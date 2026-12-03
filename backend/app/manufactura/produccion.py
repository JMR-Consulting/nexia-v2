"""NEXIA Manufactura M.2b (D-163): minutos por colaborador, control de producción y liquidación de la OP.

El parte diario registra los minutos producidos por colaborador en cada etapa y línea, por su código (el nombre vive en Planillas) y, si se
conoce, la OP. El control de producción muestra por OP lo que se pidió producir, lo que está en proceso, lo terminado y lo que falta ingresar.
La liquidación de la OP pide que no quede nada en proceso ni cortes abiertos: Costos cierra el objeto de costo y devuelve el costo real por
componente, y la prenda buena entra al kárdex como producto terminado (21) a ese costo, en un lote con el número de la OP; con el rubro valuado
por identificación específica, la venta la descarga de los lotes más antiguos y el costo de ventas de cada OP es proporcional a lo embarcado
(Pablo, 01/12).

D-172 (P-90, Pablo, 03/12): el costo minuto del mes es la mano de obra directa (básica más beneficios sociales) entre los minutos producidos, y
cada OP carga sus minutos a ese costo; las segundas entran a su almacén a costo cero; una parte puede entrar a la 21 antes de liquidar, al
costo acumulado en proporción a las prendas programadas, y al liquidar entra lo que falta con el costo total menos lo ya ingresado."""
from datetime import date, timedelta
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


class Segundas(Estricto):
    item_id: str = Field(pattern=UUID_RE)                                       # el producto de segunda (211103)
    almacen: str = Field(pattern=r'^[A-Za-z0-9_-]{1,20}$')


class Liquidacion(Estricto):
    fecha: date
    almacen: str | None = Field(default=None, pattern=r'^[A-Za-z0-9_-]{1,20}$')   # adonde entra el producto terminado
    segundas: Segundas | None = None                                            # D-172: entran a costo cero
    observacion: str | None = Field(default=None, min_length=2, max_length=300)


class IngresoParcial(Estricto):
    fecha: date
    almacen: str = Field(pattern=r'^[A-Za-z0-9_-]{1,20}$')
    cantidad: Decimal = Field(gt=0, max_digits=14, decimal_places=3)


