"""Planillas (D-128): SQL de parámetros, contratos, novedades y planillas. Solo tablas del módulo, documentos y el núcleo (terceros, centros)."""
from decimal import Decimal

from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


def parametros(conn: Connection) -> list[dict]:
    return filas(conn, 'SELECT desde::text AS desde, uit, rmv, essalud, onp, afp_aporte, sis FROM pla_parametro ORDER BY desde')


def parametro_vigente(conn: Connection, fecha: str) -> dict | None:
    return fila(conn, 'SELECT uit, rmv, essalud, onp, afp_aporte, sis, essalud_agrario FROM pla_parametro WHERE desde <= CAST(:f AS date) ORDER BY desde DESC LIMIT 1', f=fecha)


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
                     k.pago, k.remuneracion, k.asignacion_familiar, k.pension, k.afp, k.comision, k.cuspp, k.salud, k.ingreso, k.cese,
                     k.modalidad, k.fin, coalesce((SELECT max(p.hasta) FROM pla_prorroga p WHERE p.empresa_id = k.empresa_id AND p.contrato_id = k.id), k.fin) AS vence,
                     (SELECT count(*)::int FROM pla_prorroga p WHERE p.empresa_id = k.empresa_id AND p.contrato_id = k.id) AS prorrogas,
                     k.causa, k.funciones, k.jornada, k.horas_semana, k.prueba_meses, k.domicilio, k.registro_aat, k.categoria, k.especialidad, k.hijos_escolares, k.area, k.prorratea, k.cts_entidad, k.cts_cuenta,
                     (SELECT codigo FROM pla_obra o WHERE o.empresa_id = k.empresa_id AND o.id = k.obra_id) AS obra
              FROM pla_contrato k JOIN tercero t ON t.empresa_id = k.empresa_id AND t.id = k.trabajador_id
              JOIN centro_costo c ON c.empresa_id = k.empresa_id AND c.id = k.centro_costo_id"""


def contratos(conn: Connection, empresa: str | None = None) -> list[dict]:
    # empresa explícita además de RLS: la tarea de avisos (D-132) recorre las empresas con el usuario dueño, sin sesión
    return filas(conn, CONTRATO + ' WHERE k.empresa_id = coalesce(CAST(:e AS uuid), app_empresa_id()) ORDER BY t.nombre, k.ingreso', e=empresa)


def contrato(conn: Connection, i: str) -> dict | None:
    return fila(conn, CONTRATO + ' WHERE k.id = CAST(:i AS uuid)', i=i)


def contratos_del_mes(conn: Connection, desde: str, hasta: str) -> list[dict]:
    # los obreros de construcción civil van en la planilla semanal de su obra (D-133)
    return filas(conn, CONTRATO + """ WHERE k.regimen <> 'construccion' AND k.ingreso <= CAST(:h AS date) AND (k.cese IS NULL OR k.cese >= CAST(:d AS date))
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


def centro_area(conn: Connection, codigo: str) -> str | None:
    """D-193: área del centro de costo (administracion, ventas, produccion) para la cuenta de la remuneración."""
    return valor(conn, 'SELECT destino FROM centro_costo WHERE codigo = :c', c=codigo)


def centro_destino(conn: Connection, codigo: str) -> str | None:
    return valor(conn, 'SELECT cuenta_destino FROM centro_costo WHERE codigo = :c', c=codigo)


