"""Estudio contable como suscriptor de eventos (D-013, D-218): Ventas informa los honorarios facturados a los clientes del estudio y
Tesorería sus cobros y depósitos de detracción; el estudio arma su cobranza por cliente sin leer las tablas de esos módulos."""
from sqlalchemy.engine import Connection

from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('estudio')
def honorarios(conn: Connection, evento_id: str, tipo: str) -> dict:
    e = fila(conn, """SELECT documento_id::text AS documento, datos -> 'cartera' AS cartera, datos ->> 'documento_cancelado' AS cancelado,
                             datos ->> 'cancelado' AS importe, datos ->> 'detraccion' AS detraccion FROM evento WHERE id = CAST(:e AS uuid)""", e=evento_id)
    r = {}
    c = e['cartera']
    if c and c.get('lado') == 'cobrar' and valor(conn, 'SELECT 1 FROM est_cliente WHERE tercero_id = CAST(:t AS uuid)', t=c['tercero_id']):
        valor(conn, """INSERT INTO est_honorario (empresa_id, documento_id, tercero_id, comprobante, fecha, vencimiento, moneda, importe, referencia_id, detraccion)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:t AS uuid), :n, CAST(:f AS date), CAST(:v AS date), :m, CAST(:i AS numeric) * CAST(:s AS integer), CAST(:ref AS uuid),
                               coalesce(CAST(:det AS numeric), 0)) ON CONFLICT DO NOTHING RETURNING 1""",
              d=e['documento'], t=c['tercero_id'], n=c['comprobante'], f=c['fecha'], v=c.get('vencimiento'), m=c['moneda'], i=c['total'], s=c['signo'],
              ref=c.get('referencia_id'), det=c.get('detraccion'))
        r['honorario'] = c['comprobante']
    if tipo == 'tesoreria.cobro' and e['cancelado']:
        n = valor(conn, """UPDATE est_honorario SET cobrado = cobrado + CAST(:i AS numeric), detraccion_cobrada = detraccion_cobrada + coalesce(CAST(:det AS numeric), 0)
                           WHERE documento_id = CAST(:d AS uuid) RETURNING comprobante""", d=e['cancelado'], i=e['importe'], det=e['detraccion'])
        if n:
            r['cobro'] = n
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'estudio')", e=evento_id)
    return r
