"""Costos (D-109): órdenes y proyectos de costo (objeto_costo) y su libro. El libro solo se escribe con las funciones del
motor de costos (costo_acumular…); aquí, lecturas y el alta o cierre del objeto."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor

OBJETO = """SELECT o.id::text AS id, o.codigo, coalesce(o.nombre, o.codigo) AS nombre, t.codigo AS tipo, cc.codigo AS centro_costo, o.estado,
                   o.cerrado_en_periodo, coalesce((SELECT sum(m.importe) FROM movimiento_costo m WHERE m.empresa_id = o.empresa_id
                                                   AND m.objeto_costo_id = o.id), 0)::numeric(18,2) AS costo_total
            FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id
            LEFT JOIN centro_costo cc ON cc.empresa_id = o.empresa_id AND cc.id = o.centro_costo_id"""


def exigir_permiso(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('costos.objeto.administrar')")


def objetos(conn: Connection, estado: str | None) -> list[dict]:
    # órdenes y proyectos de Costos y órdenes del taller (Confección); los pools de CIF son internos del reparto
    return filas(conn, OBJETO + " WHERE t.codigo <> 'pool_cif' AND (CAST(:e AS text) IS NULL OR o.estado = :e) ORDER BY o.codigo", e=estado)


def objeto(conn: Connection, objeto_id: str) -> dict | None:
    return fila(conn, OBJETO + ' WHERE o.id = CAST(:o AS uuid)', o=objeto_id)


def centro(conn: Connection, codigo: str) -> str | None:
    return valor(conn, 'SELECT id::text FROM centro_costo WHERE codigo = :c', c=codigo)


def existe(conn: Connection, codigo: str) -> bool:
    return valor(conn, 'SELECT 1 FROM objeto_costo WHERE codigo = :c', c=codigo) is not None


def crear(conn: Connection, codigo: str, nombre: str, tipo: str, centro_id: str) -> str:
    return valor(conn, """INSERT INTO objeto_costo (empresa_id, tipo_id, codigo, nombre, centro_costo_id)
                          SELECT app_empresa_id(), id, :c, :n, CAST(:cc AS uuid) FROM tipo_objeto_costo WHERE empresa_id IS NULL AND codigo = :t
                          RETURNING id::text""", c=codigo, n=nombre, t=tipo, cc=centro_id)


def cerrar(conn: Connection, objeto_id: str, periodo: str) -> None:
    valor(conn, "UPDATE objeto_costo SET estado = 'cerrado', cerrado_en_periodo = :p WHERE id = CAST(:o AS uuid) RETURNING id", o=objeto_id, p=periodo)


def periodos_mano_obra(conn: Connection, objeto_id: str) -> list[str]:
    return [r['periodo'] for r in filas(conn, """SELECT DISTINCT op.periodo FROM movimiento_costo m JOIN operacion_costo op ON op.empresa_id = m.empresa_id AND op.id = m.operacion_id
                                                 JOIN componente_costo k ON k.empresa_id = m.empresa_id AND k.id = m.componente_id
                                                 WHERE m.objeto_costo_id = CAST(:o AS uuid) AND op.tipo = 'acumulacion' AND k.codigo = 'mano_obra'
                                                 ORDER BY op.periodo""", o=objeto_id)]


def componentes(conn: Connection, objeto_id: str) -> list[dict]:
    return filas(conn, """SELECT c.codigo AS componente, c.naturaleza, sum(m.importe)::numeric(18,2) AS importe FROM movimiento_costo m
                          JOIN componente_costo c ON c.empresa_id = m.empresa_id AND c.id = m.componente_id
                          WHERE m.objeto_costo_id = CAST(:o AS uuid) GROUP BY c.codigo, c.naturaleza ORDER BY c.codigo""", o=objeto_id)


def movimientos(conn: Connection, objeto_id: str) -> list[dict]:
    return filas(conn, """SELECT oc.registrado_en::date::text AS fecha, oc.periodo, oc.tipo AS operacion, oc.fuente_tipo AS fuente,
                                 d.serie || '-' || d.numero AS documento, c.codigo AS componente, m.importe, m.cantidad
                          FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
                          JOIN componente_costo c ON c.empresa_id = m.empresa_id AND c.id = m.componente_id
                          JOIN documento d ON d.empresa_id = oc.empresa_id AND d.id = oc.documento_id
                          WHERE m.objeto_costo_id = CAST(:o AS uuid) ORDER BY oc.registrado_en, m.linea""", o=objeto_id)


# ---- D-119: reparto del CIF por minutos estándar ----
def pools(conn: Connection, periodo: str) -> list[dict]:
    return filas(conn, """SELECT o.id::text AS id, cc.codigo AS centro,
                                 coalesce(sum(m.importe) FILTER (WHERE k.codigo = 'cif_fijo'), 0)::numeric(18,2) AS fijo,
                                 coalesce(sum(m.importe) FILTER (WHERE k.codigo = 'cif_variable'), 0)::numeric(18,2) AS variable
                          FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id
                          LEFT JOIN centro_costo cc ON cc.empresa_id = o.empresa_id AND cc.id = o.centro_costo_id
                          LEFT JOIN movimiento_costo m ON m.empresa_id = o.empresa_id AND m.objeto_costo_id = o.id
                          LEFT JOIN componente_costo k ON k.empresa_id = m.empresa_id AND k.id = m.componente_id
                          WHERE t.codigo = 'pool_cif' AND o.codigo LIKE 'CIF-%' AND right(o.codigo, 7) = :p GROUP BY o.id, cc.codigo ORDER BY cc.codigo""", p=periodo)


def bases_minutos(conn: Connection, periodo: str) -> list[dict]:
    """Minutos estándar del periodo por orden: la cantidad de la mano de obra directa imputada (D-119)."""
    return filas(conn, """SELECT o.id::text AS id, o.codigo, coalesce(o.nombre, o.codigo) AS nombre, sum(m.cantidad)::numeric(14,3) AS minutos
                          FROM movimiento_costo m JOIN operacion_costo op ON op.empresa_id = m.empresa_id AND op.id = m.operacion_id
                          JOIN componente_costo k ON k.empresa_id = m.empresa_id AND k.id = m.componente_id
                          JOIN objeto_costo o ON o.empresa_id = m.empresa_id AND o.id = m.objeto_costo_id
                          WHERE op.periodo = :p AND op.tipo = 'acumulacion' AND k.codigo = 'mano_obra' AND m.cantidad > 0 AND o.estado = 'abierto'
                          GROUP BY o.id HAVING sum(m.cantidad) > 0 ORDER BY o.codigo""", p=periodo)


def crear_documento(conn: Connection, fecha: str) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'DCI' RETURNING id::text""", f=fecha)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'DCI')", d=doc)
    return doc