def crear_contrato(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO pla_contrato (empresa_id, trabajador_id, regimen, cargo, centro_costo_id, pago, remuneracion, asignacion_familiar, pension, afp,
                                                    comision, cuspp, salud, ingreso, modalidad, fin, causa, funciones, jornada, horas_semana, prueba_meses, domicilio,
                                                    categoria, obra_id, area, prorratea, cts_entidad, cts_cuenta, especialidad, hijos_escolares)
                          VALUES (app_empresa_id(), CAST(:trabajador_id AS uuid), :regimen, :cargo, CAST(:centro_id AS uuid), :pago, :remuneracion, :asignacion_familiar,
                                  :pension, :afp, :comision, :cuspp, :salud, CAST(:ingreso AS date), :modalidad, CAST(:fin AS date), :causa, :funciones, :jornada,
                                  :horas_semana, :prueba_meses, :domicilio, :categoria, CAST(:obra_id AS uuid), :area, :prorratea, :cts_entidad, :cts_cuenta, :especialidad,
                                  :hijos_escolares) RETURNING id::text""", **d)


def cesar(conn: Connection, i: str, fecha: str, motivo: str | None = None) -> None:
    valor(conn, 'UPDATE pla_contrato SET cese = CAST(:f AS date), motivo_cese = :m WHERE id = CAST(:i AS uuid) RETURNING id', i=i, f=fecha, m=motivo)


def novedades(conn: Connection, periodo: str) -> dict[str, dict]:
    return {r['contrato_id']: r for r in filas(conn, """SELECT contrato_id::text AS contrato_id, faltas, tardanza, horas_25, horas_35, otros_ingresos, adelantos,
                                                               vacaciones FROM pla_novedad WHERE periodo = :p""", p=periodo)}


def guardar_novedades(conn: Connection, periodo: str, filas_: list[dict]) -> None:
    valor(conn, 'WITH x AS (DELETE FROM pla_novedad WHERE periodo = :p RETURNING 1) SELECT count(*) FROM x', p=periodo)
    for n in filas_:
        valor(conn, """INSERT INTO pla_novedad (empresa_id, periodo, contrato_id, faltas, tardanza, horas_25, horas_35, otros_ingresos, adelantos, vacaciones)
                       VALUES (app_empresa_id(), :p, CAST(:contrato_id AS uuid), :faltas, :tardanza, :horas_25, :horas_35, :otros_ingresos, :adelantos, :vacaciones)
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


def descansos(conn: Connection, desde: str | None = None, hasta: str | None = None, contrato_id: str | None = None) -> list[dict]:
    """Descansos médicos que tocan [desde, hasta], del contrato si se indica."""
    return filas(conn, """SELECT d.id::text AS id, d.contrato_id::text AS contrato_id, t.nombre, d.tipo, d.citt, d.desde, d.hasta, (d.hasta - d.desde + 1) AS dias
                          FROM pla_descanso d JOIN pla_contrato k ON k.empresa_id = d.empresa_id AND k.id = d.contrato_id
                          JOIN tercero t ON t.empresa_id = k.empresa_id AND t.id = k.trabajador_id
                          WHERE (CAST(:h AS date) IS NULL OR d.desde <= CAST(:h AS date)) AND (CAST(:d AS date) IS NULL OR d.hasta >= CAST(:d AS date))
                            AND (CAST(:k AS uuid) IS NULL OR d.contrato_id = CAST(:k AS uuid))
                          ORDER BY d.desde, t.nombre""", d=desde, h=hasta, k=contrato_id)


def descanso(conn: Connection, i: str) -> dict | None:
    return fila(conn, """SELECT d.id::text AS id, d.contrato_id::text AS contrato_id, t.nombre, d.tipo, d.citt, d.desde, d.hasta, (d.hasta - d.desde + 1) AS dias
                         FROM pla_descanso d JOIN pla_contrato k ON k.empresa_id = d.empresa_id AND k.id = d.contrato_id
                         JOIN tercero t ON t.empresa_id = k.empresa_id AND t.id = k.trabajador_id WHERE d.id = CAST(:i AS uuid)""", i=i)


def descanso_superpuesto(conn: Connection, contrato_id: str, desde: str, hasta: str) -> str | None:
    return valor(conn, """SELECT citt FROM pla_descanso WHERE contrato_id = CAST(:k AS uuid) AND desde <= CAST(:h AS date) AND hasta >= CAST(:d AS date)
                          LIMIT 1""", k=contrato_id, d=desde, h=hasta)


def citt_registrado(conn: Connection, citt: str) -> bool:
    return valor(conn, 'SELECT 1 FROM pla_descanso WHERE citt = :c', c=citt) is not None


def registrar_descanso(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO pla_descanso (empresa_id, contrato_id, tipo, citt, desde, hasta)
                          VALUES (app_empresa_id(), CAST(:contrato_id AS uuid), :tipo, :citt, CAST(:desde AS date), CAST(:hasta AS date)) RETURNING id::text""", **d)


def anular_descanso(conn: Connection, i: str) -> None:
    valor(conn, 'DELETE FROM pla_descanso WHERE id = CAST(:i AS uuid) RETURNING id', i=i)


def remuneraciones_previas(conn: Connection, contrato_id: str, periodo: str) -> list:
    """Remuneraciones afectas del contrato en las planillas cerradas anteriores al periodo, la más reciente primero (hasta 12)."""
    return [r['afecta'] for r in filas(conn, """SELECT l.afecta FROM pla_planilla_linea l
                                               JOIN pla_planilla p ON p.empresa_id = l.empresa_id AND p.documento_id = l.planilla_id
                                               WHERE l.contrato_id = CAST(:k AS uuid) AND p.periodo < :p ORDER BY p.periodo DESC LIMIT 12""", k=contrato_id, p=periodo)]


def meses_aportados(conn: Connection, contrato_id: str, desde: str, hasta: str) -> set[str]:
    """Periodos de planillas cerradas entre desde y hasta en que el contrato tuvo remuneración afecta."""
    return {r['periodo'] for r in filas(conn, """SELECT p.periodo FROM pla_planilla_linea l JOIN pla_planilla p ON p.empresa_id = l.empresa_id AND p.documento_id = l.planilla_id
                                                WHERE l.contrato_id = CAST(:k AS uuid) AND p.periodo BETWEEN :d AND :h AND l.afecta > 0""", k=contrato_id, d=desde, h=hasta)}


def primera_cerrada(conn: Connection) -> str | None:
    return valor(conn, 'SELECT min(periodo) FROM pla_planilla')


def crear_planilla(conn: Connection, periodo: str, fecha: str) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'PLA' RETURNING id::text""", f=fecha)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'PLA')", d=doc)
    valor(conn, 'INSERT INTO pla_planilla (empresa_id, documento_id, periodo) VALUES (app_empresa_id(), CAST(:d AS uuid), :p) RETURNING periodo', d=doc, p=periodo)
    return doc


CAMPOS = ('dias', 'basica', 'asignacion', 'horas_extra', 'otros_ingresos', 'faltas', 'afecta', 'onp', 'afp_aporte', 'afp_prima', 'afp_comision', 'renta5',
          'adelantos', 'destajo', 'defectos', 'a_cuenta', 'por_retener', 'beta', 'grati_pagada', 'cts_pagada', 'neto', 'essalud', 'sis', 'gratificacion', 'bonificacion', 'cts', 'vacaciones',
          'vacaciones_gozadas', 'credito_eps', 'dias_subsidio', 'subsidio')


