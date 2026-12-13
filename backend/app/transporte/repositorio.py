"""NEXIA Transporte T.1 (D-207): unidades, viajes y liquidación del costo por kilómetro. SQL parametrizado.

Lee del núcleo (centros de costo, terceros) y de la plataforma de costos (objetos, libro de costos y pools de CIF); no lee tablas de otros
módulos (D-013)."""
import json

from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


def centro(conn: Connection, codigo: str) -> dict | None:
    return fila(conn, 'SELECT id::text AS id, codigo, cif FROM centro_costo WHERE codigo = :c', c=codigo)


def tercero(conn: Connection, numero: str) -> dict | None:
    return fila(conn, "SELECT id::text AS id, nombre, numero_documento FROM tercero WHERE numero_documento = :n AND tipo_documento IN ('1','6')", n=numero)


UNIDAD = """SELECT u.id::text AS id, u.placa, u.tipo, u.descripcion, u.capacidad_t, c.codigo AS centro_costo, u.odometro, u.activa
            FROM trp_unidad u JOIN centro_costo c ON c.empresa_id = u.empresa_id AND c.id = u.centro_costo_id"""


def unidades(conn: Connection) -> list[dict]:
    return filas(conn, UNIDAD + ' ORDER BY u.placa')


def unidad(conn: Connection, unidad_id: str) -> dict | None:
    return fila(conn, UNIDAD + ' WHERE u.id = CAST(:u AS uuid)', u=unidad_id)


def placa_usada(conn: Connection, placa: str, salvo: str | None = None) -> bool:
    return bool(valor(conn, 'SELECT 1 FROM trp_unidad WHERE placa = :p AND id IS DISTINCT FROM CAST(:s AS uuid)', p=placa, s=salvo))


def centro_usado(conn: Connection, centro_id: str, salvo: str | None = None) -> str | None:
    return valor(conn, 'SELECT placa FROM trp_unidad WHERE centro_costo_id = CAST(:c AS uuid) AND id IS DISTINCT FROM CAST(:s AS uuid)', c=centro_id, s=salvo)


def crear_unidad(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO trp_unidad (empresa_id, placa, tipo, descripcion, capacidad_t, centro_costo_id, odometro)
                          VALUES (app_empresa_id(), :placa, :tipo, :descripcion, :capacidad_t, CAST(:centro_id AS uuid), :odometro) RETURNING id::text""", **d)


def cambiar_unidad(conn: Connection, unidad_id: str, d: dict) -> None:
    valor(conn, """UPDATE trp_unidad SET tipo = :tipo, descripcion = :descripcion, capacidad_t = :capacidad_t, centro_costo_id = CAST(:centro_id AS uuid),
                   activa = :activa WHERE id = CAST(:u AS uuid) RETURNING 1""", u=unidad_id, **d)


def en_ruta(conn: Connection, unidad_id: str) -> str | None:
    return valor(conn, """SELECT d.serie || '-' || d.numero FROM trp_viaje v JOIN documento d ON d.empresa_id = v.empresa_id AND d.id = v.documento_id
                          WHERE v.unidad_id = CAST(:u AS uuid) AND v.estado = 'en_ruta'""", u=unidad_id)


def crear_viaje(conn: Connection, d: dict, centro_id: str) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional
                         FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id WHERE t.codigo = 'VTR' RETURNING id::text""", f=d['salida'])
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'VTR')", d=doc)
    registro = valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=doc)
    objeto = valor(conn, """INSERT INTO objeto_costo (empresa_id, tipo_id, codigo, nombre, referencia_id, centro_costo_id)
                            SELECT app_empresa_id(), t.id, left(:r, 40), left(:n, 200), CAST(:d AS uuid), CAST(:c AS uuid)
                            FROM tipo_objeto_costo t WHERE t.empresa_id IS NULL AND t.codigo = 'viaje_transporte' RETURNING id::text""",
                   r=registro, n=f"Viaje {registro} · {d['placa']} · {d['origen']} - {d['destino']}", d=doc, c=centro_id)
    valor(conn, """INSERT INTO trp_viaje (empresa_id, documento_id, unidad_id, cliente_id, conductor, origen, destino, carga, toneladas, flete, salida,
                                          odometro_salida, objeto_costo_id)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:unidad_id AS uuid), CAST(:cliente_id AS uuid), :conductor, :origen, :destino, :carga,
                           :toneladas, :flete, CAST(:salida AS date), :odometro_salida, CAST(:objeto AS uuid)) RETURNING 1""", doc=doc, objeto=objeto, **d)
    return doc


