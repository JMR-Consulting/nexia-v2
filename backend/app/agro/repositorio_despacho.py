"""Repositorio de Agroexportación A.6, pallets y despacho (D-185): SQL parametrizado; solo tablas de Agro y del núcleo."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def cajas_libres(conn: Connection, proceso_id: str) -> list[dict]:
    """Cajas de la orden por presentación, calibre y categoría, con las que ya están en pallets."""
    return filas(conn, """
        WITH p AS (SELECT presentacion, calibre, categoria, sum(cajas) AS producidas FROM agr_proceso_caja WHERE proceso_id = CAST(:p AS uuid)
                   GROUP BY presentacion, calibre, categoria),
             u AS (SELECT presentacion, calibre, categoria, sum(cajas) AS usadas FROM agr_pallet_caja WHERE proceso_id = CAST(:p AS uuid)
                   GROUP BY presentacion, calibre, categoria)
        SELECT p.presentacion, p.calibre, p.categoria, CAST(p.producidas - coalesce(u.usadas, 0) AS integer) AS libres FROM p
        LEFT JOIN u ON u.presentacion = p.presentacion AND u.calibre IS NOT DISTINCT FROM p.calibre AND u.categoria IS NOT DISTINCT FROM p.categoria""", p=proceso_id)


def codigo_usado(conn: Connection, codigo: str) -> bool:
    return valor(conn, 'SELECT 1 FROM agr_pallet WHERE codigo = :c', c=codigo) is not None


def crear_pallet(conn: Connection, d: dict, cajas: list[dict]) -> str:
    i = valor(conn, """INSERT INTO agr_pallet (empresa_id, codigo, fecha, camara) VALUES (app_empresa_id(), :codigo, CAST(:fecha AS date), :camara) RETURNING id::text""",
              codigo=d['codigo'], fecha=d['fecha'], camara=d['camara'])
    for n, c in enumerate(cajas, 1):
        valor(conn, """INSERT INTO agr_pallet_caja (empresa_id, pallet_id, linea, proceso_id, presentacion, calibre, categoria, cajas)
                       VALUES (app_empresa_id(), CAST(:p AS uuid), :n, CAST(:proceso_id AS uuid), :presentacion, :calibre, :categoria, :cajas) RETURNING 1""",
              p=i, n=n, **c)
    return i


PALLET = """SELECT p.id::text AS id, p.codigo, p.fecha::text AS fecha, p.camara,
                   CAST((SELECT coalesce(sum(cajas), 0) FROM agr_pallet_caja WHERE pallet_id = p.id) AS integer) AS cajas,
                   CAST((SELECT coalesce(sum(c.cajas * r.kilos_caja), 0) FROM agr_pallet_caja c JOIN agr_presentacion r ON r.empresa_id = c.empresa_id AND r.codigo = c.presentacion
                         WHERE c.pallet_id = p.id) AS numeric(12,3)) AS kilos,
                   (SELECT d.serie || '-' || d.numero FROM agr_despacho_pallet x JOIN documento d ON d.empresa_id = x.empresa_id AND d.id = x.despacho_id
                     WHERE x.pallet_id = p.id) AS despacho
            FROM agr_pallet p"""


def pallets(conn: Connection, libres: bool) -> list[dict]:
    return filas(conn, PALLET + """ WHERE (NOT :l OR NOT EXISTS (SELECT 1 FROM agr_despacho_pallet x WHERE x.pallet_id = p.id))
                                     ORDER BY p.fecha DESC, p.codigo""", l=libres)


def pallet(conn: Connection, i: str) -> dict | None:
    p = fila(conn, PALLET + ' WHERE p.id = CAST(:i AS uuid)', i=i)
    if p is None:
        return None
    p['detalle'] = filas(conn, """SELECT d.serie || '-' || d.numero AS proceso, c.presentacion, c.calibre, c.categoria, c.cajas, CAST(c.cajas * r.kilos_caja AS numeric(12,3)) AS kilos
                                  FROM agr_pallet_caja c JOIN documento d ON d.empresa_id = c.empresa_id AND d.id = c.proceso_id
                                  JOIN agr_presentacion r ON r.empresa_id = c.empresa_id AND r.codigo = c.presentacion
                                  WHERE c.pallet_id = CAST(:i AS uuid) ORDER BY c.linea""", i=i)
    p['origen'] = filas(conn, """SELECT DISTINCT pd.serie || '-' || pd.numero AS proceso, rd.serie || '-' || rd.numero AS recepcion, r.fecha::text AS fecha, r.origen,
                                        t.nombre AS productor, f.codigo AS fundo, lc.codigo AS lote_campo
                                 FROM agr_pallet_caja c JOIN agr_proceso_lote l ON l.empresa_id = c.empresa_id AND l.proceso_id = c.proceso_id
                                 JOIN documento pd ON pd.empresa_id = c.empresa_id AND pd.id = c.proceso_id
                                 JOIN agr_recepcion r ON r.empresa_id = l.empresa_id AND r.documento_id = l.recepcion_id
                                 JOIN documento rd ON rd.empresa_id = r.empresa_id AND rd.id = r.documento_id
                                 LEFT JOIN tercero t ON t.empresa_id = r.empresa_id AND t.id = r.tercero_id
                                 LEFT JOIN agr_fundo f ON f.empresa_id = r.empresa_id AND f.id = r.fundo_id
                                 LEFT JOIN agr_campana ca ON ca.empresa_id = r.empresa_id AND ca.id = r.campana_id
                                 LEFT JOIN agr_lote_campo lc ON lc.empresa_id = ca.empresa_id AND lc.id = ca.lote_id
                                 WHERE c.pallet_id = CAST(:i AS uuid) ORDER BY 1, 2""", i=i)
    return p


def pallets_por_id(conn: Connection, ids: list[str]) -> dict[str, dict]:
    return {r['id']: r for r in filas(conn, PALLET + ' WHERE p.id = ANY(CAST(:ids AS uuid[]))', ids=ids)}


def tercero(conn: Connection, numero: str) -> dict | None:
    return fila(conn, 'SELECT id::text AS id, nombre FROM tercero WHERE numero_documento = :n', n=numero)


def crear_despacho(conn: Connection, d: dict, pallets: list[str]) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tercero_id)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional, CAST(:c AS uuid) FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id
                         WHERE t.codigo = 'DPA' RETURNING id::text""", f=d['fecha'], c=d['cliente_id'])
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'DPA')", d=doc)
    valor(conn, """INSERT INTO agr_despacho (empresa_id, documento_id, fecha, contenedor, precinto, termografo, certificado_fitosanitario, certificado_origen, cliente_id,
                                             puerto_destino, observacion)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:fecha AS date), :contenedor, :precinto, :termografo, :certificado_fitosanitario, :certificado_origen,
                           CAST(:cliente_id AS uuid), :puerto_destino, :observacion) RETURNING 1""", doc=doc, **d)
    for p in pallets:
        valor(conn, 'INSERT INTO agr_despacho_pallet (empresa_id, despacho_id, pallet_id) VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:p AS uuid)) RETURNING 1',
              d=doc, p=p)
    return doc


