"""v0.8: copia de pruebas_r4_v07.py; declarar usa documento_linea_declarar (384) con valorización (383).

Pruebas de las observaciones críticas de R4 sobre el DDL v0.7 (copia de pruebas_r4_v06.py; T102 y T103 declaran
las líneas económicas del documento, 370 y 374) (367, 368, 370, 371, 377).

Positivas, negativas y concurrentes. Se registran sobre el arnés de pruebas_ddl_v06.py.
"""
import threading
import time
import uuid

import psycopg2

EC, UC, U4 = uuid.UUID(int=0xC1C), uuid.UUID(int=0xC0C), uuid.UUID(int=0x104)



def declarar(k, d, efecto, concepto, linea, cantidad, importe, valorizacion=None, fuente=None, modulo=None):
    """Línea económica del documento (370, 374, 383, 384): la declara el módulo dueño por documento_linea_declarar,
    con su forma de valorizar y su operación fuente (por defecto, una fuente determinista de la línea)."""
    k.execute("SELECT t.modulo FROM documento x JOIN tipo_documento t ON t.empresa_id = x.empresa_id AND t.id = x.tipo_documento_id WHERE x.id=%s", (d,))
    m = k.fetchone()[0]
    k.execute("SELECT documento_linea_declarar(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
              (modulo or m, d, efecto, concepto, linea, valorizacion or ('declarada' if importe is not None else 'motor'), cantidad, importe,
               f'{m}.prueba', fuente or fuente_linea(d, efecto, concepto, linea)))


def fuente_linea(d, efecto, concepto, linea):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f'{d}:{efecto}:{concepto}:{linea}'))

