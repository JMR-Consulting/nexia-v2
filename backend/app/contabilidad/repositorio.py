"""SQL de Contabilidad. Las escrituras pasan por las funciones del DDL (asiento_registrar, asiento_extornar,
periodo_crear, periodo_cerrar), que validan permiso, licencia, periodo, cuadre e inmutabilidad."""
import json

from sqlalchemy.engine import Connection

from sqlalchemy import text

from app.nucleo.repositorio import avisos_tercero  # noqa: F401  (núcleo: lo usan los documentos de Contabilidad)
from app.db import fila, filas, valor


def cuentas(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT codigo, nombre, naturaleza, nivel, padre_codigo, imputable, activa, pide_anexo, pide_centro_costo, cif_fijo
                          FROM cuenta ORDER BY codigo""")


def crear_cuenta(conn: Connection, d: dict) -> dict:
    return fila(conn, """INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo, pide_centro_costo, cif_fijo)
                         VALUES (app_empresa_id(), :codigo, :nombre, :naturaleza, :padre, :pide_anexo, :pide_centro_costo, :cif_fijo)
                         RETURNING codigo, nombre, naturaleza, nivel, padre_codigo, imputable, activa, pide_anexo, pide_centro_costo, cif_fijo""", **d)


def periodos(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT trim(periodo) AS periodo, estado FROM periodo_contable ORDER BY periodo DESC')


def crear_periodo(conn: Connection, periodo: str) -> None:
    valor(conn, "SELECT periodo_crear('contabilidad', :p)", p=periodo)


def cerrar_periodo(conn: Connection, periodo: str) -> None:
    valor(conn, 'SELECT periodo_cerrar(:p)', p=periodo)


def crear_documento_manual(conn: Connection, fecha: str, moneda: str, tc) -> str:
    d = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio)
                       SELECT app_empresa_id(), id, CAST(:f AS date), :m, :tc FROM tipo_documento WHERE codigo = 'AS'
                       RETURNING id::text""", f=fecha, m=moneda, tc=tc)
    return d


def declarar_total(conn: Connection, documento: str, total) -> None:
    """Línea económica del documento AS (370, 383, 384, 385; DDL v0.9): el total que debe contabilizarse al confirmarlo.
    Contabilidad, dueña del tipo AS, registra primero su operación fuente con su propia función (rol del módulo) y
    declara la línea con el identificador que generó la base."""
    fuente = valor(conn, 'SELECT contabilidad_fuente_asiento_manual(CAST(:d AS uuid))', d=documento)
    valor(conn, """SELECT documento_linea_declarar('contabilidad', CAST(:d AS uuid), 'asiento', 'manual', 1, 'declarada', NULL, :t,
                                                   'contabilidad.asiento_manual', CAST(:f AS uuid))""", d=documento, t=total, f=str(fuente))


def registrar_asiento(conn: Connection, clave: str, documento: str, fecha: str, glosa: str, lineas: list[dict], origen: str = 'manual') -> str:
    return valor(conn, """SELECT asiento_registrar(:c, CAST(:d AS uuid), NULL, NULL, CAST(:f AS date), :o, :g, CAST(:l AS jsonb))::text""",
                 c=clave, d=documento, f=fecha, o=origen, g=glosa, l=json.dumps(lineas))


def apertura_vigente(conn: Connection) -> bool:
    return bool(valor(conn, """SELECT 1 FROM asiento a WHERE a.origen = 'saldo_inicial' AND a.estado = 'contabilizado'
                                 AND NOT EXISTS (SELECT 1 FROM asiento x WHERE x.empresa_id = a.empresa_id AND x.extorna_asiento_id = a.id) LIMIT 1"""))


def terceros_por_documento(conn: Connection, documentos: list[str]) -> dict:
    return {r['numero_documento']: r['id'] for r in filas(conn, 'SELECT numero_documento, id::text AS id FROM tercero WHERE numero_documento = ANY(:n)', n=documentos)}


def confirmar_documento(conn: Connection, documento: str, serie: str) -> None:
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', :s)", d=documento, s=serie)


def extornar(conn: Connection, asiento: str, clave: str, fecha: str, glosa: str) -> str:
    return valor(conn, 'SELECT asiento_extornar(CAST(:a AS uuid), :c, CAST(:f AS date), :g)::text', a=asiento, c=clave, f=fecha, g=glosa)


SELECT_ASIENTO = """SELECT a.id::text AS id, a.fecha::text AS fecha, trim(a.periodo) AS periodo, a.origen, a.estado, a.glosa,
                           d.serie, d.numero, a.extorna_asiento_id::text AS extorna_asiento_id,
                           (SELECT coalesce(sum(cargo), 0.00) FROM asiento_linea l WHERE l.empresa_id = a.empresa_id AND l.asiento_id = a.id) AS total
                    FROM asiento a JOIN documento d ON d.empresa_id = a.empresa_id AND d.id = a.documento_id"""


