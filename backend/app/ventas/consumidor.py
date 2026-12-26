"""Ventas como suscriptor de eventos (D-013, D-252, D-255): Tesorería informa cada pago con retención del IGV y cada cobro con percepción,
y Ventas los guarda para emitir el comprobante de retención o de percepción electrónico, sin leer las tablas de Tesorería. Recibe solo
esos tipos de evento."""
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.engine import Connection

from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('ventas', tipos=('tesoreria.retencion_igv', 'tesoreria.percepcion_igv'))
def consumir(conn: Connection, evento_id: str, tipo: str) -> dict:
    r = percepcion_igv(conn, evento_id) if tipo == 'tesoreria.percepcion_igv' else retencion_igv(conn, evento_id)
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'ventas')", e=evento_id)
    return r


def retencion_igv(conn: Connection, evento_id: str) -> dict:
    e = fila(conn, "SELECT documento_id::text AS movimiento, datos -> 'retencion_igv' AS r FROM evento WHERE id = CAST(:e AS uuid)", e=evento_id)
    r = e['r']
    tc = Decimal(r['tipo_cambio']) if r.get('tipo_cambio') else None
    retenido = (Decimal(r['retencion']) * (tc or 1)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    numero = valor(conn, 'SELECT count(*) + 1 FROM venta_retencion_pago WHERE tipo = :t AND comprobante = :c AND proveedor_id = CAST(:p AS uuid)',
                   t=r['tipo'], c=r['comprobante'], p=r['proveedor_id'])
    valor(conn, """INSERT INTO venta_retencion_pago (empresa_id, movimiento_id, evento_id, proveedor_id, tipo, comprobante, fecha_emision, total, moneda,
                                                     numero_pago, pagado, fecha_pago, retenido, tipo_cambio)
                   VALUES (app_empresa_id(), CAST(:m AS uuid), CAST(:e AS uuid), CAST(:p AS uuid), :t, :c, CAST(:fe AS date), :total, :moneda, :n, :pagado,
                           CAST(:fp AS date), :retenido, :tc) RETURNING 1""",
          m=e['movimiento'], e=evento_id, p=r['proveedor_id'], t=r['tipo'], c=r['comprobante'], fe=r['fecha_emision'], total=r['total'], moneda=r['moneda'],
          n=numero, pagado=r['pagado'], fp=r['fecha_pago'], retenido=retenido, tc=tc)
    return {'movimiento': e['movimiento']}


def percepcion_igv(conn: Connection, evento_id: str) -> dict:
    e = fila(conn, "SELECT documento_id::text AS movimiento, datos -> 'percepcion_igv' AS r FROM evento WHERE id = CAST(:e AS uuid)", e=evento_id)
    r = e['r']
    numero = valor(conn, 'SELECT count(*) + 1 FROM venta_percepcion_cobro WHERE tipo = :t AND comprobante = :c AND cliente_id = CAST(:p AS uuid)',
                   t=r['tipo'], c=r['comprobante'], p=r['cliente_id'])
    valor(conn, """INSERT INTO venta_percepcion_cobro (empresa_id, movimiento_id, evento_id, cliente_id, tipo, comprobante, fecha_emision, total, numero_cobro,
                                                       cobrado, fecha_cobro, percibido)
                   VALUES (app_empresa_id(), CAST(:m AS uuid), CAST(:e AS uuid), CAST(:p AS uuid), :t, :c, CAST(:fe AS date), :total, :n, :cobrado,
                           CAST(:fc AS date), :percibido) RETURNING 1""",
          m=e['movimiento'], e=evento_id, p=r['cliente_id'], t=r['tipo'], c=r['comprobante'], fe=r['fecha_emision'], total=r['total'], n=numero,
          cobrado=r['cobrado'], fc=r['fecha_cobro'], percibido=r['percepcion'])
    return {'movimiento': e['movimiento']}
