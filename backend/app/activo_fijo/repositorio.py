"""NEXIA Activo fijo (D-205): SQL de clases de activo, bienes, lecturas de uso y depreciación del periodo. Solo tablas del módulo,
documentos y el núcleo (centros de costo)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


def centro_costo(conn: Connection, codigo: str) -> dict | None:
    return fila(conn, 'SELECT id::text AS id, codigo, nombre, cuenta_destino FROM centro_costo WHERE codigo = :c', c=codigo)


# ---- clases de activo ----
CLASE = """SELECT id::text AS id, codigo, nombre, cuenta_activo, deprecia, cuenta_acumulada, cuenta_gasto, metodo, vida_util_meses, unidad,
                  tasa_tributaria, activa FROM af_clase"""


def clases(conn: Connection) -> list[dict]:
    return filas(conn, CLASE + ' ORDER BY codigo')


def clase(conn: Connection, clase_id: str) -> dict | None:
    return fila(conn, CLASE + ' WHERE id = CAST(:i AS uuid)', i=clase_id)


def clase_por_codigo(conn: Connection, codigo: str) -> dict | None:
    return fila(conn, CLASE + ' WHERE codigo = :c', c=codigo)


def crear_clase(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO af_clase (empresa_id, codigo, nombre, cuenta_activo, deprecia, cuenta_acumulada, cuenta_gasto, metodo, vida_util_meses,
                                                unidad, tasa_tributaria)
                          VALUES (app_empresa_id(), :codigo, :nombre, :cuenta_activo, :deprecia, :cuenta_acumulada, :cuenta_gasto, :metodo, :vida_util_meses,
                                  :unidad, :tasa_tributaria) RETURNING id::text""", **d)


def actualizar_clase(conn: Connection, clase_id: str, d: dict) -> None:
    valor(conn, """UPDATE af_clase SET nombre = :nombre, cuenta_activo = :cuenta_activo, deprecia = :deprecia, cuenta_acumulada = :cuenta_acumulada,
                   cuenta_gasto = :cuenta_gasto, metodo = :metodo, vida_util_meses = :vida_util_meses, unidad = :unidad, tasa_tributaria = :tasa_tributaria,
                   activa = :activa WHERE id = CAST(:i AS uuid) RETURNING 1""", i=clase_id, **d)


def bienes_de_clase(conn: Connection, clase_id: str) -> int:
    return valor(conn, 'SELECT count(*) FROM af_activo WHERE clase_id = CAST(:i AS uuid)', i=clase_id)


# ---- bienes ----
ACTIVO = """SELECT a.id::text AS id, a.codigo, a.descripcion, k.codigo AS clase, k.nombre AS clase_nombre, a.marca, a.modelo, a.serie, a.placa, a.ubicacion,
                   c.codigo AS centro_costo, a.comprobante, a.adquisicion::text AS adquisicion, a.inicio::text AS inicio, a.costo, a.residual, a.metodo,
                   a.vida_util_meses, k.unidad, a.unidades_vida, a.tasa_tributaria, a.leasing, a.corte, a.acumulada_inicial, a.tributaria_inicial,
                   a.unidades_iniciales, a.estado, a.retiro::text AS retiro
            FROM af_activo a JOIN af_clase k ON k.empresa_id = a.empresa_id AND k.id = a.clase_id
            JOIN centro_costo c ON c.empresa_id = a.empresa_id AND c.id = a.centro_costo_id"""


def activos(conn: Connection, clase_id: str | None, estado: str | None) -> list[dict]:
    return filas(conn, ACTIVO + """ WHERE (CAST(:k AS uuid) IS NULL OR a.clase_id = CAST(:k AS uuid)) AND (CAST(:e AS text) IS NULL OR a.estado = :e)
                                    ORDER BY a.codigo""", k=clase_id, e=estado)


def activo(conn: Connection, activo_id: str) -> dict | None:
    return fila(conn, ACTIVO + ' WHERE a.id = CAST(:i AS uuid)', i=activo_id)


def activo_repetido(conn: Connection, codigo: str, placa: str | None, salvo: str | None = None) -> str | None:
    return valor(conn, """SELECT CASE WHEN codigo = :c THEN 'código ' || codigo ELSE 'placa ' || placa END FROM af_activo
                          WHERE (codigo = :c OR placa = :p) AND id IS DISTINCT FROM CAST(:s AS uuid) LIMIT 1""", c=codigo, p=placa, s=salvo)


