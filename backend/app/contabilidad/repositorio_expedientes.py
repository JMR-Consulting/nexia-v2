"""Control tributario (D-146): SQL del expediente de sustento. Solo tablas de Contabilidad, documentos y el núcleo (terceros)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

CLASES = ('orden_compra', 'guia_remitente', 'guia_transportista', 'contrato', 'cotizacion', 'conformidad', 'correo', 'comprobante_xml',
          'constancia_pago', 'detraccion', 'otro')

COMPROBANTE = """SELECT c.documento_id::text AS id, c.lado, c.tipo, c.comprobante, t.numero_documento AS ruc, t.nombre AS tercero, c.fecha::text AS fecha,
                        c.periodo, c.moneda, c.total, d.estado,
                        (SELECT count(*)::int FROM ctb_sustento s WHERE s.empresa_id = c.empresa_id AND s.documento_id = c.documento_id) AS sustentos,
                        ARRAY(SELECT x.clase FROM ctb_sustento_exigido x WHERE x.empresa_id = c.empresa_id AND x.lado = c.lado AND x.tipo = c.tipo
                                AND NOT (x.clase = 'guia_remitente' AND cardinality(c.rubros) > 0      -- D-157: solo servicios, sin guía
                                         AND c.rubros <@ ARRAY(SELECT g.rubro_id FROM ctb_rubro_sin_guia g WHERE g.empresa_id = c.empresa_id))
                                AND NOT EXISTS (SELECT 1 FROM ctb_sustento s WHERE s.empresa_id = c.empresa_id AND s.documento_id = c.documento_id
                                                AND s.clase = x.clase)
                              ORDER BY array_position(CAST(:clases AS text[]), x.clase)) AS faltantes
                 FROM ctb_comprobante c JOIN documento d ON d.empresa_id = c.empresa_id AND d.id = c.documento_id
                 JOIN tercero t ON t.empresa_id = c.empresa_id AND t.id = c.tercero_id"""
ORDEN = ' ORDER BY c.periodo, c.lado, c.fecha, c.comprobante'


def exigir_permiso(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('contabilidad.expediente.registrar')")


def _patron(texto: str) -> str:
    return '%' + texto.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'


def comprobantes(conn: Connection, periodo: str | None, lado: str | None, buscar: str | None, incompletos: bool, limite: int) -> list[dict]:
    """Busca por número del comprobante, RUC, razón social o número de un sustento (OC, guía, contrato)."""
    p = None if buscar is None else _patron(buscar)
    x = filas(conn, COMPROBANTE + """ WHERE (CAST(:periodo AS text) IS NULL OR c.periodo = :periodo) AND (CAST(:lado AS text) IS NULL OR c.lado = :lado)
                                      AND (CAST(:p AS text) IS NULL OR c.comprobante ILIKE :p OR t.numero_documento ILIKE :p OR t.nombre ILIKE :p
                                           OR EXISTS (SELECT 1 FROM ctb_sustento s WHERE s.empresa_id = c.empresa_id AND s.documento_id = c.documento_id
                                                      AND s.numero ILIKE :p))""" + ORDEN + ' LIMIT :limite',
              clases=list(CLASES), periodo=periodo, lado=lado, p=p, limite=limite if not incompletos else 5000)
    return [c for c in x if c['faltantes']][:limite] if incompletos else x


def comprobante(conn: Connection, documento_id: str) -> dict | None:
    return fila(conn, COMPROBANTE + ' WHERE c.documento_id = CAST(:d AS uuid)', clases=list(CLASES), d=documento_id)


def por_numero(conn: Connection, ruc: str, numero: str) -> dict | None:
    return fila(conn, COMPROBANTE + ' WHERE t.numero_documento = :r AND c.comprobante = :n ORDER BY c.lado LIMIT 1', clases=list(CLASES), r=ruc, n=numero)


def del_periodo(conn: Connection, periodo: str, lado: str | None) -> list[dict]:
    return filas(conn, COMPROBANTE + ' WHERE c.periodo = :periodo AND (CAST(:lado AS text) IS NULL OR c.lado = :lado)' + ORDEN,
                 clases=list(CLASES), periodo=periodo, lado=lado)


def sustentos(conn: Connection, documento_id: str) -> list[dict]:
    return filas(conn, """SELECT s.id::text AS id, s.clase, s.numero, s.fecha::text AS fecha, s.descripcion, a.nombre, a.mime, length(a.contenido) AS bytes,
                                 a.sha256, s.registrado::text AS registrado, u.nombre AS usuario,
                                 (SELECT count(*)::int - 1 FROM ctb_sustento o WHERE o.empresa_id = s.empresa_id AND o.archivo_id = s.archivo_id) AS en_otros
                          FROM ctb_sustento s JOIN ctb_archivo a ON a.empresa_id = s.empresa_id AND a.id = s.archivo_id JOIN usuario u ON u.id = s.usuario_id
                          WHERE s.documento_id = CAST(:d AS uuid)
                          ORDER BY array_position(CAST(:clases AS text[]), s.clase), s.registrado""", d=documento_id, clases=list(CLASES))


def archivo_por_huella(conn: Connection, sha256: str) -> str | None:
    return valor(conn, 'SELECT id::text FROM ctb_archivo WHERE sha256 = :h', h=sha256)


def guardar_archivo(conn: Connection, nombre: str, mime: str, contenido: bytes, sha256: str) -> str:
    return valor(conn, """INSERT INTO ctb_archivo (empresa_id, nombre, mime, contenido, sha256) VALUES (app_empresa_id(), :n, :m, :c, :h) RETURNING id::text""",
                 n=nombre, m=mime, c=contenido, h=sha256)


def sustento_con_archivo(conn: Connection, documento_id: str, archivo_id: str) -> str | None:
    return valor(conn, 'SELECT clase FROM ctb_sustento WHERE documento_id = CAST(:d AS uuid) AND archivo_id = CAST(:a AS uuid)', d=documento_id, a=archivo_id)


def agregar(conn: Connection, documento_id: str, archivo_id: str, d: dict) -> str:
    return valor(conn, """INSERT INTO ctb_sustento (empresa_id, documento_id, clase, numero, fecha, descripcion, archivo_id)
                          VALUES (app_empresa_id(), CAST(:d AS uuid), :clase, :numero, CAST(:fecha AS date), :descripcion, CAST(:a AS uuid)) RETURNING id::text""",
                 d=documento_id, a=archivo_id, **d)


def contenido(conn: Connection, documento_id: str, sustento_id: str) -> dict | None:
    return fila(conn, """SELECT a.nombre, a.mime, a.contenido FROM ctb_sustento s JOIN ctb_archivo a ON a.empresa_id = s.empresa_id AND a.id = s.archivo_id
                         WHERE s.documento_id = CAST(:d AS uuid) AND s.id = CAST(:s AS uuid)""", d=documento_id, s=sustento_id)


def quitar(conn: Connection, documento_id: str, sustento_id: str) -> bool:
    """Quita el sustento del expediente; el archivo se borra solo si ya no ampara otro comprobante."""
    a = valor(conn, 'DELETE FROM ctb_sustento WHERE documento_id = CAST(:d AS uuid) AND id = CAST(:s AS uuid) RETURNING archivo_id::text', d=documento_id, s=sustento_id)
    if a is None:
        return False
    valor(conn, """WITH x AS (DELETE FROM ctb_archivo WHERE id = CAST(:a AS uuid) AND NOT EXISTS (SELECT 1 FROM ctb_sustento WHERE archivo_id = CAST(:a AS uuid))
                              RETURNING 1) SELECT count(*) FROM x""", a=a)
    return True


def archivos_del_paquete(conn: Connection, documentos: list[str]) -> list[dict]:
    return filas(conn, """SELECT s.documento_id::text AS documento, s.clase, s.numero, a.nombre, a.contenido FROM ctb_sustento s
                          JOIN ctb_archivo a ON a.empresa_id = s.empresa_id AND a.id = s.archivo_id
                          WHERE s.documento_id = ANY(CAST(:d AS uuid[])) ORDER BY s.documento_id, array_position(CAST(:clases AS text[]), s.clase), s.registrado""",
                 d=documentos, clases=list(CLASES))


def bytes_del_paquete(conn: Connection, documentos: list[str]) -> int:
    return int(valor(conn, """SELECT coalesce(sum(length(a.contenido)), 0) FROM ctb_sustento s JOIN ctb_archivo a ON a.empresa_id = s.empresa_id AND a.id = s.archivo_id
                              WHERE s.documento_id = ANY(CAST(:d AS uuid[]))""", d=documentos))


def numeros_de_sustento(conn: Connection, documentos: list[str]) -> list[dict]:
    return filas(conn, """SELECT documento_id::text AS documento, clase, numero FROM ctb_sustento WHERE documento_id = ANY(CAST(:d AS uuid[]))
                          ORDER BY documento_id, array_position(CAST(:clases AS text[]), clase), registrado""", d=documentos, clases=list(CLASES))


def exigidos(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT lado, tipo, clase FROM ctb_sustento_exigido ORDER BY lado, tipo, array_position(CAST(:clases AS text[]), clase)""", clases=list(CLASES))


