"""v0.10: copia de pruebas_ddl_v09.py sobre DDL_FASE2_v0.10.sql (v0.9 + migración 0002); agrega T123–T128 del motor de
plantillas (observación 382) en pruebas_motor_v10.py. Las suites anteriores se reutilizan sin cambios.

Pruebas del DDL v0.9 en PostgreSQL 16.

v0.9: DDL v0.9 (observaciones 385 y 386). Regresión T01–T120 sobre copias _v09 (fuentes registradas por el módulo) y T121–T122 (pruebas_r4_fuente_v09.py).

T01–T56: regresión de v0.4 adaptada a sesiones con token y aprobaciones (277). T57 en adelante: observaciones R3.
Crea una base aislada `nx05_pruebas`, ejecuta DDL_FASE2_v0.5.sql, siembra dos empresas y corre las
pruebas como el rol de aplicación `nexia_app` (sin BYPASSRLS). Cada prueba indica la observación
o invariante que verifica. Escribe los resultados en resultados_v09.json.

Uso: python pruebas_ddl_v09.py   (requiere psycopg2 y acceso local a PostgreSQL como postgres)
"""
import json
import os
import subprocess
import sys
import threading
import time
import uuid

import fuentes_v09

import psycopg2
from psycopg2.extras import Json

AQUI = os.path.dirname(os.path.abspath(__file__))
DDL = os.path.join(AQUI, '..', 'DDL_FASE2_v0.10.sql')
BD = 'nx10_pruebas'
TOKENS = {}
CLAVE = 'clave-de-prueba-{}'
RESULTADOS = []

# Identificadores fijos de la siembra
EA, EB = uuid.UUID(int=0xA1), uuid.UUID(int=0xB1)
U1, U2, U3, UB = (uuid.UUID(int=0x101), uuid.UUID(int=0x102), uuid.UUID(int=0x103), uuid.UUID(int=0x201))


def psql(*args):
    return subprocess.run(['sudo', '-u', 'postgres', 'psql', '-q', '-v', 'ON_ERROR_STOP=1', *args], capture_output=True, text=True)


def crear_base():
    psql('-c', f'DROP DATABASE IF EXISTS {BD}')
    psql('-c', f'CREATE DATABASE {BD}')
    r = psql('-d', BD, '-f', DDL)
    if r.returncode != 0:
        print(r.stderr)
        sys.exit('El DDL no corrió')
    # Solo el arnés de pruebas habilita el ingreso del rol de aplicación; el DDL no trae contraseñas
    psql('-d', BD, '-c', "ALTER ROLE nexia_app LOGIN PASSWORD 'solo_pruebas'")
    return r


def conn_admin():
    return psycopg2.connect(dbname=BD, user='postgres', password=os.environ.get('PG_ADMIN_PASS', 'pg_pruebas'), host='127.0.0.1')


class CursorConContexto(psycopg2.extensions.cursor):
    """Al empezar cada transacción repone el contexto con el token de sesión (el contexto vive una transacción)."""
    def execute(self, sql, args=None):
        k = self.connection
        if (getattr(k, 'nx_ctx', None) and k.get_transaction_status() == psycopg2.extensions.TRANSACTION_STATUS_IDLE
                and 'set_contexto' not in sql and 'sesion_abrir' not in sql):
            super().execute("SELECT set_contexto(%s)", (k.nx_ctx,))
        return super().execute(sql, args)


class ConexionApp(psycopg2.extensions.connection):
    nx_ctx = None


def conn_app():
    return psycopg2.connect(dbname=BD, user='nexia_app', password='solo_pruebas', host='127.0.0.1',
                            connection_factory=ConexionApp, cursor_factory=CursorConContexto)


def u(x):
    return str(x)


def sembrar():
    a = conn_admin()
    a.autocommit = False
    cur = a.cursor()
    cur.execute("SELECT set_config('app.origen','migracion',true)")
    for e, ruc in ((EA, '20100000001'), (EB, '20100000002')):
        cur.execute("INSERT INTO empresa (id, ruc, razon_social) VALUES (%s,%s,%s)", (u(e), ruc, f'Empresa {ruc}'))
    for us, correo in ((U1, 'u1@a.pe'), (U2, 'u2@a.pe'), (U3, 'u3@a.pe'), (UB, 'ub@b.pe')):
        cur.execute("INSERT INTO usuario (id, correo, nombre, clave_hash) VALUES (%s,%s,%s,crypt(%s, gen_salt('bf', 4)))", (u(us), correo, correo, CLAVE.format(correo)))
    # Roles: operador (casi todo), autorizador, consulta (nada)
    for e in (EA, EB):
        for rol in ('operador', 'autorizador', 'consulta'):
            cur.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,%s)", (u(e), rol))
    def rol_id(e, r):
        cur.execute("SELECT id FROM rol WHERE empresa_id=%s AND codigo=%s", (u(e), r)); return cur.fetchone()[0]
    for e in (EA, EB):
        for p in ('documentos.documento.confirmar', 'documentos.documento.anular', 'contabilidad.asiento.extornar',
                  'contabilidad.periodo.cerrar', 'inventario.ajuste.registrar'):
            cur.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (u(e), rol_id(e, 'operador'), p))
        for p in ('costos.objeto.reabrir', 'costos.operacion.compensar', 'documentos.documento.anular', 'documentos.documento.confirmar',
                  'plataforma.licencia.administrar'):
            cur.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (u(e), rol_id(e, 'autorizador'), p))
        # v0.6 (367): operar plantillas y cerrar periodos de costos exige permiso; el taller B administra su licencia
        for p in ('contabilidad.plantilla.administrar', 'contabilidad.plan.administrar', 'costos.periodo.cerrar', 'costos.configuracion.administrar',
                  'contabilidad.asiento.registrar', 'nucleo.maestro.administrar') + (('plataforma.licencia.administrar',) if e == EB else ()):
            cur.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (u(e), rol_id(e, 'operador'), p))
    for us, e, r in ((U1, EA, 'operador'), (U2, EA, 'autorizador'), (U3, EA, 'consulta'), (UB, EB, 'operador')):
        cur.execute("INSERT INTO usuario_empresa_rol VALUES (%s,%s,%s)", (u(e), u(us), rol_id(e, r)))
    for e in (EA, EB):
        # Módulos: A es Enterprise; B es un taller con edición Confección (sin Textil ni Contabilidad)
        # v0.8 (384): la declaración de líneas exige el módulo dueño habilitado. A es Enterprise, que incluye Almacenes
        # (edicion_modulo); la semilla anterior lo omitía porque nada lo verificaba.
        mods = ['contabilidad', 'compras', 'manufactura', 'textil', 'ventas', 'exportacion', 'confeccion', 'planillas', 'tesoreria', 'almacenes'] if e == EA else ['confeccion']
        for m in mods:
            cur.execute("INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia) VALUES (%s,%s,%s,'activo',%s,'[2026-01-01,)')",
                        (u(e), m, 'enterprise' if e == EA else 'confeccion', '2026-11-01' if m == 'contabilidad' else None))
        for c, n, cap in (('material', 'material', True), ('mano_obra', 'mano_obra', True), ('servicio', 'servicio', True),
                          ('cif_fijo', 'cif_fijo', True), ('cif_variable', 'cif_variable', True), ('capacidad_ociosa', 'cif_fijo', False)):
            cur.execute("INSERT INTO componente_costo (empresa_id, codigo, naturaleza, capitalizable) VALUES (%s,%s,%s,%s)", (u(e), c, n, cap))
        for p in ('2026-11', '2026-12'):
            cur.execute("INSERT INTO periodo_contable VALUES (%s,%s,'abierto')", (u(e), p))
            cur.execute("INSERT INTO periodo_operativo VALUES (%s,'costos',%s,'abierto')", (u(e), p))
        # HIL por identificación específica (la regresión v0.4 valoriza por lote); AVI promedio (312)
        cur.execute("INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'HIL','Hilo',true,'identificacion_especifica')", (u(e),))
        cur.execute("INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'AVI','Avíos',true,'promedio')", (u(e),))
        cur.execute("INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s,'AVI-01','Botón','avio','NIU',id FROM rubro WHERE empresa_id=%s AND codigo='AVI'", (u(e), u(e)))
        cur.execute("INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s,'HIL-01','Hilo 30/1','hilo','KGM',id FROM rubro WHERE empresa_id=%s AND codigo='HIL'", (u(e), u(e)))
        cur.execute("INSERT INTO almacen (empresa_id, codigo, tipo) VALUES (%s,'MP','propio'),(%s,'TAL','en_tercero')", (u(e), u(e)))
        cur.execute("INSERT INTO ubicacion (empresa_id, almacen_id, codigo) SELECT %s, id, 'U1' FROM almacen WHERE empresa_id=%s", (u(e), u(e)))
        cur.execute("INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor, es_cliente) VALUES (%s,'6','20999999991','Proveedor',true,true)", (u(e),))
        cur.execute("INSERT INTO centro_costo (empresa_id, codigo, nombre, destino) VALUES (%s,'COS','Costura','produccion')", (u(e),))
        cur.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo) VALUES (%s,'NI','almacenes'),(%s,'AS','contabilidad'),(%s,'OP','manufactura')", (u(e), u(e), u(e)))
        cur.execute("""INSERT INTO tipo_documento_transicion SELECT empresa_id, id, 1, 'borrador','confirmado','documentos.documento.confirmar', false FROM tipo_documento WHERE empresa_id=%s""", (u(e),))
        cur.execute("""INSERT INTO tipo_documento_transicion SELECT empresa_id, id, 1, 'confirmado','anulado','documentos.documento.anular', true FROM tipo_documento WHERE empresa_id=%s""", (u(e),))
        cur.execute("UPDATE tipo_documento SET maquina_publicada = 1 WHERE empresa_id=%s", (u(e),))   # 297
        for cod, nom, nat, anexo, cc in (('10', 'Efectivo', 'deudora', None, False), ('104', 'Cuentas corrientes', 'deudora', None, False),
                                          ('104101', 'Banco', 'deudora', None, False), ('42', 'Proveedores', 'acreedora', None, False),
                                          ('421', 'Facturas por pagar', 'acreedora', None, False), ('421201', 'Facturas emitidas', 'acreedora', 'tercero', False),
                                          ('63', 'Servicios', 'deudora', None, False), ('633', 'Producción encargada', 'deudora', None, False),
                                          ('633301', 'Producción encargada a terceros', 'deudora', None, True)):
            cur.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo, pide_centro_costo) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (u(e), cod, nom, nat, None if len(cod) == 2 else cod[:2] if len(cod) == 3 else cod[:3], anexo, cc))
    a.commit()
    fuentes_v09.instalar(a)   # v0.9 (385): el módulo de prueba que registra operaciones fuente
    a.close()


