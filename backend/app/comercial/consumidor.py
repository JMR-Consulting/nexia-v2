"""Comercial como suscriptor de eventos (D-013, D-147): Confección informa la orden que abrió para un estilo del pedido y las prendas
que despachó; Comercial lo anota en su seguimiento de producción sin leer las tablas de Confección."""
from sqlalchemy.engine import Connection

from app.comercial import repositorio as repo
from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('comercial')
def seguimiento(conn: Connection, evento_id: str, tipo: str) -> dict:
    p = (fila(conn, "SELECT datos -> 'pedido' AS p FROM evento WHERE id = CAST(:e AS uuid)", e=evento_id) or {}).get('p')
    anotado = False
    if p:
        anotado = repo.avance(conn, p['pedido_id'], p['estilo'], p.get('orden'), p.get('despachadas'))
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'comercial')", e=evento_id)
    return {'anotado': anotado}
