"""Ventas como suscriptor de eventos (D-013, D-252): Tesorería informa cada pago con retención del IGV y Ventas lo guarda para emitir el
comprobante de retención electrónico, sin leer las tablas de Tesorería. Recibe solo ese tipo de evento."""
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.engine import Connection

from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('ventas', tipos=('tesoreria.retencion_igv',))
def retencion_igv(conn: Connection, evento_id: str, tipo: str) -> dict:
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
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'ventas')", e=evento_id)
    return {'movimiento': e['movimiento']}
