"""Comercial como suscriptor de eventos (D-013, D-147): Confección informa la orden que abrió para un estilo del pedido y las prendas
que despachó; Comercial lo anota en su seguimiento de producción sin leer las tablas de Confección. Manufactura además manda las cajas empacadas,
que quedan listas para armar el packing list (D-170). Ventas avisa la nota de crédito o débito de una factura de exportación, que exige
rectificar la DAM del embarque (D-201)."""
from datetime import date, timedelta

from sqlalchemy.engine import Connection

from app.comercial import repositorio as repo
from app.db import fila, valor
from app.plataforma.eventos import suscribir

PLAZO_RECTIFICACION = 15            # días calendario desde la nota para pedir la rectificación de la DAM: control interno confirmado por Pablo (P-98, 10/12)


@suscribir('comercial')
def seguimiento(conn: Connection, evento_id: str, tipo: str) -> dict:
    ev = fila(conn, "SELECT datos -> 'pedido' AS p, datos -> 'exportacion' AS x, documento_id::text AS doc FROM evento WHERE id = CAST(:e AS uuid)", e=evento_id) or {}
    p = ev.get('p')
    anotado = False
    if ev.get('x'):
        x = ev['x']
        repo.anotar_nota(conn, ev['doc'], x, (date.fromisoformat(x['fecha']) + timedelta(days=PLAZO_RECTIFICACION)).isoformat())
        anotado = True
    if p:
        anotado = repo.avance(conn, p['pedido_id'], p['estilo'], p.get('orden'), p.get('despachadas'))
        if 'cajas' in p:                                                  # D-170: las cajas que Acabado de Manufactura dejó listas
            repo.cajas_listas(conn, p['pedido_id'], p['estilo'], p.get('orden'), p['cajas'])
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'comercial')", e=evento_id)
    return {'anotado': anotado}