CAMPOS = ('codigo', 'descripcion', 'clase_id', 'marca', 'modelo', 'serie', 'placa', 'ubicacion', 'centro_costo_id', 'comprobante', 'adquisicion', 'inicio',
          'costo', 'residual', 'metodo', 'vida_util_meses', 'unidades_vida', 'tasa_tributaria', 'leasing', 'corte', 'acumulada_inicial', 'tributaria_inicial',
          'unidades_iniciales')


def crear_activo(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO af_activo (empresa_id, codigo, descripcion, clase_id, marca, modelo, serie, placa, ubicacion, centro_costo_id, comprobante,
                                                 adquisicion, inicio, costo, residual, metodo, vida_util_meses, unidades_vida, tasa_tributaria, leasing, corte,
                                                 acumulada_inicial, tributaria_inicial, unidades_iniciales)
                          VALUES (app_empresa_id(), :codigo, :descripcion, CAST(:clase_id AS uuid), :marca, :modelo, :serie, :placa, :ubicacion,
                                  CAST(:centro_costo_id AS uuid), :comprobante, CAST(:adquisicion AS date), CAST(:inicio AS date), :costo, :residual, :metodo,
                                  :vida_util_meses, :unidades_vida, :tasa_tributaria, :leasing, :corte, :acumulada_inicial, :tributaria_inicial,
                                  :unidades_iniciales) RETURNING id::text""", **{k: d[k] for k in CAMPOS})


def actualizar_activo(conn: Connection, activo_id: str, d: dict) -> None:
    valor(conn, """UPDATE af_activo SET codigo = :codigo, descripcion = :descripcion, clase_id = CAST(:clase_id AS uuid), marca = :marca, modelo = :modelo,
                   serie = :serie, placa = :placa, ubicacion = :ubicacion, centro_costo_id = CAST(:centro_costo_id AS uuid), comprobante = :comprobante,
                   adquisicion = CAST(:adquisicion AS date), inicio = CAST(:inicio AS date), costo = :costo, residual = :residual, metodo = :metodo,
                   vida_util_meses = :vida_util_meses, unidades_vida = :unidades_vida, tasa_tributaria = :tasa_tributaria, leasing = :leasing, corte = :corte,
                   acumulada_inicial = :acumulada_inicial, tributaria_inicial = :tributaria_inicial, unidades_iniciales = :unidades_iniciales
                   WHERE id = CAST(:i AS uuid) RETURNING 1""", i=activo_id, **{k: d[k] for k in CAMPOS})


def periodos_depreciados(conn: Connection, activo_id: str) -> int:
    return valor(conn, """SELECT count(*) FROM af_depreciacion_linea l JOIN af_depreciacion p ON p.empresa_id = l.empresa_id AND p.documento_id = l.documento_id
                          WHERE l.activo_id = CAST(:i AS uuid) AND NOT p.anulada""", i=activo_id)


def historial(conn: Connection, activo_id: str) -> list[dict]:
    return filas(conn, """SELECT p.periodo, l.unidades, l.contable, l.tributaria, l.acumulada, l.tributaria_acumulada
                          FROM af_depreciacion_linea l JOIN af_depreciacion p ON p.empresa_id = l.empresa_id AND p.documento_id = l.documento_id
                          WHERE l.activo_id = CAST(:i AS uuid) AND NOT p.anulada ORDER BY p.periodo""", i=activo_id)


# ---- lecturas de uso ----
def lecturas(conn: Connection, activo_id: str) -> list[dict]:
    return filas(conn, 'SELECT periodo, unidades FROM af_lectura WHERE activo_id = CAST(:i AS uuid) ORDER BY periodo', i=activo_id)


def fijar_lectura(conn: Connection, activo_id: str, periodo: str, unidades) -> None:
    valor(conn, """INSERT INTO af_lectura (empresa_id, activo_id, periodo, unidades) VALUES (app_empresa_id(), CAST(:i AS uuid), :p, :u)
                   ON CONFLICT (empresa_id, activo_id, periodo) DO UPDATE SET unidades = EXCLUDED.unidades, registrado_en = clock_timestamp()
                   RETURNING 1""", i=activo_id, p=periodo, u=unidades)


def unidades_usadas(conn: Connection, activo_id: str, hasta: str) -> object:
    """Unidades ya depreciadas en NEX.IA hasta el periodo (sin incluirlo)."""
    return valor(conn, """SELECT coalesce(sum(l.unidades), 0) FROM af_depreciacion_linea l
                          JOIN af_depreciacion p ON p.empresa_id = l.empresa_id AND p.documento_id = l.documento_id
                          WHERE l.activo_id = CAST(:i AS uuid) AND NOT p.anulada AND p.periodo < :h""", i=activo_id, h=hasta)


# ---- depreciación del periodo ----
def ultimo_periodo(conn: Connection) -> str | None:
    return valor(conn, 'SELECT max(periodo) FROM af_depreciacion WHERE NOT anulada')


def por_depreciar(conn: Connection, periodo: str) -> list[dict]:
    """Los bienes vigentes de clases que se deprecian, con lo acumulado antes del periodo y su lectura del periodo."""
    return filas(conn, """SELECT a.id::text AS id, a.codigo, a.inicio::text AS inicio, a.costo, a.residual, a.metodo, a.vida_util_meses, a.unidades_vida,
                                 a.tasa_tributaria, a.corte, k.cuenta_acumulada, k.cuenta_gasto, c.codigo AS centro_costo, c.cuenta_destino,
                                 a.acumulada_inicial + coalesce(h.contable, 0) AS acumulada, a.tributaria_inicial + coalesce(h.tributaria, 0) AS tributaria_acumulada,
                                 x.unidades
                          FROM af_activo a JOIN af_clase k ON k.empresa_id = a.empresa_id AND k.id = a.clase_id AND k.deprecia
                          JOIN centro_costo c ON c.empresa_id = a.empresa_id AND c.id = a.centro_costo_id
                          LEFT JOIN (SELECT l.activo_id, sum(l.contable) AS contable, sum(l.tributaria) AS tributaria FROM af_depreciacion_linea l
                                     JOIN af_depreciacion p ON p.empresa_id = l.empresa_id AND p.documento_id = l.documento_id AND NOT p.anulada
                                     GROUP BY l.activo_id) h ON h.activo_id = a.id
                          LEFT JOIN af_lectura x ON x.empresa_id = a.empresa_id AND x.activo_id = a.id AND x.periodo = :p
                          WHERE a.estado = 'activo' AND (a.corte IS NULL OR a.corte < :p) AND to_char(a.inicio, 'YYYY-MM') <= :p
                          ORDER BY a.codigo""", p=periodo)


def registrar_depreciacion(conn: Connection, periodo: str, fecha: str, lineas: list[dict], contable, tributaria) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional
                         FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id WHERE t.codigo = 'DAF' RETURNING id::text""", f=fecha)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'DAF')", d=doc)
    valor(conn, """INSERT INTO af_depreciacion (empresa_id, documento_id, periodo, contable, tributaria)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), :p, :c, :t) RETURNING 1""", d=doc, p=periodo, c=contable, t=tributaria)
    for x in lineas:
        valor(conn, """INSERT INTO af_depreciacion_linea (empresa_id, documento_id, activo_id, unidades, contable, tributaria, acumulada, tributaria_acumulada)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:id AS uuid), :unidades, :contable, :tributaria, :acumulada, :tributaria_acumulada)
                       RETURNING 1""", d=doc, **{k: x[k] for k in ('id', 'unidades', 'contable', 'tributaria', 'acumulada', 'tributaria_acumulada')})
    return doc