def distribuir(conn: Connection, clave: str, doc: str, evento: str, periodo: str, origen: str, componente: str, destinos: list[dict]) -> None:
    import json
    valor(conn, """SELECT costo_transferir(:k, 'distribucion', CAST(:d AS uuid), CAST(:ev AS uuid), :p, CAST(:o AS uuid), (SELECT id FROM componente_costo WHERE codigo = :c),
                                           CAST(:x AS jsonb), 'minutos', NULL)::text""", k=clave, d=doc, ev=evento, p=periodo, o=origen, c=componente, x=json.dumps(destinos))


def baja(conn: Connection, clave: str, doc: str, evento: str, periodo: str, objeto: str, importe) -> None:
    valor(conn, "SELECT costo_salida_importe(:k, 'baja', CAST(:d AS uuid), CAST(:ev AS uuid), :p, CAST(:o AS uuid), CAST(:i AS numeric), NULL)::text",
          k=clave, d=doc, ev=evento, p=periodo, o=objeto, i=str(importe))


def resumen_cif(conn: Connection, periodo: str) -> dict:
    pool = filas(conn, """SELECT cc.codigo AS centro, k.codigo AS componente,
                                 coalesce(sum(m.importe) FILTER (WHERE op.tipo = 'acumulacion'), 0)::numeric(18,2) AS acumulado,
                                 coalesce(-sum(m.importe) FILTER (WHERE op.tipo = 'distribucion'), 0)::numeric(18,2) AS asignado,
                                 coalesce(-sum(m.importe) FILTER (WHERE op.tipo = 'baja'), 0)::numeric(18,2) AS no_absorbido,
                                 coalesce(sum(m.importe), 0)::numeric(18,2) AS saldo
                          FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id
                          JOIN movimiento_costo m ON m.empresa_id = o.empresa_id AND m.objeto_costo_id = o.id
                          JOIN operacion_costo op ON op.empresa_id = m.empresa_id AND op.id = m.operacion_id
                          JOIN componente_costo k ON k.empresa_id = m.empresa_id AND k.id = m.componente_id
                          LEFT JOIN centro_costo cc ON cc.empresa_id = o.empresa_id AND cc.id = o.centro_costo_id
                          WHERE t.codigo = 'pool_cif' AND right(o.codigo, 7) = :p GROUP BY cc.codigo, k.codigo ORDER BY 1, 2""", p=periodo)
    ordenes = filas(conn, """SELECT o.codigo, coalesce(o.nombre, o.codigo) AS nombre,
                                    coalesce(sum(m.cantidad) FILTER (WHERE k.codigo = 'mano_obra' AND op.tipo = 'acumulacion'), 0)::numeric(14,3) AS minutos,
                                    coalesce(sum(m.importe) FILTER (WHERE k.codigo = 'mano_obra'), 0)::numeric(18,2) AS mano_obra,
                                    coalesce(sum(m.importe) FILTER (WHERE k.codigo = 'cif_variable'), 0)::numeric(18,2) AS cif_variable,
                                    coalesce(sum(m.importe) FILTER (WHERE k.codigo = 'cif_fijo'), 0)::numeric(18,2) AS cif_fijo
                             FROM movimiento_costo m JOIN operacion_costo op ON op.empresa_id = m.empresa_id AND op.id = m.operacion_id
                             JOIN componente_costo k ON k.empresa_id = m.empresa_id AND k.id = m.componente_id
                             JOIN objeto_costo o ON o.empresa_id = m.empresa_id AND o.id = m.objeto_costo_id JOIN tipo_objeto_costo t ON t.id = o.tipo_id
                             WHERE op.periodo = :p AND t.codigo <> 'pool_cif' AND k.codigo IN ('mano_obra', 'cif_variable', 'cif_fijo')
                             GROUP BY o.id ORDER BY o.codigo""", p=periodo)
    return {'pool': pool, 'ordenes': ordenes}
