"""NEXIA Agroexportación A.5: campo, costo de la campaña y cosecha propia a valor razonable (D-189 y D-190, NIC 41).

Cada campaña es un objeto de costo (campana_agro) al que Almacén, Planillas, Compras y Costos cargan insumos, mano de obra, servicios y CIF.
Cuentas de Pablo (D-190, 07/12), por defecto en la plantilla y cambiables por el contador (D-213): al cierre de cada mes el costo acumulado de la campaña pasa a la 231101 (cultivo anual o estacional) o a la
352201 (plantación permanente en desarrollo) contra la 713101. Al cosechar, el ticket de balanza de origen propio entra a la 241101 a su
valor razonable menos costos de venta (NIC 41, párrafos 13 y 28); sale de la 23 o la 35 el costo de la campaña aún no cosechado y la
diferencia va a la 762201. Así la fruta propia entra al proceso (A.4) como la del acopio. Al cerrar la campaña, Costos devuelve su costo real;
el costo posterior a la última cosecha sale de la 23 o la 35 contra la 762201 y el resultado es el valor de lo cosechado menos el costo."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, Depends, Path
from pydantic import Field

from app.agro import repositorio as repo_agro
from app.agro import repositorio_campo as repo
from app.agro import repositorio_proceso as repo_proceso
from app.agro.router import UUID_RE, Estricto, _abrir, _existe
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/agro', tags=['agro'])
ALMACEN = r'^[A-Za-z0-9_-]{1,20}$'
COMPONENTES = ('material', 'mano_obra', 'servicio', 'cif_variable', 'cif_fijo')
C2 = Decimal('0.01')


class Cosecha(Estricto):
    fecha: date
    recepcion_id: str = Field(pattern=UUID_RE)
    almacen: str = Field(pattern=ALMACEN)
    valor_kilo: Decimal = Field(gt=0, max_digits=12, decimal_places=4)        # valor razonable menos costos de venta, por kilo


class CierreCampana(Estricto):
    fecha: date


def _trasladar(conn, c: dict, doc: str, fecha: str, acumulado: Decimal) -> Decimal:
    """Deja en la 23 o la 35 el costo acumulado de la campaña aún no cosechado (contra la 713101); devuelve lo que queda en ella."""
    meta = acumulado - repo.transferido(conn, c['id'])
    dif = meta - repo.en_proceso(conn, c['id'])
    if dif:
        eventos.publicar(conn, 'agro.campana_proceso', doc, {
            'lineas': [{'objeto': c['objeto_id'], f"sube_{c['clase']}": format(dif, 'f') if dif > 0 else '0', f"baja_{c['clase']}": format(-dif, 'f') if dif < 0 else '0'}],
            'glosa': f"Costo de la campaña {c['codigo']} del lote {c['lote_campo']} en proceso"[:200]}, fecha, solo=('contabilidad',))
        repo.registrar_proceso(conn, c['id'], doc, fecha, c['clase'], dif)
    return meta


def _campana(conn, campana_id: str) -> dict:
    c = _existe(repo.campana(conn, campana_id), 'campaña')
    if c['objeto_id'] is None:
        repo.crear_objeto(conn, campana_id)
        c = repo.campana(conn, campana_id)
    cs = repo.cosechas(conn, campana_id)
    return {**c, 'cosechas': cs, 'kilos': sum((x['kilos'] for x in cs), Decimal('0.000')), 'valor': sum((x['valor'] for x in cs), Decimal('0.00')),
            'cierre': repo.cierre(conn, campana_id)}


@router.get('/campanas/{campana_id}/costo')
def ver_campana(campana_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """La campaña con su objeto de costo (para cargarle insumos, mano de obra y servicios), sus cosechas valorizadas y su cierre."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return _campana(conn, campana_id)