class ManoObra(Estricto):
    periodo: str = Field(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$')
    importe: Decimal = Field(gt=0, max_digits=14, decimal_places=2)            # básica más beneficios sociales de la mano de obra directa
    observacion: str | None = Field(default=None, min_length=2, max_length=300)


def _resumen(x: dict) -> dict:
    costo = {k: x[k] for k in COMPONENTES}
    total = sum(costo.values(), Decimal('0.00'))
    return {'registro': x['registro'], 'fecha': x['fecha'], 'op': x['op'], 'producto': x['producto'], 'unidad': x['unidad'], 'buenas': x['buenas'],
            'segundas': x['segundas'], 'merma': x['merma'], 'minutos': x['minutos'], 'costo': {**costo, 'total': total},
            'costo_unitario': (total / x['buenas']).quantize(Decimal('0.0001')),
            'por_partes': {'cantidad': x['parcial_cantidad'], 'costo': x['parcial_costo']},
            'ingreso': {'almacen': x['almacen'], 'cantidad': x['buenas'] - x['parcial_cantidad'], 'costo': total - x['parcial_costo']} if x['almacen'] else None,
            'ingreso_segundas': {'producto': x['segundas_item'], 'almacen': x['segundas_almacen'], 'cantidad': x['segundas'], 'costo': Decimal('0.00')}
            if x['segundas_almacen'] else None, 'observacion': x['observacion']}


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
        if repo.valorizado(conn, fecha[:7]):
            raise ErrorNegocio(409, 'ESTADO', f'la mano de obra de {fecha[:7]} ya se valorizó: no admite más minutos')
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
    """Liquidación de la OP sin nada en proceso ni cortes abiertos y con la mano de obra de sus meses valorizada: Costos cierra su objeto de
    costo y devuelve el costo real; toda la merma y las segundas quedan en el costo de las buenas. Con almacén, la prenda buena que falta entra
    al kárdex con el costo real menos lo ya ingresado por partes; las segundas entran a su almacén a costo cero (D-172)."""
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
        if (d.almacen or d.segundas) and not eventos.habilitado(conn, 'almacenes', fecha):
            raise ErrorNegocio(409, 'MODULO', 'el producto terminado entra por Almacenes: la empresa no tiene contratado el módulo Almacenes')
        if periodos := repo.periodos_sin_valorizar(conn, op_id):
            raise ErrorNegocio(409, 'PENDIENTE', f"falta valorizar la mano de obra de {', '.join(periodos)}: los minutos de la OP se cuestan al costo minuto del mes")
        segundas = sum((s['segunda'] for s in x['ruta']), Decimal('0'))
        if d.segundas:
            if segundas <= 0:
                raise ErrorNegocio(422, 'DATOS', f"la OP {x['registro']} no tiene segundas que ingresar")
            if d.segundas.item_id == x['item_id']:
                raise ErrorNegocio(422, 'DATOS', 'las segundas entran con su propio producto, distinto del de primera')
            if (item_segunda := repo.item(conn, d.segundas.item_id)) is None:
                raise ErrorNegocio(404, 'NO_EXISTE', 'producto de segunda inexistente')
        parcial = repo.parciales(conn, op_id)
        doc = repo.documento(conn, fecha)
        objeto = repo.objeto_op(conn, op_id)
        _, r = eventos.publicar(conn, 'manufactura.liquidacion', doc, {'cierre': {'objeto_id': objeto},
                                                                       'glosa': f"Liquidación de la OP {x['registro']}"}, fecha, solo=('costos',))
        costo = {c: Decimal(str(v)) for c, v in r['costos']['costo'].items()}
        componentes = {c: costo.get(c, Decimal('0.00')) for c in COMPONENTES}
        almacen = d.almacen.upper() if d.almacen else None
        resto = sum(componentes.values(), Decimal('0.00')) - parcial['costo']       # D-172: lo que falta entra con la diferencia
        if resto < 0:
            raise ErrorNegocio(409, 'DATOS', f"lo ingresado por partes ({parcial['costo']}) supera el costo real de la OP: revise el libro de costos")
        if almacen:
            eventos.publicar(conn, 'manufactura.ingreso_producto', doc, {
                'kardex': [{'linea': 1, 'tipo': 'ingreso', 'item_id': x['item_id'], 'almacen': almacen, 'cantidad': str(buenas - parcial['cantidad']), 'objeto_id': objeto,
                            'lote': x['registro'], 'costo': str(resto)}],
                'glosa': f"Producto terminado {x['producto']} de la OP {x['registro']}"[:200]}, fecha, solo=('almacenes', 'contabilidad'))
        if d.segundas:                                                                  # D-172: a costo cero, sin asiento
            eventos.publicar(conn, 'manufactura.ingreso_segundas', doc, {
                'kardex': [{'linea': 2, 'tipo': 'ingreso', 'item_id': d.segundas.item_id, 'almacen': d.segundas.almacen.upper(), 'cantidad': str(segundas),
                            'lote': x['registro'], 'costo': '0.00'}],
                'glosa': f"Segundas de la OP {x['registro']} a costo cero"[:200]}, fecha, solo=('almacenes',))
        if en_23 := repo_proceso.en_23(conn, op_id):                      # D-171: lo que la OP tenía en la 23 sale contra la 713101
            productos_en_proceso.publicar(conn, doc, fecha, [{'op_id': op_id, 'objeto': objeto, 'cuenta': z['cuenta'], 'importe': -z['importe']} for z in en_23],
                             f"Sale de productos en proceso la OP {x['registro']}")
        repo.liquidar(conn, {'op_id': op_id, 'documento_id': doc, 'fecha': fecha, 'buenas': buenas, 'segundas': segundas,
                             'merma': sum((s['merma'] for s in x['ruta']), Decimal('0')), 'minutos': repo.minutos_op(conn, op_id), 'almacen': almacen, **componentes,
                             'observacion': d.observacion, 'parcial_cantidad': parcial['cantidad'], 'parcial_costo': parcial['costo'],
                             'segundas_item_id': d.segundas.item_id if d.segundas else None, 'segundas_almacen': d.segundas.almacen.upper() if d.segundas else None})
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


@router.post('/ops/{op_id}/ingresos', status_code=201)
def ingresar_parcial(d: IngresoParcial, op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """D-172 (c): una parte de lo terminado entra a la 21 antes de liquidar (p. ej. para exportarla), al costo acumulado de la OP en proporción a
    las prendas programadas. Al liquidar, lo que falta entra con el costo total menos lo ya ingresado."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha)
        x = _op(conn, op_id)
        if x['estado'] != 'en_proceso':
            raise ErrorNegocio(409, 'ESTADO', f"la OP {x['registro']} está {x['estado'].replace('_', ' ')}: entra por partes mientras está en proceso")
        if d.fecha < date.fromisoformat(x['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'el ingreso no puede ser anterior a la OP')
        if not eventos.habilitado(conn, 'almacenes', fecha):
            raise ErrorNegocio(409, 'MODULO', 'el producto terminado entra por Almacenes: la empresa no tiene contratado el módulo Almacenes')
        if not eventos.habilitado(conn, 'costos', fecha):
            raise ErrorNegocio(409, 'MODULO', 'la parte entra al costo acumulado de la OP: la empresa no tiene contratado el módulo Costos')
        terminadas, ya = x['ruta'][-1]['sale'], repo.parciales(conn, op_id)
        if ya['cantidad'] + d.cantidad >= terminadas:
            raise ErrorNegocio(409, 'PENDIENTE', f"por partes entra menos que lo terminado ({terminadas.normalize():f}, ya ingresado {ya['cantidad'].normalize():f}): "
                                                 'lo último entra al liquidar la OP con la diferencia de costo')
        objeto = repo.objeto_op(conn, op_id)
        acumulado = repo_proceso.costo_acumulado(conn, objeto, fecha[:7])
        costo = (acumulado * d.cantidad / x['cantidad']).quantize(Decimal('0.01'))
        if costo <= 0:
            raise ErrorNegocio(409, 'PENDIENTE', f"la OP {x['registro']} aún no tiene costo acumulado en el libro de costos")
        doc = repo.documento(conn, fecha)
        almacen = d.almacen.upper()
        eventos.publicar(conn, 'manufactura.ingreso_producto', doc, {
            'kardex': [{'linea': 1, 'tipo': 'ingreso', 'item_id': x['item_id'], 'almacen': almacen, 'cantidad': str(d.cantidad), 'objeto_id': objeto, 'lote': x['registro'],
                        'costo': str(costo)}],
            'glosa': f"Producto terminado {x['producto']} de la OP {x['registro']} por partes"[:200]}, fecha, solo=('almacenes', 'contabilidad'))
        repo.ingresar_parcial(conn, {'documento_id': doc, 'op_id': op_id, 'fecha': fecha, 'almacen': almacen, 'cantidad': d.cantidad, 'costo': costo})
        total = repo.parciales(conn, op_id)
        return {**repo.ingreso_parcial(conn, doc), 'acumulado': acumulado, 'programada': x['cantidad'],
                'costo_unitario': (costo / d.cantidad).quantize(Decimal('0.0001')), 'ingresado': total}


@router.post('/mano-obra', status_code=201)
def valorizar_mano_obra(d: ManoObra, token: str = Depends(token_actual)):
    """D-172 (b): costo minuto del mes = mano de obra directa (básica más beneficios sociales) ÷ minutos producidos. Cada OP vigente carga sus
    minutos a ese costo en el libro de costos; lo de los minutos sin OP no se imputa. La mano de obra indirecta va al CIF (D-119)."""
    with transaccion(token) as conn:
        fin = (date.fromisoformat(d.periodo + '-01') + timedelta(days=31)).replace(day=1) - timedelta(days=1)
        fecha = fin.isoformat()
        _abrir(conn, fecha)
        if repo.valorizado(conn, d.periodo):
            raise ErrorNegocio(409, 'DUPLICADO', f'la mano de obra de {d.periodo} ya se valorizó')
        if not eventos.habilitado(conn, 'costos', fecha):
            raise ErrorNegocio(409, 'MODULO', 'los minutos se cuestan en el libro de costos: la empresa no tiene contratado el módulo Costos')
        grupos = repo.minutos_mes(conn, d.periodo)
        minutos = sum((g['minutos'] for g in grupos), Decimal('0'))
        if minutos <= 0:
            raise ErrorNegocio(409, 'PENDIENTE', f'no hay minutos producidos en {d.periodo}')
        ops = [g for g in grupos if g['op_id']]
        con_op = sum((g['minutos'] for g in ops), Decimal('0'))
        asignado = (d.importe * con_op / minutos).quantize(Decimal('0.01'))
        importes, acum = [], Decimal('0.00')
        for i, g in enumerate(ops):
            v = asignado - acum if i == len(ops) - 1 else (asignado * g['minutos'] / con_op).quantize(Decimal('0.01'))
            importes.append(v)
            acum += v
        doc = repo.documento(conn, fecha, 'MOM')
        if ops:
            eventos.publicar(conn, 'manufactura.mano_obra', doc, {
                'costos': [{'linea': n, 'objeto_id': g['objeto'], 'fuente': 'minutos', 'componente': 'mano_obra', 'importe': str(v), 'cantidad': str(g['minutos'])}
                           for n, (g, v) in enumerate(zip(ops, importes), 1) if v > 0],
                'glosa': f'Mano de obra directa de {d.periodo} al costo minuto'}, fecha, solo=('costos',))
        repo.valorizar(conn, {'documento_id': doc, 'periodo': d.periodo, 'importe': d.importe, 'minutos': minutos,
                              'costo_minuto': (d.importe / minutos).quantize(Decimal('0.000001')), 'minutos_sin_op': minutos - con_op,
                              'sin_op': d.importe - asignado, 'observacion': d.observacion},
                       [{'op_id': g['op_id'], 'minutos': g['minutos'], 'importe': v} for g, v in zip(ops, importes)])
        return repo.mano_obra(conn, d.periodo)


@router.get('/mano-obra')
def ver_mano_obra(periodo: str = Query(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        if (x := repo.mano_obra(conn, periodo)) is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f'la mano de obra de {periodo} no está valorizada')
        return x