def asientos(conn: Connection, periodo: str | None) -> list[dict]:
    return filas(conn, SELECT_ASIENTO + " WHERE (CAST(:p AS text) IS NULL OR a.periodo = CAST(:p AS text)) ORDER BY a.fecha, d.serie, d.numero, a.id", p=periodo)


def asiento(conn: Connection, asiento_id: str) -> dict | None:
    a = fila(conn, SELECT_ASIENTO + ' WHERE a.id = CAST(:i AS uuid)', i=asiento_id)
    if a:
        a['lineas'] = lineas(conn, asiento_id)
    return a


def lineas(conn: Connection, asiento_id: str) -> list[dict]:
    return filas(conn, """SELECT l.orden, c.codigo AS cuenta, c.nombre, l.cargo, l.abono, l.moneda, l.importe_me, l.tipo_cambio,
                                 l.anexo_tipo, l.anexo_id::text AS anexo_id,
                                 CASE WHEN l.anexo_tipo IN ('tercero','trabajador') THEN
                                        (SELECT t.nombre || ' (' || t.numero_documento || ')' FROM tercero t WHERE t.empresa_id = l.empresa_id AND t.id = l.anexo_id)
                                      WHEN l.anexo_tipo = 'objeto_costo' THEN
                                        (SELECT o.codigo FROM objeto_costo o WHERE o.empresa_id = l.empresa_id AND o.id = l.anexo_id)
                                      WHEN l.anexo_tipo = 'documento' THEN
                                        (SELECT d.serie || '-' || d.numero FROM documento d WHERE d.empresa_id = l.empresa_id AND d.id = l.anexo_id) END AS anexo,
                                 cc.codigo AS centro_costo
                          FROM asiento_linea l JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                          LEFT JOIN centro_costo cc ON cc.empresa_id = l.empresa_id AND cc.id = l.centro_costo_id
                          WHERE l.asiento_id = CAST(:i AS uuid) ORDER BY l.orden""", i=asiento_id)


def diario(conn: Connection, periodo: str) -> list[dict]:
    return filas(conn, """SELECT a.fecha::text AS fecha, a.id::text AS asiento_id, d.serie || '-' || d.numero AS comprobante, a.glosa, a.estado, l.orden,
                                 c.codigo AS cuenta, c.nombre, l.cargo, l.abono
                          FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                          JOIN documento d ON d.empresa_id = a.empresa_id AND d.id = a.documento_id
                          JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                          WHERE a.periodo = :p AND a.estado IN ('contabilizado','extornado') ORDER BY a.fecha, a.id, l.orden""", p=periodo)


def mayor(conn: Connection, cuenta: str, periodo: str) -> dict:
    inicial = valor(conn, """SELECT coalesce(sum(l.cargo - l.abono), 0.00) FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
                             JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                             WHERE c.codigo LIKE :c || '%' AND a.periodo < :p AND a.estado IN ('contabilizado','extornado')""", c=cuenta, p=periodo)
    movs = filas(conn, """SELECT a.fecha::text AS fecha, a.id::text AS asiento_id, d.serie || '-' || d.numero AS comprobante, a.glosa, c.codigo AS cuenta,
                                 l.cargo, l.abono
                          FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
                          JOIN documento d ON d.empresa_id = a.empresa_id AND d.id = a.documento_id
                          JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                          WHERE c.codigo LIKE :c || '%' AND a.periodo = :p AND a.estado IN ('contabilizado','extornado')
                          ORDER BY a.fecha, a.id, l.orden""", c=cuenta, p=periodo)
    return {'cuenta': cuenta, 'periodo': periodo, 'saldo_inicial': inicial, 'movimientos': movs}


def balance(conn: Connection, periodo: str, nivel: int) -> list[dict]:
    return filas(conn, """WITH m AS (SELECT left(c.codigo, CAST(:n AS int)) AS cuenta,
                                            coalesce(sum(l.cargo - l.abono) FILTER (WHERE a.periodo < :p), 0.00) AS saldo_inicial,
                                            coalesce(sum(l.cargo) FILTER (WHERE a.periodo = :p), 0.00) AS cargos,
                                            coalesce(sum(l.abono) FILTER (WHERE a.periodo = :p), 0.00) AS abonos,
                                            coalesce(sum(l.cargo - l.abono), 0.00) AS saldo_final
                                     FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
                                     JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                                     WHERE a.periodo <= :p AND a.estado IN ('contabilizado','extornado') GROUP BY 1)
                          SELECT m.cuenta, k.nombre, m.saldo_inicial, m.cargos, m.abonos, m.saldo_final
                          FROM m LEFT JOIN cuenta k ON k.empresa_id = app_empresa_id() AND k.codigo = m.cuenta ORDER BY m.cuenta""", p=periodo, n=nivel)