VIAJE = """SELECT v.documento_id::text AS id, d.serie || '-' || d.numero AS registro, v.estado, u.id::text AS unidad_id, u.placa,
                  t.numero_documento AS cliente_documento, t.nombre AS cliente, v.conductor, v.origen, v.destino, v.carga, v.toneladas, v.flete,
                  v.salida::text AS salida, v.odometro_salida, v.llegada::text AS llegada, v.odometro_llegada,
                  (v.odometro_llegada - v.odometro_salida)::numeric(12,1) AS km, o.id::text AS objeto_id, o.codigo AS objeto,
                  coalesce((SELECT sum(m.importe) FROM movimiento_costo m JOIN operacion_costo op ON op.empresa_id = m.empresa_id AND op.id = m.operacion_id
                            WHERE m.empresa_id = v.empresa_id AND m.objeto_costo_id = o.id AND op.tipo <> 'distribucion'), 0)::numeric(18,2) AS costo_directo,
                  coalesce((SELECT sum(m.importe) FROM movimiento_costo m JOIN operacion_costo op ON op.empresa_id = m.empresa_id AND op.id = m.operacion_id
                            WHERE m.empresa_id = v.empresa_id AND m.objeto_costo_id = o.id AND op.tipo = 'distribucion'), 0)::numeric(18,2) AS costo_unidad,
                  coalesce((SELECT sum(f.importe) FROM trp_viaje_factura f WHERE f.empresa_id = v.empresa_id AND f.viaje_id = v.documento_id), 0)::numeric(14,2)
                    AS facturado
           FROM trp_viaje v JOIN documento d ON d.empresa_id = v.empresa_id AND d.id = v.documento_id
           JOIN trp_unidad u ON u.empresa_id = v.empresa_id AND u.id = v.unidad_id
           JOIN objeto_costo o ON o.empresa_id = v.empresa_id AND o.id = v.objeto_costo_id
           LEFT JOIN tercero t ON t.empresa_id = v.empresa_id AND t.id = v.cliente_id"""


def viajes(conn: Connection, estado: str | None, periodo: str | None, unidad_id: str | None) -> list[dict]:
    return filas(conn, VIAJE + """ WHERE (CAST(:e AS text) IS NULL OR v.estado = :e)
                                   AND (CAST(:p AS text) IS NULL OR to_char(coalesce(v.llegada, v.salida), 'YYYY-MM') = :p)
                                   AND (CAST(:u AS text) IS NULL OR v.unidad_id = CAST(:u AS uuid))
                                   ORDER BY v.salida, d.numero""", e=estado, p=periodo, u=unidad_id)


def viaje(conn: Connection, doc: str) -> dict | None:
    return fila(conn, VIAJE + ' WHERE v.documento_id = CAST(:d AS uuid)', d=doc)


def cerrar_viaje(conn: Connection, doc: str, unidad_id: str, llegada: str, odometro) -> None:
    valor(conn, """UPDATE trp_viaje SET estado = 'cerrado', llegada = CAST(:l AS date), odometro_llegada = :o
                   WHERE documento_id = CAST(:d AS uuid) RETURNING 1""", d=doc, l=llegada, o=odometro)
    valor(conn, 'UPDATE trp_unidad SET odometro = greatest(odometro, :o) WHERE id = CAST(:u AS uuid) RETURNING 1', u=unidad_id, o=odometro)


def anular_viaje(conn: Connection, doc: str) -> None:
    valor(conn, "UPDATE trp_viaje SET estado = 'anulado' WHERE documento_id = CAST(:d AS uuid) RETURNING 1", d=doc)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'anulado', 'VTR')", d=doc)
    valor(conn, """UPDATE objeto_costo SET estado = 'cancelado' WHERE id = (SELECT objeto_costo_id FROM trp_viaje WHERE documento_id = CAST(:d AS uuid))
                   RETURNING 1""", d=doc)


def liquidado(conn: Connection, periodo: str) -> str | None:
    return valor(conn, 'SELECT documento_id::text FROM trp_liquidacion WHERE periodo = :p', p=periodo)


def liquidado_desde(conn: Connection, fecha: str) -> str | None:
    """Último periodo liquidado igual o posterior al mes de la fecha: un viaje de ese mes ya no puede cerrarse ni anularse."""
    return valor(conn, "SELECT max(periodo) FROM trp_liquidacion WHERE periodo >= to_char(CAST(:f AS date), 'YYYY-MM')", f=fecha)


