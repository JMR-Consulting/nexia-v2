"""Avisos del Estudio contable (D-256): las declaraciones de los clientes activos que vencen en tres días hábiles o menos, las que vencen
hoy y las vencidas sin presentar, agrupadas por responsable (las de clientes sin responsable van a los correos generales del estudio).
Cada aviso (cliente, obligación, periodo, tipo, canal y destinatario) se envía una sola vez; D-173: aviso antes del vencimiento y alerta
el mismo día."""
from datetime import date

from sqlalchemy.engine import Connection

from app.estudio import repositorio as repo
from app.estudio import router as estudio

TIPO = {'por_vencer': 'por vencer', 'vence_hoy': 'VENCE HOY', 'vencida': 'VENCIDA'}


def periodos(hoy: date) -> list[str]:
    p = f'{hoy.year:04d}-{hoy.month:02d}'
    return [estudio._periodo_siguiente(p, -2), estudio._periodo_siguiente(p, -1)]


def tipo(x: dict, hoy: date) -> str | None:
    if x['estado'] == 'vencida':
        return 'vencida'
    if x['estado'] == 'por_vencer':
        return 'vence_hoy' if x['vence'] == hoy.isoformat() else 'por_vencer'
    return None


def calcular(conn: Connection, hoy: date, empresa: str | None = None) -> list[dict]:
    """Avisos del día ordenados por vencimiento y cliente, con el responsable (correo) o None."""
    r = [{**x, 'tipo': t} for x in estudio._panel(conn, periodos(hoy), hoy, empresa) if (t := tipo(x, hoy))]
    return sorted(r, key=lambda x: (x['vence'], x['cliente'], x['obligacion'], x['periodo']))


def destinatarios(avisos: list[dict], config: dict, telefonos: list[dict]) -> list[dict]:
    """Por destinatario: canal, dirección y sus avisos. Correo al responsable o a los correos generales; WhatsApp solo al responsable con
    número registrado."""
    tel = {x['correo'].lower(): x for x in telefonos}
    salida = []
    por = {}
    for a in avisos:
        por.setdefault(a['responsable'].lower() if a['responsable'] else None, []).append(a)
    for resp, lista in por.items():
        if config['por_correo']:
            for correo in ([resp] if resp else config['correos_generales']):
                salida.append({'canal': 'correo', 'destinatario': correo, 'nombre': tel.get(correo, {}).get('nombre'), 'avisos': lista})
        if config['por_whatsapp'] and resp and resp in tel:
            salida.append({'canal': 'whatsapp', 'destinatario': tel[resp]['telefono'], 'nombre': tel[resp]['nombre'], 'avisos': lista})
    return salida


def linea(a: dict) -> str:
    v = date.fromisoformat(a['vence']).strftime('%d/%m/%Y')
    return f"{a['cliente']} (RUC {a['ruc']}) · {estudio.OBLIGACION[a['obligacion']]} {a['periodo']} · vence {v} · {TIPO[a['tipo']]}"


def correo(estudio_nombre: str, hoy: date, avisos: list[dict]) -> tuple[str, str]:
    urgente = any(a['tipo'] != 'por_vencer' for a in avisos)
    asunto = f"{'ALERTA · ' if urgente else ''}NEX.IA · {len(avisos)} declaración(es) por vencer o vencidas · {estudio_nombre}"
    texto = '\n'.join([f'Declaraciones de los clientes de {estudio_nombre} al {hoy.strftime("%d/%m/%Y")}:', '', *[f'- {linea(a)}' for a in avisos], '',
                       'Revise y registre la presentación en NEX.IA › Estudio contable › Panel de declaraciones.',
                       'Este aviso lo envía NEX.IA; cada aviso se envía una sola vez.'])
    return asunto, texto


def whatsapp(nombre: str | None, estudio_nombre: str, avisos: list[dict]) -> list[str]:
    """Parámetros de la plantilla: destinatario, estudio, cantidad y el vencimiento más próximo."""
    return [nombre or 'equipo', estudio_nombre, str(len(avisos)), linea(avisos[0])]