def registrar_linea(conn: Connection, doc: str, contrato_id: str, x: dict) -> None:
    valor(conn, """INSERT INTO pla_planilla_linea (empresa_id, planilla_id, contrato_id, dias, basica, asignacion, horas_extra, otros_ingresos, faltas, afecta, onp,
                                                   afp_aporte, afp_prima, afp_comision, renta5, adelantos, destajo, defectos, a_cuenta, por_retener, beta, grati_pagada, cts_pagada,
                                                   neto, essalud, sis,
                                                   gratificacion, bonificacion, cts, vacaciones, vacaciones_gozadas, credito_eps, dias_subsidio, subsidio)
                   VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:k AS uuid), :dias, :basica, :asignacion, :horas_extra, :otros_ingresos, :faltas, :afecta, :onp,
                           :afp_aporte, :afp_prima, :afp_comision, :renta5, :adelantos, :destajo, :defectos, :a_cuenta, :por_retener, :beta, :grati_pagada,
                           :cts_pagada, :neto, :essalud, :sis, :gratificacion, :bonificacion, :cts, :vacaciones, :vacaciones_gozadas, :credito_eps, :dias_subsidio, :subsidio)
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
                                 l.afp_comision, l.renta5, l.adelantos, l.destajo, l.defectos, l.a_cuenta, l.por_retener, l.beta, l.grati_pagada, l.cts_pagada, l.neto, l.essalud, l.sis, l.gratificacion, l.bonificacion, l.cts, l.vacaciones,
                                 l.vacaciones_gozadas, l.credito_eps, l.dias_subsidio, l.subsidio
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


# ---- D-131: perfil laboral y contratos de trabajo ----
PERFIL = """SELECT p.sectores, p.remype, p.remype_desde, p.dias_alerta, p.agraria_grande, p.correos_avisos, p.actualizado_en::text AS actualizado_en FROM pla_perfil p"""


def perfil(conn: Connection, empresa: str | None = None) -> dict | None:
    return fila(conn, PERFIL + ' WHERE p.empresa_id = coalesce(CAST(:e AS uuid), app_empresa_id())', e=empresa)


def empleador(conn: Connection) -> dict | None:
    """D-202: domicilio y representante legal de los datos generales de la empresa (núcleo), para el contrato."""
    return fila(conn, """SELECT domicilio, representante, representante_documento, representante_cargo FROM empresa_perfil WHERE empresa_id = app_empresa_id()""")


def fijar_perfil(conn: Connection, d: dict) -> None:
    valor(conn, """INSERT INTO pla_perfil (empresa_id, sectores, remype, remype_desde, dias_alerta, correos_avisos, agraria_grande)
                   VALUES (app_empresa_id(), CAST(:sectores AS text[]), :remype, CAST(:remype_desde AS date), :dias_alerta, CAST(:correos_avisos AS text[]), :agraria_grande)
                   ON CONFLICT (empresa_id) DO UPDATE SET sectores = EXCLUDED.sectores, remype = EXCLUDED.remype, remype_desde = EXCLUDED.remype_desde,
                   dias_alerta = EXCLUDED.dias_alerta, correos_avisos = EXCLUDED.correos_avisos, agraria_grande = EXCLUDED.agraria_grande, actualizado_en = clock_timestamp()
                   RETURNING empresa_id""", **d)


def prorrogas(conn: Connection, contrato_id: str, empresa: str | None = None) -> list[dict]:
    return filas(conn, """SELECT numero, desde, hasta, causa, registro_aat, creado_en::date AS creado FROM pla_prorroga WHERE contrato_id = CAST(:k AS uuid)
                          AND empresa_id = coalesce(CAST(:e AS uuid), app_empresa_id()) ORDER BY numero""", k=contrato_id, e=empresa)


def crear_prorroga(conn: Connection, contrato_id: str, desde: str, hasta: str, causa: str) -> int:
    return valor(conn, """INSERT INTO pla_prorroga (empresa_id, contrato_id, numero, desde, hasta, causa)
                          SELECT app_empresa_id(), CAST(:k AS uuid), coalesce(max(numero), 0) + 1, CAST(:d AS date), CAST(:h AS date), :c FROM pla_prorroga
                          WHERE contrato_id = CAST(:k AS uuid) RETURNING numero""", k=contrato_id, d=desde, h=hasta, c=causa)


def registrar_aat(conn: Connection, contrato_id: str, numero: int | None, fecha: str) -> bool:
    if numero is None:
        return valor(conn, 'UPDATE pla_contrato SET registro_aat = CAST(:f AS date) WHERE id = CAST(:k AS uuid) RETURNING 1', k=contrato_id, f=fecha) is not None
    return valor(conn, """UPDATE pla_prorroga SET registro_aat = CAST(:f AS date) WHERE contrato_id = CAST(:k AS uuid) AND numero = :n RETURNING 1""",
                 k=contrato_id, n=numero, f=fecha) is not None


def tramos_modales(conn: Connection, trabajador_id: str, empresa: str | None = None) -> list[tuple]:
    """Contratos y prórrogas del trabajador con su modalidad, para el tope de cinco años."""
    return [(r['modalidad'], r['desde'], r['hasta']) for r in filas(conn, """
        SELECT k.modalidad, k.ingreso AS desde, least(coalesce(k.cese, k.fin), k.fin) AS hasta FROM pla_contrato k
        WHERE k.empresa_id = coalesce(CAST(:e AS uuid), app_empresa_id()) AND k.trabajador_id = CAST(:t AS uuid) AND k.fin IS NOT NULL
        UNION ALL
        SELECT k.modalidad, p.desde, least(coalesce(k.cese, p.hasta), p.hasta) FROM pla_prorroga p
        JOIN pla_contrato k ON k.empresa_id = p.empresa_id AND k.id = p.contrato_id WHERE k.empresa_id = coalesce(CAST(:e AS uuid), app_empresa_id()) AND k.trabajador_id = CAST(:t AS uuid)""", t=trabajador_id, e=empresa)]


# ---- D-133: construcción civil ----
OBRA = """SELECT o.id::text AS id, o.codigo, o.nombre, o.ubicacion, o.valor, o.renocc, c.codigo AS centro_costo, o.inicio, o.fin,
                 (SELECT count(*)::int FROM pla_contrato k WHERE k.empresa_id = o.empresa_id AND k.obra_id = o.id AND k.cese IS NULL) AS obreros
          FROM pla_obra o JOIN centro_costo c ON c.empresa_id = o.empresa_id AND c.id = o.centro_costo_id"""


def obras(conn: Connection) -> list[dict]:
    return filas(conn, OBRA + ' ORDER BY o.codigo')


def obra(conn: Connection, i: str) -> dict | None:
    return fila(conn, OBRA + ' WHERE o.id = CAST(:i AS uuid)', i=i)


def obra_por_codigo(conn: Connection, codigo: str) -> dict | None:
    return fila(conn, OBRA + ' WHERE o.codigo = :c', c=codigo)


def crear_obra(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO pla_obra (empresa_id, codigo, nombre, ubicacion, valor, renocc, centro_costo_id, inicio, fin)
                          VALUES (app_empresa_id(), :codigo, :nombre, :ubicacion, :valor, :renocc, CAST(:centro_id AS uuid), CAST(:inicio AS date), CAST(:fin AS date))
                          RETURNING id::text""", **d)


