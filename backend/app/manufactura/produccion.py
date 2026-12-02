"""NEXIA Manufactura M.2b (D-163): minutos por colaborador, control de producción y liquidación de la OP.

El parte diario registra los minutos producidos por colaborador en cada etapa y línea, por su código (el nombre vive en Planillas) y, si se
conoce, la OP. El control de producción muestra por OP lo que se pidió producir, lo que está en proceso, lo terminado y lo que falta ingresar.
La liquidación de la OP pide que no quede nada en proceso ni cortes abiertos: Costos cierra el objeto de costo y devuelve el costo real por
componente, y la prenda buena entra al kárdex como producto terminado (21) a ese costo, en un lote con el número de la OP; con el rubro valuado
por identificación específica, la venta la descarga de los lotes más antiguos y el costo de ventas de cada OP es proporcional a lo embarcado
(Pablo, 01/12)."""
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.manufactura import repositorio as repo_op
from app.manufactura import proceso as productos_en_proceso
from app.manufactura import repositorio_proceso as repo_proceso
from app.manufactura import repositorio_produccion as repo
from app.manufactura.router import ETAPA, UUID_RE, Estricto, _abrir, _op
from app.plataforma import eventos

router = APIRouter(prefix='/api/manufactura', tags=['manufactura'])
COMPONENTES = ('material', 'mano_obra', 'servicio', 'cif_variable', 'cif_fijo')


class LineaMinutos(Estricto):
    trabajador: str = Field(pattern=r'^[A-Za-z0-9-]{1,15}$')
    linea: str | None = Field(default=None, pattern=r'^[A-Za-z0-9 -]{1,15}$')
    tipo: str | None = Field(default=None, min_length=2, max_length=20)
    op_id: str | None = Field(default=None, pattern=UUID_RE)
    minutos: Decimal = Field(gt=0, le=1440, max_digits=6, decimal_places=1)

    @model_validator(mode='after')
    def mayusculas(self):
        self.trabajador = self.trabajador.upper()
        self.linea = self.linea.upper() if self.linea else None
        return self


class ParteMinutos(Estricto):
    fecha: date
    etapa: str = Field(pattern=ETAPA)
    lineas: list[LineaMinutos] = Field(min_length=1, max_length=300)

    @model_validator(mode='after')
    def coherente(self):
        self.etapa = self.etapa.upper()
        claves = [(x.trabajador, x.op_id, x.linea) for x in self.lineas]
        if len(set(claves)) < len(claves):
            raise ValueError('el colaborador va una sola vez por OP y línea en el parte')
        return self


class Liquidacion(Estricto):
    fecha: date
    almacen: str | None = Field(default=None, pattern=r'^[A-Za-z0-9_-]{1,20}$')   # adonde entra el producto terminado
    observacion: str | None = Field(default=None, min_length=2, max_length=300)


def _resumen(x: dict) -> dict:
    costo = {k: x[k] for k in COMPONENTES}
    total = sum(costo.values(), Decimal('0.00'))
    return {'registro': x['registro'], 'fecha': x['fecha'], 'op': x['op'], 'producto': x['producto'], 'unidad': x['unidad'], 'buenas': x['buenas'],
            'segundas': x['segundas'], 'merma': x['merma'], 'minutos': x['minutos'], 'costo': {**costo, 'total': total},
            'costo_unitario': (total / x['buenas']).quantize(Decimal('0.0001')),
            'ingreso': {'almacen': x['almacen'], 'cantidad': x['buenas'], 'costo': total} if x['almacen'] else None, 'observacion': x['observacion']}


@router.post('/minutos', status_code=201)
def registrar_minutos(d: ParteMinutos, token: str = Depends(token_actual)):
    """Parte diario de una etapa: minutos producidos por colaborador, por su código, en su línea o módulo y, si se sabe, en su OP."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha)
        if d.etapa not in {e['codigo'] for e in repo_op.etapas(conn)}:
            raise ErrorNegocio(422, 'DATOS', f'etapa inexistente: {d.etapa}')
        ids = sorted({x.op_id for x in d.lineas if x.op_id})
        ops = repo.ops_existentes(conn, ids)
        if faltan := [i for i in ids if i not in ops]:
            raise ErrorNegocio(404, 'NO_EXISTE', f"OP inexistente: {', '.join(faltan)}")
        if cerradas := [o['registro'] for o in ops.values() if o['estado'] not in ('abierta', 'en_proceso')]:
            raise ErrorNegocio(409, 'ESTADO', f"no admite minutos la OP {', '.join(sorted(cerradas))}: está liquidada o anulada")
        repo.registrar_minutos(conn, fecha, d.etapa, [x.model_dump() for x in d.lineas])
        return repo.minutos(conn, fecha, fecha, d.etapa, None)


@router.get('/minutos')
def ver_minutos(desde: date = Query(), hasta: date = Query(), etapa: str | None = Query(default=None, pattern=ETAPA),
                op_id: str | None = Query(default=None, pattern=UUID_RE), token: str = Depends(token_actual)):
    if hasta < desde or (hasta - desde).days > 366:
        raise ErrorNegocio(422, 'DATOS', 'el rango va de «desde» a «hasta» y no pasa de un año')
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.minutos(conn, desde.isoformat(), hasta.isoformat(), etapa.upper() if etapa else None, op_id)


@router.get('/control-produccion')
def control(liquidadas: bool = Query(default=False), token: str = Depends(token_actual)):
    """Por OP: a producir, en proceso, terminadas (buenas de la última etapa), segundas, merma, ingresadas, por ingresar y lo que falta."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.control(conn, ['abierta', 'en_proceso'] + (['liquidada'] if liquidadas else []))


