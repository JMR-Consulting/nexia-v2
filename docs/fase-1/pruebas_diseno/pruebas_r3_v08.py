"""v0.8: copia de pruebas_r3_v07.py; declarar usa documento_linea_declarar (384) con valorización (383).

Pruebas nuevas de v0.5 (observaciones R3, 271–366), copia para el DDL v0.7: T69 declara las líneas económicas
del documento antes de sus efectos (370, 374). Se registran sobre el arnés de pruebas_ddl_v05.py.

Cada prueba indica la observación que verifica. Positivas, negativas y concurrentes con sesiones reales.
"""
import threading
import time
import uuid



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

def registrar_r3(g):
    prueba, espera_error, ctx, aprobar = g['prueba'], g['espera_error'], g['ctx'], g['aprobar']
    doc, objeto, comp, acumular, lote, ubic, escalar = g['doc'], g['objeto'], g['comp'], g['acumular'], g['lote'], g['ubic'], g['escalar']
    conn_app, conn_admin, concurrentes, lineas, Json = g['conn_app'], g['conn_admin'], g['concurrentes'], g['lineas'], g['Json']
    EA, EB, U1, U2, U3, UB, u, token, HUELLA = g['EA'], g['EB'], g['U1'], g['U2'], g['U3'], g['UB'], g['u'], g['token'], g['HUELLA']

    def prov(cur):
        return str(escalar(cur, "SELECT id FROM tercero LIMIT 1"))

    def concurrentes_admin(fns):
        errores, hilos, barrera = [None] * len(fns), [], threading.Barrier(len(fns))
        def correr(i, fn):
            k = conn_admin()
            try:
                barrera.wait(); fn(k); k.commit()
            except Exception as ex:  # noqa: BLE001
                k.rollback(); errores[i] = str(ex).split('\n')[0]
            finally:
                k.close()
        for i, fn in enumerate(fns):
            h = threading.Thread(target=correr, args=(i, fn)); hilos.append(h); h.start()
        for h in hilos:
            h.join()
        return errores

    # ============================================================ Seguridad (271–288)
    @prueba('T57', '271', 'El contexto no se falsifica: set_config, SET LOCAL ni escritura directa en contexto_transaccion')
    def _(c):
        cur = c.cursor()
        cur.execute("SET LOCAL app.empresa_id = %s", (u(EA),))
        n = escalar(cur, "SELECT count(*) FROM tercero"); e = escalar(cur, "SELECT app_empresa_id()"); c.rollback()
        assert n == 0 and e is None, (n, e)
        r = espera_error(c, "INSERT INTO contexto_transaccion VALUES (pg_backend_pid(), pg_current_xact_id(), %s, %s, NULL, 'usuario')",
                         (u(EA), u(U1)), 'permission denied')
        return f'SET LOCAL sin efecto (app_empresa_id NULL, 0 filas); escritura directa {r}'

    @prueba('T58', '272', 'Suplantación: token inválido, sesión cerrada y cambio de identidad dentro de la transacción')
    def _(c):
        r1 = espera_error(c, "SELECT set_contexto(%s)", ('0' * 64,), 'NX005')
        k = conn_app(); x = k.cursor()
        x.execute("SELECT sesion_abrir('u3@a.pe','clave-de-prueba-u3@a.pe','20100000001')"); t = x.fetchone()[0]
        x.execute("SELECT sesion_cerrar(%s)", (t,)); k.commit(); k.close()
        r2 = espera_error(c, "SELECT set_contexto(%s)", (t,), 'NX00')
        cur = c.cursor(); cur.execute("SELECT set_contexto(%s)", (token(EA, U1),))
        r3 = espera_error(c, "SELECT set_contexto(%s)", (token(EB, UB),), 'NX007')
        return f'{r1}; sesión cerrada {r2}; A→B en la misma transacción {r3}'

    @prueba('T59', '285', 'Conexión reutilizada A-B-A, rollback y transacción sin contexto: no se filtra el contexto anterior')
    def _(c):
        cur = c.cursor()
        cur.execute("SELECT set_contexto(%s)", (token(EA, U1),)); a1 = escalar(cur, "SELECT count(DISTINCT empresa_id) FROM tercero WHERE empresa_id=%s", (u(EA),)); c.commit()
        cur.execute("SELECT set_contexto(%s)", (token(EB, UB),)); b = escalar(cur, "SELECT array_agg(DISTINCT empresa_id::text) FROM tercero"); c.commit()
        cur.execute("SELECT set_contexto(%s)", (token(EA, U1),)); c.rollback()
        sin = escalar(cur, "SELECT count(*) FROM tercero"); e = escalar(cur, "SELECT app_empresa_id()"); c.commit()
        cur.execute("SELECT set_contexto(%s)", (token(EA, U1),)); a2 = escalar(cur, "SELECT array_agg(DISTINCT empresa_id::text) FROM tercero"); c.commit()
        assert a1 == 1 and b == [u(EB)] and sin == 0 and e is None and a2 == [u(EA)], (a1, b, sin, e, a2)
        return 'A ve A; B ve solo B; tras rollback y en transacción nueva sin token: 0 filas; A de nuevo ve solo A'

    @prueba('T60', '273', 'La aplicación no lee el hash de las claves')
    def _(c):
        cur = c.cursor(); ctx(cur)
        n = escalar(cur, "SELECT count(correo) FROM usuario"); c.commit()
        r = espera_error(c, "SELECT clave_hash FROM usuario", (), 'permission denied', setup=lambda k: ctx(k))
        return f'lee {n} correos; clave_hash {r}'

    @prueba('T61', '274, 275, 363', 'Matriz de privilegios efectivos por rol × tabla/función y RLS forzado')
    def _(c):
        a = conn_admin(); k = a.cursor()
        k.execute("""
          WITH esperado(rol, objeto, privilegio, debe) AS (VALUES
            ('nexia_app','movimiento_costo','INSERT',false), ('nexia_app','operacion_costo','UPDATE',false),
            ('nexia_app','movimiento_inventario','INSERT',false), ('nexia_app','existencia','UPDATE',false),
            ('nexia_app','item_promedio','INSERT',false), ('nexia_app','aprobacion','INSERT',false), ('nexia_app','aprobacion','UPDATE',false),
            ('nexia_app','sesion','SELECT',false), ('nexia_app','contexto_transaccion','SELECT',false), ('nexia_app','evento_entrega','UPDATE',false),
            ('nexia_app','documento_transicion','INSERT',false), ('nexia_app','correlativo','UPDATE',false), ('nexia_app','auditoria','UPDATE',false),
            ('nexia_app','documento','INSERT',true), ('nexia_app','tercero','INSERT',true),
            ('nexia_motor','sesion','SELECT',false), ('nexia_motor','contexto_transaccion','INSERT',false),
            ('nexia_motor','movimiento_costo','INSERT',true), ('nexia_seguridad','sesion','INSERT',true), ('nexia_seguridad','tercero','SELECT',false))
          SELECT rol, objeto, privilegio, debe, has_table_privilege(rol, objeto, privilegio) FROM esperado""")
        tablas = k.fetchall()
        k.execute("""
          WITH esperado(rol, f, debe) AS (VALUES
            ('nexia_app','_costo_cabecera(text,text,uuid,uuid,text,text,text,uuid,uuid,uuid,text,uuid,text)',false),
            ('nexia_app','_costo_linea(uuid,integer,uuid,uuid,numeric,numeric,uuid)',false),
            ('nexia_app','_aprobacion_consumir(uuid,text,uuid,text)',false), ('nexia_app','_sesion_valida(text)',false),
            ('nexia_motor','sesion_abrir(text,text,text,integer)',false), ('nexia_motor','set_contexto(text)',false),
            ('nexia_app','costo_acumular(text,uuid,uuid,text,text,uuid,uuid,uuid,numeric,numeric,uuid)',true),
            ('nexia_app','aprobacion_emitir(text,uuid,text,text,integer)',true), ('nexia_app','set_contexto(text)',true))
          SELECT rol, f, debe, has_function_privilege(rol, f, 'EXECUTE') FROM esperado""")
        funcs = k.fetchall()
        k.execute("""SELECT count(*) FILTER (WHERE c.relrowsecurity AND c.relforcerowsecurity), count(*),
                            array_agg(c.relname ORDER BY c.relname) FILTER (WHERE NOT (c.relrowsecurity AND c.relforcerowsecurity))
                     FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace JOIN pg_attribute at ON at.attrelid = c.oid AND at.attname = 'empresa_id'
                     WHERE n.nspname = 'public' AND c.relkind = 'r'""")
        rls = k.fetchone()
        k.execute("""SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
                     WHERE n.nspname='public' AND p.prosecdef AND NOT EXISTS (SELECT 1 FROM unnest(p.proconfig) x WHERE x LIKE 'search_path=%%')""")
        sin_path = k.fetchone()[0]
        k.execute("""SELECT rolname, rolbypassrls, rolsuper FROM pg_roles WHERE rolname LIKE 'nexia_%%' ORDER BY 1""")
        roles = k.fetchall(); a.close()
        malas = [x for x in tablas if x[3] != x[4]] + [x for x in funcs if x[2] != x[3]]
        sin_rls = [t for t in (rls[2] or []) if t not in ('sesion', 'contexto_transaccion')]
        assert not malas and not sin_rls and sin_path == 0 and all(not r[1] and not r[2] for r in roles), (malas, sin_rls, sin_path, roles)
        return (f'{len(tablas)} privilegios de tabla y {len(funcs)} de función según lo esperado; RLS forzado en {rls[0]} tablas con empresa_id '
                f'(excluidas por diseño: sesion, contexto_transaccion); 0 SECURITY DEFINER sin search_path; 3 roles sin BYPASSRLS ni superusuario')

    @prueba('T62', '277', 'Aprobaciones: autorizador sin permiso, objeto distinto, uso doble y vencida')
    def _(c):
        cur = c.cursor(); ctx(cur); o1 = objeto(cur, 'op', 'OP-T62a'); o2 = objeto(cur, 'op', 'OP-T62b')
        cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id IN (%s,%s)", (o1, o2)); c.commit()
        r1 = espera_error(c, "SELECT aprobacion_emitir('costos.objeto.reabrir',%s,'x','x')", (o1,), 'NX035', setup=lambda k: ctx(k))
        ap = aprobar('costos.objeto.reabrir', o1, f'reabrir:{o1}:factura tardía', 'factura tardía')
        r2 = espera_error(c, "SELECT objeto_costo_reabrir(%s,%s,'factura tardía')", (o2, ap), 'otro objeto', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur); cur.execute("SELECT objeto_costo_reabrir(%s,%s,'factura tardía')", (o1, ap))
        cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (o1,)); c.commit()
        r3 = espera_error(c, "SELECT objeto_costo_reabrir(%s,%s,'factura tardía')", (o1, ap), 'ya se usó', setup=lambda k: ctx(k))
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO aprobacion (empresa_id, permiso, objeto_id, huella, motivo, autorizado_por, emitida_en, expira_en) VALUES (%s,'costos.objeto.reabrir',%s,digest(%s,'sha256'),'vieja',%s, now() - interval '2 day', now() - interval '1 day') RETURNING id",
                  (u(EA), o2, f'reabrir:{o2}:vieja', u(U2))); vieja = k.fetchone()[0]; a.commit(); a.close()
        r4 = espera_error(c, "SELECT objeto_costo_reabrir(%s,%s,'vieja')", (o2, vieja), 'venció', setup=lambda k: ctx(k))
        return f'operador sin permiso {r1}; otro objeto {r2}; segundo uso {r3}; vencida {r4}'

    @prueba('T63', '278', 'Sin Contabilidad habilitada no se registran asientos (taller con edición Confección)')
    def _(c):
        cur = c.cursor(); ctx(cur, EB, UB); d = doc(cur, 'AS', EB); c.commit()
        return espera_error(c, "SELECT asiento_registrar('t63',%s,NULL,NULL,'2026-11-10','manual','x',%s)",
                            (d, lineas(('633301', 1, 0, None, None, None), ('104101', 0, 1, None, None, None))), 'NX130', setup=lambda k: ctx(k, EB, UB))

    @prueba('T64', '279', 'Dependencias obligatorias: no se suspende Ventas con Exportación activa; no se activa Exportación sin Ventas')
    def _(c):
        r1 = espera_error(c, "SELECT modulo_suspender('ventas','prueba de dependencia')", (), 'NX022', setup=lambda k: ctx(k, EA, U2))
        r2 = espera_error(c, "SELECT modulo_activar('exportacion','confeccion','2026-11-01')", (), 'NX02', setup=lambda k: ctx(k, EB, UB))
        return f'{r1}; {r2}'

    @prueba('T65', '282', 'Auditoría de operaciones sensibles: aprobación emitida y usada, cambio de estado del asiento')
    def _(c):
        cur = c.cursor(); ctx(cur)
        n_ap = escalar(cur, "SELECT count(*) FROM auditoria WHERE tabla='aprobacion' AND operacion='UPDATE'")
        n_as = escalar(cur, "SELECT count(*) FROM auditoria WHERE tabla='asiento' AND operacion='UPDATE'"); c.commit()
        assert n_ap > 0 and n_as > 0, (n_ap, n_as)
        return f'{n_ap} usos de aprobación y {n_as} cambios de estado de asiento auditados'

    @prueba('T66', '283', 'Evidencia: la huella se verifica contra los bytes reales del archivo')
    def _(c):
        cur = c.cursor(); ctx(cur); datos = b'%PDF-1.4 guia de remision 0001'
        cur.execute("INSERT INTO evidencia (empresa_id, expediente_ref, tipo, origen, registrado_por) VALUES (%s, gen_random_uuid(), 'guia', 'manual', %s) RETURNING id", (u(EA), u(U1))); ev = cur.fetchone()[0]
        cur.execute("INSERT INTO evidencia_archivo (empresa_id, evidencia_id, version, nombre, mime, bytes, sha256, uri) VALUES (%s,%s,1,'g.pdf','application/pdf',%s,encode(digest(%s::bytea,'sha256'),'hex'),'s3://x') RETURNING id",
                    (u(EA), ev, len(datos), datos)); ar = cur.fetchone()[0]
        ok = escalar(cur, "SELECT evidencia_verificar(%s,%s)", (ar, datos)); malo = escalar(cur, "SELECT evidencia_verificar(%s,%s)", (ar, datos + b'x')); c.commit()
        assert ok is True and malo is False
        return 'archivo íntegro: verdadero; un byte alterado: falso'

    # ============================================================ Duplicados y atomicidad (289–299, 310, 317)
    @prueba('T67', '289, 317', 'La misma clave con otro contenido se rechaza (costos, kárdex y asientos)')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T67'); f = str(uuid.uuid4())
        acumular(cur, 'flete', d, o, 'servicio', 100, f); l = lote(cur, 'L-T67'); u1 = ubic(cur)
        cur.execute("SELECT inv_registrar('ingreso',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1))
        da = doc(cur, 'AS'); p = prov(cur)
        cur.execute("SELECT asiento_registrar('t67',%s,NULL,NULL,'2026-11-10','manual','uno',%s)", (da, lineas(('633301', 5, 0, None, None, 'COS'), ('421201', 0, 5, 'tercero', p, None)))); c.commit()
        r1 = espera_error(c, "SELECT costo_acumular('flete',%s,NULL,'2026-11','compra',%s,%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),120)",
                          (d, f, o), 'NX042', setup=lambda k: ctx(k))
        r2 = espera_error(c, "SELECT inv_registrar('ingreso',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',150,'2026-11-10')", (d, l, u1), 'NX042', setup=lambda k: ctx(k))
        r3 = espera_error(c, "SELECT asiento_registrar('t67',%s,NULL,NULL,'2026-11-10','manual','uno',%s)", (da, lineas(('633301', 6, 0, None, None, 'COS'), ('421201', 0, 6, 'tercero', p, None))), 'NX042', setup=lambda k: ctx(k))
        return f'costo {r1}; kárdex {r2}; asiento {r3}'

    @prueba('T68', '299', 'Clave canónica concepto:documento:línea: dos documentos con el mismo concepto no colisionan')
    def _(c):
        cur = c.cursor(); ctx(cur); d1 = doc(cur); d2 = doc(cur); o = objeto(cur, 'op', 'OP-T68')
        acumular(cur, 'flete', d1, o, 'servicio', 10); acumular(cur, 'flete', d2, o, 'servicio', 20); acumular(cur, 'flete:2', d1, o, 'servicio', 30); c.commit()
        claves = sorted(escalar(cur, "SELECT array_agg(clave_idempotente) FROM operacion_costo WHERE documento_id IN (%s,%s)", (d1, d2))); c.commit()
        r = espera_error(c, "SELECT costo_acumular(%s,%s,NULL,'2026-11','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),5)",
                         (f'flete:{d2}:9', d1, o), 'operacion_costo_check', setup=lambda k: ctx(k))
        assert claves == sorted([f'flete:{d1}:1', f'flete:{d2}:1', f'flete:{d1}:2']), claves
        return f'claves {len(claves)} distintas con documento; clave que nombra otro documento {r}'

    @prueba('T69', '293', 'Confirmar exige sus efectos en la misma transacción; un fallo no deja efectos parciales')
    def _(c):
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos) VALUES (%s,'GI','almacenes','{kardex,costo}') RETURNING id", (u(EA),)); t = k.fetchone()[0]
        k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','documentos.documento.confirmar',false)", (u(EA), t))
        k.execute("UPDATE tipo_documento SET maquina_publicada=1 WHERE id=%s", (t,)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d = doc(cur, 'GI'); c.commit()
        r1 = espera_error(c, "SELECT documento_transicionar(%s,'confirmado','G001')", (d,), 'NX120', setup=lambda k: ctx(k), commit=True)
        cur = c.cursor(); ctx(cur); l = lote(cur, 'L-T69'); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T69'); c.commit()
        ctx(cur)
        try:
            declarar(cur, d, 'kardex', 'ing', 1, 5, 50); declarar(cur, d, 'costo', 'flete', 1, None, 7)
            cur.execute("SELECT inv_registrar('ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,5,'KGM',50,'2026-11-10')", (d, l, u1))
            acumular(cur, 'flete', d, o, 'servicio', 7)
            cur.execute("SELECT evento_publicar('almacen.ingreso',1,'doc',%s,%s,'{}'::jsonb,ARRAY['contabilidad'])", (d, d))
            cur.execute("SELECT asiento_registrar('t69',%s,NULL,NULL,'2026-11-10','manual','con fallo',%s)", (d, lineas(('633301', 7, 0, None, None, 'COS'), ('421201', 0, 7, 'tercero', prov(cur), None))))
            cur.execute("SELECT documento_transicionar(%s,'confirmado','G001')", (d,))
            cur.execute("SELECT 1/0"); c.commit()
        except Exception:  # noqa: BLE001
            c.rollback()
        n = escalar(cur, """SELECT (SELECT count(*) FROM movimiento_inventario WHERE documento_id=%s) + (SELECT count(*) FROM operacion_costo WHERE documento_id=%s)
                               + (SELECT count(*) FROM documento_transicion WHERE documento_id=%s) + (SELECT count(*) FROM evento WHERE documento_id=%s)
                               + (SELECT count(*) FROM asiento WHERE documento_id=%s) + (SELECT count(*) FROM secuencia_agregado WHERE agregado_id=%s)
                               + (SELECT count(*) FROM documento_linea WHERE documento_id=%s)""", (d, d, d, d, d, d, d))
        est = escalar(cur, "SELECT estado FROM documento WHERE id=%s", (d,)); c.commit()
        assert n == 0 and est == 'borrador', (n, est)
        declarar(cur, d, 'kardex', 'ing', 1, 5, 50); declarar(cur, d, 'costo', 'flete', 1, None, 7)
        cur.execute("SELECT inv_registrar('ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,5,'KGM',50,'2026-11-10')", (d, l, u1))
        acumular(cur, 'flete', d, o, 'servicio', 7); cur.execute("SELECT documento_transicionar(%s,'confirmado','G001')", (d,)); c.commit()
        return f'sin efectos {r1}; fallo inyectado tras líneas + kárdex + costo + evento/outbox + asiento + confirmación: 0 filas en las siete tablas y documento en borrador; con efectos completos confirma'

    @prueba('T70', '294, 296, 297', 'Máquina de estados publicada es inmutable; el documento conserva su versión')
    def _(c):
        a = conn_admin(); k = a.cursor(); res = []
        try:
            k.execute("INSERT INTO tipo_documento_transicion SELECT empresa_id, id, 1, 'confirmado','cerrado','documentos.documento.confirmar', false FROM tipo_documento WHERE empresa_id=%s AND codigo='NI'", (u(EA),))
            a.commit(); res.append('ACEPTÓ')
        except Exception as ex:  # noqa: BLE001
            a.rollback(); res.append('NX039' if 'NX039' in str(ex) else str(ex)[:60])
        k.execute("SELECT id FROM tipo_documento WHERE empresa_id=%s AND codigo='OP'", (u(EA),)); t = k.fetchone()[0]; a.commit()
        cur = c.cursor(); ctx(cur); d_v1 = doc(cur, 'OP'); c.commit()
        k.execute("UPDATE tipo_documento SET maquina_version=2 WHERE id=%s", (t,))
        k.execute("INSERT INTO tipo_documento_transicion SELECT empresa_id, tipo_documento_id, 2, estado_origen, estado_destino, permiso, requiere_autorizacion FROM tipo_documento_transicion WHERE tipo_documento_id=%s AND maquina_version=1", (t,))
        k.execute("UPDATE tipo_documento SET maquina_publicada=2 WHERE id=%s", (t,)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d_v2 = doc(cur, 'OP'); vs = [escalar(cur, "SELECT maquina_version FROM documento WHERE id=%s", (x,)) for x in (d_v1, d_v2)]; c.commit()
        assert res == ['NX039'] and vs == [1, 2], (res, vs)
        return f'agregar transición a v1 publicada: {res[0]}; documento previo sigue en v1, nuevo en v2'

    # ============================================================ Concurrencia (210, 293, 303–306, 318, 181)
    @prueba('T71', '316, 210', 'Líneas vs contabilización: ninguna línea entra mientras se contabiliza, ni la contabilización ignora una línea en curso')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); p = prov(cur)
        def borrador(clave):
            cur.execute(f"INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, glosa) VALUES (%s,%s,{HUELLA},%s,'2026-11','2026-11-10','manual','concurrencia') RETURNING id", (u(EA), clave, d))
            a = cur.fetchone()[0]
            cur.execute("""INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda, centro_costo_id)
                           SELECT %s,%s,1,id,100,0,'PEN',(SELECT id FROM centro_costo WHERE empresa_id=%s AND codigo='COS') FROM cuenta WHERE empresa_id=%s AND codigo='633301'""", (u(EA), a, u(EA), u(EA)))
            cur.execute("""INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda, anexo_tipo, anexo_id)
                           SELECT %s,%s,2,id,0,100,'PEN','tercero',%s FROM cuenta WHERE empresa_id=%s AND codigo='421201'""", (u(EA), a, p, u(EA)))
            return a
        a1 = borrador('t71a'); a2 = borrador('t71b'); c.commit()
        def contab(a, espera):
            def f(k):
                x = k.cursor(); ctx(x); time.sleep(espera); x.execute("UPDATE asiento SET estado='contabilizado' WHERE id=%s", (a,)); time.sleep(0.8)
            return f
        def linea(a, espera, pausa):
            def f(k):
                x = k.cursor(); ctx(x); time.sleep(espera)
                x.execute("""INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda, centro_costo_id)
                             SELECT %s,%s,3,id,50,0,'PEN',(SELECT id FROM centro_costo WHERE empresa_id=%s AND codigo='COS') FROM cuenta WHERE empresa_id=%s AND codigo='633301'""", (u(EA), a, u(EA), u(EA)))
                time.sleep(pausa)
            return f
        e1 = concurrentes([contab(a1, 0), linea(a1, 0.3, 0)])          # contabiliza primero: la línea espera y se rechaza
        e2 = concurrentes([linea(a2, 0, 0.8), contab(a2, 0.3)])        # la línea va primero: la contabilización espera y ve el descuadre
        cur = c.cursor(); ctx(cur)
        n1 = escalar(cur, "SELECT count(*) FROM asiento_linea WHERE asiento_id=%s", (a1,)); s2 = escalar(cur, "SELECT estado FROM asiento WHERE id=%s", (a2,)); c.commit()
        assert e1[0] is None and 'NX100' in (e1[1] or '') and e2[0] is None and 'NX103' in (e2[1] or '') and n1 == 2 and s2 == 'borrador', (e1, e2, n1, s2)
        return 'contabilización primero → la línea concurrente NX100 (asiento queda con 2 líneas); línea primero → la contabilización espera y la rechaza NX103 (descuadre visto)'

    @prueba('T72', '318', 'Dos extornos simultáneos del mismo asiento: uno pasa')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); p = prov(cur)
        cur.execute("SELECT asiento_registrar('t72',%s,NULL,NULL,'2026-11-10','manual','a extornar',%s)", (d, lineas(('633301', 30, 0, None, None, 'COS'), ('421201', 0, 30, 'tercero', p, None)))); a = cur.fetchone()[0]; c.commit()
        def ext(clave):
            def f(k):
                x = k.cursor(); ctx(x); x.execute("SELECT asiento_extornar(%s,%s,'2026-11-12','extorno concurrente')", (a, clave)); time.sleep(0.3)
            return f
        err = concurrentes([ext('t72-1'), ext('t72-2')])
        cur = c.cursor(); ctx(cur); n = escalar(cur, "SELECT count(*) FROM asiento WHERE extorna_asiento_id=%s", (a,)); c.commit()
        assert sum(e is not None for e in err) == 1 and 'NX116' in [e for e in err if e][0] and n == 1, (err, n)
        return 'un extorno; el otro NX116'

    @prueba('T73', '303', 'Dos compensaciones simultáneas de la misma operación, cada una con su aprobación: una pasa')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T73'); op = acumular(cur, 'acu', d, o, 'material', 90); c.commit()
        ap1 = aprobar('costos.operacion.compensar', op, f'compensar:{op}:motivo uno', 'motivo uno'); ap2 = aprobar('costos.operacion.compensar', op, f'compensar:{op}:motivo dos', 'motivo dos')
        def comp_(clave, ap, motivo):
            def f(k):
                x = k.cursor(); ctx(x); x.execute("SELECT costo_compensar(%s,%s,%s,%s,'2026-11')", (clave, op, ap, motivo)); time.sleep(0.3)
            return f
        err = concurrentes([comp_('comp-a', ap1, 'motivo uno'), comp_('comp-b', ap2, 'motivo dos')])
        cur = c.cursor(); ctx(cur); s = escalar(cur, "SELECT costo_saldo(%s)", (o,)); c.commit()
        e = [x for x in err if x]
        assert len(e) == 1 and ('NX072' in e[0] or 'compensa_uq' in e[0]) and s == 0, (err, s)
        return f'una compensación; la otra rechazada ({e[0][:40]}); saldo 0, no −90'

    @prueba('T74', '304', 'Cierre del periodo de costos concurrente con una acumulación: espera y luego bloquea')
    def _(c):
        a = conn_admin(); k = a.cursor(); k.execute("INSERT INTO periodo_operativo VALUES (%s,'costos','2027-02','abierto')", (u(EA),)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T74'); c.commit()
        orden = []
        def acu(k):
            x = k.cursor(); ctx(x)
            x.execute("SELECT costo_acumular('t74',%s,NULL,'2027-02','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),10)", (d, o))
            time.sleep(1.0); orden.append('acumulado')
        def cerrar(k):
            time.sleep(0.3); x = k.cursor(); ctx(x); x.execute("SELECT costo_periodo_cerrar('2027-02')"); orden.append('cerrado')
        err = concurrentes([acu, cerrar])
        r = espera_error(c, "SELECT costo_acumular('t74b',%s,NULL,'2027-02','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),10)",
                         (d, o), 'NX060', setup=lambda k: ctx(k))
        assert err == [None, None] and orden == ['acumulado', 'cerrado'], (err, orden)
        return f'orden {orden}; luego {r}'

    @prueba('T75', '306', 'Transferencias cruzadas simultáneas P1→P2 y P2→P1: orden de bloqueo por UUID, sin interbloqueo')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); p1 = objeto(cur, 'proyecto', 'X1-T75'); p2 = objeto(cur, 'proyecto', 'X2-T75')
        acumular(cur, 'a1', d, p1, 'material', 100); acumular(cur, 'a2', d, p2, 'material', 100); c.commit()
        def tr(o, dd, clave):
            def f(k):
                x = k.cursor(); ctx(x)
                x.execute("SELECT costo_transferir(%s,'transferencia',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s)",
                          (clave, d, o, Json([{'objeto': str(dd), 'importe': 40}]))); time.sleep(0.4)
            return f
        err = concurrentes([tr(p1, p2, 'x12'), tr(p2, p1, 'x21')])
        cur = c.cursor(); ctx(cur); s = [escalar(cur, "SELECT costo_saldo(%s)", (x,)) for x in (p1, p2)]; c.commit()
        assert err == [None, None] and s == [100, 100], (err, s)
        return 'ambas pasan sin deadlock; saldos 100 y 100'

    @prueba('T76', '288', 'Dos consumidores procesan el mismo evento a la vez: un solo efecto')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur)
        cur.execute("SELECT evento_publicar('op.liberada',1,'op',gen_random_uuid(),%s,'{}'::jsonb,ARRAY['costos'])", (d,)); ev = cur.fetchone()[0]; c.commit()
        hechos = []
        def consumir(k):
            x = k.cursor(); ctx(x)
            x.execute("SELECT evento_reclamar(%s,'costos')", (ev,))
            if x.fetchone()[0]:
                x.execute("SELECT evento_marcar_procesado(%s,'costos')", (ev,)); hechos.append(1); time.sleep(0.5)
        err = concurrentes([consumir, consumir])
        cur = c.cursor(); ctx(cur); cur.execute("SELECT estado, intentos FROM evento_entrega WHERE evento_id=%s", (ev,)); est = cur.fetchone(); c.commit()
        assert err == [None, None] and len(hechos) == 1 and est == ('procesado', 1), (err, hechos, est)
        return 'el segundo consumidor salta la fila bloqueada (SKIP LOCKED); 1 efecto, intentos = 1'

    @prueba('T77', '276', 'Dos sesiones asignan a la vez permisos incompatibles al mismo usuario por roles distintos: una se rechaza')
    def _(c):
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,'rol_prueba_a'),(%s,'rol_prueba_b') RETURNING id", (u(EA), u(EA))); ra, rb = [x[0] for x in k.fetchall()]
        k.execute("INSERT INTO usuario_empresa_rol VALUES (%s,%s,%s),(%s,%s,%s)", (u(EA), u(U3), ra, u(EA), u(U3), rb)); a.commit(); a.close()
        def asignar(rol, permiso):
            def f(k2):
                x = k2.cursor(); x.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (u(EA), rol, permiso)); time.sleep(0.4)
            return f
        err = concurrentes_admin([asignar(ra, 'inventario.ajuste.registrar'), asignar(rb, 'inventario.ajuste.aprobar')])
        e = [x for x in err if x]
        assert len(e) == 1 and 'NX010' in e[0], err
        return 'una asignación pasa; la otra NX010 (bloqueo consultivo por empresa)'

    # ============================================================ Libro de costos y kárdex (300–319)
    @prueba('T78', '308', 'Distribución: los importes deben ser el reparto exacto de la base')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); x = objeto(cur, 'proyecto', 'X-T78'); o1 = objeto(cur, 'op', 'OP-T78a'); o2 = objeto(cur, 'op', 'OP-T78b')
        acumular(cur, 'cif', d, x, 'cif_fijo', 300); c.commit()
        q = "SELECT costo_transferir('dist','distribucion',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='cif_fijo' AND empresa_id=app_empresa_id()),%s,'minutos')"
        r = espera_error(c, q, (d, x, Json([{'objeto': str(o1), 'importe': 200, 'base': 100}, {'objeto': str(o2), 'importe': 100, 'base': 200}])), 'NX067', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur); cur.execute(q, (d, x, Json([{'objeto': str(o1), 'importe': 100, 'base': 100}, {'objeto': str(o2), 'importe': 200, 'base': 200}]))); c.commit()
        return f'importes invertidos {r}; reparto 1:2 aceptado'

    @prueba('T79', '309', 'Un componente solo recibe las fuentes que admite')
    def _(c):
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO componente_costo (empresa_id, codigo, naturaleza, capitalizable, fuentes_permitidas) VALUES (%s,'mod_directa','mano_obra',true,'{planilla}')", (u(EA),)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T79'); c.commit()
        q = "SELECT costo_acumular(%s,%s,NULL,'2026-11',%s,gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='mod_directa' AND empresa_id=app_empresa_id()),50)"
        r = espera_error(c, q, ('mod', d, 'compra', o), 'NX062', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur); cur.execute(q, ('mod', d, 'planilla', o)); c.commit()
        return f'fuente compra {r}; fuente planilla aceptada'

    @prueba('T80', '311', 'Transformación: no sale más de lo que entra')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'partida', 'P-T80'); u1 = ubic(cur); lh = lote(cur, 'L-T80h')
        cur.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, valoracion, fecha) SELECT %s, id, 'PP-T80', 'partida', 'libro_costos', '2026-11-01' FROM item WHERE empresa_id=%s AND codigo='HIL-01' RETURNING id", (u(EA), u(EA))); lt = cur.fetchone()[0]
        cur.execute("SELECT inv_registrar('ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,100,'KGM',1000,'2026-11-10')", (d, lh, u1))
        cur.execute("SELECT inv_registrar('cons',%s,NULL,'consumo',%s,%s,NULL,%s,100,'KGM',NULL,'2026-11-10')", (d, lh, u1, o)); mc = cur.fetchone()[0]
        cur.execute("SELECT costo_acumular('mat',%s,NULL,'2026-11','consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),1000,100,%s)", (d, mc, o, mc))
        cur.execute("SELECT inv_registrar('sal',%s,NULL,'ingreso',%s,NULL,%s,NULL,105,'KGM',0,'2026-11-10')", (d, lt, u1)); ms = cur.fetchone()[0]
        cur.execute("INSERT INTO transformacion (empresa_id, documento_id, proceso, objeto_costo_id, merma_estandar_pct) VALUES (%s,%s,'tejido',%s,3) RETURNING id", (u(EA), d, o)); t = cur.fetchone()[0]
        cur.execute("INSERT INTO transformacion_entrada VALUES (%s,%s,%s)", (u(EA), t, mc)); c.commit()
        return espera_error(c, "INSERT INTO transformacion_salida VALUES (%s,%s,%s)", (u(EA), t, ms), 'NX089', setup=lambda k: ctx(k), commit=True)

    @prueba('T81', '312, 313, 162', 'Promedio ponderado por ítem y almacén; la devolución vuelve al costo histórico')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T81')
        ls = []
        for cod in ('AV-1', 'AV-2'):
            cur.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, fecha) SELECT %s, id, %s, 'compra', '2026-11-01' FROM item WHERE empresa_id=%s AND codigo='AVI-01' RETURNING id", (u(EA), cod, u(EA))); ls.append(cur.fetchone()[0])
        cur.execute("SELECT inv_registrar('i1',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'NIU',10,'2026-11-10')", (d, ls[0], u1))
        cur.execute("SELECT inv_registrar('i2',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'NIU',20,'2026-11-10')", (d, ls[1], u1))
        cur.execute("SELECT inv_registrar('c1',%s,NULL,'consumo',%s,%s,NULL,%s,10,'NIU',NULL,'2026-11-11')", (d, ls[0], u1, o)); mc = cur.fetchone()[0]
        cto = escalar(cur, "SELECT costo_total FROM movimiento_inventario WHERE id=%s", (mc,))
        cur.execute("SELECT costo_acumular('k1',%s,NULL,'2026-11','consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s,10,%s)", (d, mc, o, cto, mc)); c.commit()
        prom = escalar(cur, "SELECT array[cantidad_base, costo_total] FROM item_promedio p JOIN item i ON i.empresa_id=p.empresa_id AND i.id=p.item_id WHERE i.codigo='AVI-01' AND p.empresa_id=%s", (u(EA),))
        cur.execute("SELECT inv_registrar('i3',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'NIU',40,'2026-11-12')", (d, ls[0], u1))
        cur.execute("SELECT inv_compensar('dev1',%s,4)", (mc,)); dv = cur.fetchone()[0]
        cdev = escalar(cur, "SELECT costo_total FROM movimiento_inventario WHERE id=%s", (dv,)); c.commit()
        assert float(cto) == 15 and [float(x) for x in prom] == [10, 15] and float(cdev) == 6, (cto, prom, cdev)
        return 'consumo de 10 und del lote barato a promedio S/ 15.00 (no 10.00); promedio queda 10 und / 15.00; devolución de 4 a S/ 6.00 (histórico, no el promedio nuevo)'

    @prueba('T82', '315', 'Sin retroactividad: no se registra antes del último movimiento del lote')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); u1 = ubic(cur); l = lote(cur, 'L-T82')
        cur.execute("SELECT inv_registrar('a',%s,NULL,'ingreso',%s,NULL,%s,NULL,5,'KGM',50,'2026-11-20')", (d, l, u1)); c.commit()
        return espera_error(c, "SELECT inv_registrar('b',%s,NULL,'ingreso',%s,NULL,%s,NULL,5,'KGM',50,'2026-11-15')", (d, l, u1), 'NX094', setup=lambda k: ctx(k))

    @prueba('T83', '319', 'Moneda extranjera: importe en soles = importe ME × TC')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', moneda='USD', tc=3.75); p = prov(cur); c.commit()
        ls = Json([{'cuenta': '633301', 'cargo': 380, 'moneda': 'USD', 'importe_me': 100, 'tc': 3.75, 'cc': 'COS'},
                   {'cuenta': '421201', 'abono': 380, 'moneda': 'USD', 'importe_me': 100, 'tc': 3.75, 'anexo_tipo': 'tercero', 'anexo_id': p}])
        return espera_error(c, "SELECT asiento_registrar('t83',%s,NULL,NULL,'2026-11-10','manual','ME por TC',%s)", (d, ls), 'NX119', setup=lambda k: ctx(k))

    @prueba('T84', '300, 314', 'El costo de un consumo es material, de acumulación y del periodo de su fecha')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); u1 = ubic(cur); l = lote(cur, 'L-T84'); o = objeto(cur, 'op', 'OP-T84')
        cur.execute("SELECT inv_registrar('ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); c.commit()
        def intento(k, componente, periodo):
            k.execute("SELECT inv_registrar('cons',%s,NULL,'consumo',%s,%s,NULL,%s,10,'KGM',NULL,'2026-11-10')", (d, l, u1, o)); mv = k.fetchone()[0]
            k.execute("SELECT costo_acumular('k',%s,NULL,%s,'consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo=%s AND empresa_id=app_empresa_id()),100,10,%s)", (d, periodo, mv, o, componente, mv))
        r1 = espera_error(c, "SELECT 1", (), 'NX088', setup=lambda k: (ctx(k), intento(k, 'servicio', '2026-11')), commit=True)
        r2 = espera_error(c, "SELECT 1", (), 'NX088', setup=lambda k: (ctx(k), intento(k, 'material', '2026-12')), commit=True)
        return f'componente servicio {r1}; periodo distinto a la fecha {r2}'

    @prueba('T85', '307', 'No se agrega un hijo a un padre cerrado')
    def _(c):
        cur = c.cursor(); ctx(cur); g = objeto(cur, 'grupo_produccion', 'G-T85'); o = objeto(cur, 'op', 'OP-T85')
        cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (g,)); c.commit()
        return espera_error(c, "INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), o, g), 'NX059', setup=lambda k: ctx(k))

    @prueba('T86', '291, 292', 'Documento histórico confirmado después de activar Contabilidad: se contabiliza solo con fecha ≥ corte')
    def _(c):
        a = conn_admin(); k = a.cursor(); k.execute("INSERT INTO periodo_contable VALUES (%s,'2026-10','abierto') ON CONFLICT DO NOTHING", (u(EA),)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', fecha='2026-10-20')
        cur.execute("SELECT documento_transicionar(%s,'confirmado','H001')", (d,))
        cur.execute("SELECT evento_publicar('compra.ingreso',1,'doc',%s,%s,'{}'::jsonb,ARRAY[]::text[])", (d, d)); ev = cur.fetchone()[0]
        pv = escalar(cur, "SELECT id FROM plantilla_version WHERE empresa_id=%s AND publicada LIMIT 1", (u(EA),)); c.commit()
        q = f"INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, evento_id, plantilla_version_id, periodo, fecha, origen, glosa) VALUES (%s,%s,{HUELLA},%s,%s,%s,%s,%s,'automatico','histórico')"
        r = espera_error(c, q, (u(EA), 't86a', d, ev, pv, '2026-10', '2026-10-25'), 'NX111', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur); cur.execute(q, (u(EA), 't86b', d, ev, pv, '2026-11', '2026-11-02')); c.commit()
        return f'con fecha 25/10 {r}; con fecha 02/11 aceptado (no estaba en saldos iniciales)'

    @prueba('T87', '344, D-048', 'Tasa de CIF fijos con capacidad normal: producción cero, normal y sobre la normal')
    def _(c):
        cur = c.cursor(); ctx(cur)
        cur.execute("SELECT (cif_tasa(10000,0,50000)).*"); cero = cur.fetchone()
        cur.execute("SELECT (cif_tasa(10000,40000,50000)).*"); baja = cur.fetchone()
        cur.execute("SELECT (cif_tasa(10000,60000,50000)).*"); alta = cur.fetchone(); c.commit()
        r = espera_error(c, "SELECT cif_tasa(10000,40000,NULL)", (), 'NX131', setup=lambda k: ctx(k))
        assert (float(cero[1]), float(cero[2])) == (0, 10000) and (float(baja[1]), float(baja[2])) == (8000, 2000) and (float(alta[1]), float(alta[2])) == (10000, 0), (cero, baja, alta)
        return f'producción 0 → absorbe 0 / no absorbido 10,000; 80 % → 8,000 / 2,000; 120 % → 10,000 / 0 (sin sobreabsorber); sin capacidad normal {r}'

    @prueba('T88', '310, I13', 'No cierra el periodo de costos con una orden de servicio con saldo')
    def _(c):
        a = conn_admin(); k = a.cursor(); k.execute("INSERT INTO periodo_operativo VALUES (%s,'costos','2027-03','abierto')", (u(EA),)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d = doc(cur); os_ = objeto(cur, 'orden_servicio', 'OS-T88')
        cur.execute("SELECT costo_acumular('conf',%s,NULL,'2027-03','servicio',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),100)", (d, os_)); c.commit()
        return espera_error(c, "SELECT costo_periodo_cerrar('2027-03')", (), 'NX118', setup=lambda k: ctx(k))

    @prueba('T89', '290', 'Evento compensatorio: mismo agregado y de anulación o ajuste')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); ag = str(uuid.uuid4())
        cur.execute("SELECT evento_publicar('compra.recibida',1,'oc',%s,%s,'{}'::jsonb,ARRAY[]::text[])", (ag, d)); ev = cur.fetchone()[0]; c.commit()
        r1 = espera_error(c, "SELECT evento_publicar('compra.anulada',1,'oc',gen_random_uuid(),%s,'{}'::jsonb,ARRAY[]::text[],%s)", (d, ev), 'NX043', setup=lambda k: ctx(k))
        r2 = espera_error(c, "SELECT evento_publicar('compra.recibida',1,'oc',%s,%s,'{}'::jsonb,ARRAY[]::text[],%s)", (ag, d, ev), 'NX043', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur); cur.execute("SELECT evento_publicar('compra.anulada',1,'oc',%s,%s,'{}'::jsonb,ARRAY[]::text[],%s)", (ag, d, ev)); c.commit()
        return f'otro agregado {r1}; tipo no compensatorio {r2}; anulación del mismo agregado aceptada'

    @prueba('T90', '287', 'Descartar una entrega exige aprobación de otro usuario')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur)
        cur.execute("SELECT evento_publicar('op.liberada',1,'op',gen_random_uuid(),%s,'{}'::jsonb,ARRAY['tesoreria'])", (d,)); ev = cur.fetchone()[0]
        cur.execute("SELECT evento_marcar_error(%s,'tesoreria','timeout')", (ev,)); c.commit()
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, 'documentos.evento.descartar' FROM rol WHERE empresa_id=%s AND codigo='autorizador'", (u(EA),)); a.commit(); a.close()
        r = espera_error(c, "SELECT evento_descartar(%s,'tesoreria',%s,'no aplica')", (ev, str(uuid.uuid4())), 'NX035', setup=lambda k: ctx(k))
        ap = aprobar('documentos.evento.descartar', ev, f'descartar:{ev}:tesoreria:no aplica', 'no aplica')
        cur = c.cursor(); ctx(cur); cur.execute("SELECT evento_descartar(%s,'tesoreria',%s,'no aplica')", (ev, ap))
        est = escalar(cur, "SELECT estado FROM evento_entrega WHERE evento_id=%s", (ev,)); c.commit()
        assert est == 'descartado'
        return f'sin aprobación {r}; con aprobación de U2: descartado'

    @prueba('T91', '285, I11', 'Un usuario de B no alcanza filas de A por ninguna función del motor')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T91'); acumular(cur, 'a', d, o, 'material', 10); c.commit()
        r1 = espera_error(c, "SELECT costo_transferir_fraccion('x',%s,NULL,'2026-11',%s,%s,1)", (d, o, o), 'foreign key', setup=lambda k: ctx(k, EB, UB))
        cur = c.cursor(); ctx(cur, EB, UB); s = escalar(cur, "SELECT costo_saldo(%s)", (o,)); vis = escalar(cur, "SELECT count(*) FROM objeto_costo WHERE id=%s", (o,)); c.commit()
        assert s == 0 and vis == 0, (s, vis)
        return f'transferencia sobre objeto de A desde B: {r1}; saldo y objeto invisibles (0)'

    # ============================================================ Complementarias (286, 295, 298, 301, 305)
    @prueba('T92', '286', 'Un evento sin entrega para el suscriptor no bloquea su secuencia')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); ag = str(uuid.uuid4())
        cur.execute("SELECT evento_publicar('op.liberada',1,'op',%s,%s,'{}'::jsonb,ARRAY['tesoreria'])", (ag, d))
        cur.execute("SELECT evento_publicar('op.cerrada',1,'op',%s,%s,'{}'::jsonb,ARRAY['costos'])", (ag, d)); e2 = cur.fetchone()[0]; c.commit()
        cur.execute("SELECT evento_marcar_procesado(%s,'costos')", (e2,)); est = escalar(cur, "SELECT estado FROM evento_entrega WHERE evento_id=%s", (e2,)); c.commit()
        assert est == 'procesado'
        return 'el evento 1 (solo para tesorería) no detiene al suscriptor costos en el evento 2'

    @prueba('T93', '295', 'Un tipo que no exige número se confirma sin serie; uno que lo exige no')
    def _(c):
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, requiere_numero) VALUES (%s,'PR','almacenes',false) RETURNING id", (u(EA),)); t = k.fetchone()[0]
        k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','documentos.documento.confirmar',false)", (u(EA), t))
        k.execute("UPDATE tipo_documento SET maquina_publicada=1 WHERE id=%s", (t,)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d1 = doc(cur, 'PR'); cur.execute("SELECT documento_transicionar(%s,'confirmado')", (d1,)); c.commit()
        cur = c.cursor(); ctx(cur); d2 = doc(cur); c.commit()
        r = espera_error(c, "SELECT documento_transicionar(%s,'confirmado')", (d2,), 'NX036', setup=lambda k: ctx(k))
        return f'PR confirmado sin número; NI sin serie {r}'

    @prueba('T94', '298', 'Activar Contabilidad exige plan de cuentas, periodo abierto y plantillas publicadas')
    def _(c):
        return espera_error(c, "SELECT modulo_activar('contabilidad','confeccion','2026-12-01')", (), 'NX025', setup=lambda k: ctx(k, EB, UB))

    @prueba('T95', '301', 'Las acumulaciones ligadas a un consumo no exceden su costo')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); u1 = ubic(cur); l = lote(cur, 'L-T95'); o = objeto(cur, 'op', 'OP-T95')
        cur.execute("SELECT inv_registrar('ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); c.commit()
        def doble(k):
            k.execute("SELECT inv_registrar('cons',%s,NULL,'consumo',%s,%s,NULL,%s,10,'KGM',NULL,'2026-11-10')", (d, l, u1, o)); mv = k.fetchone()[0]
            for i in (1, 2):
                k.execute("SELECT costo_acumular(%s,%s,NULL,'2026-11','consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),100,10,%s)",
                          (f'k:{i}', d, gen_fuente(mv, i), o, mv))
        return espera_error(c, "SELECT 1", (), 'NX086', setup=lambda k: (ctx(k), doble(k)), commit=True)

    def gen_fuente(mv, i):
        return str(mv) if i == 1 else str(uuid.uuid4())

    @prueba('T96', '305', 'Cierre de un objeto concurrente con una transferencia entrante: la transferencia espera y se rechaza')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); p = objeto(cur, 'proyecto', 'X-T96'); o = objeto(cur, 'op', 'OP-T96')
        acumular(cur, 'a', d, p, 'material', 50); c.commit()
        def cerrar(k):
            x = k.cursor(); ctx(x); x.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (o,)); time.sleep(0.8)
        def transferir(k):
            time.sleep(0.3); x = k.cursor(); ctx(x)
            x.execute("SELECT costo_transferir_fraccion('tr',%s,NULL,'2026-11',%s,%s,1)", (d, p, o))
        err = concurrentes([cerrar, transferir])
        cur = c.cursor(); ctx(cur); s = [escalar(cur, "SELECT costo_saldo(%s)", (x,)) for x in (p, o)]; c.commit()
        assert err[0] is None and 'NX061' in (err[1] or '') and s == [50, 0], (err, s)
        return 'el cierre toma el objeto primero; la transferencia espera el bloqueo, ve el objeto cerrado y se rechaza (NX061); saldos intactos'
