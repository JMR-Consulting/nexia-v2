"""Límite de intentos por clave (ip + correo) en una ventana de 60 s, en memoria del proceso.

Suficiente para un proceso; con varias réplicas se reemplaza por un almacén compartido (fase de despliegue).
"""
import threading
import time
from collections import defaultdict, deque

from app.comun.errores import ErrorNegocio

_intentos: dict[str, deque] = defaultdict(deque)
_cerrojo = threading.Lock()


def registrar_intento(clave: str, maximo: int, ventana: float = 60.0) -> None:
    ahora = time.monotonic()
    with _cerrojo:
        q = _intentos[clave]
        while q and ahora - q[0] > ventana:
            q.popleft()
        if len(q) >= maximo:
            raise ErrorNegocio(429, 'LIMITE', 'demasiados intentos; espere un minuto')
        q.append(ahora)


def reiniciar() -> None:
    with _cerrojo:
        _intentos.clear()