def tabla_cc(conn: Connection) -> dict:
    return {'jornales': filas(conn, 'SELECT desde, categoria, jornal, buc, movilidad FROM pla_cc_jornal ORDER BY desde, categoria'),
            'tasas': filas(conn, """SELECT desde, cts, vacaciones, gratificacion, conafovicer, capacitacion, extra_1, extra_2, altura, asfalto, bae_equipo_mediano,
                                          bae_equipo_pesado, bae_electromecanico, bae_soldador_6g, bae_topografo, nocturno, agua, escolaridad_jornales, escolaridad_pago, escolaridad_mes,
                                    feriado_sobretasa, feriado_buc, feriado_bae
                                    FROM pla_cc_tasa ORDER BY desde""")}


def crear_tabla_cc(conn: Connection, desde: str, jornales: list[dict], tasas: dict) -> None:
    for j in jornales:
        valor(conn, """INSERT INTO pla_cc_jornal (empresa_id, desde, categoria, jornal, buc, movilidad) VALUES (app_empresa_id(), CAST(:d AS date), :categoria, :jornal,
                       :buc, :movilidad) RETURNING desde""", d=desde, **j)
    valor(conn, """INSERT INTO pla_cc_tasa (empresa_id, desde, cts, vacaciones, gratificacion, conafovicer, capacitacion, extra_1, extra_2, altura, asfalto,
                                            bae_equipo_mediano, bae_equipo_pesado, bae_electromecanico, bae_soldador_6g, bae_topografo, nocturno, agua,
                                            escolaridad_jornales, escolaridad_pago, escolaridad_mes, feriado_sobretasa, feriado_buc, feriado_bae)
                   VALUES (app_empresa_id(), CAST(:d AS date), :cts, :vacaciones, :gratificacion, :conafovicer, :capacitacion, :extra_1, :extra_2, :altura, :asfalto,
                           :bae_equipo_mediano, :bae_equipo_pesado, :bae_electromecanico, :bae_soldador_6g, :bae_topografo, :nocturno, :agua,
                           :escolaridad_jornales, :escolaridad_pago, :escolaridad_mes, :feriado_sobretasa, :feriado_buc, :feriado_bae) RETURNING desde""",
          d=desde, **tasas)


def tabla_vigente(conn: Connection, fecha: str) -> tuple[dict, dict | None]:
    j = {r['categoria']: r for r in filas(conn, """SELECT DISTINCT ON (categoria) categoria, jornal, buc, movilidad FROM pla_cc_jornal
                                                    WHERE desde <= CAST(:f AS date) ORDER BY categoria, desde DESC""", f=fecha)}
    t = fila(conn, """SELECT cts, vacaciones, gratificacion, conafovicer, capacitacion, extra_1, extra_2, altura, asfalto, bae_equipo_mediano, bae_equipo_pesado,
                             bae_electromecanico, bae_soldador_6g, bae_topografo, nocturno, agua, escolaridad_jornales, escolaridad_pago, escolaridad_mes,
                             feriado_sobretasa, feriado_buc, feriado_bae FROM pla_cc_tasa WHERE desde <= CAST(:f AS date)
                      ORDER BY desde DESC LIMIT 1""", f=fecha)
    return j, t


def obreros_de_la_semana(conn: Connection, obra_id: str, desde: str, hasta: str) -> list[dict]:
    return filas(conn, CONTRATO + """ WHERE k.obra_id = CAST(:o AS uuid) AND k.ingreso <= CAST(:h AS date) AND (k.cese IS NULL OR k.cese >= CAST(:d AS date))
                                      ORDER BY t.nombre""", o=obra_id, d=desde, h=hasta)


def dias_mes_construccion(conn: Connection, trabajador_id: str, mes: str) -> Decimal:
    """P-75 (D-240): días laborados por el obrero en las semanas del mes (las que empiezan en él), en todas sus obras."""
    return valor(conn, """SELECT coalesce(sum(x.dias), 0) FROM pla_cc_tareo x JOIN pla_contrato k ON k.empresa_id = x.empresa_id AND k.id = x.contrato_id
                          WHERE k.trabajador_id = CAST(:t AS uuid) AND to_char(x.semana, 'YYYY-MM') = :m""", t=trabajador_id, m=mes)


