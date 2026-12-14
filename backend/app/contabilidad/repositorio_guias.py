"""Guías de remisión del remitente y su cruce con los comprobantes de venta (D-223): SQL parametrizado sobre tablas de Contabilidad."""
from sqlalchemy.engine import Connection

from app.db import filas, valor

# motivos del catálogo 20 de SUNAT cuyo traslado es una venta y debe ampararse en un comprobante de venta
VENTA = ('01', '03', '09', '14', '18')


def repetidas(conn: Connection, guias: list[str]) -> list[str]:
    return [r['guia'] for r in filas(conn, 'SELECT guia FROM ctb_guia WHERE guia = ANY(:g) ORDER BY guia', g=guias)]


def registrar(conn: Connection, guias: list[dict]) -> None:
    for g in guias:
        valor(conn, """INSERT INTO ctb_guia (empresa_id, guia, fecha, motivo, destinatario, nombre)
                       VALUES (app_empresa_id(), :guia, CAST(:fecha AS date), :motivo, :destinatario, :nombre) RETURNING id""", **g)


def borrar(conn: Connection, i: str) -> str | None:
    return valor(conn, 'DELETE FROM ctb_guia WHERE id = CAST(:i AS uuid) RETURNING guia', i=i)


def guias(conn: Connection, periodo: str, al: str) -> list[dict]:
    """Guías del periodo con los comprobantes de venta (factura o boleta) a cuyo expediente se adjuntó como guía del remitente; el número
    se compara por serie y por número sin ceros a la izquierda (T001-00000055 es T001-55)."""
    return filas(conn, """SELECT g.id::text AS id, g.guia, g.fecha::text AS fecha, g.motivo, g.destinatario, g.nombre,
                                 (g.motivo = ANY(:v)) AS requiere, (CAST(:al AS date) - g.fecha) AS dias,
                                 coalesce((SELECT array_agg(c.comprobante ORDER BY c.comprobante)
                                           FROM ctb_sustento s JOIN ctb_comprobante c ON c.empresa_id = s.empresa_id AND c.documento_id = s.documento_id
                                           WHERE s.clase = 'guia_remitente' AND c.lado = 'venta' AND c.tipo IN ('01', '03')
                                             AND upper(split_part(s.numero, '-', 1)) = split_part(g.guia, '-', 1)
                                             AND ltrim(split_part(s.numero, '-', 2), '0') = ltrim(split_part(g.guia, '-', 2), '0')), '{}') AS comprobantes
                          FROM ctb_guia g WHERE to_char(g.fecha, 'YYYY-MM') = :p ORDER BY g.fecha, g.guia""", p=periodo, al=al, v=list(VENTA))
