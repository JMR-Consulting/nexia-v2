"""Envío de correo desde la cuenta central de NEX.IA (D-132). La cuenta se configura en el servidor con variables de entorno;
ninguna credencial va en el repositorio: NEXIA_SMTP_HOST, NEXIA_SMTP_PUERTO (587 con STARTTLS o 465 con SSL), NEXIA_SMTP_USUARIO,
NEXIA_SMTP_CLAVE y NEXIA_SMTP_REMITENTE."""
import os
import smtplib
from email.message import EmailMessage


def configurado() -> bool:
    return all(os.environ.get(v) for v in ('NEXIA_SMTP_HOST', 'NEXIA_SMTP_USUARIO', 'NEXIA_SMTP_CLAVE', 'NEXIA_SMTP_REMITENTE'))


def enviar(destinatarios: list[str], asunto: str, texto: str) -> None:
    if not configurado():
        raise RuntimeError('falta configurar la cuenta de correo de NEX.IA (variables NEXIA_SMTP_*)')
    m = EmailMessage()
    m['From'], m['To'], m['Subject'] = os.environ['NEXIA_SMTP_REMITENTE'], ', '.join(destinatarios), asunto
    m.set_content(texto)
    host, puerto = os.environ['NEXIA_SMTP_HOST'], int(os.environ.get('NEXIA_SMTP_PUERTO', '587'))
    with (smtplib.SMTP_SSL(host, puerto, timeout=30) if puerto == 465 else smtplib.SMTP(host, puerto, timeout=30)) as s:
        if puerto != 465:
            s.starttls()
        s.login(os.environ['NEXIA_SMTP_USUARIO'], os.environ['NEXIA_SMTP_CLAVE'])
        s.send_message(m)
