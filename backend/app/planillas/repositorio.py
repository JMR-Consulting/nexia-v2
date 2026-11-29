"""Planillas (D-128): SQL de parámetros, contratos, novedades y planillas. Solo tablas del módulo, documentos y el núcleo (terceros, centros)."""
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


def parametros(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT desde::text AS desde, uit, rmv, essalud, onp, afp_aporte, sis FROM pla_parametro ORDER BY desde')


def parametro_vigente(conn: Connection, fecha: str) -> dict | None:
    return fila(conn, 'SELECT uit, rmv, essalud, onp, afp_aporte, sis FROM pla_parametro WHERE desde <= CAST(:f AS date) ORDER BY desde DESC LIMIT 1', f=fecha)


def crear_parametro(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO pla_parametro (empresa_id, desde, uit, rmv, essalud, onp, afp_aporte, sis)
                   VALUES (app_empresa_id(), CAST(:desde AS date), :uit, :rmv, :essalud, :onp, :afp_aporte, :sis) RETURNING desde""", **d)


def tasas_afp(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT afp, desde, comision_flujo, prima, tope_prima FROM pla_afp ORDER BY desde, afp')


def afp_vigente(conn: Connection, afp: str, periodo: str) -> dict | None:
    return fila(conn, 'SELECT comision_flujo, prima, tope_prima FROM pla_afp WHERE afp = :a AND desde <= :p ORDER BY desde DESC LIMIT 1', a=afp, p=periodo)


def crear_afp(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO pla_afp (empresa_id, afp, desde, comision_flujo, prima, tope_prima)
                   VALUES (app_empresa_id(), :afp, :desde, :comision_flujo, :prima, :tope_prima) RETURNING afp""", **d)


CONTRATO = """SELECT k.id::text AS id, t.id::text AS trabajador_id, t.tipo_documento, t.numero_documento, t.nombre, k.regimen, k.cargo, c.codigo AS centro_costo,
                     k.pago, k.remuneracion, k.asignacion_familiar, k.pension, k.afp, k.comision, k.cuspp, k.salud, k.ingreso, k.cese
              FROM pla_contrato k JOIN tercero t ON t.empresa_id = k.empresa_id AND t.id = k.trabajador_id
              JOIN centro_costo c ON c.empresa_id = k.empresa_id AND c.id = k.centro_costo_id"""


def contratos(conn: Connection) -> list[dict]:
    return filas(conn, CONTRATO + ' ORDER BY t.nombre, k.ingreso')


def contrato(conn: Connection, i: str) -> dict | None:
    return fila(conn, CONTRATO + ' WHERE k.id = CAST(:i AS uuid)', i=i)


def contratos_del_mes(conn: Connection, desde: str, hasta: str) -> list[dict]:
    return filas(conn, CONTRATO + """ WHERE k.ingreso <= CAST(:h AS date) AND (k.cese IS NULL OR k.cese >= CAST(:d AS date))
                                      ORDER BY t.nombre""", d=desde, h=hasta)


def trabajador(conn: Connection, tipo: str, numero: str) -> dict | None:
    return fila(conn, 'SELECT id::text AS id, es_trabajador FROM tercero WHERE tipo_documento = :t AND numero_documento = :n', t=tipo, n=numero)


def crear_trabajador(conn: Connection, tipo: str, numero: str, nombre: str) -> str:
    return valor(conn, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_trabajador)
                          VALUES (app_empresa_id(), :t, :n, :nombre, true) RETURNING id::text""", t=tipo, n=numero, nombre=nombre)


def marcar_trabajador(conn: Connection, i: str) -> None:
    valor(conn, 'UPDATE tercero SET es_trabajador = true WHERE id = CAST(:i AS uuid) RETURNING id', i=i)


def centro_id(conn: Connection, codigo: str) -> str | None:
    return valor(conn, 'SELECT id::text FROM centro_costo WHERE codigo = :c', c=codigo)


def centro_destino(conn: Connection, codigo: str) -> str | None:
    return valor(conn, 'SELECT cuenta_destino FROM centro_costo WHERE codigo = :c', c=codigo)


def crear_contrato(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO pla_contrato (empresa_id, trabajador_id, regimen, cargo, centro_costo_id, pago, remuneracion, asignacion_familiar, pension, afp,
                                                    comision, cuspp, salud, ingreso)
                          VALUES (app_empresa_id(), CAST(:trabajador_id AS uuid), :regimen, :cargo, CAST(:centro_id AS uuid), :pago, :remuneracion, :asignacion_familiar,
                                  :pension, :afp, :comision, :cuspp, :salud, CAST(:ingreso AS date)) RETURNING id::text""", **d)


