"""NEXIA Agroexportación A.5: campo, costo de la campaña y cosecha propia a valor razonable (D-189, NIC 41).

Reglas propuestas, por confirmar (P-94): cada campaña es un objeto de costo (campana_agro) al que Almacén, Planillas, Compras y Costos cargan
sus costos (insumos con el vale de salida, mano de obra, servicios y CIF), que quedan como gasto del periodo. La cosecha propia se reconoce
al cosechar a su valor razonable menos los costos de venta por kilo, que se indica al valorizar (NIC 41, párrafos 13 y 28): el ticket de
balanza de origen propio (lote de recepción) entra al kárdex a ese valor contra la ganancia por medición (cuenta de referencia 762201), y
así la fruta propia entra al proceso (A.4) como la del acopio. Al cerrar la campaña, Costos devuelve su costo real y el resultado de la
campaña es el valor de lo cosechado menos su costo."""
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
        if not repo_proceso.items(conn, [r['item_id']])[r['item_id']]['afecta_almacen']:
            raise ErrorNegocio(422, 'DATOS', f"el ítem {r['producto']} no está en un rubro que afecte al almacén")
        kilos = r['neto']
        importe = (kilos * d.valor_kilo).quantize(C2, ROUND_HALF_UP)
        doc = repo_proceso.documento(conn, 'CSA', fecha)
        _, res = eventos.publicar(conn, 'agro.cosecha', doc, {
            'kardex': [{'linea': 1, 'tipo': 'ingreso', 'item_id': r['item_id'], 'almacen': d.almacen.upper(), 'cantidad': format(kilos, 'f'), 'lote': r['registro'],
                        'costo': format(importe, 'f')}],
            'glosa': f"Cosecha propia {r['registro']} · campaña {c['codigo']} del lote {c['lote_campo']} a valor razonable"[:200]}, fecha, solo=('almacenes', 'contabilidad'))
        repo.registrar_cosecha(conn, doc, {'campana_id': campana_id, 'recepcion_id': d.recepcion_id, 'fecha': fecha, 'almacen': d.almacen.upper(), 'kilos': kilos,
                                           'valor_kilo': d.valor_kilo, 'valor': importe})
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
        repo.cerrar(conn, campana_id, {'documento_id': doc, 'fecha': fecha, **costo, 'costo': total, 'kilos': c['kilos'], 'valor': c['valor'],
                                       'resultado': c['valor'] - total})
        return _campana(conn, campana_id)