@router.post('/campanas/{campana_id}/cosechas', status_code=201)
def valorizar_cosecha(d: Cosecha, campana_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Cosecha propia (CSA): el neto del ticket de balanza de la campaña entra al kárdex a su valor razonable menos costos de venta, contra la
    ganancia por medición; cada ticket se valoriza una sola vez."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha, 'agro.recepcion.registrar')
        c = _campana(conn, campana_id)
        if c['estado'] != 'abierta':
            raise ErrorNegocio(409, 'ESTADO', f"la campaña {c['codigo']} del lote {c['lote_campo']} está cerrada")
        r = _existe(repo_agro.recepcion(conn, d.recepcion_id), 'recepción')
        if r['origen'] != 'propio' or repo.recepcion_campana(conn, d.recepcion_id) != campana_id:
            raise ErrorNegocio(422, 'DATOS', f"la recepción {r['registro']} no es cosecha de la campaña {c['codigo']} del lote {c['lote_campo']}")
        if r['estado'] not in ('aceptado', 'aceptado_descuento'):
            raise ErrorNegocio(409, 'ESTADO', f"la recepción {r['registro']} está {r['estado'].replace('_', ' ')}: se valoriza la cosecha aceptada en calidad")
        if previa := repo.cosecha_de_recepcion(conn, d.recepcion_id):
            raise ErrorNegocio(409, 'DUPLICADO', f"la recepción {r['registro']} ya se valorizó en la cosecha {previa}")
        if d.fecha < date.fromisoformat(r['fecha']):
            raise ErrorNegocio(422, 'DATOS', f"la cosecha no puede valorizarse antes de la recepción {r['registro']} ({r['fecha']})")
        if not eventos.habilitado(conn, 'almacenes', fecha):
            raise ErrorNegocio(409, 'MODULO', 'la cosecha entra al kárdex: la empresa no tiene contratado el módulo Almacenes')
        # D-200: la fruta propia entra con el ítem de fruta propia del producto, para no promediarse con la comprada
        propio = repo_agro.item_propio(conn, r['item_id'])
        if propio is None:
            raise ErrorNegocio(422, 'DATOS', f"registre el ítem de la fruta propia de {r['producto']} en su ficha: su costo se lleva aparte del de la fruta comprada")
        if not repo_proceso.items(conn, [propio['item_id']])[propio['item_id']]['afecta_almacen']:
            raise ErrorNegocio(422, 'DATOS', f"el ítem {propio['codigo']} no está en un rubro que afecte al almacén")
        kilos = r['neto']
        importe = (kilos * d.valor_kilo).quantize(C2, ROUND_HALF_UP)
        doc = repo_proceso.documento(conn, 'CSA', fecha)
        # D-190: la cosecha lleva el costo de la campaña acumulado hasta su mes y aún no cosechado; la diferencia con su valor va a la 762201
        costo = _trasladar(conn, c, doc, fecha, repo.costo_acumulado(conn, c['objeto_id'], fecha[:7]))
        dif = importe - costo
        _, res = eventos.publicar(conn, 'agro.cosecha', doc, {
            'kardex': [{'linea': 1, 'tipo': 'ingreso', 'item_id': propio['item_id'], 'almacen': d.almacen.upper(), 'cantidad': format(kilos, 'f'), 'lote': r['registro'],
                        'costo': format(importe, 'f')}],
            'lineas': [{'objeto': c['objeto_id'], f"costo_{c['clase']}": format(costo, 'f'), 'ganancia': format(max(dif, Decimal('0')), 'f'),
                        'perdida': format(max(-dif, Decimal('0')), 'f')}],
            'glosa': f"Cosecha propia {r['registro']} · campaña {c['codigo']} del lote {c['lote_campo']} a valor razonable"[:200]}, fecha, solo=('almacenes', 'contabilidad'))
        if costo:
            repo.registrar_proceso(conn, campana_id, doc, fecha, c['clase'], -costo)
        repo.registrar_cosecha(conn, doc, {'campana_id': campana_id, 'recepcion_id': d.recepcion_id, 'fecha': fecha, 'almacen': d.almacen.upper(), 'kilos': kilos,
                                           'valor_kilo': d.valor_kilo, 'valor': importe, 'costo': costo, 'item_id': propio['item_id']})
        return {**_campana(conn, campana_id), 'asiento_id': (res.get('contabilidad') or {}).get('asiento_id')}


@router.post('/campanas/{campana_id}/cierre', status_code=201)
def cerrar_campana(d: CierreCampana, campana_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Cierre de la campaña (CCA): Costos cierra su objeto y devuelve el costo real; resultado = valor de lo cosechado − costo de la campaña."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha, 'agro.maestro.administrar')
        c = _campana(conn, campana_id)
        if c['estado'] != 'abierta':
            raise ErrorNegocio(409, 'ESTADO', f"la campaña {c['codigo']} del lote {c['lote_campo']} ya está cerrada")
        if d.fecha < date.fromisoformat(c['siembra']) or any(d.fecha < date.fromisoformat(x['fecha']) for x in c['cosechas']):
            raise ErrorNegocio(422, 'DATOS', 'la campaña no puede cerrarse antes de su siembra ni de su última cosecha')
        if not eventos.habilitado(conn, 'costos', fecha):
            raise ErrorNegocio(409, 'MODULO', 'la campaña se cierra con su costo real: la empresa no tiene contratado el módulo Costos')
        doc = repo_proceso.documento(conn, 'CCA', fecha)
        _, r = eventos.publicar(conn, 'agro.cierre_campana', doc, {'cierre': {'objeto_id': c['objeto_id']},
                                                                    'glosa': f"Cierre de la campaña {c['codigo']} del lote {c['lote_campo']}"[:200]}, fecha, solo=('costos',))
        costo = {k: Decimal(str(r['costos']['costo'].get(k, '0.00'))) for k in COMPONENTES}
        total = sum(costo.values(), Decimal('0.00'))
        # D-190: el costo posterior a la última cosecha sale de la 23 o la 35 contra la 762201
        resto = _trasladar(conn, c, doc, fecha, total)
        if resto:
            eventos.publicar(conn, 'agro.ajuste_campana', doc, {'lineas': [{'objeto': c['objeto_id'], f"costo_{c['clase']}": format(resto, 'f')}],
                                                                'glosa': f"Costo de la campaña {c['codigo']} del lote {c['lote_campo']} posterior a su cosecha"[:200]},
                             fecha, solo=('contabilidad',))
            repo.registrar_proceso(conn, campana_id, doc, fecha, c['clase'], -resto)
        repo.cerrar(conn, campana_id, {'documento_id': doc, 'fecha': fecha, **costo, 'costo': total, 'kilos': c['kilos'], 'valor': c['valor'],
                                       'resultado': c['valor'] - total})
        return _campana(conn, campana_id)


@router.post('/campanas/proceso', status_code=201)
def cerrar_mes(d: CierreCampana, token: str = Depends(token_actual)):
    """Cierre del mes de las campañas abiertas (PCA): lleva a la 231101 o la 352201 su costo acumulado aún no cosechado, contra la 713101."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha, 'agro.maestro.administrar')
        if not eventos.habilitado(conn, 'contabilidad', fecha):
            raise ErrorNegocio(409, 'MODULO', 'la 23 se ajusta con un asiento: la empresa no tiene contratado el módulo Contabilidad')
        campanas = [_campana(conn, i) for i in repo.campanas_abiertas(conn)]
        pendientes = [(c, repo.costo_acumulado(conn, c['objeto_id'], fecha[:7]) - repo.transferido(conn, c['id']) - repo.en_proceso(conn, c['id'])) for c in campanas]
        if not any(x for _, x in pendientes):
            raise ErrorNegocio(409, 'SIN_CAMBIOS', 'la 23 y la 35 ya están iguales al costo de las campañas en curso')
        doc = repo_proceso.documento(conn, 'PCA', fecha)
        salida = []
        for c, x in pendientes:
            if x:
                _trasladar(conn, c, doc, fecha, repo.costo_acumulado(conn, c['objeto_id'], fecha[:7]))
                salida.append({'campana_id': c['id'], 'campana': c['codigo'], 'lote_campo': c['lote_campo'], 'clase': c['clase'], 'importe': x,
                               'en_proceso': repo.en_proceso(conn, c['id'])})
        return {'registro': repo.registro(conn, doc), 'fecha': fecha, 'campanas': salida}