def cesar(conn: Connection, i: str, fecha: str) -> None:
    valor(conn, 'UPDATE pla_contrato SET cese = CAST(:f AS date) WHERE id = CAST(:i AS uuid) RETURNING id', i=i, f=fecha)


def novedades(conn: Connection, periodo: str) -> dict[str, dict]:
    return {r['contrato_id']: r for r in filas(conn, """SELECT contrato_id::text AS contrato_id, faltas, tardanza, horas_25, horas_35, otros_ingresos, adelantos
                                                        FROM pla_novedad WHERE periodo = :p""", p=periodo)}


def guardar_novedades(conn: Connection, periodo: str, filas_: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM pla_novedad WHERE periodo = :p RETURNING 1) SELECT count(*) FROM x', p=periodo)
    for n in filas_:
        valor(conn, """INSERT INTO pla_novedad (empresa_id, periodo, contrato_id, faltas, tardanza, horas_25, horas_35, otros_ingresos, adelantos)
                       VALUES (app_empresa_id(), :p, CAST(:contrato_id AS uuid), :faltas, :tardanza, :horas_25, :horas_35, :otros_ingresos, :adelantos)
                       RETURNING periodo""", p=periodo, **n)


def acumulado_anual(conn: Connection, anio: str, periodo: str) -> dict[str, dict]:
    """Por trabajador: ingresos afectos y renta de 5.ª retenida en las planillas del año anteriores al periodo."""
    return {r['trabajador_id']: r for r in filas(conn, """SELECT k.trabajador_id::text AS trabajador_id, sum(l.afecta) AS afecta, sum(l.renta5) AS renta5
                                                          FROM pla_planilla_linea l JOIN pla_planilla p ON p.empresa_id = l.empresa_id AND p.documento_id = l.planilla_id
                                                          JOIN pla_contrato k ON k.empresa_id = l.empresa_id AND k.id = l.contrato_id
                                                          WHERE p.periodo LIKE :a AND p.periodo < :p GROUP BY k.trabajador_id""", a=anio + '-%', p=periodo)}


def planilla_del_periodo(conn: Connection, periodo: str) -> str | None:
    return valor(conn, 'SELECT documento_id::text FROM pla_planilla WHERE periodo = :p', p=periodo)


def ultima_cerrada(conn: Connection) -> str | None:
    return valor(conn, 'SELECT max(periodo) FROM pla_planilla')


