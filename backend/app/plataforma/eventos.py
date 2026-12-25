"""Despacho de eventos entre módulos dentro de la transacción (D-013, D-089).

Un módulo publica su evento con evento_publicar y lo despacha aquí; cada módulo suscriptor registra su consumidor. Un
consumidor solo corre si su módulo está habilitado para la empresa a la fecha del documento, así cada módulo funciona con
los demás apagados. Los módulos no se importan entre sí: se conocen solo por este registro.
"""
import json
from collections.abc import Callable

from sqlalchemy.engine import Connection

from app.db import valor

CONSUMIDORES: dict[str, Callable[[Connection, str, str], dict]] = {}
TIPOS: dict[str, frozenset[str]] = {}          # D-252: el módulo que lo declara recibe solo esos tipos de evento
# Orden de ejecución: primero lo físico y el costo (kárdex, libro de costos), al final Contabilidad, que lee sus hechos (D-108)
PRIORIDAD = {'almacenes': 0, 'costos': 1, 'contabilidad': 9}


def suscribir(modulo: str, tipos: tuple[str, ...] | None = None):
    def registrar(f):
        CONSUMIDORES[modulo] = f
        if tipos:
            TIPOS[modulo] = frozenset(tipos)
        return f
    return registrar


def habilitado(conn: Connection, modulo: str, fecha: str) -> bool:
    return bool(valor(conn, 'SELECT modulo_habilitado(:m, CAST(:f AS date))', m=modulo, f=fecha))


def publicar(conn: Connection, tipo: str, documento_id: str, datos: dict, fecha: str, solo: tuple[str, ...] | None = None,
            preparar: Callable[[str], None] | None = None) -> tuple[str, dict]:
    """Publica el evento del documento para los módulos suscriptores habilitados y los ejecuta. Devuelve el id del evento
    y el resultado de cada consumidor (p. ej. {'contabilidad': {'asiento_id': ...}}). Con `solo`, el evento va únicamente a
    esos módulos (p. ej. una imputación de costos sin asiento). `preparar(evento_id)` corre antes de los consumidores: el
    módulo que publica deja ahí sus propios hechos ligados al evento (p. ej. el libro de costos de una distribución)."""
    destinos = sorted((m for m in CONSUMIDORES if (solo is None or m in solo) and (m not in TIPOS or tipo in TIPOS[m]) and habilitado(conn, m, fecha)),
                      key=lambda m: PRIORIDAD.get(m, 5))
    ev = str(valor(conn, """SELECT evento_publicar(:t, 1, 'documento', CAST(:d AS uuid), CAST(:d AS uuid), CAST(:x AS jsonb), CAST(:m AS text[]))""",
                   t=tipo, d=documento_id, x=json.dumps(datos), m=destinos))
    if preparar:
        preparar(ev)
    return ev, {m: CONSUMIDORES[m](conn, ev, tipo) for m in destinos}
