"""Requerimientos de SUNAT y control de no habidos (D-209): SQL parametrizado sobre las tablas de Contabilidad y el núcleo."""
from sqlalchemy.engine import Connection

from app.contabilidad.repositorio_expedientes import CLASES, COMPROBANTE
from app.db import fila, filas, valor


def exigir_permiso(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('contabilidad.expediente.registrar')")


REQ = """SELECT r.id::text AS id, r.tipo, r.numero, r.notificacion::text AS notificacion, r.plazo_habiles, r.vencimiento::text AS vencimiento, r.materia,
                r.responsable, r.prorroga::text AS prorroga, r.motivo_prorroga, r.presentado::text AS presentado, r.escrito,
                (SELECT count(*)::int FROM ctb_requerimiento_comprobante c WHERE c.empresa_id = r.empresa_id AND c.requerimiento_id = r.id) AS pedidos
         FROM ctb_requerimiento r"""


def requerimientos(conn: Connection) -> list[dict]:
    return filas(conn, REQ + ' ORDER BY coalesce(r.prorroga, r.vencimiento), r.numero')


def requerimiento(conn: Connection, i: str) -> dict | None:
    return fila(conn, REQ + ' WHERE r.id = CAST(:i AS uuid)', i=i)


def numero_usado(conn: Connection, numero: str) -> bool:
    return bool(valor(conn, 'SELECT 1 FROM ctb_requerimiento WHERE numero = :n', n=numero))


def crear(conn: Connection, d: dict, comprobantes: list[dict]) -> str:
    i = valor(conn, """INSERT INTO ctb_requerimiento (empresa_id, tipo, numero, notificacion, plazo_habiles, vencimiento, materia, responsable)
                       VALUES (app_empresa_id(), :tipo, :numero, CAST(:notificacion AS date), :plazo_habiles, CAST(:vencimiento AS date), :materia, :responsable)
                       RETURNING id::text""", **d)
    for n, c in enumerate(comprobantes, 1):
        valor(conn, """INSERT INTO ctb_requerimiento_comprobante (empresa_id, requerimiento_id, orden, ruc, comprobante)
                       VALUES (app_empresa_id(), CAST(:i AS uuid), :n, :ruc, :comprobante) RETURNING 1""", i=i, n=n, **c)
    return i


def comprobantes(conn: Connection, i: str) -> list[dict]:
    """La lista pedida con lo que el índice sabe de cada comprobante: si está registrado, su lado y periodo, y qué sustento le falta."""
    r = []
    for p in filas(conn, """SELECT orden, ruc, comprobante FROM ctb_requerimiento_comprobante WHERE requerimiento_id = CAST(:i AS uuid) ORDER BY orden""", i=i):
        c = fila(conn, COMPROBANTE + ' WHERE t.numero_documento = :r AND c.comprobante = :n ORDER BY c.lado LIMIT 1', clases=list(CLASES), r=p['ruc'], n=p['comprobante'])
        r.append({'ruc': p['ruc'], 'comprobante': p['comprobante'], 'documento_id': c['id'] if c else None, 'lado': c['lado'] if c else None,
                  'tercero': c['tercero'] if c else None, 'periodo': c['periodo'] if c else None, 'total': c['total'] if c else None,
                  'sustentos': c['sustentos'] if c else 0, 'faltantes': c['faltantes'] if c else []})
    return r


def prorrogar(conn: Connection, i: str, vence: str, motivo: str) -> None:
    valor(conn, 'UPDATE ctb_requerimiento SET prorroga = CAST(:v AS date), motivo_prorroga = :m WHERE id = CAST(:i AS uuid) RETURNING 1', i=i, v=vence, m=motivo)


def atender(conn: Connection, i: str, presentado: str, escrito: str) -> None:
    valor(conn, 'UPDATE ctb_requerimiento SET presentado = CAST(:p AS date), escrito = :e WHERE id = CAST(:i AS uuid) RETURNING 1', i=i, p=presentado, e=escrito)


def ultima_carga(conn: Connection) -> str | None:
    return valor(conn, "SELECT to_char(max(cargado_en) AT TIME ZONE 'America/Lima', 'YYYY-MM-DD') FROM padron_sunat_carga")


def no_habidos(conn: Connection, periodo: str) -> list[dict]:
    return filas(conn, """SELECT c.documento_id::text AS id, c.tipo, c.comprobante, t.numero_documento AS ruc, t.nombre AS proveedor, c.fecha::text AS fecha, c.moneda,
                                 c.total, p.estado, p.condicion
                          FROM ctb_comprobante c JOIN tercero t ON t.empresa_id = c.empresa_id AND t.id = c.tercero_id
                          JOIN padron_sunat p ON p.ruc = t.numero_documento
                          WHERE c.lado = 'compra' AND c.periodo = :p AND (p.condicion <> 'HABIDO' OR p.estado <> 'ACTIVO')
                          ORDER BY c.fecha, c.comprobante""", p=periodo)