DEPRECIACION = """SELECT p.documento_id::text AS id, d.serie || '-' || d.numero AS registro, p.periodo, p.contable, p.tributaria, p.anulada
                  FROM af_depreciacion p JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id"""


def depreciaciones(conn: Connection) -> list[dict]:
    return filas(conn, DEPRECIACION + ' ORDER BY p.periodo DESC, d.numero DESC')


def depreciacion(conn: Connection, doc: str) -> dict | None:
    return fila(conn, DEPRECIACION + ' WHERE p.documento_id = CAST(:d AS uuid)', d=doc)


def lineas_depreciacion(conn: Connection, doc: str) -> list[dict]:
    return filas(conn, """SELECT a.id::text AS activo_id, a.codigo, a.descripcion, k.codigo AS clase, c.codigo AS centro_costo, l.unidades, l.contable,
                                 l.tributaria, l.contable - l.tributaria AS diferencia, l.acumulada, a.costo - l.acumulada AS valor_neto
                          FROM af_depreciacion_linea l JOIN af_activo a ON a.empresa_id = l.empresa_id AND a.id = l.activo_id
                          JOIN af_clase k ON k.empresa_id = a.empresa_id AND k.id = a.clase_id
                          JOIN centro_costo c ON c.empresa_id = a.empresa_id AND c.id = a.centro_costo_id
                          WHERE l.documento_id = CAST(:d AS uuid) ORDER BY a.codigo""", d=doc)