# ---------------------------------------------------------------- Plantillas y documentos por plantilla (v0.10, obs. 382)
SELECT_PLANTILLA = """SELECT v.id::text AS id, p.tipo_evento, v.version, lower(v.vigencia)::text AS vigente_desde, v.publicada,
                             (SELECT coalesce(array_agg(DISTINCT l.dato COLLATE "C" ORDER BY l.dato COLLATE "C") FILTER (WHERE l.dato IS NOT NULL), '{}')
                              FROM plantilla_linea l WHERE l.empresa_id = v.empresa_id AND l.plantilla_version_id = v.id) AS datos,
                             (SELECT count(*) FROM plantilla_linea l WHERE l.empresa_id = v.empresa_id AND l.plantilla_version_id = v.id) AS n_lineas
                      FROM plantilla_version v JOIN plantilla_asiento p ON p.empresa_id = v.empresa_id AND p.id = v.plantilla_id"""
CAMPOS_LINEA = ('lado', 'hecho', 'regla_cuenta', 'cuenta_fija', 'regla_importe', 'dato', 'filtro_tipo', 'filtro_naturaleza', 'filtro_fuente',
                'filtro_signo', 'filtro_entre_clases', 'regla_centro_costo', 'centro_costo_codigo')


def plantillas(conn: Connection) -> list[dict]:
    return filas(conn, SELECT_PLANTILLA + ' ORDER BY p.tipo_evento COLLATE "C", v.version')


def plantilla(conn: Connection, version_id: str) -> dict | None:
    p = fila(conn, SELECT_PLANTILLA + ' WHERE v.id = CAST(:i AS uuid)', i=version_id)
    if p:
        p['lineas'] = filas(conn, f"""SELECT orden, {', '.join(CAMPOS_LINEA)} FROM plantilla_linea
                                       WHERE plantilla_version_id = CAST(:i AS uuid) ORDER BY orden""", i=version_id)
    return p


def plantilla_existe(conn: Connection, tipo_evento: str) -> bool:
    return bool(valor(conn, 'SELECT count(*) FROM plantilla_asiento WHERE tipo_evento = :t', t=tipo_evento))


def crear_plantilla(conn: Connection, tipo_evento: str, desde: str, lineas: list[dict]) -> str:
    """Primera versión publicada de la plantilla del tipo de evento. Las reglas las valida el DSL cerrado del DDL."""
    p = valor(conn, 'INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (app_empresa_id(), :t) RETURNING id::text', t=tipo_evento)
    v = valor(conn, """INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia)
                       VALUES (app_empresa_id(), CAST(:p AS uuid), 1, daterange(CAST(:d AS date), NULL)) RETURNING id::text""", p=p, d=desde)
    for i, ln in enumerate(lineas, 1):
        conn.execute(text(f"""INSERT INTO plantilla_linea (empresa_id, plantilla_version_id, orden, {', '.join(CAMPOS_LINEA)})
                              VALUES (app_empresa_id(), CAST(:v AS uuid), :orden, {', '.join(':' + c for c in CAMPOS_LINEA)})"""),
                     {'v': v, 'orden': i, **{c: ln.get(c) for c in CAMPOS_LINEA}})
    conn.execute(text('UPDATE plantilla_version SET publicada = true WHERE id = CAST(:v AS uuid)'), {'v': v})
    return v