def tareo(conn: Connection, obra_id: str, semana: str) -> dict[str, dict]:
    return {r['contrato_id']: r for r in filas(conn, """SELECT contrato_id::text AS contrato_id, dias, horas_1, horas_2, dias_altura, dias_asfalto, feriados,
                                                               dias_nocturno, dias_agua, feriados_laborados FROM pla_cc_tareo
                                                        WHERE obra_id = CAST(:o AS uuid) AND semana = CAST(:s AS date)""", o=obra_id, s=semana)}


def guardar_tareo(conn: Connection, obra_id: str, semana: str, lineas: list[dict]) -> None:
    valor(conn, """WITH x AS (DELETE FROM pla_cc_tareo WHERE obra_id = CAST(:o AS uuid) AND semana = CAST(:s AS date) RETURNING 1) SELECT count(*) FROM x""",
          o=obra_id, s=semana)
    for x in lineas:
        valor(conn, """INSERT INTO pla_cc_tareo (empresa_id, obra_id, semana, contrato_id, dias, horas_1, horas_2, dias_altura, dias_asfalto, feriados,
                                                   dias_nocturno, dias_agua, feriados_laborados)
                       VALUES (app_empresa_id(), CAST(:o AS uuid), CAST(:s AS date), CAST(:contrato_id AS uuid), :dias, :horas_1, :horas_2, :dias_altura,
                               :dias_asfalto, :feriados, :dias_nocturno, :dias_agua, :feriados_laborados) RETURNING dias""",
              o=obra_id, s=semana, **x)


def semana_cerrada(conn: Connection, obra_id: str, semana: str) -> str | None:
    return valor(conn, 'SELECT documento_id::text FROM pla_cc_semana WHERE obra_id = CAST(:o AS uuid) AND semana = CAST(:s AS date)', o=obra_id, s=semana)


CAMPOS_CC = ('dias', 'jornal', 'basico', 'dominical', 'buc', 'horas_extra', 'movilidad', 'afecta', 'onp', 'afp', 'conafovicer', 'neto', 'essalud', 'capacitacion',
             'cts', 'vacaciones', 'gratificacion', 'bonificacion', 'renta5', 'altura', 'bae', 'feriados', 'asfalto',
             'nocturno', 'agua', 'escolaridad', 'feriado_laborado')


def crear_semana(conn: Connection, obra_id: str, semana: str, fecha: str, lineas: list[dict]) -> str:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'PCC' RETURNING id::text""", f=fecha)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'PCC')", d=doc)
    valor(conn, """INSERT INTO pla_cc_semana (empresa_id, documento_id, obra_id, semana) VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:o AS uuid), CAST(:s AS date))
                   RETURNING semana""", d=doc, o=obra_id, s=semana)
    for x in lineas:
        valor(conn, f"""INSERT INTO pla_cc_linea (empresa_id, semana_id, contrato_id, categoria, {', '.join(CAMPOS_CC)})
                        VALUES (app_empresa_id(), CAST(:doc AS uuid), CAST(:contrato_id AS uuid), :categoria, {', '.join(':' + c for c in CAMPOS_CC)})
                        RETURNING neto""", doc=doc, contrato_id=x['contrato_id'], categoria=x['categoria'], **{c: x[c] for c in CAMPOS_CC})
    return doc


SEMANA = """SELECT s.documento_id::text AS id, d.serie || '-' || d.numero AS registro, o.codigo AS obra, s.semana, (s.semana + 6) AS hasta"""


def semanas(conn: Connection) -> list[dict]:
    return filas(conn, SEMANA + """, count(l.*)::int AS obreros, coalesce(sum(l.afecta), 0)::numeric(14,2) AS remuneraciones, coalesce(sum(l.neto), 0)::numeric(14,2) AS neto
                                   FROM pla_cc_semana s JOIN documento d ON d.empresa_id = s.empresa_id AND d.id = s.documento_id
                                   JOIN pla_obra o ON o.empresa_id = s.empresa_id AND o.id = s.obra_id
                                   LEFT JOIN pla_cc_linea l ON l.empresa_id = s.empresa_id AND l.semana_id = s.documento_id
                                   GROUP BY s.documento_id, d.serie, d.numero, o.codigo, s.semana ORDER BY s.semana DESC, o.codigo""")


def semana(conn: Connection, i: str) -> dict | None:
    return fila(conn, SEMANA + """ FROM pla_cc_semana s JOIN documento d ON d.empresa_id = s.empresa_id AND d.id = s.documento_id
                                  JOIN pla_obra o ON o.empresa_id = s.empresa_id AND o.id = s.obra_id WHERE s.documento_id = CAST(:i AS uuid)""", i=i)


def lineas_semana(conn: Connection, i: str) -> list[dict]:
    return filas(conn, f"""SELECT l.contrato_id::text AS contrato_id, t.numero_documento, t.nombre, l.categoria, k.pension, k.afp AS afp_nombre, {', '.join('l.' + c for c in CAMPOS_CC)}
                           FROM pla_cc_linea l JOIN pla_contrato k ON k.empresa_id = l.empresa_id AND k.id = l.contrato_id
                           JOIN tercero t ON t.empresa_id = k.empresa_id AND t.id = k.trabajador_id
                           WHERE l.semana_id = CAST(:i AS uuid) ORDER BY t.nombre""", i=i)


# ---- D-136: gratificaciones y CTS semestrales ----
def contratos_al(conn: Connection, desde: str, hasta: str) -> list[dict]:
    """Contratos vigentes al cierre del semestre (quien cesó antes va en su liquidación)."""
    return filas(conn, CONTRATO + """ WHERE k.ingreso <= CAST(:h AS date) AND (k.cese IS NULL OR k.cese > CAST(:h AS date)) ORDER BY t.nombre""", h=hasta)


def acumulado_semestre(conn: Connection, contrato_id: str, periodos: list[str]) -> dict:
    return fila(conn, """SELECT coalesce(sum(l.destajo), 0) AS destajo, count(*) FILTER (WHERE l.destajo > 0)::int AS meses_destajo,
                                coalesce(sum(l.horas_extra), 0) AS horas_extra, count(*) FILTER (WHERE l.horas_extra > 0)::int AS meses_extra,
                                coalesce(sum(l.gratificacion + l.bonificacion), 0) AS gratificacion, coalesce(sum(l.cts), 0) AS cts
                         FROM pla_planilla_linea l JOIN pla_planilla p ON p.empresa_id = l.empresa_id AND p.documento_id = l.planilla_id
                         WHERE l.contrato_id = CAST(:k AS uuid) AND p.periodo = ANY(CAST(:p AS text[]))""", k=contrato_id, p=periodos)


def gratificacion_pagada(conn: Connection, contrato_id: str, periodo: str):
    return valor(conn, """SELECT l.importe FROM pla_beneficio_linea l JOIN pla_beneficio b ON b.empresa_id = l.empresa_id AND b.documento_id = l.documento_id
                          WHERE b.tipo = 'gratificacion' AND b.periodo = :p AND l.contrato_id = CAST(:k AS uuid)""", p=periodo, k=contrato_id)


def beneficio_cerrado(conn: Connection, tipo: str, periodo: str) -> str | None:
    return valor(conn, 'SELECT documento_id::text FROM pla_beneficio WHERE tipo = :t AND periodo = :p', t=tipo, p=periodo)


def crear_beneficio(conn: Connection, tipo: str, periodo: str, fecha: str, lineas: list[dict]) -> tuple[str, str]:
    codigo = 'PGR' if tipo == 'gratificacion' else 'DCT'
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = :c RETURNING id::text""", f=fecha, c=codigo)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', :c)", d=doc, c=codigo)
    valor(conn, 'INSERT INTO pla_beneficio (empresa_id, documento_id, tipo, periodo) VALUES (app_empresa_id(), CAST(:d AS uuid), :t, :p) RETURNING periodo',
          d=doc, t=tipo, p=periodo)
    for x in lineas:
        valor(conn, """INSERT INTO pla_beneficio_linea (empresa_id, documento_id, contrato_id, meses, dias, computable, variables, importe, bonificacion, provisionado)
                       VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:contrato_id AS uuid), :meses, :dias, :computable, :variables, :importe, :bonificacion,
                               :provisionado) RETURNING importe""", d=doc,
              **{k: x[k] for k in ('contrato_id', 'meses', 'dias', 'computable', 'variables', 'importe', 'bonificacion', 'provisionado')})
    return doc, valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=doc)