RUC = {EA: '20100000001', EB: '20100000002'}
CORREO = {U1: 'u1@a.pe', U2: 'u2@a.pe', U3: 'u3@a.pe', UB: 'ub@b.pe'}


def token(empresa=EA, usuario=U1):
    """Sesión abierta con credenciales (276): el contexto solo se obtiene con un token válido."""
    if (empresa, usuario) not in TOKENS:
        k = conn_app(); x = k.cursor()
        x.execute("SELECT sesion_abrir(%s,%s,%s)", (CORREO[usuario], CLAVE.format(CORREO[usuario]), RUC[empresa])); TOKENS[(empresa, usuario)] = x.fetchone()[0]
        k.commit(); k.close()
    return TOKENS[(empresa, usuario)]


def ctx(cur, empresa=EA, usuario=U1):
    t = token(empresa, usuario)
    cur.execute("SELECT set_contexto(%s)", (t,))
    cur.connection.nx_ctx = t


def aprobar(permiso, objeto, contenido, motivo, usuario=U2, empresa=EA):
    """El autorizador emite la aprobación en SU sesión, ligada a permiso, objeto y contenido (277)."""
    k = conn_app(); x = k.cursor(); ctx(x, empresa, usuario)
    x.execute("SELECT aprobacion_emitir(%s,%s,%s,%s)", (permiso, str(objeto), contenido, motivo)); a = x.fetchone()[0]
    k.commit(); k.close()
    return a


HUELLA = "decode(repeat('ab',32),'hex')"


def prueba(tid, obs, descripcion):
    def deco(fn):
        def run():
            c = conn_app()
            try:
                detalle = fn(c)
                RESULTADOS.append(dict(id=tid, obs=obs, descripcion=descripcion, resultado='PASA', detalle=detalle or ''))
            except AssertionError as ex:
                RESULTADOS.append(dict(id=tid, obs=obs, descripcion=descripcion, resultado='FALLA', detalle=str(ex)))
            except Exception as ex:  # noqa: BLE001
                RESULTADOS.append(dict(id=tid, obs=obs, descripcion=descripcion, resultado='FALLA', detalle=f'{type(ex).__name__}: {ex}'.strip()[:300]))
            finally:
                c.close()
        PRUEBAS.append(run)
        return run
    return deco


PRUEBAS = []


def espera_error(c, sql, args, esperado, setup=None, commit=False):
    cur = c.cursor()
    try:
        if setup:
            setup(cur)
        cur.execute(sql, args)
        if commit:
            c.commit()
    except Exception as ex:  # noqa: BLE001
        c.rollback()
        msg = str(ex)
        assert esperado in msg or esperado == getattr(ex, 'pgcode', None), f'error distinto: {msg[:200]}'
        return f'rechazado: {esperado}'
    c.rollback()
    raise AssertionError(f'se esperaba el error {esperado} y la operación pasó')


def doc(cur, tipo='NI', empresa=EA, fecha='2026-11-10', moneda='PEN', tc=None):
    cur.execute("INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio) SELECT %s, id, %s, %s, %s FROM tipo_documento WHERE empresa_id=%s AND codigo=%s RETURNING id",
                (u(empresa), fecha, moneda, tc, u(empresa), tipo))
    return cur.fetchone()[0]


def objeto(cur, tipo, codigo, empresa=EA):
    cur.execute("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo) SELECT %s, id, %s FROM tipo_objeto_costo WHERE codigo=%s AND empresa_id IS NULL RETURNING id",
                (u(empresa), codigo, tipo))
    return cur.fetchone()[0]


def comp(cur, codigo, empresa=EA):
    cur.execute("SELECT id FROM componente_costo WHERE empresa_id=%s AND codigo=%s", (u(empresa), codigo))
    return cur.fetchone()[0]


def acumular(cur, clave, d, obj, componente, importe, fuente=None):
    # v0.9 (385): la fuente por defecto es la operación registrada por el módulo para la línea de esa clave
    p = clave.split(':'); concepto, linea = (p[0], int(p[-1])) if len(p) in (2, 3) else (clave, 1)
    fuente = fuente or fuentes_v09.fuente_de(d, 'costo', concepto, linea) or str(uuid.uuid4())   # v0.9: la operación registrada de su línea
    cur.execute("SELECT costo_acumular(%s,%s,NULL,'2026-11','compra',%s,%s,%s,%s)", (clave, d, fuente, obj, comp(cur, componente), importe))
    return cur.fetchone()[0]


def lote(cur, codigo, propietario=None, origen='compra'):
    cur.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, propietario_tercero_id, fecha) SELECT %s, id, %s, %s, %s, '2026-11-01' FROM item WHERE empresa_id=%s AND codigo='HIL-01' RETURNING id",
                (u(EA), codigo, origen, propietario, u(EA)))
    return cur.fetchone()[0]


def ubic(cur, alm='MP'):
    cur.execute("SELECT u.id FROM ubicacion u JOIN almacen a ON a.empresa_id=u.empresa_id AND a.id=u.almacen_id WHERE u.empresa_id=%s AND a.codigo=%s", (u(EA), alm))
    return cur.fetchone()[0]


def escalar(cur, sql, args=()):
    cur.execute(sql, args)
    return cur.fetchone()[0]


# ------------------------------------------------------------------ Seguridad y multiempresa
@prueba('T01', '182, 183', 'Sin contexto la aplicación no ve ni escribe filas')
def _(c):
    cur = c.cursor()
    n = escalar(cur, "SELECT count(*) FROM tercero")
    assert n == 0, f'vio {n} filas sin contexto'
    return espera_error(c, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre) VALUES (%s,'6','1','x')", (u(EA),), 'row-level security')


@prueba('T02', '183, 271', 'Variables de sesión falsificadas (set_config, texto no UUID) no dan acceso')
def _(c):
    cur = c.cursor()
    cur.execute("SELECT set_config('app.empresa_id',%s,true), set_config('app.usuario_id',%s,true)", (u(EA), u(U1)))
    n1 = escalar(cur, "SELECT count(*) FROM tercero")
    cur.execute("SELECT set_config('app.empresa_id','no-es-uuid',true)")
    n2 = escalar(cur, "SELECT count(*) FROM tercero"); c.rollback()
    assert n1 == 0 and n2 == 0, (n1, n2)
    return 'app.empresa_id falsificado con un UUID real y con texto: 0 filas'


@prueba('T03', '184, 272', 'No se abre sesión en una empresa ajena ni con clave errada')
def _(c):
    r1 = espera_error(c, "SELECT sesion_abrir('u1@a.pe',%s,'20100000002')", (CLAVE.format('u1@a.pe'),), 'NX001')
    r2 = espera_error(c, "SELECT sesion_abrir('u1@a.pe','clave-falsa','20100000001')", (), 'NX004')
    return f'{r1}; {r2}'


