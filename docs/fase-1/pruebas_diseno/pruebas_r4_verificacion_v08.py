"""v0.8: copia de pruebas_r4_verificacion_v07.py; declarar usa documento_linea_declarar (384). T107: cambiar una línea ya no llega al trigger (NX124) porque la aplicación no tiene UPDATE sobre documento_linea: se rechaza por privilegio.

Pruebas de la verificación del cierre de R4 (24/11/2026) y de las observaciones 369–382 sobre el DDL v0.7.

T107–T111 completan la evidencia de las críticas que el revisor dejó como parciales (370, 371, 377); T112–T116
prueban 376, 375, 373, 372 y 369; T117 y T118 completan 368 y 367. Positivas, negativas y concurrentes, con
sesiones reales como nexia_app. Se registran sobre el arnés de pruebas_ddl_v07.py.
"""
import threading
import time
import uuid

ED, EF1, EF2, EG = uuid.UUID(int=0xED), uuid.UUID(int=0xEF1), uuid.UUID(int=0xEF2), uuid.UUID(int=0xE6)
UD, UF1, UF2, UG, UG2 = uuid.UUID(int=0xD0D), uuid.UUID(int=0xF01), uuid.UUID(int=0xF02), uuid.UUID(int=0x606), uuid.UUID(int=0x6062)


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