def registrar_r4(g):
    prueba, espera_error, ctx, aprobar = g['prueba'], g['espera_error'], g['ctx'], g['aprobar']
    doc, objeto, lote, ubic, escalar, lineas, Json = g['doc'], g['objeto'], g['lote'], g['ubic'], g['escalar'], g['lineas'], g['Json']
    conn_app, conn_admin, concurrentes, token = g['conn_app'], g['conn_admin'], g['concurrentes'], g['token']
    EA, U1, U2, U3, u, CLAVE = g['EA'], g['U1'], g['U2'], g['U3'], g['u'], g['CLAVE']
    g['RUC'][EC] = '20100000003'; g['CORREO'][UC] = 'uc@c.pe'; g['CORREO'][U4] = 'u4@a.pe'

    def admin(sql, args=(), uno=False):
        a = conn_admin(); k = a.cursor(); k.execute(sql, args)
        r = k.fetchone() if uno else None
        a.commit(); a.close()
        return r[0] if r else None

    def preparar_seguridad():
        """Rol 'seguridad' (seguridad.rol.administrar) para U2 y U3; usuario U4 sin roles en A."""
        if admin("SELECT count(*) FROM rol WHERE empresa_id=%s AND codigo='seguridad'", (u(EA),), True):
            return
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO usuario (id, correo, nombre, clave_hash) VALUES (%s,'u4@a.pe','u4',crypt(%s, gen_salt('bf',4)))", (u(U4), CLAVE.format('u4@a.pe')))
        k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,'seguridad') RETURNING id", (u(EA),)); r = k.fetchone()[0]
        k.execute("INSERT INTO rol_permiso VALUES (%s,%s,'seguridad.rol.administrar'),(%s,%s,'configuracion.periodo.reabrir')", (u(EA), r, u(EA), r))
        k.execute("INSERT INTO usuario_empresa_rol VALUES (%s,%s,%s),(%s,%s,%s)", (u(EA), u(U2), r, u(EA), u(U3), r))
        a.commit(); a.close()

    def preparar_ec(estado_contabilidad):
        """Empresa C con Contabilidad en el estado pedido; usuario UC con permisos de operación, plan, plantillas y licencia."""
        if not admin("SELECT count(*) FROM empresa WHERE id=%s", (u(EC),), True):
            a = conn_admin(); k = a.cursor(); e = u(EC)
            k.execute("INSERT INTO empresa (id, ruc, razon_social) VALUES (%s,'20100000003','Empresa C')", (e,))
            k.execute("INSERT INTO usuario (id, correo, nombre, clave_hash) VALUES (%s,'uc@c.pe','uc',crypt(%s, gen_salt('bf',4)))", (u(UC), CLAVE.format('uc@c.pe')))
            k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,'operador') RETURNING id", (e,)); r = k.fetchone()[0]
            for p in ('documentos.documento.confirmar', 'contabilidad.periodo.cerrar', 'contabilidad.plan.administrar', 'contabilidad.plantilla.administrar',
                      'plataforma.licencia.administrar', 'contabilidad.asiento.extornar', 'contabilidad.asiento.registrar'):
                k.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (e, r, p))
            k.execute("INSERT INTO usuario_empresa_rol VALUES (%s,%s,%s)", (e, u(UC), r))
            k.execute("INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, vigencia) VALUES (%s,'contabilidad','contable','activo','[2026-01-01,)')", (e,))
            k.execute("INSERT INTO periodo_contable VALUES (%s,'2026-11','abierto')", (e,))
            for cod, nom, nat, anexo, cc in (('63', 'Servicios', 'deudora', None, False), ('633', 'Producción encargada', 'deudora', None, False),
                                             ('633301', 'Producción encargada a terceros', 'deudora', None, False), ('10', 'Efectivo', 'deudora', None, False),
                                             ('104', 'Cuentas corrientes', 'deudora', None, False), ('104101', 'Banco', 'deudora', None, False)):
                k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo, pide_centro_costo) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                          (e, cod, nom, nat, None if len(cod) == 2 else cod[:2] if len(cod) == 3 else cod[:3], anexo, cc))
            k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos) VALUES (%s,'AS','contabilidad','{asiento}') RETURNING id", (e,)); t = k.fetchone()[0]
            k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','documentos.documento.confirmar',false)", (e, t))
            k.execute("UPDATE tipo_documento SET maquina_publicada=1 WHERE id=%s", (t,))
            a.commit(); a.close()
        admin("UPDATE modulo_empresa SET estado=%s WHERE empresa_id=%s AND modulo='contabilidad'", (estado_contabilidad, u(EC)))

    def asiento_ec(clave, d):
        return ("SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','asiento C',%s)",
                (clave, d, lineas(('633301', 10, 0, None, None, None), ('104101', 0, 10, None, None, None))))

    # ============================================================ 368
    @prueba('T97', '368', 'Credenciales nulas, vacías o con hash vacío nunca autentican')
    def _(c):
        admin("INSERT INTO usuario (id, correo, nombre, clave_hash) VALUES (gen_random_uuid(),'sinclave@a.pe','sin clave','') ON CONFLICT DO NOTHING")
        admin("INSERT INTO usuario_empresa_rol SELECT %s, id, (SELECT id FROM rol WHERE empresa_id=%s AND codigo='consulta') FROM usuario WHERE correo='sinclave@a.pe' ON CONFLICT DO NOTHING", (u(EA), u(EA)))
        casos = [("u1@a.pe", None), (None, None), (None, "clave-de-prueba-u1@a.pe"), ("", ""), ("u1@a.pe", ""),
                 ("sinclave@a.pe", None), ("sinclave@a.pe", "cualquier-clave"), ("u1@a.pe", "clave-errada-123")]
        res = [espera_error(c, "SELECT sesion_abrir(%s,%s,'20100000001')", caso, 'NX004') for caso in casos]
        res.append(espera_error(c, "SELECT sesion_abrir('u1@a.pe',%s,NULL)", ('clave-de-prueba-u1@a.pe',), 'NX004'))
        k = c.cursor(); k.execute("SELECT sesion_abrir('u1@a.pe','clave-de-prueba-u1@a.pe','20100000001')"); t = k.fetchone()[0]; c.commit()
        assert len(t) == 64 and all(r.startswith('rechazado') for r in res)
        return f'{len(res)} combinaciones nulas o inválidas rechazadas (NX004); la credencial válida abre sesión'

    # ============================================================ 367
    @prueba('T98', '367', 'La aplicación no escribe roles, permisos, asignaciones, licencias ni periodos de forma directa')
    def _(c):
        rol = admin("SELECT id FROM rol WHERE empresa_id=%s AND codigo='operador'", (u(EA),), True)
        casos = [("INSERT INTO rol_permiso VALUES (%s,%s,'documentos.documento.anular')", (u(EA), rol)),
                 ("INSERT INTO usuario_empresa_rol VALUES (%s,%s,%s)", (u(EA), u(U3), rol)),
                 ("DELETE FROM usuario_empresa_rol WHERE empresa_id=%s AND usuario_id=%s", (u(EA), u(U2))),
                 ("INSERT INTO rol (empresa_id, codigo) VALUES (%s,'directo')", (u(EA),)),
                 ("UPDATE modulo_empresa SET estado='activo' WHERE empresa_id=%s", (u(EA),)),
                 ("UPDATE periodo_contable SET estado='abierto' WHERE empresa_id=%s", (u(EA),)),
                 ("UPDATE periodo_operativo SET estado='abierto' WHERE empresa_id=%s", (u(EA),))]
        res = [espera_error(c, sql, args, 'permission denied', setup=lambda k: ctx(k)) for sql, args in casos]
        return f'{len(res)} escrituras directas rechazadas por privilegio'

    @prueba('T99', '367', 'Roles por función: permiso, sin autoasignación ni autoampliación, aprobación para lo sensible')
    def _(c):
        preparar_seguridad()
        r1 = espera_error(c, "SELECT rol_crear('cajero')", (), 'NX011', setup=lambda k: ctx(k, EA, U1))
        cur = c.cursor(); ctx(cur, EA, U2); cur.execute("SELECT rol_crear('cajero')"); caj = cur.fetchone()[0]
        cur.execute("SELECT rol_permiso_otorgar(%s,'documentos.documento.confirmar')", (caj,)); c.commit()
        seg = admin("SELECT id FROM rol WHERE empresa_id=%s AND codigo='seguridad'", (u(EA),), True)
        r2 = espera_error(c, "SELECT rol_permiso_otorgar(%s,'costos.periodo.cerrar')", (seg,), 'NX012', setup=lambda k: ctx(k, EA, U2))
        r3 = espera_error(c, "SELECT usuario_rol_asignar(%s,%s)", (u(U2), caj), 'NX012', setup=lambda k: ctx(k, EA, U2))
        r4 = espera_error(c, "SELECT rol_permiso_otorgar(%s,'documentos.documento.anular')", (caj,), 'NX035', setup=lambda k: ctx(k, EA, U2))
        ap = aprobar('seguridad.rol.administrar', caj, f'otorgar:{caj}:documentos.documento.anular', 'anular duplicados', usuario=U3)
        cur = c.cursor(); ctx(cur, EA, U2); cur.execute("SELECT rol_permiso_otorgar(%s,'documentos.documento.anular',%s)", (caj, ap)); c.commit()
        r5 = espera_error(c, "SELECT usuario_rol_asignar(%s,%s)", (u(U4), caj), 'NX035', setup=lambda k: ctx(k, EA, U2))
        ap2 = aprobar('seguridad.rol.administrar', caj, f'asignar:{U4}:{caj}', 'nuevo cajero', usuario=U3)
        cur = c.cursor(); ctx(cur, EA, U2); cur.execute("SELECT usuario_rol_asignar(%s,%s,%s)", (u(U4), caj, ap2)); c.commit()
        n = escalar(cur, "SELECT count(*) FROM auditoria WHERE tabla IN ('rol_permiso','usuario_empresa_rol') AND usuario_id=%s", (u(U2),)); c.commit()
        assert n >= 3, n
        return (f'sin permiso {r1}; ampliar su propio rol {r2}; asignarse un rol {r3}; permiso sensible sin aprobación {r4}; con aprobación de U3 pasa; '
                f'asignar rol con permiso sensible sin aprobación {r5}; con aprobación pasa; {n} cambios auditados')

    @prueba('T100', '367', 'Configuración sensible solo con su permiso; periodo cerrado se reabre solo con aprobación')
    def _(c):
        preparar_seguridad()
        res = [espera_error(c, "INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo) VALUES (%s,'633302','x','deudora','633')", (u(EA),), 'NX011', setup=lambda k: ctx(k, EA, U3)),
               espera_error(c, "UPDATE tipo_documento SET efectos='{}' WHERE empresa_id=%s", (u(EA),), 'NX011', setup=lambda k: ctx(k, EA, U3)),
               espera_error(c, "UPDATE componente_costo SET capitalizable=true WHERE empresa_id=%s", (u(EA),), 'NX011', setup=lambda k: ctx(k, EA, U3)),
               espera_error(c, "INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo) VALUES (%s,'nuevo_tipo','costos')", (u(EA),), 'NX011', setup=lambda k: ctx(k, EA, U3))]
        admin("INSERT INTO periodo_operativo VALUES (%s,'costos','2025-01','cerrado') ON CONFLICT DO NOTHING", (u(EA),))
        res.append(espera_error(c, "SELECT periodo_reabrir('costos','2025-01',%s,'corrección de inventario')", (str(uuid.uuid4()),), 'NX035', setup=lambda k: ctx(k, EA, U2)))
        ap = aprobar('configuracion.periodo.reabrir', EA, 'reabrir-periodo:costos:2025-01:corrección de inventario', 'corrección de inventario', usuario=U3)
        cur = c.cursor(); ctx(cur, EA, U2); cur.execute("SELECT periodo_reabrir('costos','2025-01',%s,'corrección de inventario')", (ap,))
        est = escalar(cur, "SELECT estado FROM periodo_operativo WHERE empresa_id=%s AND periodo='2025-01'", (u(EA),)); c.commit()
        assert est == 'abierto'
        return '; '.join(res) + '; con aprobación de U3 el periodo se reabre'

    @prueba('T101', '367, 276', 'Dos administradores asignan a la vez roles incompatibles al mismo usuario: una asignación se rechaza')
    def _(c):
        preparar_seguridad()
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,'registra_ajuste'),(%s,'aprueba_ajuste') RETURNING id", (u(EA), u(EA))); rr, ra = [x[0] for x in k.fetchall()]
        k.execute("INSERT INTO rol_permiso VALUES (%s,%s,'inventario.ajuste.registrar'),(%s,%s,'inventario.ajuste.aprobar')", (u(EA), rr, u(EA), ra)); a.commit(); a.close()
        ap = aprobar('seguridad.rol.administrar', ra, f'asignar:{U4}:{ra}', 'aprobador de ajustes', usuario=U2)
        def asignar(usuario, rol, apr):
            def f(kk):
                x = kk.cursor(); ctx(x, EA, usuario); x.execute("SELECT usuario_rol_asignar(%s,%s,%s)", (u(U4), rol, apr)); time.sleep(0.4)
            return f
        err = concurrentes([asignar(U2, rr, None), asignar(U3, ra, ap)])
        e = [x for x in err if x]
        assert len(e) == 1 and 'NX010' in e[0], err
        return 'una asignación pasa; la otra NX010 (la verificación se serializa por empresa)'

    # ============================================================ 370
    @prueba('T102', '370', 'Efectos obligatorios íntegros: evento del tipo declarado, efectos ligados al documento, kárdex y libro iguales a contabilidad')
    def _(c):
        a = conn_admin(); k = a.cursor(); e = u(EA)
        if not escalar(k, "SELECT count(*) FROM tipo_documento WHERE empresa_id=%s AND codigo='TX'", (e,)):
            for cod, nom, anexo in (('24', 'Materias primas', None), ('241', 'MP manufactura', None), ('241101', 'Hilo', None),
                                    ('23', 'Productos en proceso', None), ('231', 'PP manufactura', None), ('231201', 'OP en corte', 'objeto_costo')):
                k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo) VALUES (%s,%s,%s,'deudora',%s,%s) ON CONFLICT DO NOTHING",
                          (e, cod, nom, None if len(cod) == 2 else cod[:2] if len(cod) == 3 else cod[:3], anexo))
            k.execute("INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_existencia) SELECT %s, id, '241101' FROM rubro WHERE empresa_id=%s AND codigo='HIL'", (e, e))
            k.execute("""INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos, eventos_confirmacion)
                         VALUES (%s,'TX','almacenes','{evento,kardex,costo,asiento}','{almacen.ingreso}') RETURNING id""", (e,)); t = k.fetchone()[0]
            k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','documentos.documento.confirmar',false)", (e, t))
            k.execute("UPDATE tipo_documento SET maquina_publicada=1 WHERE id=%s", (t,))
        a.commit(); a.close()
        pv = None
        def flujo(k, tipo_ev='almacen.ingreso', ev_kardex=True, cargo_241=100, cargo_op=7):
            nonlocal pv
            d = doc(k, 'TX'); l = lote(k, f'L-T102-{uuid.uuid4().hex[:6]}'); u1 = ubic(k); o = objeto(k, 'op', f'OP-T102-{uuid.uuid4().hex[:6]}')
            k.execute("SELECT evento_publicar(%s,1,'doc',%s,%s,'{}'::jsonb,ARRAY[]::text[])", (tipo_ev, d, d)); ev = k.fetchone()[0]
            declarar(k, d, 'kardex', 'ing', 1, 10, 100); declarar(k, d, 'costo', 'flete', 1, None, 7); declarar(k, d, 'asiento', 'total', 1, None, cargo_241 + cargo_op)
            k.execute("SELECT inv_registrar('ing',%s,%s,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, ev if ev_kardex else None, l, u1))
            # v0.8 (384): la acumulación nace de la operación fuente declarada en la línea de costo
            k.execute("SELECT costo_acumular('flete',%s,%s,'2026-11','compra',%s,%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),7)", (d, ev, fuente_linea(d, 'costo', 'flete', 1), o))
            if pv is None:
                k.execute("SELECT v.id FROM plantilla_version v JOIN plantilla_asiento p ON p.id=v.plantilla_id WHERE v.empresa_id=%s AND v.publicada LIMIT 1", (u(EA),)); pv = k.fetchone()[0]
            prov = escalar(k, "SELECT id FROM tercero LIMIT 1")
            ls = Json([{'cuenta': '241101', 'cargo': cargo_241}, {'cuenta': '231201', 'cargo': cargo_op, 'anexo_tipo': 'objeto_costo', 'anexo_id': str(o)},
                       {'cuenta': '421201', 'abono': cargo_241 + cargo_op, 'anexo_tipo': 'tercero', 'anexo_id': str(prov)}])
            k.execute("SELECT asiento_registrar(%s,%s,%s,%s,'2026-11-10','automatico','ingreso TX',%s)", (f'tx-{uuid.uuid4()}', d, ev, pv, ls))
            k.execute("SELECT documento_transicionar(%s,'confirmado','X001')", (d,))
        r1 = espera_error(c, "SELECT 1", (), 'NX120', setup=lambda k: (ctx(k), flujo(k, tipo_ev='almacen.otro')), commit=True)
        r2 = espera_error(c, "SELECT 1", (), 'NX121', setup=lambda k: (ctx(k), flujo(k, ev_kardex=False)), commit=True)
        r3 = espera_error(c, "SELECT 1", (), 'NX122', setup=lambda k: (ctx(k), flujo(k, cargo_241=90)), commit=True)
        r4 = espera_error(c, "SELECT 1", (), 'NX122', setup=lambda k: (ctx(k), flujo(k, cargo_op=8)), commit=True)
        cur = c.cursor(); ctx(cur); flujo(cur); c.commit()
        return f'evento de otro tipo {r1}; kárdex sin evento {r2}; kárdex 100 vs 241101 90 {r3}; libro 7 vs 231201 8 {r4}; íntegro: confirma'

    # ============================================================ 371
    @prueba('T103', '371', 'Una sola regla de obligación contable: el histórico confirmado después de activar exige asiento con fecha ≥ corte')
    def _(c):
        admin("INSERT INTO periodo_contable VALUES (%s,'2026-10','abierto') ON CONFLICT DO NOTHING", (u(EA),))
        if not admin("SELECT count(*) FROM tipo_documento WHERE empresa_id=%s AND codigo='HX'", (u(EA),), True):
            a = conn_admin(); k = a.cursor()
            k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos) VALUES (%s,'HX','contabilidad','{asiento}') RETURNING id", (u(EA),)); t = k.fetchone()[0]
            k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','documentos.documento.confirmar',false)", (u(EA), t))
            k.execute("UPDATE tipo_documento SET maquina_publicada=1 WHERE id=%s", (t,)); a.commit(); a.close()
        def flujo(k, fecha_asiento=None):
            d = doc(k, 'HX', fecha='2026-10-20'); k.execute("SELECT documento_transicionar(%s,'confirmado','H101')", (d,))
            if fecha_asiento:
                declarar(k, d, 'asiento', 'total', 1, None, 5)
                k.execute("SELECT evento_publicar('contabilidad.historico',1,'doc',%s,%s,'{}'::jsonb,ARRAY[]::text[])", (d, d)); ev = k.fetchone()[0]
                pv = escalar(k, "SELECT id FROM plantilla_version WHERE empresa_id=%s AND publicada LIMIT 1", (u(EA),)); prov = escalar(k, "SELECT id FROM tercero LIMIT 1")
                k.execute("SELECT asiento_registrar(%s,%s,%s,%s,%s,'automatico','histórico',%s)",
                          (f'hx-{uuid.uuid4()}', d, ev, pv, fecha_asiento, lineas(('633301', 5, 0, None, None, 'COS'), ('421201', 0, 5, 'tercero', str(prov), None))))
            return d
        r1 = espera_error(c, "SELECT 1", (), 'NX120', setup=lambda k: (ctx(k), flujo(k)), commit=True)
        r2 = espera_error(c, "SELECT 1", (), 'NX111', setup=lambda k: (ctx(k), flujo(k, '2026-10-25')), commit=True)
        cur = c.cursor(); ctx(cur); d = flujo(cur, '2026-11-02'); c.commit()
        cur.execute("SELECT (contabilidad_regla(%s,%s)).*", (u(EA), d)); r = cur.fetchone(); c.commit()
        assert r[0] is True and str(r[1]) == '2026-11-01', r
        return f'sin asiento {r1} (la confirmación usa la misma regla que el asiento); asiento del 25/10 {r2}; asiento del 02/11 confirma; regla: exigible, fecha mínima 2026-11-01'

    # ============================================================ 377
    @prueba('T104', '377, 371', 'Contabilidad suspendida: ninguna escritura contable, y la confirmación deja de exigir asiento (misma regla)')
    def _(c):
        preparar_ec('suspendido')
        cur = c.cursor(); ctx(cur, EC, UC); d = doc(cur, 'AS', empresa=EC); c.commit()
        res = [espera_error(c, *asiento_ec('c1', d), 'NX130', setup=lambda k: ctx(k, EC, UC)),
               espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, glosa) VALUES (%s,'c2',decode(repeat('ab',32),'hex'),%s,'2026-11','2026-11-10','manual','directo')",
                            (u(EC), d), 'NX130', setup=lambda k: ctx(k, EC, UC)),
               espera_error(c, "INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo) VALUES (%s,'104102','Banco 2','deudora','104')", (u(EC),), 'NX130', setup=lambda k: ctx(k, EC, UC)),
               espera_error(c, "INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,'venta.reconocida')", (u(EC),), 'NX130', setup=lambda k: ctx(k, EC, UC)),
               espera_error(c, "SELECT periodo_cerrar('2026-11')", (), 'NX130', setup=lambda k: ctx(k, EC, UC))]
        cur = c.cursor(); ctx(cur, EC, UC); cur.execute("SELECT documento_transicionar(%s,'confirmado','A001')", (d,)); c.commit()
        n = escalar(cur, "SELECT count(*) FROM asiento WHERE empresa_id=%s", (u(EC),)); c.commit()
        assert n == 0
        return '; '.join(res) + '; el documento con efecto asiento confirma sin asiento porque la regla única lo declara no exigible'

    @prueba('T105', '377', 'Suspensión concurrente con un registro contable: el registro espera y se rechaza; en el orden inverso la suspensión espera')
    def _(c):
        preparar_ec('activo')
        cur = c.cursor(); ctx(cur, EC, UC); d1 = doc(cur, 'AS', empresa=EC); d2 = doc(cur, 'AS', empresa=EC); c.commit()
        orden = []
        def suspender(espera):
            def f(k):
                time.sleep(espera); x = k.cursor(); ctx(x, EC, UC); x.execute("SELECT modulo_suspender('contabilidad','prueba de concurrencia',true)"); orden.append('suspendido'); time.sleep(0.8)
            return f
        def registrar(dd, clave, espera):
            def f(k):
                time.sleep(espera); x = k.cursor(); ctx(x, EC, UC); x.execute(*asiento_ec(clave, dd)); orden.append('registrado'); time.sleep(0.8)
            return f
        e1 = concurrentes([suspender(0), registrar(d1, 'k1', 0.3)])
        n1 = admin("SELECT count(*) FROM asiento WHERE empresa_id=%s", (u(EC),), True)
        admin("UPDATE modulo_empresa SET estado='activo' WHERE empresa_id=%s AND modulo='contabilidad'", (u(EC),))
        orden2 = list(orden); orden.clear()
        e2 = concurrentes([registrar(d2, 'k2', 0), suspender(0.3)])
        n2 = admin("SELECT count(*) FROM asiento WHERE empresa_id=%s", (u(EC),), True)
        admin("UPDATE modulo_empresa SET estado='activo' WHERE empresa_id=%s AND modulo='contabilidad'", (u(EC),))
        assert e1[0] is None and 'NX130' in (e1[1] or '') and n1 == 0, (e1, n1)
        assert e2 == [None, None] and orden == ['registrado', 'suspendido'] and n2 == 1, (e2, orden, n2)
        return 'suspensión primero → el registro espera la fila de licencia y se rechaza (NX130), 0 asientos; registro primero → la suspensión espera y llega después, 1 asiento'

    @prueba('T106', 'fase 2 (autorización contable)', 'Registrar a mano y extornar exigen su permiso, por función o por INSERT directo')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); p = str(escalar(cur, "SELECT id FROM tercero LIMIT 1"))
        cur.execute("SELECT asiento_registrar('t106',%s,NULL,NULL,'2026-11-10','manual','con permiso',%s)", (d, lineas(('633301', 3, 0, None, None, 'COS'), ('421201', 0, 3, 'tercero', p, None)))); a = cur.fetchone()[0]; c.commit()
        r1 = espera_error(c, "SELECT asiento_registrar('t106b',%s,NULL,NULL,'2026-11-10','manual','sin permiso',%s)",
                          (d, lineas(('633301', 3, 0, None, None, 'COS'), ('421201', 0, 3, 'tercero', p, None))), 'NX011', setup=lambda k: ctx(k, EA, U3))
        r2 = espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, glosa) VALUES (%s,'t106c',decode(repeat('ab',32),'hex'),%s,'2026-11','2026-11-10','manual','directo')",
                          (u(EA), d), 'NX011', setup=lambda k: ctx(k, EA, U3))
        r3 = espera_error(c, "SELECT asiento_extornar(%s,'t106-ext','2026-11-12','extorno sin permiso')", (a,), 'NX011', setup=lambda k: ctx(k, EA, U3))
        return f'usuario de consulta: registrar {r1}; INSERT directo {r2}; extornar {r3}; con permiso registra'