def reemplazar_exigidos(conn: Connection, reglas: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM ctb_sustento_exigido RETURNING 1) SELECT count(*) FROM x')
    for r in reglas:
        valor(conn, 'INSERT INTO ctb_sustento_exigido (empresa_id, lado, tipo, clase) VALUES (app_empresa_id(), :lado, :tipo, :clase) RETURNING clase', **r)


def empresa_actual(conn: Connection) -> dict:
    return fila(conn, 'SELECT ruc, razon_social FROM empresa WHERE id = app_empresa_id()')


# ---- D-157 (P-83): rubros cuyo comprobante no lleva guía del remitente ----
def rubros_sin_guia(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT r.codigo, r.nombre FROM ctb_rubro_sin_guia g JOIN rubro r ON r.empresa_id = g.empresa_id AND r.id = g.rubro_id ORDER BY r.codigo""")


def rubros_por_codigo(conn: Connection, codigos: list[str]) -> dict[str, str]:
    return {r['codigo']: r['id'] for r in filas(conn, 'SELECT codigo, id::text AS id FROM rubro WHERE codigo = ANY(CAST(:c AS text[]))', c=codigos)}


def reemplazar_rubros_sin_guia(conn: Connection, ids: list[str]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM ctb_rubro_sin_guia RETURNING 1) SELECT count(*) FROM x')
    for i in ids:
        valor(conn, 'INSERT INTO ctb_rubro_sin_guia (empresa_id, rubro_id) VALUES (app_empresa_id(), CAST(:i AS uuid)) RETURNING rubro_id', i=i)