DESPACHO = """SELECT d.documento_id::text AS id, x.serie || '-' || x.numero AS registro, d.fecha::text AS fecha, d.contenedor, d.precinto, d.termografo,
                     d.certificado_fitosanitario, d.certificado_origen, t.numero_documento AS cliente_documento, t.nombre AS cliente, d.puerto_destino, d.observacion,
                     CAST((SELECT count(*) FROM agr_despacho_pallet WHERE despacho_id = d.documento_id) AS integer) AS pallets
              FROM agr_despacho d JOIN documento x ON x.empresa_id = d.empresa_id AND x.id = d.documento_id
              LEFT JOIN tercero t ON t.empresa_id = d.empresa_id AND t.id = d.cliente_id"""


def despachos(conn: Connection, desde: str, hasta: str) -> list[dict]:
    return filas(conn, DESPACHO + ' WHERE d.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) ORDER BY d.fecha DESC, x.numero DESC', d=desde, h=hasta)


def despacho(conn: Connection, i: str) -> dict | None:
    x = fila(conn, DESPACHO + ' WHERE d.documento_id = CAST(:i AS uuid)', i=i)
    if x is None:
        return None
    x['packing'] = filas(conn, """SELECT p.codigo AS pallet, c.presentacion, r.nombre AS presentacion_nombre, c.calibre, c.categoria, c.cajas,
                                         CAST(c.cajas * r.kilos_caja AS numeric(12,3)) AS kilos, pd.serie || '-' || pd.numero AS proceso
                                  FROM agr_despacho_pallet x JOIN agr_pallet p ON p.empresa_id = x.empresa_id AND p.id = x.pallet_id
                                  JOIN agr_pallet_caja c ON c.empresa_id = p.empresa_id AND c.pallet_id = p.id
                                  JOIN agr_presentacion r ON r.empresa_id = c.empresa_id AND r.codigo = c.presentacion
                                  JOIN documento pd ON pd.empresa_id = c.empresa_id AND pd.id = c.proceso_id
                                  WHERE x.despacho_id = CAST(:i AS uuid) ORDER BY p.codigo, c.linea""", i=i)
    return x


def empresa_actual(conn: Connection) -> dict:
    return fila(conn, 'SELECT ruc, razon_social FROM empresa WHERE id = app_empresa_id()')