def beneficios(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT b.documento_id::text AS id, d.serie || '-' || d.numero AS registro, b.tipo, b.periodo, count(l.*)::int AS trabajadores,
                                 coalesce(sum(l.importe + l.bonificacion), 0)::numeric(14,2) AS total
                          FROM pla_beneficio b JOIN documento d ON d.empresa_id = b.empresa_id AND d.id = b.documento_id
                          LEFT JOIN pla_beneficio_linea l ON l.empresa_id = b.empresa_id AND l.documento_id = b.documento_id
                          GROUP BY b.documento_id, d.serie, d.numero, b.tipo, b.periodo ORDER BY b.periodo DESC, b.tipo""")


# ---- D-137: liquidación de beneficios sociales ----
def provisiones_trabajador(conn: Connection, contrato_id: str) -> dict:
    """Lo que queda de cada provisión del contrato: lo provisionado en las planillas menos lo aplicado en los cierres de gratificación y CTS
    (cada cierre ajusta la provisión de su semestre al importe real); de vacaciones, menos la remuneración vacacional ya gozada (D-140)."""
    return fila(conn, """SELECT coalesce((SELECT sum(l.gratificacion + l.bonificacion) FROM pla_planilla_linea l WHERE l.contrato_id = CAST(:k AS uuid)), 0)
                                  - coalesce((SELECT sum(b.provisionado) FROM pla_beneficio_linea b JOIN pla_beneficio p ON p.empresa_id = b.empresa_id
                                              AND p.documento_id = b.documento_id WHERE p.tipo = 'gratificacion' AND b.contrato_id = CAST(:k AS uuid)), 0) AS gratificacion,
                                coalesce((SELECT sum(l.cts) FROM pla_planilla_linea l WHERE l.contrato_id = CAST(:k AS uuid)), 0)
                                  - coalesce((SELECT sum(b.provisionado) FROM pla_beneficio_linea b JOIN pla_beneficio p ON p.empresa_id = b.empresa_id
                                              AND p.documento_id = b.documento_id WHERE p.tipo = 'cts' AND b.contrato_id = CAST(:k AS uuid)), 0) AS cts,
                                coalesce((SELECT sum(l.vacaciones - l.vacaciones_gozadas) FROM pla_planilla_linea l WHERE l.contrato_id = CAST(:k AS uuid)), 0)
                                  AS vacaciones""", k=contrato_id)


def cts_depositada(conn: Connection, contrato_id: str, periodo: str) -> bool:
    return valor(conn, """SELECT count(*) FROM pla_beneficio_linea l JOIN pla_beneficio b ON b.empresa_id = l.empresa_id AND b.documento_id = l.documento_id
                          WHERE b.tipo = 'cts' AND b.periodo = :p AND l.contrato_id = CAST(:k AS uuid)""", p=periodo, k=contrato_id) > 0


def liquidacion_de(conn: Connection, contrato_id: str) -> str | None:
    return valor(conn, 'SELECT documento_id::text FROM pla_liquidacion WHERE contrato_id = CAST(:k AS uuid)', k=contrato_id)


def crear_liquidacion(conn: Connection, fecha: str, x: dict) -> tuple[str, str]:
    doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda)
                         SELECT app_empresa_id(), id, CAST(:f AS date), 'PEN' FROM tipo_documento WHERE codigo = 'LBS' RETURNING id::text""", f=fecha)
    valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'LBS')", d=doc)
    campos = ('contrato_id', 'cese', 'computable', 'cts_meses', 'cts_dias', 'cts', 'grati_meses', 'gratificacion', 'bonificacion', 'vac_meses', 'vac_dias',
              'vacaciones_truncas', 'vac_pendientes_dias', 'vacaciones_pendientes', 'grati_provisionado', 'cts_provisionado', 'vac_provisionado', 'total',
              'vac_vencidas_dias', 'indemnizacion_vacacional', 'despido', 'indemnizacion_despido', 'onp', 'afp', 'renta5', 'essalud', 'neto')
    valor(conn, """INSERT INTO pla_liquidacion (empresa_id, documento_id, contrato_id, cese, computable, cts_meses, cts_dias, cts, grati_meses, gratificacion,
                                                bonificacion, vac_meses, vac_dias, vacaciones_truncas, vac_pendientes_dias, vacaciones_pendientes,
                                                grati_provisionado, cts_provisionado, vac_provisionado, total, vac_vencidas_dias, indemnizacion_vacacional,
                                                despido, indemnizacion_despido, onp, afp, renta5, essalud, neto)
                   VALUES (app_empresa_id(), CAST(:d AS uuid), CAST(:contrato_id AS uuid), CAST(:cese AS date), :computable, :cts_meses, :cts_dias, :cts,
                           :grati_meses, :gratificacion, :bonificacion, :vac_meses, :vac_dias, :vacaciones_truncas, :vac_pendientes_dias,
                           :vacaciones_pendientes, :grati_provisionado, :cts_provisionado, :vac_provisionado, :total, :vac_vencidas_dias,
                           :indemnizacion_vacacional, :despido, :indemnizacion_despido, :onp, :afp, :renta5, :essalud, :neto) RETURNING total""",
          d=doc, **{c: x[c] for c in campos})
    return doc, valor(conn, "SELECT serie || '-' || numero FROM documento WHERE id = CAST(:d AS uuid)", d=doc)