@prueba('T04', '256 (I11), 182', 'Usuario de A no ve datos de B ni escribe con empresa_id de B')
def _(c):
    cur = c.cursor(); ctx(cur)
    vistos = escalar(cur, "SELECT count(DISTINCT empresa_id) FROM tercero")
    assert vistos == 1
    return espera_error(c, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre) VALUES (%s,'6','2','x')", (u(EB),),
                        'row-level security', setup=lambda k: ctx(k))


@prueba('T05', '146, 200', 'FK compuesta impide referenciar un almacén de otra empresa (aun como superusuario)')
def _(c):
    a = conn_admin(); cur = a.cursor()
    try:
        cur.execute("INSERT INTO ubicacion (empresa_id, almacen_id, codigo) SELECT %s, id, 'X' FROM almacen WHERE empresa_id=%s LIMIT 1", (u(EA), u(EB)))
        a.commit(); raise AssertionError('aceptó la referencia cruzada')
    except psycopg2.errors.ForeignKeyViolation:
        a.rollback(); return 'violación de FK compuesta'
    finally:
        a.close()


@prueba('T06', '154, 186', 'Tipo de objeto de otra empresa no se ve ni se puede usar')
def _(c):
    a = conn_admin(); cur = a.cursor()
    cur.execute("INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo) VALUES (%s,'exclusivo_b','costos') ON CONFLICT DO NOTHING", (u(EB),)); a.commit()
    try:
        cur.execute("SELECT set_config('app.origen','migracion',true)")
        cur.execute("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo) SELECT %s, id, 'X-B' FROM tipo_objeto_costo WHERE codigo='exclusivo_b'", (u(EA),))
        a.commit(); raise AssertionError('aceptó el tipo de otra empresa')
    except psycopg2.Error as ex:
        a.rollback(); assert 'NX050' in str(ex)
    finally:
        a.close()
    k = c.cursor(); ctx(k)
    assert escalar(k, "SELECT count(*) FROM tipo_objeto_costo WHERE codigo='exclusivo_b'") == 0
    assert escalar(k, "SELECT count(*) FROM tipo_objeto_costo WHERE empresa_id IS NULL") == 8
    return 'NX050 y tipo invisible para A; 8 tipos globales visibles'


@prueba('T07', '186', 'La aplicación no crea tipos globales')
def _(c):
    return espera_error(c, "INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo) VALUES (NULL,'global_nuevo','costos')", (), 'row-level security', setup=lambda k: ctx(k))


@prueba('T08', '185, 257 (I12)', 'La aplicación no escribe directo en el libro de costos ni en existencias')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T08'); c.commit()
    r1 = espera_error(c, "INSERT INTO operacion_costo (empresa_id, clave_idempotente, tipo, documento_id, periodo, fuente_tipo, fuente_id, registrado_por) VALUES (%s,'directa-123','acumulacion',%s,'2026-11','x',%s,%s)",
                      (u(EA), d, str(uuid.uuid4()), u(U1)), 'permission denied', setup=lambda k: ctx(k))
    r2 = espera_error(c, "INSERT INTO existencia VALUES (%s, gen_random_uuid(), gen_random_uuid(), 1, 1)", (u(EA),), 'permission denied', setup=lambda k: ctx(k))
    return f'{r1}; {r2}'


# ------------------------------------------------------------------ Libro de costos
@prueba('T10', '142, 248, 252 (I7)', 'Repetir la misma conformidad no genera un segundo efecto económico')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T10'); f = str(uuid.uuid4())
    op1 = acumular(cur, 'conformidad-os-1', d, o, 'servicio', 1000, f)
    op2 = acumular(cur, 'conformidad-os-1', d, o, 'servicio', 1000, f)
    c.commit()
    assert op1 == op2
    s = escalar(cur, "SELECT costo_saldo(%s)", (o,))
    assert s == 1000, s
    return 'misma operación; saldo 1,000 (no 2,000)'


@prueba('T11', '252 (I7)', 'La misma fuente con otra clave no se reconoce dos veces')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T11'); f = str(uuid.uuid4())
    acumular(cur, 'fuente-a-1', d, o, 'material', 500, f); c.commit()
    return espera_error(c, "SELECT costo_acumular('fuente-a-2',%s,NULL,'2026-11','compra',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),500)",
                        (d, f, o), 'operacion_costo_fuente_uq', setup=lambda k: ctx(k))


@prueba('T12', '141, 253 (I8)', 'Transferencia mayor al saldo disponible se rechaza')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); p = objeto(cur, 'partida', 'P-T12'); o = objeto(cur, 'op', 'OP-T12')
    acumular(cur, 'hilo-t12', d, p, 'material', 1000); c.commit()
    return espera_error(c, "SELECT costo_transferir('tr-t12','transferencia',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s)",
                        (d, p, Json([{'objeto': str(o), 'importe': 1000.01}])), 'NX068', setup=lambda k: ctx(k))


@prueba('T13', 'I1, 158', 'Transferencia de la composición por componente suma cero')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); p = objeto(cur, 'partida', 'P-T13'); o1 = objeto(cur, 'op', 'OP-T13a'); o2 = objeto(cur, 'op', 'OP-T13b')
    acumular(cur, 'hilo-t13', d, p, 'material', 1000); acumular(cur, 'tej-t13', d, p, 'servicio', 300)
    cur.execute("SELECT costo_transferir_fraccion('fr-t13a',%s,NULL,'2026-11',%s,%s,0.6)", (d, p, o1))
    cur.execute("SELECT costo_transferir_fraccion('fr-t13b',%s,NULL,'2026-11',%s,%s,1)", (d, p, o2)); c.commit()
    s = [escalar(cur, "SELECT costo_saldo(%s)", (x,)) for x in (p, o1, o2)]
    assert s == [0, 780, 520], s
    comps = escalar(cur, "SELECT count(DISTINCT componente_id) FROM movimiento_costo WHERE objeto_costo_id=%s", (o1,))
    assert comps == 2
    return 'partida 1,300 → OP 780 + OP 520; partida en 0; composición material/servicio conservada'


@prueba('T14', '259 (I14)', 'Un componente no capitalizable (capacidad ociosa) no entra a un objeto de costo')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T14'); c.commit()
    return espera_error(c, "SELECT costo_acumular('ocio-t14',%s,NULL,'2026-11','cif',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='capacidad_ociosa' AND empresa_id=app_empresa_id()),100)",
                        (d, o), 'NX062', setup=lambda k: ctx(k))


@prueba('T15', '153', 'El grupo de producción no recibe transferencias (solo consolida)')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); p = objeto(cur, 'partida', 'P-T15'); g = objeto(cur, 'grupo_produccion', 'G-T15')
    acumular(cur, 'hilo-t15', d, p, 'material', 100); c.commit()
    return espera_error(c, "SELECT costo_transferir('tr-t15','transferencia',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s)",
                        (d, p, Json([{'objeto': str(g), 'importe': 50}])), 'NX063', setup=lambda k: ctx(k))


@prueba('T16', '160', 'Un objeto cerrado no acepta costos')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T16')
    cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (o,)); c.commit()
    return espera_error(c, "SELECT costo_acumular('t16',%s,NULL,'2026-11','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),10)",
                        (d, o), 'NX061', setup=lambda k: ctx(k))


@prueba('T17', '258 (I13)', 'La O.S. transitoria no cierra con saldo; cierra en cero tras transferir')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); os_ = objeto(cur, 'orden_servicio', 'OS-T17'); o = objeto(cur, 'op', 'OP-T17')
    acumular(cur, 'conf-t17', d, os_, 'servicio', 450); c.commit()
    r = espera_error(c, "UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (os_,), 'NX052', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("SELECT costo_transferir_fraccion('t17-tr',%s,NULL,'2026-11',%s,%s,1)", (d, os_, o))
    cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (os_,)); c.commit()
    return f'{r}; luego cierra con saldo 0'


