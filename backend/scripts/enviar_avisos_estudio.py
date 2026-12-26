"""Avisos diarios del Estudio contable (D-256): declaraciones de los clientes por vencer (3 días hábiles o menos), que vencen hoy o
vencidas sin presentar, por correo desde la cuenta central de NEX.IA y por WhatsApp desde el número único de NEX.IA (P-103), a cada
responsable. Pensado como tarea programada diaria, como la de contratos (D-132):
    NEXIA_MIGRACION_URL=... NEXIA_SMTP_...=... NEXIA_WA_...=... python scripts/enviar_avisos_estudio.py [AAAA-MM-DD]
Cada aviso se registra al enviarse y no se repite; si un envío falla, ese estudio queda para la corrida siguiente. Un canal sin configurar
en el servidor se omite y se informa."""
import os
import sys
from collections.abc import Callable
from datetime import date

from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from app.comun import correo as correo_nexia  # noqa: E402
from app.comun import whatsapp as whatsapp_nexia  # noqa: E402
from app.estudio import avisos  # noqa: E402
from app.estudio import repositorio as repo  # noqa: E402


def enviar_avisos(url: str, hoy: date, correo: Callable[[list[str], str, str], None] | None,
                  whatsapp: Callable[[str, list[str]], str] | None) -> dict:
    """Envía a cada estudio sus avisos nuevos por los canales disponibles. Devuelve {ruc: {canal: avisos enviados}} o el error del estudio."""
    motor = create_engine(url.replace('postgresql://', 'postgresql+psycopg2://', 1))
    resultado = {}
    with motor.connect() as c:
        estudios = c.execute(text("""SELECT e.id::text, e.ruc, e.razon_social FROM empresa e JOIN modulo_empresa m ON m.empresa_id = e.id
                                     WHERE m.modulo = 'estudio' AND m.estado = 'activo' ORDER BY e.ruc""")).all()
    for eid, ruc, razon in estudios:
        with motor.connect() as c:
            t = c.begin()
            try:
                config = repo.aviso_config(c, eid)
                cuenta = {'correo': 0, 'whatsapp': 0}
                for d in avisos.destinatarios(avisos.calcular(c, hoy, eid), config, repo.telefonos(c, eid)):
                    canal = correo if d['canal'] == 'correo' else whatsapp
                    if canal is None:
                        continue
                    nuevos = [a for a in d['avisos'] if repo.registrar_envio(c, eid, a, d['canal'], d['destinatario'])]
                    if not nuevos:
                        continue
                    if d['canal'] == 'correo':
                        correo([d['destinatario']], *avisos.correo(razon, hoy, nuevos))
                    else:
                        whatsapp(d['destinatario'], avisos.whatsapp(d['nombre'], razon, nuevos))
                    cuenta[d['canal']] += len(nuevos)
                t.commit()
                resultado[ruc] = cuenta
            except Exception as ex:                                   # el estudio queda para la corrida siguiente
                t.rollback()
                resultado[ruc] = f'error: {ex}'
    motor.dispose()
    return resultado


if __name__ == '__main__':
    url = os.environ.get('NEXIA_MIGRACION_URL') or sys.exit('Defina NEXIA_MIGRACION_URL')
    canales = {'correo': correo_nexia.enviar if correo_nexia.configurado() else None, 'whatsapp': whatsapp_nexia.enviar if whatsapp_nexia.configurado() else None}
    if not any(canales.values()):
        sys.exit('Defina la cuenta de correo (NEXIA_SMTP_*) o la de WhatsApp (NEXIA_WA_*) de NEX.IA')
    for canal, f in canales.items():
        if f is None:
            print(f'Aviso: {canal} sin configurar en el servidor; se omite')
    r = enviar_avisos(url, date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today(), canales['correo'], canales['whatsapp'])
    print(', '.join(f'{ruc}: {n}' for ruc, n in r.items()) or 'Ningún estudio con el módulo activo')
    if any(isinstance(n, str) for n in r.values()):
        sys.exit(1)
