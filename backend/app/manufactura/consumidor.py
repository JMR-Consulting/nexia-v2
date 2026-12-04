"""Manufactura como suscriptor de eventos (D-013, D-167): lo que Comercial pide producir de un pedido llega como requerimiento por estilo, con
sus colores, tallas y cantidades; y la factura del taller que Compras carga a la OP queda para controlarla contra la liquidación de su
orden de servicio (D-181). Sin leer tablas de Comercial ni de Compras."""
import json

from sqlalchemy.engine import Connection

from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('manufactura')
def consumir(conn: Connection, evento_id: str, tipo: str) -> dict:
    requerimiento = None
    if tipo == 'comercial.produccion':
        x = fila(conn, "SELECT datos -> 'produccion' AS p FROM evento WHERE id = CAST(:e AS uuid)", e=evento_id)['p']
        requerimiento = valor(conn, """INSERT INTO mfg_requerimiento (empresa_id, evento_id, pedido_id, pedido, po, cliente_id, estilo, descripcion, destino, entrega, lineas)
                                       VALUES (app_empresa_id(), CAST(:e AS uuid), CAST(:pedido_id AS uuid), :pedido, :po, CAST(:cliente_id AS uuid), :estilo,
                                               :descripcion, :destino, CAST(:entrega AS date), CAST(:lineas AS jsonb))
                                       ON CONFLICT DO NOTHING RETURNING id::text""",
                              e=evento_id, **{**{k: x.get(k) for k in ('pedido_id', 'pedido', 'po', 'cliente_id', 'estilo', 'descripcion', 'destino', 'entrega')},
                                              'lineas': json.dumps(x['lineas'])})
    facturas = 0
    e = fila(conn, "SELECT datos -> 'costos' AS costos, datos -> 'cartera' AS cartera, documento_id::text AS documento FROM evento WHERE id = CAST(:e AS uuid)", e=evento_id)
    if tipo.startswith('compras.') and e['cartera'] and e['cartera'].get('signo') == 1:
        for c in e['costos'] or []:
            if c['componente'] != 'servicio':
                continue
            orden = valor(conn, """SELECT s.documento_id::text FROM mfg_orden_servicio s JOIN mfg_op o ON o.empresa_id = s.empresa_id AND o.documento_id = s.op_id
                                   WHERE o.objeto_costo_id = CAST(:obj AS uuid) AND s.tercero_id = CAST(:t AS uuid) AND s.estado <> 'anulada'
                                   ORDER BY s.fecha, s.documento_id LIMIT 1""", obj=c['objeto_id'], t=e['cartera']['tercero_id'])
            if orden is None:
                continue
            valor(conn, """INSERT INTO mfg_orden_servicio_factura (empresa_id, documento_id, linea, orden_id, comprobante, fecha, moneda, importe)
                           VALUES (app_empresa_id(), CAST(:d AS uuid), :l, CAST(:o AS uuid), :c, CAST(:f AS date), :m, CAST(:i AS numeric))
                           ON CONFLICT DO NOTHING RETURNING 1""", d=e['documento'], l=c['linea'], o=orden, c=e['cartera']['comprobante'], f=e['cartera']['fecha'],
                  m=e['cartera']['moneda'], i=c.get('original', c['importe']))
            facturas += 1
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'manufactura')", e=evento_id)
    return {'requerimiento': requerimiento, 'facturas_taller': facturas}
