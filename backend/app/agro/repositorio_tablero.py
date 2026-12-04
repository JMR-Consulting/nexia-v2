"""Repositorio del tablero de Agroexportación A.7 (D-186): solo lectura de tablas de Agro y del núcleo."""
from sqlalchemy.engine import Connection

from app.db import filas


def recepcion(conn: Connection, desde: str, hasta: str) -> list[dict]:
    """Kilos netos recibidos por producto y origen (productor o fundo), con lo aceptado, rechazado y por evaluar."""
    return filas(conn, """
        SELECT i.codigo AS producto, r.origen, coalesce(t.nombre, f.codigo) AS de, count(*)::integer AS recepciones,
               CAST(sum(r.peso_bruto - r.tara) AS numeric(14,3)) AS neto,
               CAST(coalesce(sum(r.peso_bruto - r.tara) FILTER (WHERE q.dictamen IN ('aceptado','aceptado_descuento')), 0) AS numeric(14,3)) AS aceptado,
               CAST(coalesce(sum(r.peso_bruto - r.tara) FILTER (WHERE q.dictamen = 'rechazado'), 0) AS numeric(14,3)) AS rechazado,
               CAST(coalesce(sum(r.peso_bruto - r.tara) FILTER (WHERE q.recepcion_id IS NULL), 0) AS numeric(14,3)) AS por_evaluar
        FROM agr_recepcion r JOIN documento d ON d.empresa_id = r.empresa_id AND d.id = r.documento_id AND d.estado <> 'anulado'
        JOIN item i ON i.empresa_id = r.empresa_id AND i.id = r.item_id
        LEFT JOIN tercero t ON t.empresa_id = r.empresa_id AND t.id = r.tercero_id LEFT JOIN agr_fundo f ON f.empresa_id = r.empresa_id AND f.id = r.fundo_id
        LEFT JOIN agr_calidad q ON q.empresa_id = r.empresa_id AND q.recepcion_id = r.documento_id
        WHERE r.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date)
        GROUP BY i.codigo, r.origen, coalesce(t.nombre, f.codigo) ORDER BY i.codigo, r.origen, 3""", d=desde, h=hasta)


def procesos(conn: Connection, desde: str, hasta: str) -> list[dict]:
    """Órdenes cerradas en el periodo: rendimiento, descarte, merma y costo por kilo exportable."""
    return filas(conn, """
        SELECT d.serie || '-' || d.numero AS proceso, c.fecha::text AS cierre, i.codigo AS producto, c.kilos_entrada, c.kilos_cajas,
               round(100 * c.kilos_cajas / nullif(c.kilos_entrada, 0), 2) AS rendimiento, c.kilos_nacional + c.kilos_desecho AS descarte, c.merma,
               c.material + c.mano_obra + c.servicio + c.cif_variable + c.cif_fijo AS costo, c.costo_descarte, c.costo_cajas,
               round(c.costo_cajas / nullif(c.kilos_cajas, 0), 4) AS costo_kilo
        FROM agr_proceso_cierre c JOIN agr_proceso p ON p.empresa_id = c.empresa_id AND p.documento_id = c.proceso_id
        JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id JOIN item i ON i.empresa_id = p.empresa_id AND i.id = p.item_id
        WHERE c.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) ORDER BY c.fecha, d.numero""", d=desde, h=hasta)


def cajas(conn: Connection, desde: str, hasta: str) -> list[dict]:
    """Cajas producidas por presentación en órdenes cerradas del periodo, con su costo por caja (costo por kilo × kilos por caja)."""
    return filas(conn, """
        SELECT x.presentacion, r.nombre, CAST(sum(x.cajas) AS integer) AS cajas, CAST(sum(x.kilos) AS numeric(14,3)) AS kilos,
               round(sum(x.kilos * c.costo_cajas / nullif(c.kilos_cajas, 0)) / nullif(sum(x.cajas), 0), 4) AS costo_caja
        FROM agr_proceso_caja x JOIN agr_proceso_cierre c ON c.empresa_id = x.empresa_id AND c.proceso_id = x.proceso_id
        JOIN agr_presentacion r ON r.empresa_id = x.empresa_id AND r.codigo = x.presentacion
        WHERE c.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date) GROUP BY x.presentacion, r.nombre ORDER BY x.presentacion""", d=desde, h=hasta)


def despachos(conn: Connection, desde: str, hasta: str) -> list[dict]:
    return filas(conn, """
        SELECT x.serie || '-' || x.numero AS despacho, d.fecha::text AS fecha, d.contenedor, d.puerto_destino, count(DISTINCT dp.pallet_id)::integer AS pallets,
               CAST(sum(c.cajas) AS integer) AS cajas, CAST(sum(c.cajas * r.kilos_caja) AS numeric(14,3)) AS kilos
        FROM agr_despacho d JOIN documento x ON x.empresa_id = d.empresa_id AND x.id = d.documento_id
        JOIN agr_despacho_pallet dp ON dp.empresa_id = d.empresa_id AND dp.despacho_id = d.documento_id
        JOIN agr_pallet_caja c ON c.empresa_id = dp.empresa_id AND c.pallet_id = dp.pallet_id
        JOIN agr_presentacion r ON r.empresa_id = c.empresa_id AND r.codigo = c.presentacion
        WHERE d.fecha BETWEEN CAST(:d AS date) AND CAST(:h AS date)
        GROUP BY x.serie, x.numero, d.fecha, d.contenedor, d.puerto_destino ORDER BY d.fecha, x.numero""", d=desde, h=hasta)
