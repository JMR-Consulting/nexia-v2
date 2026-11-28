"""Almacenes como suscriptor de eventos (D-013, D-108): registra en el kárdex los bienes que Compras, Ventas o el propio
almacén publican en datos.kardex, y lleva al libro de costos el consumo imputado a una orden o proyecto (D-109)."""
from decimal import Decimal

from sqlalchemy.engine import Connection

from app.almacenes import repositorio as repo
from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('almacenes')
def registrar(conn: Connection, evento_id: str, tipo: str) -> dict:
    e = fila(conn, """SELECT e.documento_id::text AS documento, e.datos -> 'kardex' AS kardex, d.fecha_operativa::text AS fecha
                      FROM evento e JOIN documento d ON d.empresa_id = e.empresa_id AND d.id = e.documento_id WHERE e.id = CAST(:e AS uuid)""", e=evento_id)
    movimientos = []
    for k in e['kardex'] or []:
        item = repo.items(conn, [k['item_id']])[k['item_id']]
        lote = repo.lote_general(conn, k['item_id'], e['fecha'])
        entra = k['tipo'] in ('ingreso', 'ajuste_mas')
        m = repo.registrar(conn, f"kardex:{e['documento']}:{k['linea']}", e['documento'], evento_id, k['tipo'], lote,
                           None if entra else k['ubicacion_id'], k['ubicacion_id'] if entra else None, k.get('objeto_id'),
                           Decimal(k['cantidad']), item['unidad_base'], Decimal(k['costo']) if entra else None, e['fecha'])
        if k['tipo'] == 'consumo' and m['costo_total'] > 0:          # 171: el consumo valorizado entra al libro de costos por el mismo importe
            repo.acumular(conn, f"costo:{e['documento']}:{k['linea']}", e['documento'], evento_id, e['fecha'][:7], 'consumo', m['id'],
                          k['objeto_id'], repo.componente(conn, 'material'), m['costo_total'], m['cantidad_base'], m['id'])
        movimientos.append(m)
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'almacenes')", e=evento_id)
    return {'movimientos': movimientos}
