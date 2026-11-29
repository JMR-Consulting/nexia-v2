"""Costos como suscriptor de eventos (D-109): lleva al libro de costos lo que un módulo imputa a una orden o proyecto en
datos.costos (p. ej. un servicio comprado). Lo que sale del almacén entra al libro desde el kárdex (Almacenes)."""
import uuid

from sqlalchemy.engine import Connection

from app.comun.errores import ErrorNegocio
from app.costos import repositorio as repo
from app.db import fila, valor
from app.plataforma.eventos import suscribir

ESPACIO = uuid.UUID('5f1c9b2e-6a77-4f0e-9d2b-1f8f3d6c2a10')


@suscribir('costos')
def acumular(conn: Connection, evento_id: str, tipo: str) -> dict:
    e = fila(conn, """SELECT e.documento_id::text AS documento, e.datos -> 'costos' AS costos, e.datos -> 'cierre' AS cierre, d.fecha_operativa::text AS fecha
                      FROM evento e JOIN documento d ON d.empresa_id = e.empresa_id AND d.id = e.documento_id WHERE e.id = CAST(:e AS uuid)""", e=evento_id)
    for c in e['costos'] or []:
        # una fuente económica se reconoce una sola vez (I7): la línea del documento es la fuente
        fuente = str(uuid.uuid5(ESPACIO, f"{e['documento']}:{c['linea']}"))
        valor(conn, """SELECT costo_acumular(:k, CAST(:d AS uuid), CAST(:e AS uuid), :p, :ft, CAST(:fi AS uuid), CAST(:o AS uuid),
                                             (SELECT id FROM componente_costo WHERE codigo = :comp), CAST(:i AS numeric), CAST(:q AS numeric), NULL)""",
              k=f"costo:{e['documento']}:{c['linea']}", d=e['documento'], e=evento_id, p=e['fecha'][:7], ft=c['fuente'], fi=fuente,
              o=c['objeto_id'], comp=c['componente'], i=c['importe'], q=c.get('cantidad'))
    resultado = {'operaciones': len(e['costos'] or [])}
    if e['cierre']:
        resultado['costo'] = _cerrar(conn, e['cierre']['objeto_id'], e['fecha'][:7])
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'costos')", e=evento_id)
    return resultado


def _cerrar(conn: Connection, objeto_id: str, periodo: str) -> dict:
    """D-125: cierre de una orden por su documento (p. ej. la orden de servicio del taller). No se cierra con CIF por repartir
    en un mes en que la orden tuvo mano de obra; devuelve su costo real por componente."""
    o = repo.objeto(conn, objeto_id)
    if o is None or o['estado'] != 'abierto':
        raise ErrorNegocio(409, 'ESTADO', 'la orden de costo no está abierta')
    for p in repo.periodos_mano_obra(conn, objeto_id):
        if any(x['fijo'] > 0 or x['variable'] > 0 for x in repo.pools(conn, p)):
            raise ErrorNegocio(409, 'CIF_PENDIENTE', f'hay CIF de {p} por repartir: distribúyalo en Costos antes de cerrar la orden')
    repo.cerrar(conn, objeto_id, periodo)
    return {c['componente']: c['importe'] for c in repo.componentes(conn, objeto_id)}
