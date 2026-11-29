"""Planillas como suscriptor de eventos (D-013, D-130): recibe el destajo de cada planilla de destajo de Confección por el DNI
del operario, sin leer sus tablas. La planilla mensual lo toma como remuneración del mes."""
from sqlalchemy.engine import Connection

from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('planillas')
def destajo(conn: Connection, evento_id: str, tipo: str) -> dict:
    e = fila(conn, """SELECT documento_id::text AS documento, datos -> 'destajo' AS destajo, (SELECT fecha_operativa::text FROM documento WHERE id = evento.documento_id) AS fecha
                      FROM evento WHERE id = CAST(:e AS uuid)""", e=evento_id)
    faltan = []
    for x in e['destajo'] or []:
        k = valor(conn, """SELECT k.id::text FROM pla_contrato k JOIN tercero t ON t.empresa_id = k.empresa_id AND t.id = k.trabajador_id
                           WHERE t.tipo_documento = '1' AND t.numero_documento = :dni AND k.pago = :pago
                           AND k.ingreso <= CAST(:f AS date) AND (k.cese IS NULL OR k.cese >= CAST(:f AS date))""",
                  dni=x['dni'], pago='domicilio' if x['modalidad'] == 'domicilio' else 'destajo', f=e['fecha'])
        if k is None:
            faltan.append(x['nombre'])
            continue
        valor(conn, """INSERT INTO pla_destajo (empresa_id, documento_id, contrato_id, periodo, remuneracion, defectos)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:k AS uuid), :p, CAST(:r AS numeric), CAST(:x AS numeric))
                       ON CONFLICT DO NOTHING RETURNING 1""", d=e['documento'], k=k, p=e['fecha'][:7], r=x['remuneracion'], x=x['defectos'])
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'planillas')", e=evento_id)
    return {'sin_contrato': faltan}