@prueba('T18', '160, 80', 'Reapertura solo por función con autorizador distinto')
def _(c):
    cur = c.cursor(); ctx(cur)
    o = objeto(cur, 'op', 'OP-T18'); cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (o,)); c.commit()
    r1 = espera_error(c, "UPDATE objeto_costo SET estado='abierto' WHERE id=%s", (o,), 'NX051', setup=lambda k: ctx(k))
    r2 = espera_error(c, "SELECT objeto_costo_reabrir(%s,%s,'prueba')", (o, str(uuid.uuid4())), 'NX053', setup=lambda k: ctx(k))
    ap = aprobar('costos.objeto.reabrir', o, f'reabrir:{o}:factura tardía', 'factura tardía')
    r3 = espera_error(c, "SELECT objeto_costo_reabrir(%s,%s,'otro motivo')", (o, ap), 'NX053', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT objeto_costo_reabrir(%s,%s,'factura tardía')", (o, ap)); c.commit()
    assert escalar(cur, "SELECT estado FROM objeto_costo WHERE id=%s", (o,)) == 'abierto'
    return f'{r1}; sin aprobación {r2}; motivo distinto al aprobado {r3}; con aprobación de U2 se reabre'


@prueba('T19', '149, 255 (I10)', 'Compensación autorizada, exacta y una sola vez')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T19')
    op = acumular(cur, 'acu-t19', d, o, 'material', 800); c.commit()
    r1 = espera_error(c, "SELECT costo_compensar('comp-t19',%s,%s,'error de digitación','2026-11')", (op, str(uuid.uuid4())), 'NX073', setup=lambda k: ctx(k))
    ap = aprobar('costos.operacion.compensar', op, f'compensar:{op}:error de digitación', 'error de digitación')
    cur = c.cursor(); ctx(cur); cur.execute("SELECT costo_compensar('comp-t19',%s,%s,'error de digitación','2026-11')", (op, ap)); c.commit()
    assert escalar(cur, "SELECT costo_saldo(%s)", (o,)) == 0
    ap2 = aprobar('costos.operacion.compensar', op, f'compensar:{op}:otra vez', 'otra vez')
    r2 = espera_error(c, "SELECT costo_compensar('comp-t19-bis',%s,%s,'otra vez','2026-11')", (op, ap2), 'NX072', setup=lambda k: ctx(k))
    return f'{r1}; compensada a 0; {r2}'


@prueba('T20', '149, I8', 'No se compensa una transferencia cuyo destino ya consumió el costo')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); p = objeto(cur, 'partida', 'P-T20'); o = objeto(cur, 'op', 'OP-T20'); t = objeto(cur, 'terminado', 'PT-T20')
    acumular(cur, 'acu-t20', d, p, 'material', 100)
    cur.execute("SELECT costo_transferir_fraccion('tr-t20',%s,NULL,'2026-11',%s,%s,1)", (d, p, o)); tr = cur.fetchone()[0]
    cur.execute("SELECT costo_transferir_fraccion('tr-t20b',%s,NULL,'2026-11',%s,%s,1)", (d, o, t)); c.commit()
    ap = aprobar('costos.operacion.compensar', tr, f'compensar:{tr}:revertir', 'revertir')
    return espera_error(c, "SELECT costo_compensar('comp-t20',%s,%s,'revertir','2026-11')", (tr, ap), 'NX074', setup=lambda k: ctx(k))


@prueba('T21', '151, 152, 153', 'Jerarquía: tipos válidos, sin ciclos y congelada al cierre del padre')
def _(c):
    cur = c.cursor(); ctx(cur)
    p = objeto(cur, 'partida', 'P-T21'); g = objeto(cur, 'grupo_produccion', 'G-T21'); o = objeto(cur, 'op', 'OP-T21')
    x1 = objeto(cur, 'proyecto', 'X1-T21'); x2 = objeto(cur, 'proyecto', 'X2-T21'); c.commit()
    r1 = espera_error(c, "INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), p, g), 'NX055', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), x1, x2)); c.commit()
    r2 = espera_error(c, "INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), x2, x1), 'NX057', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)') RETURNING id", (u(EA), o, g)); pid = cur.fetchone()[0]
    cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (g,)); c.commit()
    r3 = espera_error(c, "UPDATE objeto_costo_pertenencia SET vigencia='[2026-11-01,2026-12-01)' WHERE id=%s", (pid,), 'NX054', setup=lambda k: ctx(k))
    return f'{r1}; {r2}; {r3}'


