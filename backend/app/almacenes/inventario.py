"""Almacenes · toma de inventario físico (D-197). Se abre el conteo de un almacén a una fecha con el saldo del kárdex de cada ítem,
se registra lo contado y al cerrarlo la diferencia entra al kárdex como ajuste: el sobrante (ajuste_mas) al costo promedio del ítem
a la fecha, o al costo unitario indicado si el kárdex no tenía saldo; el faltante (ajuste_menos) sale a su costo. Contabilidad genera
el asiento con la plantilla almacenes.inventario. Al cerrar se vuelve a leer el kárdex a la fecha: lo registrado después de abrir el
conteo con fecha anterior también cuenta."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field

from app.almacenes import repositorio as repo
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/almacenes', tags=['almacenes'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
ALMACEN_RE = r'^[A-Z0-9_-]{1,20}$'
C = Decimal('0.01')


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Apertura(Estricto):
    almacen: str = Field(pattern=ALMACEN_RE)
    fecha: date


class LineaConteo(Estricto):
    item_id: str = Field(pattern=UUID_RE)
    contado: Decimal = Field(ge=0, max_digits=20, decimal_places=6)
    costo_unitario: Decimal | None = Field(default=None, gt=0, max_digits=24, decimal_places=10)   # solo para un ítem sin saldo en el kárdex


class Conteo(Estricto):
    lineas: list[LineaConteo] = Field(min_length=1, max_length=2000)


def _diferencias(v: dict) -> dict:
    """Diferencia y su valor por línea, y los totales de faltante y sobrante."""
    faltante = sobrante = Decimal('0.00')
    for x in v['lineas']:
        x['unitario'] = (x['costo_teorico'] / x['teorico']).quantize(Decimal('0.000001')) if x['teorico'] else x['costo_unitario']
        if x['contado'] is None:
            x['diferencia'] = x['valor_diferencia'] = None
            continue
        x['diferencia'] = x['contado'] - x['teorico']
        if x['diferencia'] < 0:
            x['valor_diferencia'] = -(x['costo_teorico'] if x['contado'] == 0 else (x['costo_teorico'] * -x['diferencia'] / x['teorico']).quantize(C, ROUND_HALF_UP))
            faltante -= x['valor_diferencia']
        else:
            base = x['costo_teorico'] / x['teorico'] if x['teorico'] else x['costo_unitario']
            x['valor_diferencia'] = (base * x['diferencia']).quantize(C, ROUND_HALF_UP)
            sobrante += x['valor_diferencia']
    pendientes = sum(1 for x in v['lineas'] if x['contado'] is None)
    for x in v['lineas']:
        del x['metodo_valuacion']
    return {**{k: v[k] for k in v if k != 'ubicacion_id'}, 'resumen': {'items': len(v['lineas']), 'por_contar': pendientes, 'faltante': faltante,
                                                                      'sobrante': sobrante, 'neto': sobrante - faltante}}


def _vista(conn, i: str) -> dict:
    v = repo.inventario(conn, i)
    if v is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'inventario inexistente')
    return _diferencias(v)


@router.post('/inventarios', status_code=201)
def abrir(d: Apertura, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        ub = repo.ubicaciones(conn, [d.almacen]).get(d.almacen)
        if ub is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f'almacén inexistente: {d.almacen}')
        abierto = repo.conteo_abierto(conn, ub)
        if abierto:
            raise ErrorNegocio(409, 'EXISTE', f'el almacén {d.almacen} ya tiene el conteo {abierto} abierto: ciérrelo antes de abrir otro')
        fecha = d.fecha.isoformat()
        doc = repo.documento(conn, 'TIF', fecha)
        repo.crear_inventario(conn, doc, ub, fecha, [s for s in repo.saldos_a_fecha(conn, ub, fecha) if s['cantidad'] > 0])
        return _vista(conn, doc)


@router.get('/inventarios')
def listar(almacen: str | None = Query(default=None, pattern=ALMACEN_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.inventarios(conn, almacen)


@router.get('/inventarios/{inventario_id}')
def ver(inventario_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return _vista(conn, inventario_id)


@router.put('/inventarios/{inventario_id}/conteo')
def contar(d: Conteo, inventario_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Registra o corrige lo contado. Un ítem que no está en la lista (el kárdex no tenía saldo) se agrega con su costo unitario."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        v = repo.inventario(conn, inventario_id)
        if v is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'inventario inexistente')
        if v['estado'] != 'conteo':
            raise ErrorNegocio(409, 'ESTADO', f"el inventario {v['registro']} está cerrado")
        ids = [x.item_id for x in d.lineas]
        if len(set(ids)) < len(ids):
            raise ErrorNegocio(422, 'DATOS', 'cada ítem va una sola vez en el conteo')
        items = repo.items(conn, ids)
        faltan = sorted(set(ids) - set(items))
        if faltan:
            raise ErrorNegocio(404, 'NO_EXISTE', f'ítem inexistente: {faltan[0]}')
        sin = sorted(x['codigo'] for x in items.values() if not x['afecta_almacen'])
        if sin:
            raise ErrorNegocio(422, 'DATOS', f'el ítem {sin[0]} es de un rubro que no se almacena')
        listados = {x['item_id']: x for x in v['lineas']}
        for x in d.lineas:
            if x.item_id not in listados:                                 # saldo que entró con fecha del inventario después de abrirlo
                s = next(iter(repo.saldos_a_fecha(conn, v['ubicacion_id'], v['fecha'], x.item_id)), None)
                if s and s['cantidad'] > 0:
                    repo.crear_linea(conn, inventario_id, s)
                    listados[x.item_id] = {'teorico': s['cantidad'], 'costo_unitario': None}
            nuevo = x.item_id not in listados or listados[x.item_id]['teorico'] == 0
            if nuevo and x.contado > 0 and x.costo_unitario is None and not (x.item_id in listados and listados[x.item_id]['costo_unitario']):
                raise ErrorNegocio(422, 'DATOS', f"el ítem {items[x.item_id]['codigo']} no tiene saldo en el kárdex: indique su costo unitario")
            if not nuevo and x.costo_unitario is not None:
                raise ErrorNegocio(422, 'DATOS', f"el ítem {items[x.item_id]['codigo']} se valoriza a su costo promedio del kárdex: no lleva costo unitario")
            if nuevo and x.contado == 0 and x.item_id not in listados:
                continue                                                # contar cero de algo que no había no agrega nada
            repo.contar(conn, inventario_id, x.item_id, x.contado, x.costo_unitario if nuevo else None)
        return _vista(conn, inventario_id)


@router.post('/inventarios/{inventario_id}/cierre')
def cerrar(inventario_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        v = repo.inventario(conn, inventario_id)
        if v is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'inventario inexistente')
        if v['estado'] != 'conteo':
            raise ErrorNegocio(409, 'ESTADO', f"el inventario {v['registro']} ya está cerrado")
        por_contar = [x['item'] for x in v['lineas'] if x['contado'] is None]
        if por_contar:
            raise ErrorNegocio(422, 'DATOS', f"faltan contar {len(por_contar)} ítems, el primero {por_contar[0]}: registre cero si no hay")
        for s in repo.saldos_a_fecha(conn, v['ubicacion_id'], v['fecha']):    # lo registrado con fecha anterior después de abrir el conteo
            x = next((y for y in v['lineas'] if y['item_id'] == s['item_id']), None)
            if x and (x['teorico'], x['costo_teorico']) != (max(s['cantidad'], Decimal('0')), max(s['costo'], Decimal('0.00'))):
                repo.actualizar_teorico(conn, inventario_id, s['item_id'], max(s['cantidad'], Decimal('0')), max(s['costo'], Decimal('0.00')))
            elif x is None and s['cantidad'] > 0:
                item = repo.items(conn, [s['item_id']])[s['item_id']]['codigo']
                raise ErrorNegocio(409, 'ESTADO', f'el ítem {item} tiene saldo a la fecha del inventario que no estaba al abrir el conteo: cuéntelo')
        vista = _vista(conn, inventario_id)
        kardex, n = [], 0
        for x in vista['lineas']:
            if x['diferencia'] == 0:
                continue
            n += 1
            if x['diferencia'] > 0:
                kardex.append({'linea': n, 'tipo': 'ajuste_mas', 'item_id': x['item_id'], 'ubicacion_id': v['ubicacion_id'], 'cantidad': str(x['diferencia']),
                               'costo': str(x['valor_diferencia'])})
            else:
                kardex.append({'linea': n, 'tipo': 'ajuste_menos', 'item_id': x['item_id'], 'ubicacion_id': v['ubicacion_id'], 'cantidad': str(-x['diferencia'])})
        asiento = None
        if kardex:
            if eventos.habilitado(conn, 'contabilidad', v['fecha']):
                sin = repo.rubros_sin_existencia(conn, [k['item_id'] for k in kardex])
                if sin:
                    raise ErrorNegocio(422, 'DATOS', f'el rubro {sin[0]} no tiene cuenta de existencias: complétela en «Rubros»')
            _, r = eventos.publicar(conn, 'almacenes.inventario', inventario_id, {'kardex': kardex, 'glosa': f"Inventario físico {v['registro']} · almacén {v['almacen']}"},
                                    v['fecha'])
            if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
                raise ErrorNegocio(409, 'SIN_ASIENTO', 'el ajuste del inventario no genera asiento con la plantilla vigente')
            asiento = r.get('contabilidad', {}).get('asiento_id')
        repo.cerrar_inventario(conn, inventario_id)
        return {**_vista(conn, inventario_id), 'asiento_id': asiento}