def registrar_r4v(g):
    prueba, espera_error, ctx, aprobar = g['prueba'], g['espera_error'], g['ctx'], g['aprobar']
    doc, objeto, lote, ubic, escalar, lineas, acumular = g['doc'], g['objeto'], g['lote'], g['ubic'], g['escalar'], g['lineas'], g['acumular']
    conn_app, conn_admin, concurrentes = g['conn_app'], g['conn_admin'], g['concurrentes']
    EA, U1, U2, U3, u, CLAVE, RUC, CORREO = g['EA'], g['U1'], g['U2'], g['U3'], g['u'], g['CLAVE'], g['RUC'], g['CORREO']

    def admin(sql, args=(), uno=False):
        a = conn_admin(); k = a.cursor(); k.execute(sql, args)
        r = k.fetchone() if uno else None
        a.commit(); a.close()
        return r[0] if r else None

    def empresa(e, ruc, usuarios, permisos, contabilidad=None, corte=None):
        """Empresa de prueba: usuarios con roles, plan mínimo, periodos 2026-10 (cerrado) y 2026-11 (abierto), plantilla
        publicada, tipo AS con efecto asiento y Contabilidad en el estado pedido (None = no contratada)."""
        RUC[e] = ruc
        for uid, correo, _ in usuarios:
            CORREO[uid] = correo
        if admin("SELECT count(*) FROM empresa WHERE id=%s", (u(e),), True):
            return
        a = conn_admin(); k = a.cursor(); x = u(e)
        k.execute("SELECT set_config('app.origen','migracion',true)")
        k.execute("INSERT INTO empresa (id, ruc, razon_social) VALUES (%s,%s,%s)", (x, ruc, f'Empresa {ruc}'))
        roles = {}
        for rol, ps in permisos.items():
            k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,%s) RETURNING id", (x, rol)); roles[rol] = k.fetchone()[0]
            for p in ps:
                k.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (x, roles[rol], p))
        for uid, correo, rol in usuarios:
            k.execute("INSERT INTO usuario (id, correo, nombre, clave_hash) VALUES (%s,%s,%s,crypt(%s, gen_salt('bf',4))) ON CONFLICT DO NOTHING", (u(uid), correo, correo, CLAVE.format(correo)))
            k.execute("INSERT INTO usuario_empresa_rol VALUES (%s,%s,%s)", (x, u(uid), roles[rol]))
        for cod, nom, nat, anexo in (('10', 'Efectivo', 'deudora', None), ('104', 'Cuentas corrientes', 'deudora', None), ('104101', 'Banco', 'deudora', None),
                                     ('104102', 'Banco 2', 'deudora', None), ('63', 'Servicios', 'deudora', None), ('633', 'Producción encargada', 'deudora', None),
                                     ('633301', 'Producción encargada a terceros', 'deudora', None), ('42', 'Proveedores', 'acreedora', None),
                                     ('421', 'Facturas por pagar', 'acreedora', None), ('421201', 'Facturas emitidas', 'acreedora', 'tercero')):
            k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo) VALUES (%s,%s,%s,%s,%s,%s)",
                      (x, cod, nom, nat, None if len(cod) == 2 else cod[:2] if len(cod) == 3 else cod[:3], anexo))
        k.execute("INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor) VALUES (%s,'6','20999999991','Proveedor',true)", (x,))
        k.execute("INSERT INTO periodo_contable VALUES (%s,'2026-10','cerrado'),(%s,'2026-11','abierto')", (x, x))
        k.execute("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,'contabilidad.historico') RETURNING id", (x,)); p = k.fetchone()[0]
        k.execute("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia, publicada) VALUES (%s,%s,1,'[2026-01-01,)',true)", (x, p))
        k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos) VALUES (%s,'AS','contabilidad','{asiento}') RETURNING id", (x,)); t = k.fetchone()[0]
        k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','documentos.documento.confirmar',false)", (x, t))
        k.execute("UPDATE tipo_documento SET maquina_publicada=1 WHERE id=%s", (t,))
        if contabilidad:
            k.execute("INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia) VALUES (%s,'contabilidad','contable',%s,%s,'[2026-01-01,)')",
                      (x, contabilidad, corte))
        a.commit(); a.close()

    def prov(k):
        return str(escalar(k, "SELECT id FROM tercero LIMIT 1"))

    def doc_e(k, e, fecha):
        k.execute("INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda) SELECT %s, id, %s, 'PEN' FROM tipo_documento WHERE empresa_id=%s AND codigo='AS' RETURNING id",
                  (u(e), fecha, u(e)))
        return k.fetchone()[0]

    def asiento_e(k, d, clave, fecha, importe, origen='manual', ev=None, pv=None):
        k.execute("SELECT asiento_registrar(%s,%s,%s,%s,%s,%s,'asiento de prueba',%s)",
                  (clave, d, ev, pv, fecha, origen, lineas(('633301', importe, 0, None, None, None), ('421201', 0, importe, 'tercero', prov(k), None))))
        return k.fetchone()[0]

    def regla(k, e, d):
        k.execute("SELECT exigible, fecha_minima::text, motivo FROM contabilidad_regla(%s,%s)", (u(e), d))
        return k.fetchone()

    # ------------------------------------------------------------------ 370 · documento fuente
    def preparar_tl():
        a = conn_admin(); k = a.cursor(); e = u(EA)
        for cod, nom, anexo in (('24', 'Materias primas', None), ('241', 'MP manufactura', None), ('241101', 'Hilo', None),
                                ('23', 'Productos en proceso', None), ('231', 'PP manufactura', None), ('231201', 'OP en corte', 'objeto_costo')):
            k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo) VALUES (%s,%s,%s,'deudora',%s,%s) ON CONFLICT DO NOTHING",
                      (e, cod, nom, None if len(cod) == 2 else cod[:2] if len(cod) == 3 else cod[:3], anexo))
        k.execute("INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_existencia) SELECT %s, id, '241101' FROM rubro WHERE empresa_id=%s AND codigo='HIL' ON CONFLICT DO NOTHING", (e, e))
        if not escalar(k, "SELECT count(*) FROM tipo_documento WHERE empresa_id=%s AND codigo='TL'", (e,)):
            k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos) VALUES (%s,'TL','almacenes','{kardex,costo,asiento}') RETURNING id", (e,)); t = k.fetchone()[0]
            k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','documentos.documento.confirmar',false)", (e, t))
            k.execute("UPDATE tipo_documento SET maquina_publicada=1 WHERE id=%s", (t,))
        a.commit(); a.close()

    def efectos_tl(k, d, kardex=((1, 10, 100),), costo=7, cuenta_241=None):
        """Registra kárdex por línea, el costo de flete y un asiento cuyo cargo a 241101 es la suma del kárdex (o cuenta_241)."""
        l = lote(k, f'L-TL-{uuid.uuid4().hex[:8]}'); u1 = ubic(k); o = objeto(k, 'op', f'OP-TL-{uuid.uuid4().hex[:8]}')
        for lin, cant, imp in kardex:
            k.execute("SELECT inv_registrar(%s,%s,NULL,'ingreso',%s,NULL,%s,NULL,%s,'KGM',%s,'2026-11-10')", (f'ing:{lin}', d, l, u1, cant, imp))
        acumular(k, 'flete', d, o, 'servicio', costo)
        c241 = sum(x[2] for x in kardex) if cuenta_241 is None else cuenta_241
        k.execute("SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','ingreso TL',%s)",
                  (f'tl-{uuid.uuid4()}', d, lineas(('241101', c241, 0, None, None, None), ('231201', costo, 0, 'objeto_costo', str(o), None),
                                                   ('421201', 0, c241 + costo, 'tercero', prov(k), None))))

    def filas_doc(k, d):
        return escalar(k, """SELECT (SELECT count(*) FROM documento_linea WHERE documento_id=%s) + (SELECT count(*) FROM movimiento_inventario WHERE documento_id=%s)
                                  + (SELECT count(*) FROM operacion_costo WHERE documento_id=%s) + (SELECT count(*) FROM asiento WHERE documento_id=%s)
                                  + (SELECT count(*) FROM documento_transicion WHERE documento_id=%s)""", (d, d, d, d, d))

    @prueba('T107', '370, 374', 'Integridad respecto del documento fuente: línea omitida en todos los subsistemas, importes concordantes entre sí pero distintos del documento, efectos sin línea; rechazo al commit sin efectos persistidos')
    def _(c):
        preparar_tl()
        res = []
        casos = (
            ('dos líneas declaradas, la segunda omitida en kárdex, costo y contabilidad', 'NX120',
             [('kardex', 'ing', 1, 10, 100), ('kardex', 'ing', 2, 5, 50), ('costo', 'flete', 1, None, 7), ('asiento', 'total', 1, None, 107)], {}),
            ('kárdex 90 y 241101 90 concuerdan, el documento declara 100', 'NX122',
             [('kardex', 'ing', 1, 10, 100), ('costo', 'flete', 1, None, 7), ('asiento', 'total', 1, None, 97)], {'kardex': ((1, 10, 90),)}),
            ('cantidad 9 en kárdex, el documento declara 10', 'NX122',
             [('kardex', 'ing', 1, 10, 100), ('costo', 'flete', 1, None, 7), ('asiento', 'total', 1, None, 107)], {'kardex': ((1, 9, 100),)}),
            ('libro de costos 5 y 231201 5 concuerdan, el documento declara 7', 'NX122',
             [('kardex', 'ing', 1, 10, 100), ('costo', 'flete', 1, None, 7), ('asiento', 'total', 1, None, 105)], {'costo': 5}),
            ('contabiliza 107, el documento declara 120', 'NX122',
             [('kardex', 'ing', 1, 10, 100), ('costo', 'flete', 1, None, 7), ('asiento', 'total', 1, None, 120)], {}))
        for texto, codigo, decl, kw in casos:
            cur = c.cursor(); ctx(cur); d = doc(cur, 'TL'); c.commit()
            def flujo(k, d=d, decl=decl, kw=kw):
                for x in decl:
                    declarar(k, d, *x)
                efectos_tl(k, d, **kw)
                k.execute("SELECT documento_transicionar(%s,'confirmado','L001')", (d,))   # pasa: la verificación es diferida
            r = espera_error(c, "SELECT 1", (), codigo, setup=lambda k, f=flujo: (ctx(k), f(k)), commit=True)
            cur = c.cursor(); ctx(cur); n = filas_doc(cur, d); est = escalar(cur, "SELECT estado FROM documento WHERE id=%s", (d,)); c.commit()
            assert n == 0 and est == 'borrador', (texto, n, est)
            res.append(f'{texto}: {r} al commit, 0 filas y documento en borrador')
        cur = c.cursor(); ctx(cur); d = doc(cur, 'TL'); lx = lote(cur, f'L-X-{uuid.uuid4().hex[:6]}'); ux = ubic(cur); o = objeto(cur, 'op', f'OP-X-{uuid.uuid4().hex[:6]}'); c.commit()
        r6 = espera_error(c, "SELECT inv_registrar('otro:1',%s,NULL,'ingreso',%s,NULL,%s,NULL,1,'KGM',1,'2026-11-10')", (d, lx, ux),
                          'NX123', setup=lambda k: (ctx(k), declarar(k, d, 'kardex', 'ing', 1, 10, 100)))
        r7 = espera_error(c, "SELECT costo_acumular('arbitrario',%s,NULL,'2026-11','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),7)",
                          (d, o), 'NX123', setup=lambda k: (ctx(k), declarar(k, d, 'costo', 'flete', 1, None, 7)))
        cur = c.cursor(); ctx(cur)
        for x in (('kardex', 'ing', 1, 10, 100), ('costo', 'flete', 1, None, 7), ('asiento', 'total', 1, None, 107)):
            declarar(cur, d, *x)
        efectos_tl(cur, d); cur.execute("SELECT documento_transicionar(%s,'confirmado','L001')", (d,)); c.commit()
        r8 = espera_error(c, "SELECT 1", (), 'NX124', setup=lambda k: (ctx(k), declarar(k, d, 'kardex', 'ing', 2, 1, 1)))
        r9 = espera_error(c, "UPDATE documento_linea SET importe=99 WHERE documento_id=%s", (d,), 'permission denied', setup=lambda k: ctx(k))
        r10 = espera_error(c, "DELETE FROM documento_linea WHERE documento_id=%s", (d,), 'permission denied', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur); n = filas_doc(cur, d); c.commit()
        assert n == 7, n
        return ('; '.join(res) + f'; kárdex con concepto no declarado {r6} (al registrar); costo con concepto no declarado {r7}; documento íntegro confirma '
                f'(3 líneas, kárdex, costo, asiento, transición); línea nueva tras confirmar {r8}; cambiar línea {r9}; borrar línea {r10}')

    @prueba('T108', '370', 'Concurrencia: una línea declarada mientras otra sesión confirma. Línea primero: la confirmación espera y se rechaza; confirmación primero: la línea espera y se rechaza')
    def _(c):
        preparar_tl()
        def doc_listo():
            k = c.cursor(); ctx(k); d = doc(k, 'TL')
            for x in (('kardex', 'ing', 1, 10, 100), ('costo', 'flete', 1, None, 7), ('asiento', 'total', 1, None, 107)):
                declarar(k, d, *x)
            efectos_tl(k, d); c.commit()
            return d
        orden = []
        def confirmar(d, espera):
            def f(k):
                time.sleep(espera); x = k.cursor(); ctx(x); x.execute("SELECT documento_transicionar(%s,'confirmado','L001')", (d,)); orden.append('confirma'); time.sleep(0.8)
            return f
        def linea(d, espera):
            def f(k):
                time.sleep(espera); x = k.cursor(); ctx(x); declarar(x, d, 'kardex', 'ing', 2, 5, 50); orden.append('línea'); time.sleep(0.8)
            return f
        d1 = doc_listo()
        e1 = concurrentes([linea(d1, 0), confirmar(d1, 0.3)])
        o1 = list(orden); orden.clear()
        d2 = doc_listo()
        e2 = concurrentes([confirmar(d2, 0), linea(d2, 0.3)])
        cur = c.cursor(); ctx(cur)
        s1 = escalar(cur, "SELECT estado FROM documento WHERE id=%s", (d1,)); n1 = escalar(cur, "SELECT count(*) FROM documento_linea WHERE documento_id=%s AND efecto='kardex'", (d1,))
        s2 = escalar(cur, "SELECT estado FROM documento WHERE id=%s", (d2,)); n2 = escalar(cur, "SELECT count(*) FROM documento_linea WHERE documento_id=%s AND efecto='kardex'", (d2,)); c.commit()
        assert e1[0] is None and 'NX120' in (e1[1] or '') and o1 == ['línea', 'confirma'] and s1 == 'borrador' and n1 == 2, (e1, o1, s1, n1)
        assert e2[0] is None and 'NX124' in (e2[1] or '') and s2 == 'confirmado' and n2 == 1, (e2, s2, n2)
        return ('línea primero → la confirmación espera el bloqueo del documento y al commit encuentra la línea 2 sin efecto (NX120); documento en borrador con 2 líneas. '
                'Confirmación primero → la línea espera y relee el documento ya confirmado (NX124); documento confirmado con 1 línea')

    # ------------------------------------------------------------------ 371 · regla única
    @prueba('T109', '371', 'Regla contable: frontera exacta del corte, histórico confirmado antes y después de activar, asiento antes de la confirmación, activación con confirmados sin asiento')
    def _(c):
        empresa(ED, '20100000011', [(UD, 'ud@d.pe', 'admin')],
                {'admin': ['documentos.documento.confirmar', 'plataforma.licencia.administrar', 'contabilidad.asiento.registrar', 'contabilidad.plantilla.administrar']})
        cur = c.cursor(); ctx(cur, ED, UD)
        x1 = doc_e(cur, ED, '2026-10-15'); cur.execute("SELECT documento_transicionar(%s,'confirmado','H001')", (x1,))
        x2 = doc_e(cur, ED, '2026-11-05'); cur.execute("SELECT documento_transicionar(%s,'confirmado','H001')", (x2,)); c.commit()
        r1 = espera_error(c, "SELECT modulo_activar('contabilidad','contable','2026-11-01','2026-11-01')", (), 'NX028', setup=lambda k: ctx(k, ED, UD))
        cur = c.cursor(); ctx(cur, ED, UD); cur.execute("SELECT modulo_activar('contabilidad','contable','2026-11-01','2026-11-06')"); c.commit()
        cur = c.cursor(); ctx(cur, ED, UD)
        q1, q2 = regla(cur, ED, x1), regla(cur, ED, x2)
        x3 = doc_e(cur, ED, '2026-11-06'); x4 = doc_e(cur, ED, '2026-11-05'); x5 = doc_e(cur, ED, '2026-11-05'); c.commit()
        q3, q4 = regla(cur, ED, x3), regla(cur, ED, x4); c.commit()
        assert q1 == (False, None, 'anterior al corte y en saldos iniciales') and q2 == q1, (q1, q2)
        assert q3 == (True, None, 'documento posterior al corte') and q4 == (True, '2026-11-06', 'histórico confirmado después de activar'), (q3, q4)
        r2 = espera_error(c, "SELECT documento_transicionar(%s,'confirmado','H001')", (x3,), 'NX120', setup=lambda k: ctx(k, ED, UD), commit=True)
        r3 = espera_error(c, "SELECT 1", (), 'NX111', setup=lambda k: (ctx(k, ED, UD), asiento_e(k, x4, 'x4-a', '2026-11-05', 5, origen='automatico',
                                                                                              ev=escalar(k, "SELECT evento_publicar('contabilidad.historico',1,'doc',%s,%s,'{}'::jsonb,ARRAY[]::text[])", (x4, x4)),
                                                                                              pv=escalar(k, "SELECT id FROM plantilla_version WHERE publicada LIMIT 1"))))
        # asiento automático antes de confirmar, con fecha del corte: la regla ya lo trata como exigible
        cur = c.cursor(); ctx(cur, ED, UD)
        ev = escalar(cur, "SELECT evento_publicar('contabilidad.historico',1,'doc',%s,%s,'{}'::jsonb,ARRAY[]::text[])", (x4, x4)); pv = escalar(cur, "SELECT id FROM plantilla_version WHERE publicada LIMIT 1")
        declarar(cur, x4, 'asiento', 'total', 1, None, 5); asiento_e(cur, x4, 'x4-b', '2026-11-06', 5, origen='automatico', ev=ev, pv=pv)
        cur.execute("SELECT documento_transicionar(%s,'confirmado','H001')", (x4,)); c.commit()
        r4 = espera_error(c, "SELECT 1", (), 'NX111', setup=lambda k: (ctx(k, ED, UD), asiento_e(k, x1, 'x1-a', '2026-11-06', 5, origen='automatico',
                                                                                              ev=escalar(k, "SELECT evento_publicar('contabilidad.historico',1,'doc',%s,%s,'{}'::jsonb,ARRAY[]::text[])", (x1, x1)),
                                                                                              pv=escalar(k, "SELECT id FROM plantilla_version WHERE publicada LIMIT 1"))))
        cur = c.cursor(); ctx(cur, ED, UD); declarar(cur, x5, 'asiento', 'total', 1, None, 5); asiento_e(cur, x5, 'x5-a', '2026-11-06', 5)
        cur.execute("SELECT documento_transicionar(%s,'confirmado','H001')", (x5,)); c.commit()
        return (f'activar con corte 01/11 habiendo un confirmado del 05/11 sin asiento {r1}; con vigencia desde 01/11 y corte 06/11 activa. '
                f'Confirmados antes de activar (15/10 y 05/11): {q1[2]}, no exigibles. Fecha = corte (06/11): exigible, sin fecha mínima; sin asiento {r2}. '
                f'Corte − 1 (05/11) confirmado después: exigible con fecha mínima 06/11; asiento automático del 05/11 {r3}; asiento automático del 06/11 registrado ANTES de confirmar pasa y confirma. '
                f'Asiento automático para el del 15/10 (saldos iniciales) {r4}. Asiento manual del 06/11 para otro histórico confirma')

    @prueba('T110', '371', 'Confirmación concurrente con la activación de Contabilidad: en ambos órdenes la obligación no cambia entre la verificación y el commit')
    def _(c):
        permisos = {'admin': ['documentos.documento.confirmar', 'plataforma.licencia.administrar']}
        empresa(EF1, '20100000012', [(UF1, 'uf1@f.pe', 'admin')], permisos)
        empresa(EF2, '20100000013', [(UF2, 'uf2@f.pe', 'admin')], permisos)
        orden = []
        def confirmar(e, us, d, espera):
            def f(k):
                time.sleep(espera); x = k.cursor(); ctx(x, e, us); x.execute("SET CONSTRAINTS ALL IMMEDIATE")
                x.execute("SELECT documento_transicionar(%s,'confirmado','C001')", (d,)); orden.append('confirma'); time.sleep(0.8)
            return f
        def activar(e, us, corte, espera):
            def f(k):
                time.sleep(espera); x = k.cursor(); ctx(x, e, us); x.execute("SELECT modulo_activar('contabilidad','contable',%s,%s)", (corte, corte)); orden.append('activa'); time.sleep(0.8)
            return f
        cur = c.cursor(); ctx(cur, EF1, UF1); y1 = doc_e(cur, EF1, '2026-11-10'); c.commit()
        e1 = concurrentes([confirmar(EF1, UF1, y1, 0), activar(EF1, UF1, '2026-11-01', 0.3)])
        o1 = list(orden); orden.clear()
        cur = c.cursor(); ctx(cur, EF2, UF2); y2 = doc_e(cur, EF2, '2026-11-10'); c.commit()
        e2 = concurrentes([activar(EF2, UF2, '2026-11-01', 0), confirmar(EF2, UF2, y2, 0.3)])
        s1 = admin("SELECT estado FROM documento WHERE id=%s", (y1,), True); m1 = admin("SELECT count(*) FROM modulo_empresa WHERE empresa_id=%s AND modulo='contabilidad'", (u(EF1),), True)
        s2 = admin("SELECT estado FROM documento WHERE id=%s", (y2,), True); m2 = admin("SELECT count(*) FROM modulo_empresa WHERE empresa_id=%s AND modulo='contabilidad'", (u(EF2),), True)
        assert e1[0] is None and 'NX028' in (e1[1] or '') and o1 == ['confirma'] and s1 == 'confirmado' and m1 == 0, (e1, o1, s1, m1)
        assert e2[0] is None and 'NX120' in (e2[1] or '') and orden == ['activa'] and s2 == 'borrador' and m2 == 1, (e2, orden, s2, m2)
        return ('confirmación primero (sin Contabilidad, no exigible) → la activación espera la llave y se rechaza (NX028): no queda un confirmado exigible sin asiento. '
                'Activación primero → la confirmación espera, ve la licencia activa y exige el asiento (NX120); documento en borrador')

    # ------------------------------------------------------------------ 377 · matriz completa
    @prueba('T111', '377', 'Contabilidad suspendida: matriz INSERT/UPDATE/DELETE de cabeceras, líneas, plan, cuentas por rubro, plantillas y periodos, y funciones de registro, contabilización, extorno, cierre, creación y reapertura; control positivo con Contabilidad activa')
    def _(c):
        perm = ['documentos.documento.confirmar', 'contabilidad.asiento.registrar', 'contabilidad.asiento.extornar', 'contabilidad.periodo.cerrar',
                'contabilidad.plan.administrar', 'contabilidad.plantilla.administrar', 'configuracion.periodo.administrar', 'configuracion.periodo.reabrir']
        empresa(EG, '20100000014', [(UG, 'ug@g.pe', 'contador'), (UG2, 'ug2@g.pe', 'jefe')], {'contador': perm, 'jefe': ['configuracion.periodo.reabrir']}, contabilidad='activo')
        x = u(EG)
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'R1','Rubro 1',true,'promedio'),(%s,'R2','Rubro 2',true,'promedio') ON CONFLICT DO NOTHING", (x, x))
        k.execute("INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_existencia) SELECT %s, id, '104101' FROM rubro WHERE empresa_id=%s AND codigo='R1' ON CONFLICT DO NOTHING", (x, x))
        k.execute("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,'compra.registrada') ON CONFLICT DO NOTHING", (x,))
        k.execute("SELECT id FROM plantilla_asiento WHERE empresa_id=%s AND tipo_evento='compra.registrada'", (x,)); pa = k.fetchone()[0]
        k.execute("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,1,'[2026-01-01,2027-01-01)') ON CONFLICT DO NOTHING", (x, pa))
        k.execute("SELECT id FROM plantilla_version WHERE empresa_id=%s AND plantilla_id=%s AND version=1", (x, pa)); pv = k.fetchone()[0]
        k.execute("INSERT INTO plantilla_linea (empresa_id, plantilla_version_id, orden, lado, regla_cuenta, cuenta_fija, regla_importe) VALUES (%s,%s,1,'cargo','fija','633301','base') ON CONFLICT DO NOTHING", (x, pv))
        a.commit(); a.close()
        cur = c.cursor(); ctx(cur, EG, UG); d0 = doc_e(cur, EG, '2026-11-10'); a1 = asiento_e(cur, d0, f'g-a1-{uuid.uuid4().hex[:6]}', '2026-11-10', 10)
        cur.execute("INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, glosa) VALUES (%s,%s,decode(repeat('ab',32),'hex'),%s,'2026-11','2026-11-10','manual','borrador uno') RETURNING id",
                    (x, f'g-b1-{uuid.uuid4().hex[:6]}', d0)); b1 = cur.fetchone()[0]
        for orden_, cta, cargo, abono in ((1, '633301', 10, 0), (2, '104101', 0, 10)):
            cur.execute("INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda) SELECT %s,%s,%s,id,%s,%s,'PEN' FROM cuenta WHERE empresa_id=%s AND codigo=%s",
                        (x, b1, orden_, cargo, abono, x, cta))
        cur.execute("INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, glosa) VALUES (%s,%s,decode(repeat('ab',32),'hex'),%s,'2026-11','2026-11-10','manual','borrador dos') RETURNING id",
                    (x, f'g-b2-{uuid.uuid4().hex[:6]}', d0)); b2 = cur.fetchone()[0]
        c.commit()
        ap = aprobar('configuracion.periodo.reabrir', EG, 'reabrir-periodo:contabilidad:2026-10:ajuste de auditoría', 'ajuste de auditoría', usuario=UG2, empresa=EG)
        cid = lambda cod: f"(SELECT id FROM cuenta WHERE empresa_id='{x}' AND codigo='{cod}')"
        casos = [
            ('asiento', 'INSERT', "INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, glosa) VALUES (%s,'g-directo',decode(repeat('ab',32),'hex'),%s,'2026-11','2026-11-10','manual','directo')", (x, d0)),
            ('asiento', 'UPDATE glosa del borrador', "UPDATE asiento SET glosa='borrador cambiado' WHERE id=%s", (b1,)),
            ('asiento', 'UPDATE contabilizar el borrador', "UPDATE asiento SET estado='contabilizado' WHERE id=%s", (b1,)),
            ('asiento', 'DELETE del borrador', "DELETE FROM asiento WHERE id=%s", (b2,)),
            ('asiento_linea', 'INSERT', f"INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda) VALUES (%s,%s,3,{cid('633301')},1,0,'PEN')", (x, b1)),
            ('asiento_linea', 'UPDATE', "UPDATE asiento_linea SET cargo=cargo WHERE asiento_id=%s AND orden=1", (b1,)),
            ('asiento_linea', 'DELETE', "DELETE FROM asiento_linea WHERE asiento_id=%s AND orden=2", (b1,)),
            ('cuenta', 'INSERT', "INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo) VALUES (%s,'104103','Banco 3','deudora','104')", (x,)),
            ('cuenta', 'UPDATE', "UPDATE cuenta SET nombre='Banco dos' WHERE empresa_id=%s AND codigo='104102'", (x,)),
            ('cuenta', 'DELETE', "DELETE FROM cuenta WHERE empresa_id=%s AND codigo='104102'", (x,)),
            ('rubro_cuenta', 'INSERT', "INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_existencia) SELECT %s, id, '104101' FROM rubro WHERE empresa_id=%s AND codigo='R2'", (x, x)),
            ('rubro_cuenta', 'UPDATE', "UPDATE rubro_cuenta SET cuenta_consumo='633301' WHERE empresa_id=%s", (x,)),
            ('rubro_cuenta', 'DELETE', "DELETE FROM rubro_cuenta WHERE empresa_id=%s", (x,)),
            ('plantilla_asiento', 'INSERT', "INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,'venta.reconocida')", (x,)),
            ('plantilla_asiento', 'UPDATE', "UPDATE plantilla_asiento SET condicion_clave='origen_lote=partida' WHERE id=%s", (pa,)),
            ('plantilla_asiento', 'DELETE', "DELETE FROM plantilla_asiento WHERE id=%s", (pa,)),
            ('plantilla_version', 'INSERT', "INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,2,'[2027-01-01,)')", (x, pa)),
            ('plantilla_version', 'UPDATE', "UPDATE plantilla_version SET prioridad=50 WHERE id=%s", (pv,)),
            ('plantilla_version', 'DELETE', "DELETE FROM plantilla_version WHERE id=%s", (pv,)),
            ('plantilla_linea', 'INSERT', "INSERT INTO plantilla_linea (empresa_id, plantilla_version_id, orden, lado, regla_cuenta, cuenta_fija, regla_importe) VALUES (%s,%s,2,'abono','fija','421201','total')", (x, pv)),
            ('plantilla_linea', 'UPDATE', "UPDATE plantilla_linea SET regla_importe='total' WHERE plantilla_version_id=%s", (pv,)),
            ('plantilla_linea', 'DELETE', "DELETE FROM plantilla_linea WHERE plantilla_version_id=%s", (pv,)),
            ('periodo_contable', 'INSERT', "INSERT INTO periodo_contable VALUES (%s,'2026-12','abierto')", (x,)),
            ('periodo_contable', 'UPDATE', "UPDATE periodo_contable SET estado='cerrado' WHERE empresa_id=%s AND periodo='2026-11'", (x,)),
            ('periodo_contable', 'DELETE', "DELETE FROM periodo_contable WHERE empresa_id=%s AND periodo='2026-11'", (x,)),
            ('función', 'asiento_registrar', "SELECT asiento_registrar('g-fn',%s,NULL,NULL,'2026-11-10','manual','por función',%s)", (d0, None)),
            ('función', 'asiento_extornar', "SELECT asiento_extornar(%s,'g-ext','2026-11-12','extorno de prueba')", (a1,)),
            ('función', 'periodo_cerrar', "SELECT periodo_cerrar('2026-11')", ()),
            ('función', 'periodo_crear', "SELECT periodo_crear('contabilidad','2026-12')", ()),
            ('función', 'periodo_reabrir', "SELECT periodo_reabrir('contabilidad','2026-10',%s,'ajuste de auditoría')", (ap,))]
        def correr():
            out = []
            for tabla, op, sql, args in casos:
                k = conn_app(); kk = k.cursor()
                try:
                    ctx(kk, EG, UG)
                    if op == 'asiento_registrar':
                        args = (d0, lineas(('633301', 4, 0, None, None, None), ('421201', 0, 4, 'tercero', prov(kk), None)))
                    kk.execute(sql, args); out.append('pasa')
                except Exception as ex:  # noqa: BLE001
                    m = str(ex); out.append('NX130' if 'NX130' in m else 'privilegio' if 'permission denied' in m else 'otro: ' + m.split('\n')[0][:120])
                finally:
                    k.rollback(); k.close()
            return out
        activo = correr()
        r_perm = espera_error(c, "UPDATE asiento SET estado='contabilizado' WHERE id=%s", (b1,), 'NX011', setup=lambda k: ctx(k, EG, UG2))
        admin("UPDATE modulo_empresa SET estado='suspendido' WHERE empresa_id=%s AND modulo='contabilidad'", (x,))
        try:
            suspendido = correr()
        finally:
            admin("UPDATE modulo_empresa SET estado='activo' WHERE empresa_id=%s AND modulo='contabilidad'", (x,))
        malos = [(casos[i][0], casos[i][1], activo[i], suspendido[i]) for i in range(len(casos))
                 if suspendido[i] not in ('NX130', 'privilegio') or (activo[i] == 'pasa' and suspendido[i] != 'NX130') or activo[i] not in ('pasa', 'privilegio')]
        assert not malos, malos
        n130 = suspendido.count('NX130'); npriv = suspendido.count('privilegio')
        filas = '; '.join(f'{t} {o}: activa {a_}, suspendida {s_}' for (t, o, _, _), a_, s_ in zip(casos, activo, suspendido))
        return (f'{len(casos)} escrituras: con Contabilidad activa {activo.count("pasa")} pasan y {activo.count("privilegio")} no tienen privilegio; suspendida, '
                f'{n130} se rechazan por NX130 (todas las que pasaban) y {npriv} por privilegio; ninguna pasa. Contabilizar un borrador por UPDATE directo sin el permiso de registrar, con Contabilidad activa: {r_perm}. Detalle: {filas}')

    # ------------------------------------------------------------------ 376 · idempotencia concurrente
    @prueba('T112', '376', 'Idempotencia concurrente: la misma clave en dos sesiones devuelve el mismo efecto; con otro contenido, NX042 y no una violación de unicidad')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); dn = doc(cur); o = objeto(cur, 'op', f'OP-T112-{uuid.uuid4().hex[:6]}'); p = prov(cur); c.commit()
        ids = {}; fuentes = {'t112c': str(uuid.uuid4()), 't112d': str(uuid.uuid4())}
        def asiento(nombre, clave, glosa, espera, retiene):
            def f(k):
                time.sleep(espera); x = k.cursor(); ctx(x)
                x.execute("SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual',%s,%s)", (clave, d, glosa, lineas(('633301', 2, 0, None, None, 'COS'), ('421201', 0, 2, 'tercero', p, None))))
                ids[nombre] = x.fetchone()[0]; time.sleep(retiene)
            return f
        def costo(nombre, clave, importe, espera, retiene):
            def f(k):
                time.sleep(espera); x = k.cursor(); ctx(x)
                x.execute("SELECT costo_acumular(%s,%s,NULL,'2026-11','compra',%s,%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),%s)",
                          (clave, dn, fuentes[clave], o, importe)); ids[nombre] = x.fetchone()[0]; time.sleep(retiene)
            return f
        clave = f't112-{uuid.uuid4().hex[:6]}'
        e1 = concurrentes([asiento('a1', clave, 'mismo contenido', 0, 0.8), asiento('a2', clave, 'mismo contenido', 0.3, 0)])
        clave2 = f't112b-{uuid.uuid4().hex[:6]}'
        e2 = concurrentes([asiento('b1', clave2, 'contenido uno', 0, 0.8), asiento('b2', clave2, 'contenido dos', 0.3, 0)])
        e3 = concurrentes([costo('c1', 't112c', 9, 0, 0.8), costo('c2', 't112c', 9, 0.3, 0)])
        e4 = concurrentes([costo('d1', 't112d', 9, 0, 0.8), costo('d2', 't112d', 8, 0.3, 0)])
        n = admin("SELECT count(*) FROM asiento WHERE clave_idempotente IN (%s,%s)", (clave, clave2), True)
        nc = admin("SELECT count(*) FROM operacion_costo WHERE documento_id=%s", (dn,), True)
        assert e1 == [None, None] and ids['a1'] == ids['a2'], (e1, ids)
        assert e2[0] is None and 'NX042' in (e2[1] or '') and 'duplicate key' not in (e2[1] or ''), e2
        assert e3 == [None, None] and e4[0] is None and 'NX042' in (e4[1] or ''), (e3, e4)
        assert n == 2 and nc == 2, (n, nc)
        return ('asiento: la segunda sesión llega mientras la primera no confirma, su lectura no la ve, el INSERT espera y devuelve el mismo asiento; con otra glosa NX042 '
                '(no 23505). Costo: igual (mismo id; con otro importe NX042). 1 asiento y 1 operación por clave')

    # ------------------------------------------------------------------ 375 · cronología bajo bloqueo
    @prueba('T113', '375', 'Dos ingresos concurrentes con fechas distintas: el de fecha anterior espera al bloqueo del ámbito y se rechaza por cronología')
    def _(c):
        a = conn_admin(); k = a.cursor(); e = u(EA)
        it = f'AVI-{uuid.uuid4().hex[:6]}'          # ítem promedio propio: sin movimientos de otras pruebas
        k.execute("INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s,%s,'Botón T113','avio','NIU',id FROM rubro WHERE empresa_id=%s AND codigo='AVI'", (e, it, e))
        k.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, fecha) SELECT %s, id, %s, 'compra', '2026-11-01' FROM item WHERE empresa_id=%s AND codigo=%s RETURNING id", (e, f'AV-A-{uuid.uuid4().hex[:6]}', e, it)); la = k.fetchone()[0]
        k.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, fecha) SELECT %s, id, %s, 'compra', '2026-11-01' FROM item WHERE empresa_id=%s AND codigo=%s RETURNING id", (e, f'AV-B-{uuid.uuid4().hex[:6]}', e, it)); lb = k.fetchone()[0]
        a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d = doc(cur); lh = lote(cur, f'L-T113-{uuid.uuid4().hex[:6]}'); u1 = ubic(cur); c.commit()
        def ingreso(clave, lt, fecha, espera, retiene):
            def f(k):
                time.sleep(espera); x = k.cursor(); ctx(x)
                x.execute("SELECT inv_registrar(%s,%s,NULL,'ingreso',%s,NULL,%s,NULL,1,%s,1,%s)", (clave, d, lt, u1, 'KGM' if lt == lh else 'NIU', fecha)); time.sleep(retiene)
            return f
        e1 = concurrentes([ingreso('t113-1', lh, '2026-11-20', 0, 0.8), ingreso('t113-2', lh, '2026-11-15', 0.3, 0)])
        e2 = concurrentes([ingreso('t113-3', la, '2026-11-20', 0, 0.8), ingreso('t113-4', lb, '2026-11-15', 0.3, 0)])
        assert e1[0] is None and 'NX094' in (e1[1] or ''), e1
        assert e2[0] is None and 'NX094' in (e2[1] or ''), e2
        return ('mismo lote (identificación específica): el ingreso del 15/11 espera al del 20/11, ve el movimiento posterior y se rechaza (NX094); '
                'promedio: otro lote del mismo ítem también (el ámbito es el ítem)')

    # ------------------------------------------------------------------ 373 · huella canónica
    @prueba('T114', '373', 'Huella canónica: dos contenidos distintos que concat_ws confundía (nulos en otra posición) ya no se toman por un reintento')
    def _(c):
        cur = c.cursor(); ctx(cur)
        cur.execute("""SELECT concat_ws('|','x',NULL,'y') = concat_ws('|',NULL,'x','y'),
                              _huella(jsonb_build_object('a','x','b',NULL,'c','y')) = _huella(jsonb_build_object('a',NULL,'b','x','c','y')),
                              _huella(jsonb_build_object('n',trim_scale(10.00::numeric))) = _huella(jsonb_build_object('n',trim_scale(10::numeric)))""")
        viejo, nuevo, escala = cur.fetchone()
        d = doc(cur); lt = lote(cur, f'L-T114-{uuid.uuid4().hex[:6]}'); u1 = ubic(cur)
        cur.execute("SELECT inv_registrar('t114',%s,NULL,'ingreso',%s,NULL,%s,NULL,3,'KGM',30,'2026-11-10')", (d, lt, u1)); c.commit()
        r = espera_error(c, "SELECT inv_registrar('t114',%s,NULL,'ingreso',%s,%s,NULL,NULL,3,'KGM',30,'2026-11-10')", (d, lt, u1), 'NX042', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur); cur.execute("SELECT inv_registrar('t114',%s,NULL,'ingreso',%s,NULL,%s,NULL,3.000,'KGM',30.00,'2026-11-10')", (d, lt, u1)); c.commit()
        assert viejo is True and nuevo is False and escala is True
        return (f'concat_ws: origen y destino intercambiados daban la misma huella; _huella las distingue. Misma clave con origen en lugar de destino {r}; '
                'el reintento idéntico con 3.000 y 30.00 (otra escala) devuelve el mismo movimiento')

    # ------------------------------------------------------------------ 372 · auditoría
    @prueba('T115', '372', 'La aplicación no inserta auditoría directamente; los triggers siguen auditando con el usuario real')
    def _(c):
        r = espera_error(c, "INSERT INTO auditoria (empresa_id, origen, usuario_id, tabla, registro_id, operacion) VALUES (%s,'usuario',%s,'tercero','x','INSERT')",
                         (u(EA), u(U1)), 'permission denied', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur)
        n0 = escalar(cur, "SELECT count(*) FROM auditoria WHERE tabla='tercero' AND usuario_id=%s AND origen='usuario'", (u(U1),))
        cur.execute("UPDATE tercero SET nombre=nombre WHERE empresa_id=%s AND numero_documento='20999999991'", (u(EA),))
        n1 = escalar(cur, "SELECT count(*) FROM auditoria WHERE tabla='tercero' AND usuario_id=%s AND origen='usuario'", (u(U1),)); c.commit()
        priv = admin("SELECT has_table_privilege('nexia_app','auditoria','INSERT')", (), True)
        assert n1 == n0 + 1 and priv is False, (n0, n1, priv)
        return f'INSERT directo {r}; has_table_privilege(INSERT) = falso; un cambio de tercero deja 1 registro con el usuario real'

    # ------------------------------------------------------------------ 369 · duración de sesión
    @prueba('T116', '369', 'La duración de la sesión está acotada por política (1 a 12 horas)')
    def _(c):
        res = [espera_error(c, "SELECT sesion_abrir('u1@a.pe','clave-de-prueba-u1@a.pe','20100000001',%s)", (h,), 'NX009') for h in (13, 0, -1, None, 100000)]
        res.append(espera_error(c, "SELECT sesion_abrir_predeterminada('u1@a.pe','clave-de-prueba-u1@a.pe',24)", (), 'NX009'))
        cur = c.cursor(); cur.execute("SELECT sesion_abrir('u1@a.pe','clave-de-prueba-u1@a.pe','20100000001',12)"); t = cur.fetchone()[0]; c.commit()
        horas = admin("SELECT extract(epoch FROM expira_en - abierta_en)/3600 FROM sesion WHERE token_hash = digest(%s,'sha256')", (t,), True)
        assert len(res) == 6 and float(horas) <= 12.0001, horas
        return f'13, 0, −1, nulo y 100000 horas, y 24 por la vía predeterminada: rechazados (NX009); 12 horas abre sesión de {float(horas):.2f} h'

    # ------------------------------------------------------------------ 368 · complemento
    @prueba('T117', '368', 'Credenciales nulas por todas las vías de sesión: ninguna crea sesión ni fija contexto')
    def _(c):
        n0 = admin("SELECT count(*) FROM sesion", (), True)
        casos = [("SELECT sesion_abrir(%s,%s,'20100000001')", x, 'NX004') for x in
                 (("u1@a.pe", None), (None, None), (None, "clave-de-prueba-u1@a.pe"), ("", ""), ("u1@a.pe", ""), ("sinclave@a.pe", None),
                  ("sinclave@a.pe", "cualquier-clave"), ("u1@a.pe", "clave-errada-123"))]
        casos += [("SELECT sesion_abrir('u1@a.pe',%s,NULL)", ('clave-de-prueba-u1@a.pe',), 'NX004'),
                  ("SELECT sesion_abrir_predeterminada(%s,%s)", (None, None), 'NX004'),
                  ("SELECT sesion_abrir_predeterminada(%s,%s)", ('u1@a.pe', None), 'NX004'),
                  ("SELECT sesion_abrir_predeterminada(%s,%s)", ('u1@a.pe', ''), 'NX004'),
                  ("SELECT sesion_cambiar_empresa(%s,'20100000001')", (None,), 'NX00'),
                  ("SELECT sesion_cambiar_empresa(%s,'20100000001')", ('0' * 64,), 'NX00'),
                  ("SELECT sesion_empresas(%s)", (None,), 'NX00'),
                  ("SELECT set_contexto(%s)", (None,), 'NX00'),
                  ("SELECT set_contexto(%s)", ('',), 'NX00')]
        res = [espera_error(c, sql, args, esp) for sql, args, esp in casos]
        n1 = admin("SELECT count(*) FROM sesion", (), True)
        cur = c.cursor(); cur.execute("SELECT app_empresa_id(), app_usuario_id()"); ctx_vacio = cur.fetchone(); c.commit()
        assert n1 == n0 and ctx_vacio == (None, None), (n0, n1, ctx_vacio)
        return f'{len(res)} intentos nulos, vacíos o con token inválido rechazados (sesion_abrir, predeterminada, cambiar empresa, listar empresas, set_contexto); sesiones antes {n0}, después {n1}; contexto vacío'

    # ------------------------------------------------------------------ 367 · complemento
    @prueba('T118', '367', 'Privilegios efectivos: matriz completa tabla × operación, sin herencia de roles ni concesiones a PUBLIC; sin autoaprobación ni ampliación indirecta del propio rol')
    def _(c):
        tablas = ['rol', 'rol_permiso', 'usuario_empresa_rol', 'modulo_empresa', 'periodo_contable', 'periodo_operativo', 'auditoria', 'aprobacion',
                  'documento_transicion', 'sesion', 'contexto_transaccion', 'permiso', 'permiso_incompatible', 'modulo', 'modulo_dependencia',
                  'edicion', 'edicion_modulo', 'usuario', 'empresa']
        a = conn_admin(); k = a.cursor()
        k.execute("""SELECT t, op FROM unnest(%s::text[]) t CROSS JOIN unnest(ARRAY['INSERT','UPDATE','DELETE','TRUNCATE']) op
                     WHERE has_table_privilege('nexia_app', t, op)""", (tablas,)); concedidos = k.fetchall()
        k.execute("SELECT count(*) FROM pg_auth_members WHERE member = 'nexia_app'::regrole"); miembros = k.fetchone()[0]
        k.execute("SELECT rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb FROM pg_roles WHERE rolname='nexia_app'"); atributos = k.fetchone()[0]
        k.execute("SELECT count(*) FROM information_schema.role_table_grants WHERE grantee='PUBLIC' AND table_schema='public'"); publicos = k.fetchone()[0]
        k.execute("""SELECT count(*) FROM information_schema.column_privileges WHERE grantee='nexia_app' AND privilege_type IN ('INSERT','UPDATE')
                     AND table_name = ANY (%s)""", (tablas,)); columnas = k.fetchone()[0]
        a.close()
        intentos = []
        for t in tablas[:8]:
            for sql in (f"INSERT INTO {t} DEFAULT VALUES", f"UPDATE {t} SET empresa_id = empresa_id", f"DELETE FROM {t}"):
                intentos.append(espera_error(c, sql, (), 'permission denied', setup=lambda kk: ctx(kk)))
        caj = admin("SELECT id FROM rol WHERE empresa_id=%s AND codigo='cajero'", (u(EA),), True)
        aut = admin("SELECT id FROM rol WHERE empresa_id=%s AND codigo='autorizador'", (u(EA),), True)
        ope = admin("SELECT id FROM rol WHERE empresa_id=%s AND codigo='operador'", (u(EA),), True)
        ap = aprobar('seguridad.rol.administrar', caj, f'otorgar:{caj}:inventario.ajuste.aprobar', 'autoaprobación de prueba', usuario=U2)
        r1 = espera_error(c, "SELECT rol_permiso_otorgar(%s,'inventario.ajuste.aprobar',%s)", (caj, ap), 'NX035', setup=lambda kk: ctx(kk, EA, U2))
        r2 = espera_error(c, "SELECT rol_permiso_otorgar(%s,'inventario.ajuste.registrar')", (aut,), 'NX012', setup=lambda kk: ctx(kk, EA, U2))
        r3 = espera_error(c, "SELECT usuario_rol_asignar(%s,%s)", (u(U2), ope), 'NX012', setup=lambda kk: ctx(kk, EA, U2))
        assert not concedidos and miembros == 0 and atributos is False and publicos == 0 and columnas == 0, (concedidos, miembros, atributos, publicos, columnas)
        assert len(intentos) == 24
        return (f'{len(tablas)} tablas × 4 operaciones: 0 privilegios de escritura (has_table_privilege), 0 por columna; nexia_app no es miembro de ningún rol, '
                f'sin superusuario, BYPASSRLS ni CREATEROLE; 0 concesiones a PUBLIC. 24 escrituras ejecutadas (8 tablas × INSERT/UPDATE/DELETE) rechazadas por privilegio. '
                f'Usar su propia aprobación {r1}; otorgar a otro rol que él tiene (autorizador) {r2}; asignarse otro rol (operador) {r3}. '
                'El modelo no tiene roles anidados: un permiso solo llega por rol_permiso del rol asignado')