@prueba('T22', 'I3, I4, 249', 'Consolidado del grupo = suma de sus OP, calculado sin movimientos')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); g = objeto(cur, 'grupo_produccion', 'G-T22'); o1 = objeto(cur, 'op', 'OP-T22a'); o2 = objeto(cur, 'op', 'OP-T22b')
    for o in (o1, o2):
        cur.execute("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), o, g))
    acumular(cur, 'a-t22', d, o1, 'material', 700); acumular(cur, 'b-t22', d, o2, 'mano_obra', 300)
    antes = escalar(cur, "SELECT count(*) FROM movimiento_costo")
    cons = escalar(cur, "SELECT costo_consolidado(%s, DATE '2026-11-15')", (g,))
    despues = escalar(cur, "SELECT count(*) FROM movimiento_costo"); c.commit()
    assert cons == 1000 and antes == despues
    return 'consolidado 1,000 = 700 + 300; movimientos antes = después'


# ------------------------------------------------------------------ Kárdex
@prueba('T23', '163, 164, 250 (I5)', 'Material ajeno: no se valoriza y exige propietario')
def _(c):
    cur = c.cursor(); ctx(cur)
    prov = escalar(cur, "SELECT id FROM tercero LIMIT 1")
    l = lote(cur, 'CLI-T23', prov, 'cliente'); d = doc(cur); dest = ubic(cur); c.commit()
    r1 = espera_error(c, "SELECT inv_registrar('ing-t23',%s,NULL,'ingreso',%s,NULL,%s,NULL,800,'KGM',1500,'2026-11-10')", (d, l, dest), 'NX081', setup=lambda k: ctx(k))
    r2 = espera_error(c, "INSERT INTO lote (empresa_id, item_id, codigo, origen, fecha) SELECT %s, id, 'CLI-SIN', 'cliente', '2026-11-01' FROM item WHERE empresa_id=%s AND codigo='HIL-01'", (u(EA), u(EA)), 'lote_check', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT inv_registrar('ing-t23-ok',%s,NULL,'ingreso',%s,NULL,%s,NULL,800,'KGM',0,'2026-11-10')", (d, l, dest)); c.commit()
    return f'{r1}; {r2}; ingreso a valor 0 aceptado'


@prueba('T24', '165, 166', 'Ubicaciones coherentes con el tipo de movimiento')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T24'); d = doc(cur); u1 = ubic(cur)
    cur.execute("SELECT inv_registrar('t24-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); c.commit()
    r1 = espera_error(c, "SELECT inv_registrar('t24a',%s,NULL,'consumo',%s,%s,NULL,NULL,1,'KGM',NULL,'2026-11-10')", (d, l, u1), 'movimiento_inventario_check', setup=lambda k: ctx(k))
    r2 = espera_error(c, "SELECT inv_registrar('t24b',%s,NULL,'transferencia',%s,%s,%s,NULL,1,'KGM',NULL,'2026-11-10')", (d, l, u1, u1), 'movimiento_inventario_check', setup=lambda k: ctx(k))
    return f'{r1}; {r2}'


@prueba('T25', '167', 'Conversión de unidad histórica por ítem')
def _(c):
    a = conn_admin(); k = a.cursor()
    k.execute("INSERT INTO item_unidad (empresa_id, item_id, unidad, factor_a_base, vigencia) SELECT %s, id, 'DZN', 0.5, '[2026-11-01,2026-11-16)' FROM item WHERE empresa_id=%s AND codigo='HIL-01'", (u(EA), u(EA)))
    k.execute("INSERT INTO item_unidad (empresa_id, item_id, unidad, factor_a_base, vigencia) SELECT %s, id, 'DZN', 0.6, '[2026-11-16,)' FROM item WHERE empresa_id=%s AND codigo='HIL-01'", (u(EA), u(EA))); a.commit(); a.close()
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T25'); d = doc(cur); u1 = ubic(cur)
    cur.execute("SELECT inv_registrar('t25a',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'DZN',100,'2026-11-10')", (d, l, u1))
    cur.execute("SELECT inv_registrar('t25b',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'DZN',100,'2026-11-20')", (d, l, u1)); c.commit()
    cur.execute("SELECT factor_aplicado, cantidad_base FROM movimiento_inventario WHERE split_part(clave_idempotente,':',1) IN ('t25a','t25b') ORDER BY clave_idempotente")
    f = cur.fetchall()
    assert [float(x[0]) for x in f] == [0.5, 0.6]
    r = espera_error(c, "SELECT inv_registrar('t25c',%s,NULL,'ingreso',%s,NULL,%s,NULL,1,'MTR',1,'2026-11-20')", (d, l, u1), 'NX080', setup=lambda k: ctx(k))
    return f'factores 0.5 y 0.6 según fecha; {r}'


@prueba('T26', '162, 170', 'Salida total sin residuo monetario; salida parcial conserva su costo histórico')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T26'); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T26')
    cur.execute("SELECT inv_registrar('t26-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,3,'KGM',100,'2026-11-10')", (d, l, u1))
    for i, q in enumerate((1, 2)):
        cur.execute("SELECT inv_registrar(%s,%s,NULL,'consumo',%s,%s,NULL,%s,%s,'KGM',NULL,'2026-11-10')", (f't26-c{i}', d, l, u1, o, q)); mv = cur.fetchone()[0]
        cto = escalar(cur, "SELECT costo_total FROM movimiento_inventario WHERE id=%s", (mv,))
        cur.execute("SELECT costo_acumular(%s,%s,NULL,'2026-11','consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s,%s,%s)",
                    (f't26-k{i}', d, mv, o, cto, q, mv))
    c.commit()
    cur.execute("SELECT cantidad_base, costo_total FROM existencia WHERE lote_id=%s", (l,)); e = cur.fetchone()
    cur.execute("SELECT costo_total FROM movimiento_inventario WHERE split_part(clave_idempotente,':',1) IN ('t26-c0','t26-c1') ORDER BY clave_idempotente"); s = [float(x[0]) for x in cur.fetchall()]
    assert float(e[0]) == 0 and float(e[1]) == 0 and s == [33.33, 66.67], (e, s)
    return 'salidas 33.33 + 66.67 = 100.00; existencia 0 kg y S/ 0.00'


@prueba('T27', '171, 254 (I9)', 'Un consumo valorizado sin su movimiento de costo no se confirma')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T27'); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T27')
    cur.execute("SELECT inv_registrar('t27-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); c.commit()
    return espera_error(c, "SELECT inv_registrar('t27-c',%s,NULL,'consumo',%s,%s,NULL,%s,4,'KGM',NULL,'2026-11-10')", (d, l, u1, o), 'NX086', setup=lambda k: ctx(k), commit=True)


@prueba('T28', '171, I9', 'Un lote de producto en proceso se valoriza en el libro de costos, no en el kárdex')
def _(c):
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, valoracion, fecha) SELECT %s, id, 'PP-T28', 'partida', 'libro_costos', '2026-11-01' FROM item WHERE empresa_id=%s AND codigo='HIL-01' RETURNING id", (u(EA), u(EA)))
    l = cur.fetchone()[0]; d = doc(cur); u1 = ubic(cur); c.commit()
    return espera_error(c, "SELECT inv_registrar('t28',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',500,'2026-11-10')", (d, l, u1), 'NX087', setup=lambda k: ctx(k))


@prueba('T29', '172', 'Compensación de un ingreso limitada a lo registrado')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T29'); d = doc(cur); u1 = ubic(cur)
    cur.execute("SELECT inv_registrar('t29-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); m = cur.fetchone()[0]
    cur.execute("SELECT inv_compensar('t29-c1',%s,6)", (m,)); c.commit()
    r = espera_error(c, "SELECT inv_compensar('t29-c2',%s,5)", (m,), 'NX084', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT inv_compensar('t29-c3',%s,4)", (m,)); c.commit()
    e = escalar(cur, "SELECT costo_total FROM existencia WHERE lote_id=%s", (l,))
    assert e == 0
    return f'6 + 4 compensados; {r} al intentar 6 + 5; existencia en S/ 0.00'


@prueba('T30', '161, 169', 'Existencia insuficiente se rechaza')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T30'); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T30')
    cur.execute("SELECT inv_registrar('t30-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,5,'KGM',50,'2026-11-10')", (d, l, u1)); c.commit()
    return espera_error(c, "SELECT inv_registrar('t30-c',%s,NULL,'consumo',%s,%s,NULL,%s,6,'KGM',NULL,'2026-11-10')", (d, l, u1, o), 'NX082', setup=lambda k: ctx(k))


# ------------------------------------------------------------------ Eventos
@prueba('T31', '179, 180, 181', 'Secuencia transaccional, duplicado sin efecto, faltante detectado y efecto atómico con la marca')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); ag = str(uuid.uuid4()); ids = []
    for i in range(3):
        cur.execute("SELECT evento_publicar('op.liberada',1,'op',%s,%s,'{}'::jsonb,ARRAY['control'])", (ag, d)); ids.append(cur.fetchone()[0])
    c.commit()
    seqs = [escalar(cur, "SELECT secuencia FROM evento WHERE id=%s", (i,)) for i in ids]
    assert seqs == [1, 2, 3], seqs
    r = espera_error(c, "SELECT evento_marcar_procesado(%s,'control')", (ids[1],), 'NX040', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("SELECT evento_marcar_procesado(%s,'control')", (ids[0],))
    cur.execute("SELECT evento_marcar_procesado(%s,'control')", (ids[0],))   # duplicado
    c.commit()
    # Efecto y marca en la misma transacción: si el efecto falla, la marca se revierte
    try:
        ctx(cur); cur.execute("SELECT evento_marcar_procesado(%s,'control')", (ids[1],)); cur.execute("SELECT 1/0"); c.commit()
    except psycopg2.Error:
        c.rollback()
    ctx(cur)
    est = escalar(cur, "SELECT estado FROM evento_entrega WHERE evento_id=%s", (ids[1],)); c.commit()
    assert est == 'pendiente', est
    return f'secuencias 1,2,3; {r}; duplicado ignorado; tras fallar el efecto, la entrega sigue pendiente'


@prueba('T32', '175, 176, 177', 'Eventos y entregas no cruzan empresas (FK compuestas)')
def _(c):
    a = conn_admin(); k = a.cursor()
    k.execute("SELECT id FROM evento WHERE empresa_id=%s LIMIT 1", (u(EA),)); ev = k.fetchone()[0]
    out = []
    for sql, args in (("INSERT INTO evento_entrega (empresa_id, evento_id, suscriptor, estado) VALUES (%s,%s,'x','pendiente')", (u(EB), ev)),
                      ("INSERT INTO evento (empresa_id, tipo, version_esquema, agregado_tipo, agregado_id, secuencia, datos, compensa_evento_id, ocurrido_en, usuario_id) VALUES (%s,'op.anulada',1,'op',gen_random_uuid(),1,'{}',%s,now(),%s)", (u(EB), ev, u(UB)))):
        try:
            k.execute(sql, args); a.commit(); out.append('ACEPTÓ')
        except psycopg2.errors.ForeignKeyViolation:
            a.rollback(); out.append('FK')
    a.close()
    assert out == ['FK', 'FK'], out
    return 'entrega y compensación hacia otra empresa rechazadas por FK compuesta'


# ------------------------------------------------------------------ Documentos y permisos
@prueba('T33', '128, 189, 190, 191', 'Numeración, serie obligatoria, número positivo, moneda con TC y documento confirmado no editable')
def _(c):
    cur = c.cursor(); ctx(cur)
    d1 = doc(cur); d2 = doc(cur); c.commit()
    r1 = espera_error(c, "SELECT documento_transicionar(%s,'confirmado')", (d1,), 'NX036', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("SELECT documento_transicionar(%s,'confirmado','F001')", (d1,)); cur.execute("SELECT documento_transicionar(%s,'confirmado','F001')", (d2,)); c.commit()
    nums = [escalar(cur, "SELECT numero FROM documento WHERE id=%s", (x,)) for x in (d1, d2)]
    assert nums[1] == nums[0] + 1
    r2 = espera_error(c, "UPDATE documento SET fecha_operativa='2026-11-11' WHERE id=%s", (d1,), 'NX031', setup=lambda k: ctx(k))
    r3 = espera_error(c, "INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda) SELECT %s, id, '2026-11-10','USD' FROM tipo_documento WHERE empresa_id=%s AND codigo='NI'", (u(EA), u(EA)), 'NX030', setup=lambda k: ctx(k))
    r4 = espera_error(c, "INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, serie, numero, estado) SELECT %s, id, '2026-11-10','PEN','F001',0,'confirmado' FROM tipo_documento WHERE empresa_id=%s AND codigo='NI'", (u(EA), u(EA)), 'NX037', setup=lambda k: ctx(k))
    r5 = espera_error(c, "INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, serie, numero) SELECT %s, id, '2026-11-10','PEN','F001',0 FROM tipo_documento WHERE empresa_id=%s AND codigo='NI'", (u(EA), u(EA)), 'documento_numero_check', setup=lambda k: ctx(k))
    return f'{r1}; números {nums}; {r2}; {r3}; nace confirmado {r4}; número 0 {r5}'


@prueba('T34', '192, 194', 'Transiciones solo por la máquina de estados, con permiso y autorizador distinto')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); cur.execute("SELECT documento_transicionar(%s,'confirmado','F002')", (d,)); c.commit()
    r1 = espera_error(c, "UPDATE documento SET estado='anulado' WHERE id=%s", (d,), 'NX002', setup=lambda k: ctx(k))
    propia = aprobar('documentos.documento.anular', d, f'documento:{d}:anulado:duplicado', 'duplicado', usuario=U1)
    r2 = espera_error(c, "SELECT documento_transicionar(%s,'anulado',NULL,%s,'duplicado')", (d, propia), 'NX035', setup=lambda k: ctx(k))
    r3 = espera_error(c, "SELECT documento_transicionar(%s,'cerrado')", (d,), 'NX033', setup=lambda k: ctx(k))
    r4 = espera_error(c, "SELECT documento_transicionar(%s,'anulado')", (d,), 'NX034', setup=lambda k: ctx(k, EA, U3))
    ap = aprobar('documentos.documento.anular', d, f'documento:{d}:anulado:duplicado', 'duplicado')
    cur = c.cursor(); ctx(cur); cur.execute("SELECT documento_transicionar(%s,'anulado',NULL,%s,'duplicado')", (d, ap)); c.commit()
    return f'{r1}; autoaprobación {r2}; {r3}; {r4}; anulación con aprobación de U2 aceptada'


@prueba('T35', '193', 'No se asignan permisos incompatibles a un mismo usuario')
def _(c):
    a = conn_admin(); k = a.cursor()
    try:
        k.execute("SELECT set_config('app.origen','migracion',true)")
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, 'inventario.ajuste.aprobar' FROM rol WHERE empresa_id=%s AND codigo='operador'", (u(EA),))
        a.commit(); raise AssertionError('aceptó la incompatibilidad')
    except psycopg2.Error as ex:
        a.rollback(); assert 'NX010' in str(ex), str(ex)
    finally:
        a.close()
    return 'NX010: registrar y aprobar ajustes en el mismo usuario'


# ------------------------------------------------------------------ Contabilidad
def lineas(*ls):
    return Json([dict(zip(('cuenta', 'cargo', 'abono', 'anexo_tipo', 'anexo_id', 'cc'), l)) for l in ls])


@prueba('T36', '198, 199, 200, 209, 210, 212', 'Validaciones al contabilizar: cuadre, mínimo de líneas, cuenta imputable, anexo y centro de costo')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1"); c.commit()
    q = "SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','prueba asiento',%s)"
    res = [espera_error(c, q, ('t36a', d, lineas(('633301', 100, 0, None, None, 'COS'), ('421201', 0, 90, 'tercero', str(prov), None))), 'NX103', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36b', d, lineas(('633301', 100, 0, None, None, 'COS'))), 'NX102', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36c', d, lineas(('633', 100, 0, None, None, None), ('421201', 0, 100, 'tercero', str(prov), None))), 'NX104', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36d', d, lineas(('633301', 100, 0, None, None, 'COS'), ('421201', 0, 100, None, None, None))), 'NX105', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36e', d, lineas(('633301', 100, 0, None, None, None), ('421201', 0, 100, 'tercero', str(prov), None))), 'NX106', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36f', d, lineas(('633301', 100, 0, None, None, 'COS'), ('421201', 0, 100, 'tercero', str(uuid.uuid4()), None))), 'NX107', setup=lambda k: ctx(k))]
    return '; '.join(res)


@prueba('T37', '211, 217', 'El asiento nace en borrador y contabilizado es inmutable')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1")
    cur.execute("SELECT asiento_registrar('t37',%s,NULL,NULL,'2026-11-10','manual','asiento válido',%s)", (d, lineas(('633301', 100, 0, None, None, 'COS'), ('421201', 0, 100, 'tercero', str(prov), None)))); a = cur.fetchone()[0]; c.commit()
    res = [espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, estado, glosa) VALUES (%s,'t37x',"+HUELLA+",%s,'2026-11','2026-11-10','manual','contabilizado','directo')", (u(EA), d), 'NX110', setup=lambda k: ctx(k)),
           espera_error(c, "UPDATE asiento SET glosa='cambiada' WHERE id=%s", (a,), 'NX113', setup=lambda k: ctx(k)),
           espera_error(c, "DELETE FROM asiento WHERE id=%s", (a,), 'NX112', setup=lambda k: ctx(k)),
           espera_error(c, "UPDATE asiento_linea SET cargo=200 WHERE asiento_id=%s AND orden=1", (a,), 'NX100', setup=lambda k: ctx(k))]
    return '; '.join(res)


@prueba('T38', '206', 'La proyección contable es idempotente')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1")
    ls = lineas(('633301', 50, 0, None, None, 'COS'), ('421201', 0, 50, 'tercero', str(prov), None))
    cur.execute("SELECT asiento_registrar('t38',%s,NULL,NULL,'2026-11-10','manual','idempotente',%s)", (d, ls)); a1 = cur.fetchone()[0]
    cur.execute("SELECT asiento_registrar('t38',%s,NULL,NULL,'2026-11-10','manual','idempotente',%s)", (d, ls)); a2 = cur.fetchone()[0]; c.commit()
    assert a1 == a2 and escalar(cur, "SELECT count(*) FROM asiento WHERE clave_idempotente='t38'") == 1
    return 'misma clave → un solo asiento'


@prueba('T39', '216, 61', 'Extorno único, inverso y nunca de sí mismo')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1")
    cur.execute("SELECT asiento_registrar('t39',%s,NULL,NULL,'2026-11-10','manual','a extornar',%s)", (d, lineas(('633301', 70, 0, None, None, 'COS'), ('421201', 0, 70, 'tercero', str(prov), None)))); a = cur.fetchone()[0]
    cur.execute("SELECT asiento_extornar(%s,'t39-ext','2026-11-12','extorno t39')", (a,)); e = cur.fetchone()[0]; c.commit()
    estado = escalar(cur, "SELECT estado FROM asiento WHERE id=%s", (a,))
    neto = escalar(cur, "SELECT sum(cargo-abono) FROM asiento_linea l JOIN cuenta k ON k.id=l.cuenta_id WHERE asiento_id IN (%s,%s) AND k.codigo='633301'", (a, e))
    assert estado == 'extornado' and neto == 0
    r = espera_error(c, "SELECT asiento_extornar(%s,'t39-ext2','2026-11-12','otra vez')", (a,), 'NX116', setup=lambda k: ctx(k))
    return f'original extornado, neto 0 en 633301; {r}'


@prueba('T40', '218, 219, 220', 'Periodo válido, fecha dentro del periodo y periodo cerrado bloquea')
def _(c):
    a = conn_admin(); k = a.cursor()
    try:
        k.execute("INSERT INTO periodo_contable VALUES (%s,'2026-13','abierto')", (u(EA),)); a.commit(); res = ['ACEPTÓ 2026-13']
    except psycopg2.Error as ex:
        a.rollback(); res = ['rechazado: periodo_contable_periodo_check' if 'periodo_contable_periodo_check' in str(ex) else str(ex)[:60]]
    a.close()
    res.append(espera_error(c, "INSERT INTO periodo_contable VALUES (%s,'2027-05','abierto')", (u(EA),), 'permission denied', setup=lambda k: ctx(k)))
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1"); c.commit()
    res.append(espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, glosa) VALUES (%s,'t40f',"+HUELLA+",%s,'2026-11','2026-12-02','manual','fuera')", (u(EA), d), 'asiento_check', setup=lambda k: ctx(k)))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT periodo_cerrar('2026-12')"); c.commit()
    res.append(espera_error(c, "SELECT asiento_registrar('t40c',%s,NULL,NULL,'2026-12-05','manual','periodo cerrado',%s)", (d, lineas(('633301', 10, 0, None, None, 'COS'), ('421201', 0, 10, 'tercero', str(prov), None))), 'NX101', setup=lambda k: ctx(k)))
    return '; '.join(res)


