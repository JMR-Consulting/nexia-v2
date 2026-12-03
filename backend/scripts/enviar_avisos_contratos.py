"""Correo diario de avisos de contratos de trabajo (D-132), desde la cuenta central de NEX.IA a los destinatarios del perfil laboral
de cada empresa con Planillas. Pensado como tarea programada diaria:
    NEXIA_MIGRACION_URL=... NEXIA_SMTP_...=... python scripts/enviar_avisos_contratos.py [AAAA-MM-DD]
Cada aviso (contrato, tipo y fecha) se envía una sola vez; si el envío falla, la empresa queda para la corrida siguiente.
D-173 (Pablo, 03/12): el vencimiento se avisa dos veces, faltando 3 días y, si no se atendió (sin prórroga ni cese), el mismo día con una
alerta más fuerte. Remitente: la cuenta de alertas de JMR (alerta@jmrconsulting.org), definida en NEXIA_SMTP_REMITENTE."""
import os
import sys
from collections.abc import Callable
from datetime import date

from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from app.comun import correo  # noqa: E402
from app.planillas import avisos  # noqa: E402

PRIMER_AVISO = 3                                                      # días antes del vencimiento (D-173)


def enviar_avisos(url: str, hoy: date, enviar: Callable[[list[str], str, str], None]) -> dict:
    """Envía a cada empresa sus avisos nuevos. Devuelve {ruc: avisos enviados} (o el error de esa empresa)."""
    motor = create_engine(url.replace('postgresql://', 'postgresql+psycopg2://', 1))
    resultado = {}
    with motor.connect() as c:
        empresas = c.execute(text("""SELECT e.id::text, e.ruc, e.razon_social FROM empresa e JOIN modulo_empresa m ON m.empresa_id = e.id
                                     JOIN pla_perfil p ON p.empresa_id = e.id
                                     WHERE m.modulo = 'planillas' AND m.estado = 'activo' AND cardinality(p.correos_avisos) > 0 ORDER BY e.ruc""")).all()
    for eid, ruc, razon in empresas:
        with motor.connect() as c:
            t = c.begin()
            try:
                para = c.execute(text('SELECT correos_avisos FROM pla_perfil WHERE empresa_id = CAST(:e AS uuid)'), {'e': eid}).scalar()
                _, lista = avisos.calcular(c, hoy, eid)
                lista = [a for a in lista if a['tipo'] != 'por_vencer' or (a['fecha'] - hoy).days <= PRIMER_AVISO]
                nuevos = [a for a in lista if c.execute(text("""INSERT INTO pla_aviso_enviado (empresa_id, contrato_id, tipo, fecha, destinatarios)
                                                                 VALUES (CAST(:e AS uuid), CAST(:k AS uuid), :t, :f, CAST(:d AS text[]))
                                                                 ON CONFLICT DO NOTHING RETURNING 1"""),
                                                          {'e': eid, 'k': a['contrato_id'], 't': a['tipo'], 'f': a['fecha'], 'd': para}).first()]
                if nuevos:
                    urgente = any(a['tipo'] in ('vence_hoy', 'vencido') for a in nuevos)
                    enviar(para, f"{'ALERTA · ' if urgente else ''}NEX.IA · {len(nuevos)} aviso(s) de contratos · {razon}", avisos.texto(razon, hoy, nuevos))
                t.commit()
                resultado[ruc] = len(nuevos)
            except Exception as ex:                                   # la empresa queda para la corrida siguiente
                t.rollback()
                resultado[ruc] = f'error: {ex}'
    motor.dispose()
    return resultado


if __name__ == '__main__':
    url = os.environ.get('NEXIA_MIGRACION_URL') or sys.exit('Defina NEXIA_MIGRACION_URL')
    if not correo.configurado():
        sys.exit('Defina la cuenta de correo de NEX.IA (NEXIA_SMTP_HOST, NEXIA_SMTP_USUARIO, NEXIA_SMTP_CLAVE, NEXIA_SMTP_REMITENTE)')
    r = enviar_avisos(url, date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today(), correo.enviar)
    print(', '.join(f'{ruc}: {n}' for ruc, n in r.items()) or 'Ninguna empresa con destinatarios de avisos')
    if any(isinstance(n, str) for n in r.values()):
        sys.exit(1)