def pool(conn: Connection, centro: str, periodo: str) -> dict:
    """Saldo del pool de CIF del centro de la unidad en el mes, por componente (lo que Contabilidad llevó a Costos y nadie repartió)."""
    o = valor(conn, "SELECT id::text FROM objeto_costo WHERE codigo = :c", c=f'CIF-{centro}-{periodo}')
    if o is None:
        return {'objeto': None, 'cif_fijo': 0, 'cif_variable': 0}
    s = {r['componente']: r['saldo'] for r in filas(conn, """SELECT k.codigo AS componente, costo_saldo(CAST(:o AS uuid), k.id)::numeric(18,2) AS saldo
                                                         FROM componente_costo k WHERE k.codigo IN ('cif_fijo', 'cif_variable')""", o=o)}
    return {'objeto': o, 'cif_fijo': s.get('cif_fijo', 0), 'cif_variable': s.get('cif_variable', 0)}


def cerrados_del_mes(conn: Connection, unidad_id: str, periodo: str) -> list[dict]:
    return filas(conn, """SELECT v.objeto_costo_id::text AS objeto, (v.odometro_llegada - v.odometro_salida)::numeric(12,1) AS km,
                                 coalesce((SELECT sum(m.importe) FROM movimiento_costo m WHERE m.empresa_id = v.empresa_id AND m.objeto_costo_id = v.objeto_costo_id), 0)::numeric(18,2) AS directo
                          FROM trp_viaje v JOIN documento d ON d.empresa_id = v.empresa_id AND d.id = v.documento_id
                          WHERE v.unidad_id = CAST(:u AS uuid) AND v.estado = 'cerrado' AND to_char(v.llegada, 'YYYY-MM') = :p ORDER BY v.llegada, d.numero""",
                 u=unidad_id, p=periodo)


def crear_liquidacion(conn: Connection, periodo: str, fecha: str) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional
                         FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id WHERE t.codigo = 'LTR' RETURNING id::text""", f=fecha)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'LTR')", d=doc)
    valor(conn, 'INSERT INTO trp_liquidacion (empresa_id, documento_id, periodo) VALUES (app_empresa_id(), CAST(:d AS uuid), :p) RETURNING 1', d=doc, p=periodo)
    return doc


def guardar_unidad(conn: Connection, doc: str, u: dict) -> None:
    valor(conn, """INSERT INTO trp_liquidacion_unidad (empresa_id, documento_id, unidad_id, km, viajes, costo_centro, costo_directo, no_absorbido)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:unidad_id AS uuid), :km, :viajes, :costo_centro, :costo_directo, :no_absorbido)
                   RETURNING 1""", d=doc, **u)


def distribuir(conn: Connection, clave: str, doc: str, evento: str, periodo: str, origen: str, componente: str, destinos: list[dict]) -> None:
    valor(conn, """SELECT costo_transferir(:k, 'distribucion', CAST(:d AS uuid), CAST(:ev AS uuid), :p, CAST(:o AS uuid), (SELECT id FROM componente_costo WHERE codigo = :c),
                                           CAST(:x AS jsonb), 'km', NULL)::text""", k=clave, d=doc, ev=evento, p=periodo, o=origen, c=componente, x=json.dumps(destinos))


def baja(conn: Connection, clave: str, doc: str, evento: str, periodo: str, objeto: str, importe) -> None:
    valor(conn, "SELECT costo_salida_importe(:k, 'baja', CAST(:d AS uuid), CAST(:ev AS uuid), :p, CAST(:o AS uuid), CAST(:i AS numeric), NULL)::text",
          k=clave, d=doc, ev=evento, p=periodo, o=objeto, i=str(importe))


def liquidacion(conn: Connection, periodo: str) -> dict | None:
    cab = fila(conn, """SELECT l.documento_id::text AS id, d.serie || '-' || d.numero AS registro, l.periodo FROM trp_liquidacion l
                        JOIN documento d ON d.empresa_id = l.empresa_id AND d.id = l.documento_id WHERE l.periodo = :p""", p=periodo)
    if cab is None:
        return None
    cab['unidades'] = filas(conn, """SELECT u.placa, x.viajes, x.km, x.costo_centro, x.costo_directo, x.no_absorbido,
                                            (x.costo_centro + x.costo_directo - x.no_absorbido)::numeric(18,2) AS costo_viajes,
                                            CASE WHEN x.km > 0 THEN round((x.costo_centro + x.costo_directo) / x.km, 4) END AS costo_km
                                     FROM trp_liquidacion_unidad x JOIN trp_unidad u ON u.empresa_id = x.empresa_id AND u.id = x.unidad_id
                                     WHERE x.documento_id = CAST(:d AS uuid) ORDER BY u.placa""", d=cab['id'])
    return cab


# ---- T.2 (D-211): tarifario por ruta y mantenimiento preventivo ----
TARIFA = """SELECT x.id::text AS id, x.origen, x.destino, t.numero_documento AS cliente_documento, t.nombre AS cliente, x.modalidad, x.precio, x.desde::text AS desde
            FROM trp_tarifa x LEFT JOIN tercero t ON t.empresa_id = x.empresa_id AND t.id = x.cliente_id"""


def tarifas(conn: Connection) -> list[dict]:
    return filas(conn, TARIFA + ' ORDER BY lower(x.origen), lower(x.destino), t.nombre NULLS FIRST, x.desde')


def tarifa_repetida(conn: Connection, d: dict) -> bool:
    return bool(valor(conn, """SELECT 1 FROM trp_tarifa WHERE lower(origen) = lower(:origen) AND lower(destino) = lower(:destino)
                               AND cliente_id IS NOT DISTINCT FROM CAST(:cliente_id AS uuid) AND desde = CAST(:desde AS date)""", **d))


def crear_tarifa(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO trp_tarifa (empresa_id, origen, destino, cliente_id, modalidad, precio, desde)
                          VALUES (app_empresa_id(), :origen, :destino, CAST(:cliente_id AS uuid), :modalidad, :precio, CAST(:desde AS date)) RETURNING id::text""", **d)


