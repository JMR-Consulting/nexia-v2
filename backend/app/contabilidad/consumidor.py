"""Contabilidad como suscriptor de eventos (D-013): proyecta el asiento con la plantilla vigente del tipo de evento."""
from sqlalchemy.engine import Connection

from app.db import valor
from app.plataforma.eventos import suscribir


@suscribir('contabilidad')
def proyectar(conn: Connection, evento_id: str, tipo: str) -> dict:
    # la glosa la propone el módulo que publica (p. ej. «Factura F001-123 · Proveedor S.A.C.»)
    a = valor(conn, "SELECT asiento_proyectar(CAST(:e AS uuid), (SELECT datos ->> 'glosa' FROM evento WHERE id = CAST(:e AS uuid)))::text", e=evento_id)
    if a is not None:
        valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'contabilidad')", e=evento_id)
    return {'asiento_id': a}