def documento_por_plantilla(conn: Connection, tipo_evento: str, fecha: str, moneda: str, tc, tercero: str | None, datos: dict, glosa: str) -> str | None:
    """Documento contable (tipo DP): se crea, se confirma con su numeración, publica su evento con los datos y el motor
    genera el asiento con la plantilla vigente. Todo en la transacción de la petición: si no hay asiento, no queda nada."""
    d = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio, tercero_id)
                       SELECT app_empresa_id(), id, CAST(:f AS date), :m, :tc, CAST(:t AS uuid) FROM tipo_documento WHERE codigo = 'DP'
                       RETURNING id::text""", f=fecha, m=moneda, tc=tc, t=tercero)
    if d is None:
        return None
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'DP')", d=d)
    ev = valor(conn, """SELECT evento_publicar(:t, 1, 'documento', CAST(:d AS uuid), CAST(:d AS uuid), CAST(:x AS jsonb), ARRAY['contabilidad'])::text""",
               t=tipo_evento, d=d, x=json.dumps(datos))
    a = valor(conn, 'SELECT asiento_proyectar(CAST(:e AS uuid), :g)::text', e=ev, g=glosa)
    if a is not None:
        valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'contabilidad')", e=ev)
    return a or ''


def asiento_por_clave(conn: Connection, tipo_evento: str, clave: str) -> str | None:
    return valor(conn, """SELECT a.id::text FROM asiento a JOIN evento e ON e.empresa_id = a.empresa_id AND e.id = a.evento_id
                          WHERE e.tipo = :t AND e.datos ->> 'clave_idempotente' = :c AND a.origen = 'automatico'""", t=tipo_evento, c=clave)


def empresa_actual(conn: Connection) -> dict:
    return fila(conn, 'SELECT razon_social, ruc FROM empresa WHERE id = app_empresa_id()')


# ---- D-119: CIF del periodo para Costos ----
def marcar_cif_fijo(conn: Connection, codigo: str, fijo: bool) -> dict | None:
    return fila(conn, """UPDATE cuenta SET cif_fijo = :f WHERE codigo = :c
                         RETURNING codigo, nombre, naturaleza, nivel, padre_codigo, imputable, activa, pide_anexo, pide_centro_costo, cif_fijo""", c=codigo, f=fijo)


def cif_contable(conn: Connection, periodo: str) -> list[dict]:
    """Gastos (clase 6 sin 69) contabilizados en el periodo con centros de costo marcados como CIF, por centro: fijo si la cuenta está marcada."""
    return filas(conn, """SELECT c.id::text AS centro_id, c.codigo AS centro, c.nombre,
                                 coalesce(sum(l.cargo - l.abono) FILTER (WHERE cu.cif_fijo), 0)::numeric(18,2) AS fijo,
                                 coalesce(sum(l.cargo - l.abono) FILTER (WHERE NOT cu.cif_fijo), 0)::numeric(18,2) AS variable
                          FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
                          JOIN cuenta cu ON cu.empresa_id = l.empresa_id AND cu.id = l.cuenta_id
                          JOIN centro_costo c ON c.empresa_id = l.empresa_id AND c.id = l.centro_costo_id
                          WHERE c.cif AND a.estado <> 'borrador' AND a.periodo = :p AND cu.codigo LIKE '6%' AND cu.codigo NOT LIKE '69%'
                          GROUP BY c.id ORDER BY c.codigo""", p=periodo)


def pool(conn: Connection, centro_id: str, centro: str, nombre: str, periodo: str) -> str:
    """Objeto de costo transitorio que junta el CIF del centro en el periodo (se reparte por completo antes del cierre)."""
    codigo = f'CIF-{centro}-{periodo}'
    return valor(conn, "SELECT id::text FROM objeto_costo WHERE codigo = :c", c=codigo) or valor(conn, """
        INSERT INTO objeto_costo (empresa_id, tipo_id, codigo, nombre, centro_costo_id)
        SELECT app_empresa_id(), t.id, :c, :n, CAST(:ce AS uuid) FROM tipo_objeto_costo t WHERE t.empresa_id IS NULL AND t.codigo = 'pool_cif' RETURNING id::text""",
        c=codigo, n=f'CIF {nombre} {periodo}'[:200], ce=centro_id)


def acumulado_pool(conn: Connection, objeto_id: str) -> dict[str, object]:
    return {r['componente']: r['importe'] for r in filas(conn, """SELECT k.codigo AS componente, sum(m.importe)::numeric(18,2) AS importe FROM movimiento_costo m
        JOIN operacion_costo o ON o.empresa_id = m.empresa_id AND o.id = m.operacion_id JOIN componente_costo k ON k.empresa_id = m.empresa_id AND k.id = m.componente_id
        WHERE m.objeto_costo_id = CAST(:o AS uuid) AND o.tipo = 'acumulacion' GROUP BY k.codigo""", o=objeto_id)}


def crear_documento_cif(conn: Connection, fecha: str) -> tuple[str, str]:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'CIF' RETURNING id::text""", f=fecha)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'CIF')", d=doc)
    return doc, valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=doc)


def exigir_permiso_asiento(conn: Connection) -> None:
    valor(conn, "SELECT _exigir_permiso('contabilidad.asiento.registrar')")


def saldos_por_tercero(conn: Connection, fecha: str) -> list[dict]:
    """Saldo a la fecha de corte de las cuentas por cobrar comerciales (12) y por pagar comerciales (42) por tercero y moneda (D-187):
    en soles el cargo menos el abono; en otra moneda su importe en esa moneda. Las 12 en positivo y las 42 como saldo acreedor. Sin las
    divisionarias 1211 y 4211 (no emitidas): la recepción contra la orden aún no tiene comprobante en la cartera de Tesorería."""
    return filas(conn, """
        SELECT l.anexo_id::text AS tercero_id, CASE WHEN c.codigo LIKE '12%' THEN 'cobrar' ELSE 'pagar' END AS lado, l.moneda,
               CAST(sum((CASE WHEN c.codigo LIKE '12%' THEN 1 ELSE -1 END)
                        * CASE WHEN l.moneda = e.moneda_funcional THEN l.cargo - l.abono
                               ELSE CASE WHEN l.cargo > 0 THEN l.importe_me ELSE -l.importe_me END END) AS numeric(14,2)) AS saldo
        FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
        JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id JOIN empresa e ON e.id = l.empresa_id
        WHERE a.estado IN ('contabilizado','extornado') AND a.fecha <= CAST(:f AS date) AND l.anexo_tipo = 'tercero'
          AND (c.codigo LIKE '12%' OR c.codigo LIKE '42%') AND (l.moneda = e.moneda_funcional OR l.importe_me IS NOT NULL)
          AND c.codigo NOT LIKE '1211%' AND c.codigo NOT LIKE '4211%'   -- D-237: las no emitidas no tienen comprobante en la cartera
        GROUP BY 1, 2, 3""", f=fecha)