@prueba('T42', '202, 203, 205, 207, 268', 'Plantillas: DSL cerrado, cuenta fija, vigencias, inmutabilidad y ambigüedad')
def _(c):
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,'servicio.conformidad') RETURNING id", (u(EA),)); p = cur.fetchone()[0]
    cur.execute("INSERT INTO plantilla_asiento (empresa_id, tipo_evento, condicion_clave) VALUES (%s,'servicio.conformidad','taller') RETURNING id", (u(EA),)); p2 = cur.fetchone()[0]
    cur.execute("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,1,'[2026-01-01,)') RETURNING id", (u(EA), p)); v = cur.fetchone()[0]
    cur.execute("INSERT INTO plantilla_linea VALUES (%s,%s,1,'cargo','fija','633301','base',NULL,'documento')", (u(EA), v))
    cur.execute("UPDATE plantilla_version SET publicada=true WHERE id=%s", (v,))
    cur.execute("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia, publicada) VALUES (%s,%s,1,'[2026-01-01,)',true)", (u(EA), p2)); c.commit()
    cur.execute("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,'corte.salida_tela') RETURNING id", (u(EA),)); p3 = cur.fetchone()[0]
    cur.execute("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,1,'[2026-01-01,)') RETURNING id", (u(EA), p3)); v3 = cur.fetchone()[0]; c.commit()
    res = [espera_error(c, "INSERT INTO plantilla_linea VALUES (%s,%s,2,'abono','fija',NULL,'base',NULL,NULL)", (u(EA), v3), 'plantilla_linea_check', setup=lambda k: ctx(k)),
           espera_error(c, "INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,2,'[2026-06-01,)')", (u(EA), p), 'plantilla_version_empresa_id_plantilla_id_vigencia_excl', setup=lambda k: ctx(k)),
           espera_error(c, "UPDATE plantilla_version SET prioridad=5 WHERE id=%s", (v,), 'NX090', setup=lambda k: ctx(k)),
           espera_error(c, "SELECT plantilla_seleccionar('servicio.conformidad', ARRAY['taller'], '2026-11-10')", (), 'NX093', setup=lambda k: ctx(k))]
    a = conn_admin(); k = a.cursor()
    try:
        k.execute("INSERT INTO plantilla_linea VALUES (%s,%s,3,'abono','fija','421201','importe * 2',NULL,NULL)", (u(EA), v3)); a.commit(); res.append('ACEPTÓ DSL libre')
    except psycopg2.Error as ex:
        a.rollback(); res.append('DSL libre rechazado' if 'check' in str(ex) or 'NX091' in str(ex) else str(ex)[:80])
    a.close()
    return '; '.join(res)