def crear_planilla(conn: Connection, periodo: str, fecha: str) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'PLA' RETURNING id::text""", f=fecha)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'PLA')", d=doc)
    valor(conn, 'INSERT INTO pla_planilla (empresa_id, documento_id, periodo) VALUES (app_empresa_id(), CAST(:d AS uuid), :p) RETURNING periodo', d=doc, p=periodo)
    return doc


CAMPOS = ('dias', 'basica', 'asignacion', 'horas_extra', 'otros_ingresos', 'faltas', 'afecta', 'onp', 'afp_aporte', 'afp_prima', 'afp_comision', 'renta5',
          'adelantos', 'destajo', 'defectos', 'a_cuenta', 'por_retener', 'neto', 'essalud', 'sis', 'gratificacion', 'bonificacion', 'cts', 'vacaciones')


def registrar_linea(conn: Connection, doc: str, contrato_id: str, x: dict) -> None:
    valor(conn, """INSERT INTO pla_planilla_linea (empresa_id, planilla_id, contrato_id, dias, basica, asignacion, horas_extra, otros_ingresos, faltas, afecta, onp,
                                                   afp_aporte, afp_prima, afp_comision, renta5, adelantos, destajo, defectos, a_cuenta, por_retener, neto, essalud, sis,
                                                   gratificacion, bonificacion, cts, vacaciones)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:k AS uuid), :dias, :basica, :asignacion, :horas_extra, :otros_ingresos, :faltas, :afecta, :onp,
                           :afp_aporte, :afp_prima, :afp_comision, :renta5, :adelantos, :destajo, :defectos, :a_cuenta, :por_retener, :neto, :essalud, :sis, :gratificacion, :bonificacion, :cts, :vacaciones)
                   RETURNING contrato_id""", doc=doc, k=contrato_id, **{c: x[c] for c in CAMPOS})


def planillas(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT p.documento_id::text AS id, d.serie || '-' || d.numero AS registro, p.periodo, count(l.*)::int AS trabajadores,
                                 sum(l.afecta)::numeric(14,2) AS remuneraciones, sum(l.neto)::numeric(14,2) AS neto, sum(l.essalud)::numeric(14,2) AS essalud, sum(l.sis)::numeric(14,2) AS sis
                          FROM pla_planilla p JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id
                          LEFT JOIN pla_planilla_linea l ON l.empresa_id = p.empresa_id AND l.planilla_id = p.documento_id
                          GROUP BY p.documento_id, d.serie, d.numero, p.periodo ORDER BY p.periodo DESC""")


def planilla(conn: Connection, i: str) -> dict | None:
    return fila(conn, """SELECT p.documento_id::text AS id, d.serie || '-' || d.numero AS registro, p.periodo, d.fecha_operativa::text AS fecha
                         FROM pla_planilla p JOIN documento d ON d.empresa_id = p.empresa_id AND d.id = p.documento_id WHERE p.documento_id = CAST(:i AS uuid)""", i=i)


def lineas(conn: Connection, i: str) -> list[dict]:
    return filas(conn, """SELECT l.contrato_id::text AS contrato_id, t.numero_documento, t.nombre, k.cargo, k.regimen, c.codigo AS centro_costo, k.pension,
                                 k.afp, l.dias, l.basica, l.asignacion, l.horas_extra, l.otros_ingresos, l.faltas, l.afecta, l.onp, l.afp_aporte, l.afp_prima,
                                 l.afp_comision, l.renta5, l.adelantos, l.destajo, l.defectos, l.a_cuenta, l.por_retener, l.neto, l.essalud, l.sis, l.gratificacion, l.bonificacion, l.cts, l.vacaciones
                          FROM pla_planilla_linea l JOIN pla_contrato k ON k.empresa_id = l.empresa_id AND k.id = l.contrato_id
                          JOIN tercero t ON t.empresa_id = k.empresa_id AND t.id = k.trabajador_id
                          JOIN centro_costo c ON c.empresa_id = k.empresa_id AND c.id = k.centro_costo_id
                          WHERE l.planilla_id = CAST(:i AS uuid) ORDER BY t.nombre""", i=i)


def empresa(conn: Connection) -> dict:
    return fila(conn, 'SELECT razon_social, ruc FROM empresa WHERE id = app_empresa_id()')


def destajo_del_mes(conn: Connection, periodo: str) -> dict[str, dict]:
    """Por contrato: el destajo (remuneración) y los descuentos por defectos que trajeron las planillas de destajo del mes (D-130)."""
    return {r['contrato_id']: r for r in filas(conn, """SELECT contrato_id::text AS contrato_id, sum(remuneracion) AS remuneracion, sum(defectos) AS defectos
                                                        FROM pla_destajo WHERE periodo = :p GROUP BY 1""", p=periodo)}
