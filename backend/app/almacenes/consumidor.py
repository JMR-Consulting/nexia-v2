"""Almacenes como suscriptor de eventos (D-013, D-108): registra en el kárdex los bienes que Compras, Ventas o el propio
almacén publican en datos.kardex, y lleva al libro de costos el consumo imputado a una orden o proyecto (D-109)."""
from decimal import Decimal

from sqlalchemy.engine import Connection

from app.almacenes import repositorio as repo
from app.comun.errores import ErrorNegocio
from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('almacenes')
def registrar(conn: Connection, evento_id: str, tipo: str) -> dict:
    e = fila(conn, """SELECT e.documento_id::text AS documento, e.datos -> 'kardex' AS kardex, d.fecha_operativa::text AS fecha
                      FROM evento e JOIN documento d ON d.empresa_id = e.empresa_id AND d.id = e.documento_id WHERE e.id = CAST(:e AS uuid)""", e=evento_id)
    movimientos = []
    for k in e['kardex'] or []:
        if k['tipo'] == 'precio':                                     # D-237: diferencia de precio de la factura contra la orden
            ubicacion = k.get('ubicacion_id') or repo.ubicaciones(conn, [k['almacen']]).get(k['almacen'])
            repo.ajustar_precio(conn, int(k['linea']), e['documento'], evento_id, k['item_id'], ubicacion,
                                Decimal(k['importe']), Decimal(k['cantidad']), k['documentos'], repo.tiene_costo_venta(conn, k['item_id']), e['fecha'])
            continue
        if k['tipo'].startswith('devolucion_'):
            d = _devolucion(conn, e, evento_id, k)
            movimientos += d if isinstance(d, list) else [d]
            continue
        item = repo.items(conn, [k['item_id']])[k['item_id']]
        if 'almacen' in k:                                            # D-154: otro módulo nombra el almacén por su código; aquí se resuelve
            k = {**k, 'ubicacion_id': repo.ubicaciones(conn, [k['almacen']]).get(k['almacen'])}
            if k['ubicacion_id'] is None:
                raise ErrorNegocio(404, 'NO_EXISTE', f"almacén inexistente: {k['almacen']}")
            if not item['afecta_almacen']:
                raise ErrorNegocio(422, 'DATOS', f"el ítem {item['codigo']} es de un rubro que no se almacena")
        entra = k['tipo'] in ('ingreso', 'ajuste_mas')
        if not entra and 'lote' not in k and item['metodo_valuacion'] == 'identificacion_especifica':
            movimientos += _por_lotes(conn, e, evento_id, k, item)
            continue
        lote = repo.lote(conn, k['item_id'], k['lote'], e['fecha']) if 'lote' in k else repo.lote_general(conn, k['item_id'], e['fecha'])
        destino = k['destino_id'] if k['tipo'] == 'transferencia' else k['ubicacion_id'] if entra else None   # D-236: de almacén a almacén
        m = repo.registrar(conn, f"kardex:{e['documento']}:{k['linea']}", e['documento'], evento_id, k['tipo'], lote,
                           None if entra else k['ubicacion_id'], destino, k.get('objeto_id'),
                           Decimal(k['cantidad']), item['unidad_base'], Decimal(k['costo']) if entra else None, e['fecha'])
        if k['tipo'] == 'consumo' and m['costo_total'] > 0:          # 171: el consumo valorizado entra al libro de costos por el mismo importe
            repo.acumular(conn, f"costo:{e['documento']}:{k['linea']}", e['documento'], evento_id, e['fecha'][:7], 'consumo', m['id'],
                          k['objeto_id'], repo.componente(conn, 'material'), m['costo_total'], m['cantidad_base'], m['id'])
        if k.get('rebaja_objeto') and m['costo_total'] > 0:           # D-164: lo que vuelve de la orden rebaja su costo
            repo.rebajar(conn, f"costo:{e['documento']}:{k['linea']}", e['documento'], evento_id, e['fecha'][:7], k['objeto_id'], m['costo_total'])
        movimientos.append(m)
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'almacenes')", e=evento_id)
    return {'movimientos': movimientos}