@prueba('T43', '208', 'Asiento automático exige evento y versión de plantilla')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); c.commit()
    return espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, glosa) VALUES (%s,'t43',"+HUELLA+",%s,'2026-11','2026-11-10','automatico','sin evento')", (u(EA), d), 'asiento_check', setup=lambda k: ctx(k))


# v0.7 (371): un documento anterior al corte que aún no se confirmó se confirmará después de activar, así que la regla
# única lo declara exigible con fecha mínima = corte (como T103). T44 prueba ahora esa frontera: el asiento con fecha
# anterior al corte se rechaza. El caso "confirmado antes de activar, en saldos iniciales" lo prueba T109.
@prueba('T44', '262, 371', 'Frontera de corte: un documento anterior al corte no se proyecta con fecha anterior al corte')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', fecha='2026-10-20')
    cur.execute("SELECT evento_publicar('compra.ingreso',1,'doc',%s,%s,'{}'::jsonb,ARRAY[]::text[])", (d, d)); ev = cur.fetchone()[0]
    cur.execute("SELECT v.id FROM plantilla_version v WHERE v.empresa_id=%s LIMIT 1", (u(EA),)); pv = cur.fetchone()
    c.commit()
    pv = pv[0] if pv else None
    return espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, evento_id, plantilla_version_id, periodo, fecha, origen, glosa) VALUES (%s,'t44',"+HUELLA+",%s,%s,%s,'2026-10','2026-10-25','automatico','antes del corte')",
                        (u(EA), d, ev, pv), 'NX111', setup=lambda k: ctx(k))


@prueba('T45', '263, 35', 'Un módulo con documentos abiertos no se suspende sin cierre forzado motivado')
def _(c):
    cur = c.cursor(); ctx(cur); doc(cur, 'OP'); c.commit()
    r1 = espera_error(c, "SELECT modulo_suspender('manufactura','x')", (), 'NX020', setup=lambda k: ctx(k, EA, U2))
    r2 = espera_error(c, "SELECT modulo_suspender('manufactura','x',true)", (), 'NX021', setup=lambda k: ctx(k, EA, U2))
    return f'{r1}; {r2}'


@prueba('T46', '245, 260, 261', 'Taller con solo Confección: opera sin Textil ni Contabilidad')
def _(c):
    cur = c.cursor(); ctx(cur, EB, UB)
    r = {m: escalar(cur, "SELECT modulo_habilitado(%s)", (m,)) for m in ('confeccion', 'textil', 'contabilidad', 'costos', 'inventario')}
    assert r == {'confeccion': True, 'textil': False, 'contabilidad': False, 'costos': True, 'inventario': True}, r
    cur.execute("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo) SELECT %s, id, 'OR-77' FROM tipo_objeto_costo WHERE codigo='orden_recibida' AND empresa_id IS NULL RETURNING id", (u(EB),)); o = cur.fetchone()[0]
    d = doc(cur, 'OP', EB)
    cur.execute("SELECT costo_acumular('mo-or77',%s,NULL,'2026-11','planilla',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='mano_obra' AND empresa_id=app_empresa_id()),4000)", (d, o)); c.commit()
    asientos = escalar(cur, "SELECT count(*) FROM asiento")
    assert escalar(cur, "SELECT costo_saldo(%s)", (o,)) == 4000 and asientos == 0
    return f'derechos {r}; costo del servicio 4,000 sin asientos'


@prueba('T47', '187, 188', 'Auditoría con origen, transacción y solo anexar')
def _(c):
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre) VALUES (%s,'6','20111111111','Auditado')", (u(EA),)); c.commit()
    ctx(cur)
    cur.execute("SELECT origen, usuario_id, transaccion IS NOT NULL FROM auditoria WHERE tabla='tercero' ORDER BY id DESC LIMIT 1"); fila = cur.fetchone(); c.commit()
    assert fila[0] == 'usuario' and str(fila[1]) == u(U1) and fila[2]
    r = espera_error(c, "UPDATE auditoria SET tabla='x'", (), 'permission denied', setup=lambda k: ctx(k))
    return f'origen usuario, usuario U1, transacción registrada; {r}'


@prueba('T52', '213, 214, 215', 'Moneda extranjera: importe ME y TC por línea; cuadre en moneda original')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', moneda='USD', tc=3.75); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1"); c.commit()
    q = "SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','en dólares',%s)"
    l1 = Json([{'cuenta': '633301', 'cargo': 375, 'moneda': 'USD', 'cc': 'COS'}, {'cuenta': '421201', 'abono': 375, 'moneda': 'USD', 'importe_me': 100, 'tc': 3.75, 'anexo_tipo': 'tercero', 'anexo_id': str(prov)}])
    l2 = Json([{'cuenta': '633301', 'cargo': 375, 'moneda': 'USD', 'importe_me': 100, 'tc': 3.75, 'cc': 'COS'}, {'cuenta': '421201', 'abono': 375, 'moneda': 'USD', 'importe_me': 99, 'tc': 3.7878, 'anexo_tipo': 'tercero', 'anexo_id': str(prov)}])
    return '; '.join([espera_error(c, q, ('t52a', d, l1), 'NX108', setup=lambda k: ctx(k)), espera_error(c, q, ('t52b', d, l2), 'NX109', setup=lambda k: ctx(k))])


@prueba('T53', '269', 'Distribución exige base positiva por destino')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur); g = objeto(cur, 'proyecto', 'X-T53'); o = objeto(cur, 'op', 'OP-T53')
    acumular(cur, 't53-a', d, g, 'servicio', 600); c.commit()
    return espera_error(c, "SELECT costo_transferir('t53','distribucion',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),%s,'prendas')",
                        (d, g, Json([{'objeto': str(o), 'importe': 600}])), 'NX067', setup=lambda k: ctx(k))


@prueba('T54', '160', 'Un periodo de costos cerrado no admite operaciones')
def _(c):
    a = conn_admin(); k = a.cursor(); k.execute("INSERT INTO periodo_operativo VALUES (%s,'costos','2026-10','cerrado')", (u(EA),)); a.commit(); a.close()
    cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T54'); c.commit()
    return espera_error(c, "SELECT costo_acumular('t54',%s,NULL,'2026-10','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),10)",
                        (d, o), 'NX060', setup=lambda k: ctx(k))


@prueba('T55', '174, 103', 'Evidencia y archivos solo se anexan; conteo físico registrable')
def _(c):
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO evidencia (empresa_id, expediente_ref, tipo, origen, registrado_por) VALUES (%s, gen_random_uuid(), 'guia', 'manual', %s) RETURNING id", (u(EA), u(U1))); ev = cur.fetchone()[0]
    cur.execute("INSERT INTO evidencia_archivo (empresa_id, evidencia_id, version, nombre, mime, bytes, sha256, uri) VALUES (%s,%s,1,'guia.pdf','application/pdf',100,%s,'s3://x')", (u(EA), ev, 'a' * 64))
    d = doc(cur); cur.execute("INSERT INTO conteo (empresa_id, documento_id, almacen_id, estado) SELECT %s, %s, id, 'abierto' FROM almacen WHERE empresa_id=%s AND codigo='MP'", (u(EA), d, u(EA))); c.commit()
    r1 = espera_error(c, "UPDATE evidencia_archivo SET uri='s3://y' WHERE evidencia_id=%s", (ev,), 'NX003', setup=lambda k: ctx(k))
    r2 = espera_error(c, "INSERT INTO evidencia_archivo (empresa_id, evidencia_id, version, nombre, mime, bytes, sha256, uri) VALUES (%s,%s,2,'x','x',1,'NO-HEX','s3://x')", (u(EA), ev), 'sha256_check', setup=lambda k: ctx(k))
    return f'{r1}; {r2}; conteo creado'


