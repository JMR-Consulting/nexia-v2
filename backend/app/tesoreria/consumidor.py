"""Tesorería como suscriptor de eventos (D-013, D-127): arma la cartera por cobrar y por pagar con lo que Ventas y Compras
publican en datos.cartera, sin leer sus tablas."""
from sqlalchemy.engine import Connection

from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('tesoreria')
def cartera(conn: Connection, evento_id: str, tipo: str) -> dict:
    e = fila(conn, "SELECT documento_id::text AS documento, datos -> 'cartera' AS cartera, datos -> 'carteras' AS carteras FROM evento WHERE id = CAST(:e AS uuid)",
             e=evento_id)
    filas_ = ([e['cartera']] if e['cartera'] else []) + list(e['carteras'] or [])   # D-130: una fila por trabajador del documento
    for c in filas_:
        ref = c.get('referencia_id')
        if ref and valor(conn, 'SELECT 1 FROM tes_documento WHERE id = CAST(:r AS uuid)', r=ref) is None:
            ref = None                                       # el comprobante que modifica es anterior a Tesorería
        valor(conn, """INSERT INTO tes_documento (empresa_id, id, documento_id, clase, lado, tipo_evento, tercero_id, comprobante, fecha, vencimiento, moneda, total,
                                                  signo, detraccion, honorarios, referencia_id)
                       VALUES (app_empresa_id(), CASE WHEN :clase IN ('comprobante', 'drawback') THEN CAST(:d AS uuid) ELSE gen_random_uuid() END, CAST(:d AS uuid), :clase, :lado,
                               :t, CAST(:tercero AS uuid), :comprobante, CAST(:fecha AS date), CAST(:vencimiento AS date), :moneda, CAST(:total AS numeric), :signo,
                               CAST(:detraccion AS numeric), :honorarios, CAST(:ref AS uuid))
                       ON CONFLICT (empresa_id, documento_id, tercero_id) DO NOTHING RETURNING 1""",
              d=e['documento'], clase=c.get('clase', 'comprobante'), lado=c['lado'], t=tipo, tercero=c['tercero_id'], comprobante=c['comprobante'], fecha=c['fecha'],
              vencimiento=c.get('vencimiento'), moneda=c['moneda'], total=c['total'], signo=c['signo'], detraccion=c.get('detraccion'),
              honorarios=bool(c.get('honorarios')), ref=ref)
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'tesoreria')", e=evento_id)
    return {'cartera': bool(filas_)}