@router.post('/ops/{op_id}/liquidacion', status_code=201)
def liquidar(d: Liquidacion, op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Liquidación de la OP sin nada en proceso ni cortes abiertos: Costos cierra su objeto de costo y devuelve el costo real; toda la merma y las
    segundas quedan en el costo de las buenas. Con almacén, la prenda buena entra al kárdex como producto terminado a ese costo."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha)
        x = _op(conn, op_id)
        if x['estado'] != 'en_proceso':
            raise ErrorNegocio(409, 'ESTADO', f"la OP {x['registro']} está {x['estado'].replace('_', ' ')}: se liquida en proceso")
        if d.fecha < date.fromisoformat(x['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'la liquidación no puede ser anterior a la OP')
        if proceso := [f"{r['en_proceso']} en {r['nombre']}" for r in x['ruta'] if r['en_proceso'] > 0]:
            raise ErrorNegocio(409, 'PENDIENTE', f"queda en proceso: {', '.join(proceso)}")
        if pendiente := [f"{x['ruta'][i - 1]['sale'] - r['entra']} de {x['ruta'][i - 1]['nombre']} a {r['nombre']}" for i, r in enumerate(x['ruta'])
                         if i > 0 and x['ruta'][i - 1]['sale'] > r['entra']]:
            raise ErrorNegocio(409, 'PENDIENTE', f"falta pasar: {', '.join(pendiente)}")
        if cortes := repo.cortes_abiertos(conn, op_id):
            raise ErrorNegocio(409, 'PENDIENTE', f"faltan cerrar las órdenes de corte {', '.join(cortes)}")
        buenas = x['ruta'][-1]['sale']
        if buenas <= 0:
            raise ErrorNegocio(409, 'PENDIENTE', f"la OP {x['registro']} no tiene producción buena que liquidar")
        if not eventos.habilitado(conn, 'costos', fecha):
            raise ErrorNegocio(409, 'MODULO', 'la OP se liquida con su costo real: la empresa no tiene contratado el módulo Costos')
        if d.almacen and not eventos.habilitado(conn, 'almacenes', fecha):
            raise ErrorNegocio(409, 'MODULO', 'el producto terminado entra por Almacenes: la empresa no tiene contratado el módulo Almacenes')
        doc = repo.documento(conn, fecha)
        objeto = repo.objeto_op(conn, op_id)
        _, r = eventos.publicar(conn, 'manufactura.liquidacion', doc, {'cierre': {'objeto_id': objeto},
                                                                       'glosa': f"Liquidación de la OP {x['registro']}"}, fecha, solo=('costos',))
        costo = {c: Decimal(str(v)) for c, v in r['costos']['costo'].items()}
        componentes = {c: costo.get(c, Decimal('0.00')) for c in COMPONENTES}
        almacen = d.almacen.upper() if d.almacen else None
        if almacen:
            eventos.publicar(conn, 'manufactura.ingreso_producto', doc, {
                'kardex': [{'linea': 1, 'tipo': 'ingreso', 'item_id': x['item_id'], 'almacen': almacen, 'cantidad': str(buenas), 'objeto_id': objeto, 'lote': x['registro'],
                            'costo': str(sum(componentes.values(), Decimal('0.00')))}],
                'glosa': f"Producto terminado {x['producto']} de la OP {x['registro']}"[:200]}, fecha, solo=('almacenes', 'contabilidad'))
        if en_23 := repo_proceso.en_23(conn, op_id):                      # D-171: lo que la OP tenía en la 23 sale contra la 713101
            productos_en_proceso.publicar(conn, doc, fecha, [{'op_id': op_id, 'objeto': objeto, 'cuenta': z['cuenta'], 'importe': -z['importe']} for z in en_23],
                             f"Sale de productos en proceso la OP {x['registro']}")
        repo.liquidar(conn, {'op_id': op_id, 'documento_id': doc, 'fecha': fecha, 'buenas': buenas, 'segundas': sum((s['segunda'] for s in x['ruta']), Decimal('0')),
                             'merma': sum((s['merma'] for s in x['ruta']), Decimal('0')), 'minutos': repo.minutos_op(conn, op_id), 'almacen': almacen, **componentes,
                             'observacion': d.observacion})
        return _resumen(repo.liquidacion(conn, op_id))


@router.get('/ops/{op_id}/liquidacion')
def ver_liquidacion(op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        x = _op(conn, op_id)
        y = repo.liquidacion(conn, op_id)
        if y is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f"la OP {x['registro']} no está liquidada")
        return _resumen(y)