# ---- P-54 (D-192): libros electrónicos del PLE ----
def lineas_ple(conn: Connection, periodo: str) -> list[dict]:
    """Líneas de los asientos contabilizados del periodo (incluye los extornados y sus extornos), con su documento y el tercero del anexo."""
    return filas(conn, """SELECT a.id::text AS asiento_id, a.fecha, a.origen, a.glosa, l.orden, c.codigo AS cuenta, cc.codigo AS centro_costo, l.moneda,
                                 l.anexo_tipo, t.tipo_documento, t.numero_documento, d.serie, d.numero::text AS numero, l.cargo, l.abono,
                                 k.lado AS comprobante_lado, k.tipo AS comprobante_tipo, k.comprobante, k.fecha AS comprobante_fecha, k.periodo AS comprobante_periodo,
                                 min(l.orden) OVER (PARTITION BY a.id) AS primera
                          FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                          JOIN documento d ON d.empresa_id = a.empresa_id AND d.id = a.documento_id
                          LEFT JOIN ctb_comprobante k ON k.empresa_id = a.empresa_id AND k.documento_id = a.documento_id
                          JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                          LEFT JOIN centro_costo cc ON cc.empresa_id = l.empresa_id AND cc.id = l.centro_costo_id
                          LEFT JOIN tercero t ON t.empresa_id = l.empresa_id AND t.id = l.anexo_id AND l.anexo_tipo IN ('tercero', 'trabajador')
                          WHERE a.periodo = :p AND a.estado IN ('contabilizado','extornado') ORDER BY a.fecha, a.id, l.orden""", p=periodo)


def plan_ple(conn: Connection) -> list[dict]:
    """Cuentas del plan desde tres dígitos, como pide la estructura 5.3."""
    return filas(conn, 'SELECT codigo, nombre FROM cuenta WHERE length(codigo) >= 3 ORDER BY codigo')


def kardex_ple(conn: Connection, hasta: str) -> list[dict]:
    """D-247, PLE 13.1: movimientos del kárdex (plataforma) anteriores a `hasta` (el primer día del mes siguiente), por almacén y bien, con el rubro (tipo de existencia
    y método), el comprobante del índice de Contabilidad, el asiento del documento y la guía que traiga el evento. Una salida y una
    entrada de la misma transferencia van como dos filas, una por almacén."""
    return filas(conn, """SELECT x.almacen, x.entra, m.id::text AS movimiento_id, m.fecha, m.tipo, m.cantidad_base AS cantidad, m.costo_total AS costo,
                                 i.codigo AS item, i.descripcion, i.unidad_base AS unidad, r.tipo_existencia, r.metodo_valuacion, r.codigo AS rubro,
                                 td.codigo AS tipo_documento, d.serie, d.numero::text AS numero, d.id::text AS documento_id,
                                 k.tipo AS comprobante_tipo, k.comprobante, k.fecha AS comprobante_fecha,
                                 (SELECT a.id::text FROM asiento a WHERE a.empresa_id = m.empresa_id AND a.documento_id = m.documento_id
                                    AND a.estado = 'contabilizado' ORDER BY a.fecha LIMIT 1) AS asiento_id,
                                 (SELECT e.datos ->> 'guia' FROM evento e WHERE e.empresa_id = m.empresa_id AND e.documento_id = m.documento_id
                                    AND e.datos ? 'guia' LIMIT 1) AS guia
                          FROM movimiento_inventario m JOIN lote l ON l.empresa_id = m.empresa_id AND l.id = m.lote_id
                          JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                          JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                          JOIN documento d ON d.empresa_id = m.empresa_id AND d.id = m.documento_id
                          JOIN tipo_documento td ON td.empresa_id = d.empresa_id AND td.id = d.tipo_documento_id
                          LEFT JOIN ctb_comprobante k ON k.empresa_id = m.empresa_id AND k.documento_id = m.documento_id
                          CROSS JOIN LATERAL (SELECT a.codigo AS almacen, false AS entra FROM ubicacion u JOIN almacen a ON a.empresa_id = u.empresa_id AND a.id = u.almacen_id
                                              WHERE u.empresa_id = m.empresa_id AND u.id = m.ubicacion_origen_id
                                              UNION ALL
                                              SELECT a.codigo, true FROM ubicacion u JOIN almacen a ON a.empresa_id = u.empresa_id AND a.id = u.almacen_id
                                              WHERE u.empresa_id = m.empresa_id AND u.id = m.ubicacion_destino_id) x
                          WHERE m.fecha < CAST(:h AS date) AND m.tipo NOT IN ('precio_costo', 'precio_costo_menos')
                          ORDER BY x.almacen, i.codigo, m.fecha, m.registrado_en, x.entra""", h=hasta)