def tarifa(conn: Connection, i: str) -> dict | None:
    return fila(conn, TARIFA + ' WHERE x.id = CAST(:i AS uuid)', i=i)


def tarifa_vigente(conn: Connection, origen: str, destino: str, cliente_id: str | None, fecha: str) -> dict | None:
    """La del cliente si la hay; si no, la general de la ruta; en ambos casos, la de inicio más reciente hasta la fecha."""
    return fila(conn, TARIFA + """ WHERE lower(x.origen) = lower(:o) AND lower(x.destino) = lower(:d) AND x.desde <= CAST(:f AS date)
                                   AND (x.cliente_id IS NULL OR x.cliente_id = CAST(:c AS uuid))
                                   ORDER BY (x.cliente_id IS NULL), x.desde DESC LIMIT 1""", o=origen, d=destino, c=cliente_id, f=fecha)


MANTENIMIENTO = """SELECT m.id::text AS id, u.id::text AS unidad_id, u.placa, m.tarea, m.cada_km, m.cada_dias, m.ultimo_km, m.ultima_fecha::text AS ultima_fecha,
                          u.odometro, (m.ultimo_km + m.cada_km)::numeric(12,1) AS proximo_km, (m.ultima_fecha + m.cada_dias)::text AS proxima_fecha
                   FROM trp_mantenimiento m JOIN trp_unidad u ON u.empresa_id = m.empresa_id AND u.id = m.unidad_id"""


def mantenimientos(conn: Connection, unidad_id: str | None) -> list[dict]:
    return filas(conn, MANTENIMIENTO + ' WHERE u.activa AND (CAST(:u AS text) IS NULL OR u.id = CAST(:u AS uuid)) ORDER BY u.placa, m.tarea', u=unidad_id)


def mantenimiento(conn: Connection, i: str) -> dict | None:
    return fila(conn, MANTENIMIENTO + ' WHERE m.id = CAST(:i AS uuid)', i=i)


def tarea_repetida(conn: Connection, unidad_id: str, tarea: str) -> bool:
    return bool(valor(conn, 'SELECT 1 FROM trp_mantenimiento WHERE unidad_id = CAST(:u AS uuid) AND lower(tarea) = lower(:t)', u=unidad_id, t=tarea))


def crear_mantenimiento(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO trp_mantenimiento (empresa_id, unidad_id, tarea, cada_km, cada_dias, ultimo_km, ultima_fecha)
                          VALUES (app_empresa_id(), CAST(:unidad_id AS uuid), :tarea, :cada_km, :cada_dias, :ultimo_km, CAST(:ultima_fecha AS date)) RETURNING id::text""", **d)


def realizar(conn: Connection, i: str, km, fecha: str) -> None:
    valor(conn, 'UPDATE trp_mantenimiento SET ultimo_km = :k, ultima_fecha = CAST(:f AS date) WHERE id = CAST(:i AS uuid) RETURNING 1', i=i, k=km, f=fecha)