def datos_asiento(conn: Connection, doc: str) -> list[dict]:
    """Gasto por cuenta y centro de costo, y acumulada por cuenta, del periodo (para el asiento y su extorno)."""
    return filas(conn, """SELECT k.cuenta_gasto, k.cuenta_acumulada, c.codigo AS centro_costo, c.cuenta_destino, sum(l.contable) AS importe
                          FROM af_depreciacion_linea l JOIN af_activo a ON a.empresa_id = l.empresa_id AND a.id = l.activo_id
                          JOIN af_clase k ON k.empresa_id = a.empresa_id AND k.id = a.clase_id
                          JOIN centro_costo c ON c.empresa_id = a.empresa_id AND c.id = a.centro_costo_id
                          WHERE l.documento_id = CAST(:d AS uuid) AND l.contable > 0
                          GROUP BY k.cuenta_gasto, k.cuenta_acumulada, c.codigo, c.cuenta_destino ORDER BY 1, 3""", d=doc)


def anular_depreciacion(conn: Connection, doc: str, motivo: str) -> None:
    valor(conn, 'UPDATE af_depreciacion SET anulada = true WHERE documento_id = CAST(:d AS uuid) RETURNING 1', d=doc)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'anulado', :m)", d=doc, m=motivo)


# ---- cuadro de depreciación ----
def cuadro(conn: Connection, periodo: str) -> list[dict]:
    """Por bien, al cierre del periodo: costo, depreciación del ejercicio y acumulada (contable y tributaria) y valor neto."""
    return filas(conn, """SELECT a.id::text AS id, a.codigo, a.descripcion, k.codigo AS clase, c.codigo AS centro_costo, a.inicio::text AS inicio, a.costo,
                                 a.residual, a.metodo, a.estado,
                                 coalesce(sum(l.contable) FILTER (WHERE p.periodo >= :ini), 0.00) AS contable_ejercicio,
                                 a.acumulada_inicial + coalesce(sum(l.contable), 0) AS acumulada,
                                 coalesce(sum(l.tributaria) FILTER (WHERE p.periodo >= :ini), 0.00) AS tributaria_ejercicio,
                                 a.tributaria_inicial + coalesce(sum(l.tributaria), 0) AS tributaria_acumulada
                          FROM af_activo a JOIN af_clase k ON k.empresa_id = a.empresa_id AND k.id = a.clase_id
                          JOIN centro_costo c ON c.empresa_id = a.empresa_id AND c.id = a.centro_costo_id
                          LEFT JOIN af_depreciacion_linea l ON l.empresa_id = a.empresa_id AND l.activo_id = a.id
                            AND EXISTS (SELECT 1 FROM af_depreciacion q WHERE q.empresa_id = l.empresa_id AND q.documento_id = l.documento_id
                                        AND NOT q.anulada AND q.periodo <= :p)
                          LEFT JOIN af_depreciacion p ON p.empresa_id = l.empresa_id AND p.documento_id = l.documento_id
                          WHERE to_char(a.adquisicion, 'YYYY-MM') <= :p AND (a.retiro IS NULL OR to_char(a.retiro, 'YYYY-MM') > :p)
                          GROUP BY a.empresa_id, a.id, k.codigo, c.codigo ORDER BY k.codigo, a.codigo""", p=periodo, ini=periodo[:4] + '-01')