def almacenes_ple(conn: Connection) -> list[str]:
    """Almacenes en orden de código: su posición da el correlativo del campo 4 (posiciones 5 a 7)."""
    return [x['codigo'] for x in filas(conn, 'SELECT codigo FROM almacen ORDER BY codigo')]


# ---- D-249: Libro de Inventarios y Balances (3.x) y estados financieros ----
VIGENTE = "a.estado IN ('contabilizado','extornado')"


def saldos_cuentas(conn: Connection, fecha: str) -> dict:
    """Saldo deudor (cargos - abonos) de cada cuenta a la fecha."""
    return {x['cuenta']: x['saldo'] for x in filas(conn, f"""SELECT c.codigo AS cuenta, sum(l.cargo - l.abono) AS saldo
            FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
            JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
            WHERE {VIGENTE} AND a.fecha <= CAST(:f AS date) GROUP BY 1""", f=fecha)}


def balance_anual(conn: Connection, fecha: str) -> list[dict]:
    """Por cuenta a dos dígitos: saldo al inicio del ejercicio y cargos y abonos del ejercicio hasta la fecha (3.17)."""
    return filas(conn, f"""SELECT left(c.codigo, 2) AS cuenta,
                                  coalesce(sum(l.cargo - l.abono) FILTER (WHERE a.fecha < date_trunc('year', CAST(:f AS date))), 0.00) AS inicial,
                                  coalesce(sum(l.cargo) FILTER (WHERE a.fecha >= date_trunc('year', CAST(:f AS date))), 0.00) AS cargos,
                                  coalesce(sum(l.abono) FILTER (WHERE a.fecha >= date_trunc('year', CAST(:f AS date))), 0.00) AS abonos
                           FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
                           JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                           WHERE {VIGENTE} AND a.fecha <= CAST(:f AS date) AND left(c.codigo, 1) <> '0' GROUP BY 1 ORDER BY 1""", f=fecha)


def detalle_saldos(conn: Connection, fecha: str, prefijos: tuple[str, ...]) -> list[dict]:
    """Saldos pendientes a la fecha por cuenta, tercero y comprobante de origen (3.3 a 3.5, 3.11 a 3.13): el CUO y el correlativo son los
    de la primera línea que lo registró; la fecha, la de emisión del comprobante si está en el índice (D-146) o la del primer asiento."""
    return filas(conn, f"""WITH l AS (SELECT c.codigo AS cuenta, x.anexo_tipo, x.anexo_id, coalesce(x.documento_referencia_id, a.documento_id) AS referencia,
                                             x.cargo - x.abono AS importe, a.id AS asiento_id, a.origen, a.fecha, x.orden
                                      FROM asiento_linea x JOIN asiento a ON a.empresa_id = x.empresa_id AND a.id = x.asiento_id
                                      JOIN cuenta c ON c.empresa_id = x.empresa_id AND c.id = x.cuenta_id
                                      WHERE {VIGENTE} AND a.fecha <= CAST(:f AS date) AND left(c.codigo, 2) = ANY(:p)),
                                g AS (SELECT cuenta, anexo_tipo, anexo_id, referencia, sum(importe) AS saldo,
                                             (array_agg(asiento_id::text ORDER BY fecha, asiento_id, orden))[1] AS asiento_id,
                                             (array_agg(origen ORDER BY fecha, asiento_id, orden))[1] AS origen,
                                             (array_agg(orden ORDER BY fecha, asiento_id, orden))[1] AS orden, min(fecha) AS fecha
                                      FROM l GROUP BY 1, 2, 3, 4 HAVING sum(importe) <> 0),
                                -- el tercero sin saldo en la cuenta no se detalla aunque un pago manual no lleve la referencia del comprobante
                                g2 AS (SELECT * FROM g WHERE (cuenta, anexo_id) NOT IN (SELECT cuenta, anexo_id FROM l WHERE anexo_id IS NOT NULL
                                                                                       GROUP BY 1, 2 HAVING sum(importe) = 0))
                           SELECT g.cuenta, g.saldo, g.asiento_id, g.origen, g.orden, coalesce(k.fecha, g.fecha) AS fecha,
                                  t.tipo_documento, t.numero_documento, t.nombre, k.tipo AS tipo_comprobante, k.comprobante,
                                  (SELECT a.glosa FROM asiento a WHERE a.empresa_id = app_empresa_id() AND a.id = CAST(g.asiento_id AS uuid)) AS glosa
                           FROM g2 g LEFT JOIN tercero t ON t.empresa_id = app_empresa_id() AND t.id = g.anexo_id AND g.anexo_tipo IN ('tercero', 'trabajador')
                           LEFT JOIN ctb_comprobante k ON k.empresa_id = app_empresa_id() AND k.documento_id = g.referencia
                           ORDER BY g.cuenta, t.numero_documento NULLS FIRST, g.fecha, g.asiento_id, g.orden""", f=fecha, p=list(prefijos))


