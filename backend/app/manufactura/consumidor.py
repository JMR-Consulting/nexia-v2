"""Manufactura como suscriptor de eventos (D-013, D-167): lo que Comercial pide producir de un pedido llega como requerimiento por estilo, con
sus colores, tallas y cantidades. Sin leer tablas de Comercial."""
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
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'manufactura')", e=evento_id)
    return {'requerimiento': requerimiento}