def _por_lotes(conn: Connection, e: dict, evento_id: str, k: dict, item: dict) -> list[dict]:
    """D-163: salida de un ítem por identificación específica (p. ej. la prenda de varias OP): se descarga de los lotes más antiguos y cada
    parte sale al costo de su lote con la OP que lo produjo como objeto, así el costo de ventas es proporcional a lo embarcado de cada OP."""
    falta, movs = Decimal(k['cantidad']), []
    for n, x in enumerate(repo.lotes_con_saldo(conn, k['item_id'], k['ubicacion_id']), 1):
        if falta <= 0:
            break
        parte = min(falta, x['cantidad_base'])
        m = repo.registrar(conn, f"kardex:{e['documento']}:{k['linea'] * 1000 + n}", e['documento'], evento_id, k['tipo'], x['id'], k['ubicacion_id'],
                           k.get('destino_id') if k['tipo'] == 'transferencia' else None,
                           k.get('objeto_id') or x['objeto'], parte, item['unidad_base'], None, e['fecha'])
        if k['tipo'] == 'consumo' and m['costo_total'] > 0:
            repo.acumular(conn, f"costo:{e['documento']}:{k['linea'] * 1000 + n}", e['documento'], evento_id, e['fecha'][:7], 'consumo', m['id'],
                          k['objeto_id'], repo.componente(conn, 'material'), m['costo_total'], m['cantidad_base'], m['id'])
        movs.append(m)
        falta -= parte
    if falta > 0:
        disponible = Decimal(k['cantidad']) - falta
        raise ErrorNegocio(409, 'NX082', f"existencia insuficiente de {item['codigo']}: hay {disponible.normalize():f}, se pide {Decimal(k['cantidad']).normalize():f}")
    return movs


def _devolucion_por_lotes(conn: Connection, e: dict, evento_id: str, k: dict, item: dict, partes: list[dict], cantidad: Decimal) -> list[dict]:
    """Lo devuelto vuelve a los lotes de donde salió, empezando por el último descargado, al costo unitario con que salió de cada uno y con la
    OP del lote como objeto; así el extorno del costo de ventas lleva la misma OP como anexo."""
    vendido = sum(p['cantidad_base'] for p in partes)
    if sum(p['devuelto'] for p in partes) + cantidad > vendido:
        raise ErrorNegocio(422, 'DATOS', f"se devolvería más {item['codigo']} del que salió con el comprobante ({vendido})")
    falta, movs = cantidad, []
    for n, p in enumerate(partes, 1):
        libre = p['cantidad_base'] - p['devuelto']
        if falta <= 0 or libre <= 0:
            continue
        q = min(falta, libre)
        costo = p['costo_total'] if q == p['cantidad_base'] else (p['costo_total'] * q / p['cantidad_base']).quantize(Decimal('0.01'))
        movs.append(repo.registrar(conn, f"kardex:{e['documento']}:{k['linea'] * 1000 + n}", e['documento'], evento_id, 'ingreso', p['lote'], None, p['ubicacion'],
                                   p['objeto'], q, item['unidad_base'], costo, e['fecha']))
        falta -= q
    return movs


def _devolucion(conn: Connection, e: dict, evento_id: str, k: dict) -> dict:
    """D-111: devolución al mismo costo. Compra: se compensa el ingreso original a su costo histórico (172). Venta: el bien
    reingresa al almacén de donde salió, al costo unitario con que salió."""
    compra = k['tipo'] == 'devolucion_compra'
    o = repo.movimiento_original(conn, k['referencia_id'], k['item_id'], 'ingreso' if compra else 'venta')
    item = repo.items(conn, [k['item_id']])[k['item_id']]
    if o is None:
        raise ErrorNegocio(422, 'DATOS', f"el comprobante que se modifica no movió {item['codigo']} en el almacén: la devolución no se puede valorizar")
    cantidad = Decimal(k['cantidad'])
    if compra:
        n = repo.contar_devoluciones(conn, k['referencia_id']) + 1          # clave propia de cada devolución del mismo comprobante
        return repo.compensar(conn, f'devolucion:{n}', o['id'], cantidad)
    partes = repo.salidas_por_lote(conn, k['referencia_id'], k['item_id'], k['referencia_id'])
    if item['metodo_valuacion'] == 'identificacion_especifica' and partes:  # D-167: vuelve a los lotes de donde salió, con su OP
        return _devolucion_por_lotes(conn, e, evento_id, k, item, partes, cantidad)
    if repo.devuelto(conn, k['referencia_id'], k['item_id']) + cantidad > o['cantidad_base']:
        raise ErrorNegocio(422, 'DATOS', f"se devolvería más {item['codigo']} del que salió con el comprobante ({o['cantidad_base']})")
    costo = o['costo_total'] if cantidad == o['cantidad_base'] else (o['costo_total'] * cantidad / o['cantidad_base']).quantize(Decimal('0.01'))
    return repo.registrar(conn, f"kardex:{e['documento']}:{k['linea']}", e['documento'], evento_id, 'ingreso',
                          repo.lote_general(conn, k['item_id'], e['fecha']), None, o['ubicacion'], None, cantidad, item['unidad_base'], costo, e['fecha'])
