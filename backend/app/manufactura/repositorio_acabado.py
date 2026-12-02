"""Repositorio de Acabado (M.5, D-165): distribución por talla, empaque por cajas y saldos de primera. SQL parametrizado."""
from sqlalchemy.engine import Connection

from app.db import filas, valor


def tallas_registradas(conn: Connection, op_id: str) -> bool:
    return valor(conn, 'SELECT EXISTS (SELECT 1 FROM mfg_caja WHERE op_id = CAST(:o AS uuid)) OR EXISTS (SELECT 1 FROM mfg_saldo WHERE op_id = CAST(:o AS uuid))', o=op_id)


def reemplazar_tallas(conn: Connection, op_id: str, tallas: list[dict]) -> None:
    valor(conn, 'WITH b AS (DELETE FROM mfg_op_talla WHERE op_id = CAST(:o AS uuid) RETURNING 1) SELECT count(*) FROM b', o=op_id)
    for t in tallas:
        valor(conn, """INSERT INTO mfg_op_talla (empresa_id, op_id, color, talla, cantidad) VALUES (app_empresa_id(), CAST(:o AS uuid), :color, :talla, :cantidad)
                       RETURNING talla""", o=op_id, **t)


def cajas_ocupadas(conn: Connection, op_id: str) -> list[dict]:
    return filas(conn, 'SELECT desde, hasta FROM mfg_caja WHERE op_id = CAST(:o AS uuid) ORDER BY desde', o=op_id)


def empacar(conn: Connection, op_id: str, fecha: str, cajas: list[dict]) -> None:
    for c in cajas:
        valor(conn, """INSERT INTO mfg_caja (empresa_id, op_id, desde, hasta, fecha, color, talla, prendas_caja, peso_neto, peso_bruto, largo, ancho, alto)
                       VALUES (app_empresa_id(), CAST(:o AS uuid), :desde, :hasta, CAST(:f AS date), :color, :talla, :prendas_caja, :peso_neto, :peso_bruto,
                               :largo, :ancho, :alto) RETURNING desde""", o=op_id, f=fecha, **c)


def saldar(conn: Connection, op_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO mfg_saldo (empresa_id, op_id, fecha, color, talla, cantidad, motivo)
                   VALUES (app_empresa_id(), CAST(:o AS uuid), CAST(:fecha AS date), :color, :talla, :cantidad, :motivo) RETURNING id""", o=op_id, **d)


def acabado(conn: Connection, op_id: str) -> dict:
    tallas = filas(conn, """
        WITH c AS (SELECT color, talla, sum((hasta - desde + 1) * prendas_caja) AS prendas, sum(hasta - desde + 1) AS cajas FROM mfg_caja
                   WHERE op_id = CAST(:o AS uuid) GROUP BY color, talla),
             s AS (SELECT color, talla, sum(cantidad) AS saldo FROM mfg_saldo WHERE op_id = CAST(:o AS uuid) GROUP BY color, talla)
        SELECT t.color, t.talla, t.cantidad AS programado, CAST(coalesce(c.prendas, 0) AS integer) AS empacado, CAST(coalesce(c.cajas, 0) AS integer) AS cajas,
               CAST(coalesce(s.saldo, 0) AS integer) AS saldo, CAST(t.cantidad - coalesce(c.prendas, 0) - coalesce(s.saldo, 0) AS integer) AS falta
        FROM mfg_op_talla t LEFT JOIN c ON c.color = t.color AND c.talla = t.talla LEFT JOIN s ON s.color = t.color AND s.talla = t.talla
        WHERE t.op_id = CAST(:o AS uuid) ORDER BY t.color, t.talla""", o=op_id)
    cajas = filas(conn, """SELECT desde, hasta, fecha::text AS fecha, color, talla, prendas_caja, (hasta - desde + 1) * prendas_caja AS prendas, peso_neto, peso_bruto,
                                  largo, ancho, alto FROM mfg_caja WHERE op_id = CAST(:o AS uuid) ORDER BY desde""", o=op_id)
    saldos = filas(conn, """SELECT id::text AS id, fecha::text AS fecha, color, talla, cantidad, motivo FROM mfg_saldo WHERE op_id = CAST(:o AS uuid)
                            ORDER BY fecha, registrado""", o=op_id)
    total = lambda k: sum(t[k] for t in tallas)
    return {'tallas': tallas, 'cajas': cajas, 'saldos': saldos,
            'totales': {'programado': total('programado'), 'empacado': total('empacado'), 'cajas': total('cajas'), 'saldo': total('saldo'), 'falta': total('falta')}}