def existencias_al(conn: Connection, fecha: str) -> list[dict]:
    """Existencias valorizadas a la fecha (kárdex de la plataforma) de los bienes cuyo rubro lleva la cuenta 20 o 21 (3.7)."""
    return filas(conn, """SELECT i.codigo AS item, i.descripcion, i.unidad_base AS unidad, r.tipo_existencia, r.metodo_valuacion,
                                 sum(CASE WHEN m.ubicacion_destino_id IS NOT NULL AND m.ubicacion_origen_id IS NULL THEN m.cantidad_base
                                          WHEN m.ubicacion_origen_id IS NOT NULL AND m.ubicacion_destino_id IS NULL THEN -m.cantidad_base ELSE 0 END) AS cantidad,
                                 sum(CASE WHEN m.ubicacion_destino_id IS NOT NULL AND m.ubicacion_origen_id IS NULL THEN m.costo_total
                                          WHEN m.ubicacion_origen_id IS NOT NULL AND m.ubicacion_destino_id IS NULL THEN -m.costo_total ELSE 0 END) AS costo
                          FROM movimiento_inventario m JOIN lote l ON l.empresa_id = m.empresa_id AND l.id = m.lote_id
                          JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                          JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                          JOIN rubro_cuenta rc ON rc.empresa_id = r.empresa_id AND rc.rubro_id = r.id
                          WHERE m.fecha <= CAST(:f AS date) AND left(rc.cuenta_existencia, 2) IN ('20', '21')
                          GROUP BY 1, 2, 3, 4, 5 ORDER BY 1""", f=fecha)