# ---- AF.2 (D-206): movimientos del bien ----
def ultimo_del_bien(conn: Connection, activo_id: str) -> str | None:
    """Último periodo depreciado del bien: en NEX.IA o, si no hay, el de su carga inicial."""
    return valor(conn, """SELECT coalesce(max(p.periodo), a.corte) FROM af_activo a
                          LEFT JOIN af_depreciacion_linea l ON l.empresa_id = a.empresa_id AND l.activo_id = a.id
                          LEFT JOIN af_depreciacion p ON p.empresa_id = l.empresa_id AND p.documento_id = l.documento_id AND NOT p.anulada
                          WHERE a.id = CAST(:i AS uuid) GROUP BY a.corte""", i=activo_id)


def registrar_movimiento(conn: Connection, activo_id: str, d: dict) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), t.id, CAST(:f AS date), e.moneda_funcional
                         FROM tipo_documento t JOIN empresa e ON e.id = t.empresa_id WHERE t.codigo = 'MAF' RETURNING id::text""", f=d['fecha'])
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'MAF')", d=doc)
    valor(conn, """INSERT INTO af_movimiento (empresa_id, documento_id, activo_id, tipo, fecha, importe, comprobante, motivo, vida_util_meses,
                                              centro_costo_anterior_id, centro_costo_id, ubicacion_anterior, ubicacion, costo, acumulada, tributaria_acumulada)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:a AS uuid), :tipo, CAST(:fecha AS date), :importe, :comprobante, :motivo, :vida_util_meses,
                           CAST(:cc_anterior AS uuid), CAST(:cc AS uuid), :ubicacion_anterior, :ubicacion, :costo, :acumulada, :tributaria_acumulada)
                   RETURNING 1""", d=doc, a=activo_id, **d)
    return doc


def mejorar(conn: Connection, activo_id: str, importe, vida_util_meses: int | None) -> None:
    valor(conn, """UPDATE af_activo SET costo = costo + :i, vida_util_meses = coalesce(:v, vida_util_meses) WHERE id = CAST(:a AS uuid) RETURNING 1""",
          a=activo_id, i=importe, v=vida_util_meses)


def trasladar(conn: Connection, activo_id: str, cc: str | None, ubicacion: str | None) -> None:
    valor(conn, """UPDATE af_activo SET centro_costo_id = coalesce(CAST(:c AS uuid), centro_costo_id), ubicacion = coalesce(:u, ubicacion)
                   WHERE id = CAST(:a AS uuid) RETURNING 1""", a=activo_id, c=cc, u=ubicacion)


def retirar(conn: Connection, activo_id: str, estado: str, fecha: str) -> None:
    valor(conn, "UPDATE af_activo SET estado = :e, retiro = CAST(:f AS date) WHERE id = CAST(:a AS uuid) RETURNING 1", a=activo_id, e=estado, f=fecha)


def cuentas_del_bien(conn: Connection, activo_id: str) -> dict:
    return fila(conn, """SELECT k.cuenta_activo, k.cuenta_acumulada FROM af_activo a JOIN af_clase k ON k.empresa_id = a.empresa_id AND k.id = a.clase_id
                         WHERE a.id = CAST(:a AS uuid)""", a=activo_id)


def movimientos(conn: Connection, activo_id: str) -> list[dict]:
    return filas(conn, """SELECT m.documento_id::text AS id, d.serie || '-' || d.numero AS registro, m.tipo, m.fecha::text AS fecha, m.importe, m.comprobante,
                                 m.motivo, m.vida_util_meses, ca.codigo AS centro_costo_anterior, cn.codigo AS centro_costo, m.ubicacion_anterior, m.ubicacion,
                                 m.costo, m.acumulada, m.tributaria_acumulada
                          FROM af_movimiento m JOIN documento d ON d.empresa_id = m.empresa_id AND d.id = m.documento_id
                          LEFT JOIN centro_costo ca ON ca.empresa_id = m.empresa_id AND ca.id = m.centro_costo_anterior_id
                          LEFT JOIN centro_costo cn ON cn.empresa_id = m.empresa_id AND cn.id = m.centro_costo_id
                          WHERE m.activo_id = CAST(:a AS uuid) ORDER BY m.fecha, m.registrado_en""", a=activo_id)


def registro_ple(conn: Connection, anio: str) -> list[dict]:
    """D-247, PLE 7.1: cada bien con vida en el ejercicio, con sus mejoras, su retiro y su depreciación contable antes y durante el año."""
    return filas(conn, """SELECT a.id::text AS id, a.codigo, a.descripcion, a.marca, a.modelo, coalesce(a.serie, a.placa) AS serie, a.adquisicion, a.inicio,
                                 a.costo, a.metodo, a.vida_util_meses, a.estado, a.retiro, k.cuenta_activo, a.acumulada_inicial, a.corte,
                                 coalesce((SELECT sum(m.importe) FROM af_movimiento m WHERE m.empresa_id = a.empresa_id AND m.activo_id = a.id
                                           AND m.tipo = 'mejora' AND to_char(m.fecha, 'YYYY') = :y), 0.00) AS mejoras_anio,
                                 coalesce((SELECT sum(m.importe) FROM af_movimiento m WHERE m.empresa_id = a.empresa_id AND m.activo_id = a.id
                                           AND m.tipo = 'mejora' AND to_char(m.fecha, 'YYYY') > :y), 0.00) AS mejoras_despues,
                                 coalesce((SELECT sum(l.contable) FROM af_depreciacion_linea l JOIN af_depreciacion p ON p.empresa_id = l.empresa_id
                                           AND p.documento_id = l.documento_id AND NOT p.anulada
                                           WHERE l.empresa_id = a.empresa_id AND l.activo_id = a.id AND p.periodo < :y || '-01'), 0.00) AS depreciacion_previa,
                                 coalesce((SELECT sum(l.contable) FROM af_depreciacion_linea l JOIN af_depreciacion p ON p.empresa_id = l.empresa_id
                                           AND p.documento_id = l.documento_id AND NOT p.anulada
                                           WHERE l.empresa_id = a.empresa_id AND l.activo_id = a.id AND substr(p.periodo, 1, 4) = :y), 0.00) AS depreciacion_anio
                          FROM af_activo a JOIN af_clase k ON k.empresa_id = a.empresa_id AND k.id = a.clase_id
                          WHERE to_char(a.adquisicion, 'YYYY') <= :y AND (a.retiro IS NULL OR to_char(a.retiro, 'YYYY') >= :y)
                            AND k.cuenta_activo NOT LIKE '34%'                      -- los intangibles van al 3.9 (D-254), no al 7.1
                          ORDER BY a.codigo""", y=anio)


def intangibles_al(conn: Connection, fecha: str) -> list[dict]:
    """D-254, 3.9: bienes de clases con cuenta 34 vigentes a la fecha, con su costo sin las mejoras posteriores y la amortización
    contable acumulada hasta el periodo de la fecha (carga inicial más depreciaciones no anuladas)."""
    return filas(conn, """SELECT a.id::text AS id, a.codigo, a.descripcion, a.adquisicion, k.cuenta_activo,
                                 a.costo - coalesce((SELECT sum(m.importe) FROM af_movimiento m WHERE m.empresa_id = a.empresa_id AND m.activo_id = a.id
                                                     AND m.tipo = 'mejora' AND m.fecha > CAST(:f AS date)), 0.00) AS costo,
                                 a.acumulada_inicial + coalesce((SELECT sum(l.contable) FROM af_depreciacion_linea l JOIN af_depreciacion p
                                                                 ON p.empresa_id = l.empresa_id AND p.documento_id = l.documento_id AND NOT p.anulada
                                                                 WHERE l.empresa_id = a.empresa_id AND l.activo_id = a.id
                                                                   AND p.periodo <= to_char(CAST(:f AS date), 'YYYY-MM')), 0.00) AS amortizacion
                          FROM af_activo a JOIN af_clase k ON k.empresa_id = a.empresa_id AND k.id = a.clase_id
                          WHERE k.cuenta_activo LIKE '34%' AND a.adquisicion <= CAST(:f AS date) AND (a.retiro IS NULL OR a.retiro > CAST(:f AS date))
                          ORDER BY a.codigo""", f=fecha)


def empresa_ruc(conn: Connection) -> str:
    return valor(conn, 'SELECT ruc FROM empresa WHERE id = app_empresa_id()')
