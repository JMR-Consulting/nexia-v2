"""Estudio contable (D-216): SQL de la cartera de clientes, declaraciones y tareas. Lee del núcleo: tercero, usuario y cronograma tributario."""
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.db import fila, filas, valor


def exigir_permiso(conn: Connection, permiso: str) -> None:
    valor(conn, 'SELECT _exigir_permiso(:p)', p=permiso)


def cronograma(conn: Connection, anio: int, anexo: str) -> list[dict]:
    return filas(conn, """SELECT periodo, grupo, vence::text AS vence FROM cronograma_tributario WHERE left(periodo, 4) = :a AND anexo = :x
                          ORDER BY periodo, array_position(ARRAY['0','1','2-3','4-5','6-7','8-9','buc'], grupo)""", a=str(anio), x=anexo)


def vencimientos(conn: Connection, periodos: list[str]) -> dict:
    return {(x['anexo'], x['periodo'], x['grupo']): x['vence'] for x in filas(conn, """SELECT anexo, periodo, grupo, vence FROM cronograma_tributario
                                                                                      WHERE periodo = ANY(CAST(:p AS text[]))""", p=periodos)}


# empresa explícita además de RLS: la tarea de avisos (D-256) recorre los estudios con el usuario dueño, sin sesión, como la de contratos
EMPRESA = 'empresa_id = coalesce(CAST(:e AS uuid), app_empresa_id())'


def prorrogas(conn: Connection, periodos: list[str], empresa: str | None = None) -> dict:
    return {(x['tercero_id'], x['obligacion'], x['periodo']): x for x in filas(conn, f"""
        SELECT tercero_id::text AS tercero_id, obligacion, periodo, vence, base_legal FROM est_prorroga WHERE periodo = ANY(CAST(:p AS text[])) AND {EMPRESA}""",
        p=periodos, e=empresa)}


def prorrogar(conn: Connection, tercero_id: str, obligacion: str, periodo: str, vence: str, base_legal: str) -> None:
    valor(conn, """INSERT INTO est_prorroga (empresa_id, tercero_id, obligacion, periodo, vence, base_legal, registrado_por)
                   VALUES (app_empresa_id(), CAST(:t AS uuid), :o, :p, CAST(:v AS date), :b, app_usuario_id())
                   ON CONFLICT (empresa_id, tercero_id, obligacion, periodo) DO UPDATE SET vence = EXCLUDED.vence, base_legal = EXCLUDED.base_legal,
                     registrado_por = EXCLUDED.registrado_por RETURNING 1""", t=tercero_id, o=obligacion, p=periodo, v=vence, b=base_legal)


def usuario(conn: Connection, correo: str) -> dict | None:
    """Usuario del estudio: con un rol en la empresa de la sesión."""
    return fila(conn, """SELECT u.id::text AS id, u.nombre FROM usuario u WHERE lower(u.correo) = lower(:c)
                         AND EXISTS (SELECT 1 FROM usuario_empresa_rol x WHERE x.empresa_id = app_empresa_id() AND x.usuario_id = u.id)""", c=correo)


def tercero(conn: Connection, ruc: str) -> dict | None:
    return fila(conn, "SELECT id::text AS id, nombre FROM tercero WHERE tipo_documento = '6' AND numero_documento = :r", r=ruc)