def liquidaciones(conn: Connection) -> list[dict]:
    return filas(conn, """SELECT q.documento_id::text AS id, d.serie || '-' || d.numero AS registro, q.contrato_id::text AS contrato_id, t.nombre, q.cese,
                                 q.cts, q.gratificacion + q.bonificacion AS gratificacion, q.vacaciones_truncas + q.vacaciones_pendientes AS vacaciones,
                                 q.indemnizacion_vacacional + q.indemnizacion_despido AS indemnizaciones, q.onp + q.afp + q.renta5 AS retenciones, q.total, q.neto
                          FROM pla_liquidacion q JOIN documento d ON d.empresa_id = q.empresa_id AND d.id = q.documento_id
                          JOIN pla_contrato k ON k.empresa_id = q.empresa_id AND k.id = q.contrato_id
                          JOIN tercero t ON t.empresa_id = k.empresa_id AND t.id = k.trabajador_id ORDER BY q.cese DESC, t.nombre""")


def gratificaciones_del_anio(conn: Connection, contrato_id: str, anio: str):
    """Gratificaciones con su bonificación cerradas en el año: renta de 5.ª ya percibida (D-139)."""
    return valor(conn, """SELECT coalesce(sum(l.importe + l.bonificacion), 0) FROM pla_beneficio_linea l JOIN pla_beneficio b ON b.empresa_id = l.empresa_id
                          AND b.documento_id = l.documento_id WHERE b.tipo = 'gratificacion' AND b.periodo LIKE :a AND l.contrato_id = CAST(:k AS uuid)""",
                 a=anio + '-%', k=contrato_id)


def quinta_construccion(conn: Connection, trabajador_id: str, hasta: str) -> dict:
    """Renta de 5.ª del obrero para el mes en que se paga la semana (D-141): lo afecto y lo retenido del año en sus planillas semanales y
    mensuales de los meses anteriores, y lo afecto y retenido en las semanas ya cerradas del mismo mes."""
    anio, mes = hasta[:4], hasta[:7]
    cc = fila(conn, """SELECT coalesce(sum(l.afecta + l.escolaridad) FILTER (WHERE to_char(s.semana + 6, 'YYYY-MM') < :m), 0) AS anterior,
                              coalesce(sum(l.renta5) FILTER (WHERE to_char(s.semana + 6, 'YYYY-MM') < :m), 0) AS retenido,
                              coalesce(sum(l.afecta + l.escolaridad) FILTER (WHERE to_char(s.semana + 6, 'YYYY-MM') = :m), 0) AS en_el_mes,
                              coalesce(sum(l.renta5) FILTER (WHERE to_char(s.semana + 6, 'YYYY-MM') = :m), 0) AS retenido_mes
                       FROM pla_cc_linea l JOIN pla_cc_semana s ON s.empresa_id = l.empresa_id AND s.documento_id = l.semana_id
                       JOIN pla_contrato k ON k.empresa_id = l.empresa_id AND k.id = l.contrato_id
                       WHERE k.trabajador_id = CAST(:t AS uuid) AND to_char(s.semana + 6, 'YYYY') = :a""", t=trabajador_id, a=anio, m=mes)
    mensual = acumulado_anual(conn, anio, mes).get(trabajador_id, {'afecta': 0, 'renta5': 0})
    return {'mes': int(hasta[5:7]), 'anterior': cc['anterior'] + mensual['afecta'], 'retenido': cc['retenido'] + mensual['renta5'],
            'en_el_mes': cc['en_el_mes'], 'retenido_mes': cc['retenido_mes']}