@prueba('T56', '196, 197', 'Jerarquía de cuentas: el padre es prefijo y de menor nivel; nivel = dígitos')
def _(c):
    cur = c.cursor(); ctx(cur)
    n = escalar(cur, "SELECT nivel FROM cuenta WHERE codigo='633301'")
    assert n == 6
    return espera_error(c, "INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo) VALUES (%s,'634101','x','deudora','633')", (u(EA),), 'cuenta_check', setup=lambda k: ctx(k)) + '; nivel 6 calculado'


# ------------------------------------------------------------------ Concurrencia (dos sesiones reales)
def concurrentes(fns):
    errores, hilos = [None] * len(fns), []
    barrera = threading.Barrier(len(fns))
    def correr(i, fn):
        c = conn_app()
        try:
            barrera.wait(); fn(c); c.commit()
        except Exception as ex:  # noqa: BLE001
            c.rollback(); errores[i] = str(ex).split('\n')[0]
        finally:
            c.close()
    for i, fn in enumerate(fns):
        h = threading.Thread(target=correr, args=(i, fn)); hilos.append(h); h.start()
    for h in hilos:
        h.join()
    return errores


@prueba('T48', '141, 243 (I8)', 'Dos transferencias simultáneas de 60 sobre un saldo de 100: una se rechaza')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur); p = objeto(cur, 'partida', 'P-T48'); o1 = objeto(cur, 'op', 'OP-T48a'); o2 = objeto(cur, 'op', 'OP-T48b')
    acumular(cur, 't48-a', d, p, 'material', 100); c.commit()
    def tr(dest, clave):
        def f(k):
            x = k.cursor(); ctx(x)
            x.execute("SELECT costo_transferir(%s,'transferencia',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s)",
                      (clave, d, p, Json([{'objeto': str(dest), 'importe': 60}])))
            time.sleep(0.3)
        return f
    err = concurrentes([tr(o1, 't48-1'), tr(o2, 't48-2')])
    cur = c.cursor(); ctx(cur); s = escalar(cur, "SELECT costo_saldo(%s)", (p,)); c.commit()
    assert sum(e is not None for e in err) == 1 and 'NX068' in [e for e in err if e][0] and s == 40, (err, s)
    return f'una pasa, otra NX068; saldo final 40'


@prueba('T49', '169, 243', 'Dos consumos simultáneos de 60 kg sobre 100 kg: uno se rechaza')
def _(c):
    cur = c.cursor(); ctx(cur); l = lote(cur, 'L-T49'); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T49')
    cur.execute("SELECT inv_registrar('t49-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,100,'KGM',1000,'2026-11-10')", (d, l, u1)); c.commit()
    def cons(clave):
        def f(k):
            x = k.cursor(); ctx(x)
            x.execute("SELECT inv_registrar(%s,%s,NULL,'consumo',%s,%s,NULL,%s,60,'KGM',NULL,'2026-11-10')", (clave, d, l, u1, o)); mv = x.fetchone()[0]
            x.execute("SELECT costo_acumular(%s,%s,NULL,'2026-11','consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),600,60,%s)", (clave + 'k', d, mv, o, mv))
            time.sleep(0.3)
        return f
    err = concurrentes([cons('t49-1'), cons('t49-2')])
    cur = c.cursor(); ctx(cur); q = escalar(cur, "SELECT cantidad_base FROM existencia WHERE lote_id=%s", (l,)); c.commit()
    assert sum(e is not None for e in err) == 1 and 'NX082' in [e for e in err if e][0] and q == 40, (err, q)
    return 'uno pasa, otro NX082; quedan 40 kg'


@prueba('T50', '152', 'Dos sesiones crean A→B y B→A al mismo tiempo: no se forma el ciclo')
def _(c):
    cur = c.cursor(); ctx(cur); x1 = objeto(cur, 'proyecto', 'X1-T50'); x2 = objeto(cur, 'proyecto', 'X2-T50'); c.commit()
    def per(h, p):
        def f(k):
            x = k.cursor(); ctx(x)
            x.execute("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), h, p)); time.sleep(0.3)
        return f
    err = concurrentes([per(x1, x2), per(x2, x1)])
    assert sum(e is not None for e in err) == 1 and 'NX057' in [e for e in err if e][0], err
    return 'una pasa, la otra NX057 (bloqueo consultivo por empresa)'


@prueba('T51', '128', 'Dos confirmaciones simultáneas obtienen números distintos y consecutivos')
def _(c):
    cur = c.cursor(); ctx(cur); d1 = doc(cur); d2 = doc(cur); c.commit()
    def conf(dd):
        def f(k):
            x = k.cursor(); ctx(x); x.execute("SELECT documento_transicionar(%s,'confirmado','C001')", (dd,)); time.sleep(0.2)
        return f
    err = concurrentes([conf(d1), conf(d2)])
    cur = c.cursor(); ctx(cur); n = sorted(escalar(cur, "SELECT numero FROM documento WHERE id=%s", (x,)) for x in (d1, d2)); c.commit()
    assert err == [None, None] and n == [1, 2], (err, n)
    return f'números {n}'


@prueba('T41', '220', 'Cierre de periodo concurrente con una contabilización: el cierre espera y luego bloquea')
def _(c):
    a = conn_admin(); k = a.cursor(); k.execute("INSERT INTO periodo_contable VALUES (%s,'2027-01','abierto') ON CONFLICT DO NOTHING", (u(EA),)); a.commit(); a.close()
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', fecha='2027-01-05'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1"); c.commit()
    orden = []
    def contabilizar(k):
        x = k.cursor(); ctx(x)
        x.execute("SELECT asiento_registrar('t41',%s,NULL,NULL,'2027-01-05','manual','concurrente',%s)", (d, lineas(('633301', 10, 0, None, None, 'COS'), ('421201', 0, 10, 'tercero', str(prov), None))))
        time.sleep(1.0); orden.append('contabilizado')
    def cerrar(k):
        time.sleep(0.3); x = k.cursor(); ctx(x); x.execute("SELECT periodo_cerrar('2027-01')"); orden.append('cerrado')
    err = concurrentes([contabilizar, cerrar])
    assert err == [None, None] and orden == ['contabilizado', 'cerrado'], (err, orden)
    r = espera_error(c, "SELECT asiento_registrar('t41b',%s,NULL,NULL,'2027-01-06','manual','tras cierre',%s)", (d, lineas(('633301', 10, 0, None, None, 'COS'), ('421201', 0, 10, 'tercero', str(prov), None))), 'NX101', setup=lambda k: ctx(k))
    return f'orden {orden}; luego {r}'


# ==================================================================================== R3 (v0.5)
from pruebas_r3_v09 import registrar_r3  # noqa: E402
from pruebas_r4_v09 import registrar_r4  # noqa: E402
registrar_r3(globals())
registrar_r4(globals())
from pruebas_r4_verificacion_v09 import registrar_r4v  # noqa: E402
registrar_r4v(globals())
from pruebas_r4_cierre_v09 import registrar_r4c  # noqa: E402
registrar_r4c(globals())
from pruebas_r4_fuente_v09 import registrar_r4f  # noqa: E402
registrar_r4f(globals())
from pruebas_motor_v10 import registrar_motor  # noqa: E402
registrar_motor(globals())


def main():
    t0 = time.time()
    r = crear_base()
    sembrar()
    for fn in PRUEBAS:
        fn()
    RESULTADOS.sort(key=lambda x: int(x['id'][1:]))
    with open(os.path.join(AQUI, 'resultados_v10.json'), 'w') as f:
        json.dump(dict(ejecutado=time.strftime('%Y-%m-%d %H:%M:%S'), segundos=round(time.time() - t0, 1),
                       postgres=subprocess.run(['sudo', '-u', 'postgres', 'psql', '-Atc', 'select version()'], capture_output=True, text=True).stdout.strip(),
                       resultados=RESULTADOS), f, ensure_ascii=False, indent=1)
    for x in RESULTADOS:
        print(f"{x['id']:4} {x['resultado']:5} {x['obs']:22} {x['detalle'][:110]}")
    ok = sum(x['resultado'] == 'PASA' for x in RESULTADOS)
    print(f'\n{ok}/{len(RESULTADOS)} pasan')
    sys.exit(0 if ok == len(RESULTADOS) else 1)


if __name__ == '__main__':
    main()