def crear_tercero(conn: Connection, ruc: str, nombre: str) -> str:
    return valor(conn, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente)
                          VALUES (app_empresa_id(), '6', :r, :n, true) RETURNING id::text""", r=ruc, n=nombre)


CLIENTE = """SELECT c.tercero_id::text AS id, t.numero_documento AS ruc, t.nombre, c.regimen, c.buen_contribuyente, c.obligaciones,
                    u.correo AS responsable, u.nombre AS responsable_nombre, c.honorario, c.activo
             FROM est_cliente c JOIN tercero t ON t.empresa_id = c.empresa_id AND t.id = c.tercero_id
             LEFT JOIN usuario u ON u.id = c.responsable_id"""


def clientes(conn: Connection, activos: bool | None, empresa: str | None = None) -> list[dict]:
    return filas(conn, CLIENTE + ' WHERE (CAST(:a AS boolean) IS NULL OR c.activo = :a) AND c.' + EMPRESA + ' ORDER BY t.nombre, t.numero_documento', a=activos, e=empresa)


def cliente(conn: Connection, tercero_id: str) -> dict | None:
    return fila(conn, CLIENTE + ' WHERE c.tercero_id = CAST(:t AS uuid)', t=tercero_id)


def guardar_cliente(conn: Connection, tercero_id: str, d: dict, nuevo: bool) -> None:
    if nuevo:
        valor(conn, """INSERT INTO est_cliente (empresa_id, tercero_id, regimen, buen_contribuyente, obligaciones, responsable_id, honorario)
                       VALUES (app_empresa_id(), CAST(:t AS uuid), :regimen, :buen_contribuyente, CAST(:obligaciones AS text[]), CAST(:responsable_id AS uuid),
                               :honorario) RETURNING 1""", t=tercero_id, **d)
    else:
        valor(conn, """UPDATE est_cliente SET regimen = :regimen, buen_contribuyente = :buen_contribuyente, obligaciones = CAST(:obligaciones AS text[]),
                       responsable_id = CAST(:responsable_id AS uuid), honorario = :honorario, activo = :activo
                       WHERE tercero_id = CAST(:t AS uuid) RETURNING 1""", t=tercero_id, **d)


def declaraciones(conn: Connection, periodos: list[str], empresa: str | None = None) -> dict:
    return {(x['tercero_id'], x['obligacion'], x['periodo']): x for x in filas(conn, f"""
        SELECT tercero_id::text AS tercero_id, obligacion, periodo, presentada, numero_orden, pagado FROM est_declaracion
        WHERE periodo = ANY(CAST(:p AS text[])) AND {EMPRESA}""", p=periodos, e=empresa)}


def declarada(conn: Connection, tercero_id: str, obligacion: str, periodo: str) -> dict | None:
    return fila(conn, """SELECT presentada::text AS presentada, numero_orden FROM est_declaracion
                         WHERE tercero_id = CAST(:t AS uuid) AND obligacion = :o AND periodo = :p""", t=tercero_id, o=obligacion, p=periodo)


def registrar_declaracion(conn: Connection, tercero_id: str, d: dict) -> None:
    valor(conn, """INSERT INTO est_declaracion (empresa_id, tercero_id, obligacion, periodo, presentada, numero_orden, pagado, registrado_por)
                   VALUES (app_empresa_id(), CAST(:t AS uuid), :obligacion, :periodo, CAST(:presentada AS date), :numero_orden, :pagado, app_usuario_id())
                   RETURNING 1""", t=tercero_id, **d)


TAREA = """SELECT x.id::text AS id, x.titulo, x.detalle, x.tercero_id::text AS cliente_id, t.nombre AS cliente, u.correo AS responsable,
                  u.nombre AS responsable_nombre, x.vence::text AS vence, x.estado, x.hecha_en::text AS hecha_en
           FROM est_tarea x JOIN usuario u ON u.id = x.responsable_id
           LEFT JOIN tercero t ON t.empresa_id = x.empresa_id AND t.id = x.tercero_id"""


def tareas(conn: Connection, estado: str | None, responsable: str | None, desde: str | None, hasta: str | None) -> list[dict]:
    return filas(conn, TAREA + """ WHERE (CAST(:e AS text) IS NULL OR x.estado = :e) AND (CAST(:r AS text) IS NULL OR lower(u.correo) = lower(:r))
                                   AND (CAST(:d AS date) IS NULL OR x.vence >= CAST(:d AS date)) AND (CAST(:h AS date) IS NULL OR x.vence <= CAST(:h AS date))
                                   ORDER BY x.vence, x.titulo, x.id""", e=estado, r=responsable, d=desde, h=hasta)


def tarea(conn: Connection, tarea_id: str) -> dict | None:
    return fila(conn, TAREA + ' WHERE x.id = CAST(:i AS uuid)', i=tarea_id)


def crear_tarea(conn: Connection, d: dict) -> str:
    return valor(conn, """INSERT INTO est_tarea (empresa_id, tercero_id, titulo, detalle, responsable_id, vence, creada_por)
                          VALUES (app_empresa_id(), CAST(:cliente_id AS uuid), :titulo, :detalle, CAST(:responsable_id AS uuid), CAST(:vence AS date), app_usuario_id())
                          RETURNING id::text""", **d)


def completar_tarea(conn: Connection, tarea_id: str, fecha: str) -> None:
    valor(conn, "UPDATE est_tarea SET estado = 'hecha', hecha_en = CAST(:f AS date) WHERE id = CAST(:i AS uuid) RETURNING 1", i=tarea_id, f=fecha)


# ---- clave SOL de los clientes (D-217): cifrada con la llave del servidor; la aplicación solo ve el estado ----
def claves_sol(conn: Connection) -> dict:
    return {x['tercero_id']: x for x in filas(conn, """SELECT tercero_id::text AS tercero_id, usuario_sol, actualizado_en FROM est_clave_sol_estado()""")}


def guardar_clave_sol(conn: Connection, tercero_id: str, usuario: str, clave: str, llave: str) -> None:
    valor(conn, 'SELECT est_clave_sol_guardar(CAST(:t AS uuid), :u, :c, :k)', t=tercero_id, u=usuario, c=clave, k=llave)


# ---- cobranza de honorarios (D-218) ----
def cobranzas(conn: Connection, al: str) -> list[dict]:
    """Por cliente y moneda: facturado, notas de crédito, cobrado, por cobrar, vencido al corte (neto de sus notas) y detracción pendiente."""
    return filas(conn, """
        WITH f AS (SELECT h.*, coalesce((SELECT sum(n.importe) FROM est_honorario n WHERE n.empresa_id = h.empresa_id AND n.referencia_id = h.documento_id), 0) AS notas
                   FROM est_honorario h WHERE h.importe > 0)
        SELECT c.tercero_id::text AS cliente_id, t.nombre AS cliente, t.numero_documento AS ruc, h.moneda,
               count(*) FILTER (WHERE h.importe > 0) AS comprobantes,
               coalesce(sum(h.importe) FILTER (WHERE h.importe > 0), 0)::numeric(14,2) AS facturado,
               coalesce(-sum(h.importe) FILTER (WHERE h.importe < 0), 0)::numeric(14,2) AS notas_credito,
               sum(h.cobrado)::numeric(14,2) AS cobrado,
               (sum(h.importe) - sum(h.cobrado))::numeric(14,2) AS por_cobrar,
               coalesce((SELECT sum(greatest(f.importe + f.notas - f.cobrado, 0)) FROM f WHERE f.tercero_id = c.tercero_id AND f.moneda = h.moneda
                         AND f.vencimiento < CAST(:al AS date)), 0)::numeric(14,2) AS vencido,
               sum(h.detraccion - h.detraccion_cobrada)::numeric(14,2) AS detraccion_pendiente
        FROM est_honorario h JOIN est_cliente c ON c.empresa_id = h.empresa_id AND c.tercero_id = h.tercero_id
        JOIN tercero t ON t.empresa_id = c.empresa_id AND t.id = c.tercero_id
        GROUP BY c.tercero_id, t.nombre, t.numero_documento, h.moneda ORDER BY t.nombre, h.moneda""", al=al)


# ---- D-256: avisos por correo y WhatsApp ----
def aviso_config(conn: Connection, empresa: str | None = None) -> dict:
    c = fila(conn, f'SELECT por_correo, por_whatsapp, correos_generales FROM est_aviso_config WHERE {EMPRESA}', e=empresa)
    return c or {'por_correo': True, 'por_whatsapp': False, 'correos_generales': []}


def telefonos(conn: Connection, empresa: str | None = None) -> list[dict]:
    return filas(conn, f"""SELECT u.correo, u.nombre, x.telefono FROM est_aviso_telefono x JOIN usuario u ON u.id = x.usuario_id
                           WHERE x.{EMPRESA} ORDER BY u.correo""", e=empresa)


def guardar_aviso_config(conn: Connection, d: dict, lista: list[dict]) -> None:
    valor(conn, """INSERT INTO est_aviso_config (empresa_id, por_correo, por_whatsapp, correos_generales)
                   VALUES (app_empresa_id(), :por_correo, :por_whatsapp, CAST(:correos_generales AS text[]))
                   ON CONFLICT (empresa_id) DO UPDATE SET por_correo = EXCLUDED.por_correo, por_whatsapp = EXCLUDED.por_whatsapp,
                                                          correos_generales = EXCLUDED.correos_generales RETURNING 1""", **d)
    conn.execute(text('DELETE FROM est_aviso_telefono'))
    for x in lista:
        valor(conn, """INSERT INTO est_aviso_telefono (empresa_id, usuario_id, telefono) VALUES (app_empresa_id(), CAST(:u AS uuid), :t) RETURNING 1""",
              u=x['usuario_id'], t=x['telefono'])


def enviados(conn: Connection, empresa: str | None = None) -> set[tuple]:
    return {(x['tercero_id'], x['obligacion'], x['periodo'], x['tipo'], x['canal'], x['destinatario']) for x in filas(conn, f"""
        SELECT tercero_id::text AS tercero_id, obligacion, periodo, tipo, canal, destinatario FROM est_aviso_enviado WHERE {EMPRESA}""", e=empresa)}


def registrar_envio(conn: Connection, empresa: str, a: dict, canal: str, destinatario: str) -> bool:
    return bool(valor(conn, """INSERT INTO est_aviso_enviado (empresa_id, tercero_id, obligacion, periodo, tipo, canal, destinatario)
                               VALUES (CAST(:e AS uuid), CAST(:t AS uuid), :o, :p, :tipo, :c, :d) ON CONFLICT DO NOTHING RETURNING 1""",
                      e=empresa, t=a['cliente_id'], o=a['obligacion'], p=a['periodo'], tipo=a['tipo'], c=canal, d=destinatario))