def rubros_eeff(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT prefijo, codigo, codigo_contrario FROM ctb_rubro_eeff ORDER BY prefijo COLLATE "C"')


def reemplazar_rubros_eeff(conn: Connection, rubros: list[dict]) -> None:
    valor(conn, "SELECT _exigir_permiso('contabilidad.plan.administrar')")
    conn.execute(text('DELETE FROM ctb_rubro_eeff'))
    for r in rubros:
        conn.execute(text("""INSERT INTO ctb_rubro_eeff (empresa_id, prefijo, codigo, codigo_contrario)
                             VALUES (app_empresa_id(), :prefijo, :codigo, :codigo_contrario)"""), r)


# ---- D-253: Libro de Inventarios y Balances complementario ----
EJERCICIO = "a.fecha >= date_trunc('year', CAST(:f AS date)) AND a.fecha <= CAST(:f AS date)"


def saldos_inicio(conn: Connection, fecha: str) -> dict:
    """Saldo deudor de cada cuenta al empezar el ejercicio de la fecha: lo anterior al 1 de enero más el asiento de apertura del ejercicio."""
    return {x['cuenta']: x['saldo'] for x in filas(conn, f"""SELECT c.codigo AS cuenta, sum(l.cargo - l.abono) AS saldo
            FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
            JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
            WHERE {VIGENTE} AND (a.fecha < date_trunc('year', CAST(:f AS date))
                                 OR (a.origen = 'saldo_inicial' AND a.fecha <= CAST(:f AS date) AND a.fecha >= date_trunc('year', CAST(:f AS date))))
            GROUP BY 1""", f=fecha)}


def lineas_efectivo(conn: Connection, fecha: str) -> list[dict]:
    """Líneas de los asientos del ejercicio (sin apertura ni cierre) que mueven alguna cuenta 10, para el método directo."""
    return filas(conn, f"""WITH a AS (SELECT a.id FROM asiento a WHERE {VIGENTE} AND {EJERCICIO} AND a.origen NOT IN ('saldo_inicial', 'cierre')
                                      AND EXISTS (SELECT 1 FROM asiento_linea x JOIN cuenta k ON k.empresa_id = x.empresa_id AND k.id = x.cuenta_id
                                                  WHERE x.asiento_id = a.id AND k.codigo LIKE '10%'))
                           SELECT l.asiento_id::text AS asiento_id, c.codigo AS cuenta, sum(l.cargo - l.abono) AS importe
                           FROM asiento_linea l JOIN a ON a.id = l.asiento_id JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                           GROUP BY 1, 2 ORDER BY 1, 2""", f=fecha)


def cuentas_efectivo(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT cuenta, entidad, numero, moneda FROM ctb_cuenta_efectivo ORDER BY cuenta COLLATE "C"')


def reemplazar_cuentas_efectivo(conn: Connection, cuentas: list[dict]) -> None:
    valor(conn, "SELECT _exigir_permiso('contabilidad.plan.administrar')")
    conn.execute(text('DELETE FROM ctb_cuenta_efectivo'))
    for c in cuentas:
        conn.execute(text("""INSERT INTO ctb_cuenta_efectivo (empresa_id, cuenta, entidad, numero, moneda)
                             VALUES (app_empresa_id(), :cuenta, :entidad, :numero, :moneda)"""), c)


def rubros_flujo(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT prefijo, cobro, pago FROM ctb_rubro_flujo ORDER BY prefijo COLLATE "C"')


def reemplazar_rubros_flujo(conn: Connection, rubros: list[dict]) -> None:
    valor(conn, "SELECT _exigir_permiso('contabilidad.plan.administrar')")
    conn.execute(text('DELETE FROM ctb_rubro_flujo'))
    for r in rubros:
        conn.execute(text('INSERT INTO ctb_rubro_flujo (empresa_id, prefijo, cobro, pago) VALUES (app_empresa_id(), :prefijo, :cobro, :pago)'), r)


# ---- D-254: 3.8 títulos y 3.16 capital y accionistas ----
def saldos_por_anexo(conn: Connection, fecha: str, cuentas: list[str]) -> list[dict]:
    """Saldo deudor a la fecha por cuenta y anexo de las cuentas dadas, con el CUO y el correlativo de la primera línea (3.8)."""
    return filas(conn, f"""SELECT c.codigo AS cuenta, l.anexo_id::text AS anexo_id, sum(l.cargo - l.abono) AS saldo,
                                  (array_agg(a.id::text ORDER BY a.fecha, a.id, l.orden))[1] AS asiento_id,
                                  (array_agg(a.origen ORDER BY a.fecha, a.id, l.orden))[1] AS origen,
                                  (array_agg(l.orden ORDER BY a.fecha, a.id, l.orden))[1] AS orden
                           FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
                           JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                           WHERE {VIGENTE} AND a.fecha <= CAST(:f AS date) AND c.codigo = ANY(:c)
                           GROUP BY 1, 2 HAVING sum(l.cargo - l.abono) <> 0""", f=fecha, c=cuentas)


def titulos(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT x.cuenta, x.emisor_id::text AS emisor_id, x.tipo, x.valor_nominal, x.cantidad, x.cuenta_desvalorizacion,
                                 t.tipo_documento, t.numero_documento, t.nombre
                          FROM ctb_titulo x JOIN tercero t ON t.empresa_id = x.empresa_id AND t.id = x.emisor_id
                          ORDER BY x.cuenta COLLATE "C", t.numero_documento""")


def reemplazar_titulos(conn: Connection, lista: list[dict]) -> None:
    valor(conn, "SELECT _exigir_permiso('contabilidad.plan.administrar')")
    conn.execute(text('DELETE FROM ctb_titulo'))
    for x in lista:
        conn.execute(text("""INSERT INTO ctb_titulo (empresa_id, cuenta, emisor_id, tipo, valor_nominal, cantidad, cuenta_desvalorizacion)
                             VALUES (app_empresa_id(), :cuenta, CAST(:emisor_id AS uuid), :tipo, :valor_nominal, :cantidad, :cuenta_desvalorizacion)"""), x)


def capital(conn: Connection) -> dict | None:
    return fila(conn, 'SELECT valor_nominal, suscritas, pagadas FROM ctb_capital')


def accionistas(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT x.tercero_id::text AS tercero_id, x.tipo, x.acciones, t.tipo_documento, t.numero_documento, t.nombre
                          FROM ctb_accionista x JOIN tercero t ON t.empresa_id = x.empresa_id AND t.id = x.tercero_id
                          ORDER BY x.acciones DESC, t.numero_documento, x.tipo""")


def reemplazar_capital(conn: Connection, datos: dict | None, lista: list[dict]) -> None:
    valor(conn, "SELECT _exigir_permiso('contabilidad.plan.administrar')")
    conn.execute(text('DELETE FROM ctb_accionista'))
    conn.execute(text('DELETE FROM ctb_capital'))
    if datos:
        conn.execute(text("""INSERT INTO ctb_capital (empresa_id, valor_nominal, suscritas, pagadas)
                             VALUES (app_empresa_id(), :valor_nominal, :suscritas, :pagadas)"""), datos)
    for x in lista:
        conn.execute(text("""INSERT INTO ctb_accionista (empresa_id, tercero_id, tipo, acciones)
                             VALUES (app_empresa_id(), CAST(:tercero_id AS uuid), :tipo, :acciones)"""), x)


def terceros_existentes(conn: Connection, ids: list[str]) -> set[str]:
    return {x['id'] for x in filas(conn, 'SELECT id::text AS id FROM tercero WHERE id = ANY(CAST(:i AS uuid[]))', i=ids)}
