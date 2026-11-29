"""Confección como suscriptor de eventos (D-013, D-130): lo que la planilla mensual no pudo retener al trabajador a destajo se le
descuenta en la siguiente planilla de destajo. Llega por el DNI del trabajador, sin leer las tablas de Planillas."""
from sqlalchemy.engine import Connection

from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('confeccion')
def retenciones(conn: Connection, evento_id: str, tipo: str) -> dict:
    e = fila(conn, """SELECT datos -> 'retener' AS retener, datos ->> 'glosa' AS glosa, (SELECT fecha_operativa::text FROM documento WHERE id = evento.documento_id) AS fecha
                      FROM evento WHERE id = CAST(:e AS uuid)""", e=evento_id)
    faltan = []
    for x in e['retener'] or []:
        o = valor(conn, "SELECT id::text FROM conf_operario WHERE dni = :d AND pago = 'destajo'", d=x['dni'])
        if o is None:
            faltan.append(x['dni'])
            continue
        valor(conn, """INSERT INTO conf_ajuste (empresa_id, operario_id, tipo, motivo, fecha, importe, detalle)
                       VALUES (app_empresa_id(), CAST(:o AS uuid), 'descuento', 'planilla', CAST(:f AS date) + 1, CAST(:i AS numeric), :g) RETURNING id""",
              o=o, f=e['fecha'], i=x['importe'], g=f"Retenciones no cubiertas · {e['glosa']}"[:200])
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'confeccion')", e=evento_id)
    return {'sin_operario': faltan}
