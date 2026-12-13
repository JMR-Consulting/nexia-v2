"""Transporte como suscriptor de eventos (D-013, D-215): Ventas informa el servicio facturado por objeto de costo y Transporte guarda lo
facturado de cada viaje, para medir su margen contra el costo, sin leer las tablas de Ventas."""
from sqlalchemy.engine import Connection

from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('transporte')
def flete_facturado(conn: Connection, evento_id: str, tipo: str) -> dict:
    s = (fila(conn, "SELECT datos -> 'servicio' AS s FROM evento WHERE id = CAST(:e AS uuid)", e=evento_id) or {}).get('s')
    viajes = []
    for x in (s or {}).get('objetos', []):
        v = valor(conn, """SELECT v.documento_id::text FROM trp_viaje v JOIN objeto_costo o ON o.empresa_id = v.empresa_id AND o.id = v.objeto_costo_id
                           WHERE v.objeto_costo_id = CAST(:o AS uuid)""", o=x['objeto_id'])
        if v:
            valor(conn, """INSERT INTO trp_viaje_factura (empresa_id, viaje_id, comprobante_id, comprobante, fecha, importe)
                           VALUES (app_empresa_id(), CAST(:v AS uuid), CAST(:d AS uuid), :n, CAST(:f AS date), :i) RETURNING 1""",
                  v=v, d=s['comprobante_id'], n=s['comprobante'], f=s['fecha'], i=x['importe'])
            viajes.append(v)
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'transporte')", e=evento_id)
    return {'viajes': viajes}