# ---- D-174: PLAME ----
def beneficio_lineas(conn: Connection, tipo: str, periodo: str) -> list[dict]:
    """Gratificación o CTS pagadas en el mes, por trabajador."""
    return filas(conn, """SELECT t.tipo_documento, t.numero_documento, t.nombre, l.importe, l.bonificacion
                          FROM pla_beneficio b JOIN pla_beneficio_linea l ON l.empresa_id = b.empresa_id AND l.documento_id = b.documento_id
                          JOIN pla_contrato k ON k.empresa_id = l.empresa_id AND k.id = l.contrato_id JOIN tercero t ON t.empresa_id = k.empresa_id AND t.id = k.trabajador_id
                          WHERE b.tipo = :t AND b.periodo = :p ORDER BY t.numero_documento""", t=tipo, p=periodo)


# ---- D-175: T-Registro ----
FICHA = ('apellido_paterno', 'apellido_materno', 'nombres', 'nacimiento', 'sexo', 'nacionalidad', 'pais_emisor', 'celular', 'correo', 'via_tipo', 'via_nombre',
         'via_numero', 'departamento', 'interior', 'manzana', 'lote', 'kilometro', 'block', 'etapa', 'zona_tipo', 'zona_nombre', 'referencia', 'ubigeo',
         'situacion_educativa', 'ocupacion', 'discapacidad', 'sindicalizado', 'jornada_atipica', 'jornada_maxima', 'nocturno', 'categoria_ocupacional',
         'situacion_especial', 'tipo_pago', 'sctr_salud', 'sctr_pension', 'eps')


def contrato_vigente(conn: Connection, trabajador_id: str) -> dict | None:
    """D-199: contrato sin cese del trabajador, con lo que pide la remuneración mínima del trabajo nocturno."""
    return fila(conn, """SELECT regimen, pago, remuneracion, horas_semana FROM pla_contrato
                         WHERE trabajador_id = CAST(:t AS uuid) AND cese IS NULL""", t=trabajador_id)


def trabajador_de_planilla(conn: Connection, i: str) -> dict | None:
    return fila(conn, """SELECT id::text AS id, tipo_documento, numero_documento, nombre FROM tercero WHERE id = CAST(:i AS uuid) AND es_trabajador""", i=i)


def ficha(conn: Connection, i: str) -> dict | None:
    return fila(conn, f"SELECT {', '.join(FICHA)} FROM pla_ficha WHERE trabajador_id = CAST(:i AS uuid)", i=i)


def guardar_ficha(conn: Connection, i: str, d: dict) -> None:
    valor(conn, f"""INSERT INTO pla_ficha (empresa_id, trabajador_id, {', '.join(FICHA)})
                    VALUES (app_empresa_id(), CAST(:i AS uuid), {', '.join(':' + c for c in FICHA)})
                    ON CONFLICT (empresa_id, trabajador_id) DO UPDATE SET {', '.join(f'{c} = EXCLUDED.{c}' for c in FICHA)}, registrado = clock_timestamp()
                    RETURNING trabajador_id""", i=i, **{c: d[c] for c in FICHA})


def contratos_tregistro(conn: Connection, desde: str | None) -> list[dict]:
    """Contratos con alta o baja desde la fecha (todos sin fecha), con la ficha de su trabajador."""
    return filas(conn, CONTRATO.replace('SELECT ', "SELECT k.motivo_cese, k.horas_semana < 24 AS parcial, ", 1)
                 + """ WHERE CAST(:d AS date) IS NULL OR k.ingreso >= CAST(:d AS date) OR k.cese >= CAST(:d AS date) ORDER BY t.numero_documento, k.ingreso""", d=desde)


def lineas_cc_mes(conn: Connection, periodo: str) -> list[dict]:
    """D-174: líneas de las planillas semanales de construcción civil pagadas en el mes, con su tareo."""
    return filas(conn, f"""SELECT l.contrato_id::text AS contrato_id, t.tipo_documento, t.numero_documento, t.nombre, k.pension, k.afp AS afp_nombre, k.comision,
                                  s.semana, d.fecha_operativa AS pagada, coalesce(r.horas_1, 0) AS horas_1, coalesce(r.horas_2, 0) AS horas_2,
                                  {', '.join('l.' + c for c in CAMPOS_CC)}
                           FROM pla_cc_semana s JOIN documento d ON d.empresa_id = s.empresa_id AND d.id = s.documento_id
                           JOIN pla_cc_linea l ON l.empresa_id = s.empresa_id AND l.semana_id = s.documento_id
                           JOIN pla_contrato k ON k.empresa_id = l.empresa_id AND k.id = l.contrato_id
                           JOIN tercero t ON t.empresa_id = k.empresa_id AND t.id = k.trabajador_id
                           LEFT JOIN pla_cc_tareo r ON r.empresa_id = s.empresa_id AND r.obra_id = s.obra_id AND r.semana = s.semana AND r.contrato_id = l.contrato_id
                           WHERE to_char(d.fecha_operativa, 'YYYY-MM') = :p ORDER BY t.numero_documento, s.semana""", p=periodo)
