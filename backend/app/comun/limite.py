"""Límite de intentos por clave (IP + correo) en una ventana de 60 s, guardado en la base (D-118, P-45).

Compartido por todas las réplicas del servidor y persistente ante reinicios. La base guarda solo la huella SHA-256 de la
clave; la función ingreso_intento es de nexia_seguridad y la aplicación solo la ejecuta.
"""
from app.comun.errores import ErrorNegocio
from app.db import transaccion, valor


def registrar_intento(clave: str, maximo: int, ventana: int = 60) -> None:
    with transaccion() as conn:
        permitido = valor(conn, 'SELECT ingreso_intento(:c, :m, :v)', c=clave, m=maximo, v=ventana)
    if not permitido:
        raise ErrorNegocio(429, 'LIMITE', 'demasiados intentos; espere un minuto')
