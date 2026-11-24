"""Pruebas de las observaciones 385 y 386 sobre el DDL v0.9.

T121 (385): autenticidad de la fuente económica. Fuentes inexistentes, inventadas, no autorizadas, de otro módulo, de
otro documento, de otra empresa, duplicadas y registradas en concurrencia; identificador generado por la base,
inmutabilidad, usuario y auditoría; la función real de Contabilidad.
T122 (386): la acumulación de costo y la fuente de su línea se comparan en tipo e identificador a la vez: el mismo
UUID con otro tipo se rechaza al commit, con rollback completo.
"""
import time
import uuid

from fuentes_v09 import declarar, registrar_fuente

UL = uuid.UUID(int=0x1EC)


def registrar_r4f(g):
    prueba, espera_error, ctx = g['prueba'], g['espera_error'], g['ctx']
    doc, objeto, lote, ubic, escalar, lineas, acumular = g['doc'], g['objeto'], g['lote'], g['ubic'], g['escalar'], g['lineas'], g['acumular']
    conn_admin, concurrentes = g['conn_admin'], g['concurrentes']
    EA, EB, U1, UB, u = g['EA'], g['EB'], g['U1'], g['UB'], g['u']

    def admin(sql, args=(), uno=False):
        a = conn_admin(); k = a.cursor(); k.execute(sql, args)
        r = k.fetchone() if uno else None
        a.commit(); a.close()
        return r[0] if r else None

    def nuevo(c, tipo):
        k = c.cursor(); ctx(k); d = doc(k, tipo); c.commit()
        return d

    def filas_doc(k, d):
        return escalar(k, """SELECT (SELECT count(*) FROM documento_linea WHERE documento_id=%s) + (SELECT count(*) FROM movimiento_inventario WHERE documento_id=%s)
                                  + (SELECT count(*) FROM operacion_costo WHERE documento_id=%s) + (SELECT count(*) FROM asiento WHERE documento_id=%s)
                                  + (SELECT count(*) FROM documento_transicion WHERE documento_id=%s) + (SELECT count(*) FROM operacion_fuente WHERE documento_id=%s)""",
                       (d, d, d, d, d, d))

    # ------------------------------------------------------------------ 385
    @prueba('T121', '385', 'Fuente económica auténtica: registrada por el módulo dueño con su rol, existente, de la empresa y del documento, única, inmutable, con id de la base, usuario y auditoría; concurrencia')
    def _(c):
        res = []
        # funciones «impostoras» instaladas como lo haría una migración maliciosa o errada: el rol de Compras intenta
        # registrar operaciones de Almacenes, y el de Almacenes intenta imponer el identificador
        a = conn_admin(); k = a.cursor()
        k.execute("""CREATE OR REPLACE FUNCTION prueba_impostor_compras(p_documento uuid) RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
                     DECLARE v uuid; BEGIN
                       INSERT INTO operacion_fuente (empresa_id, modulo, tipo, referencia, documento_id, registrado_por)
                       VALUES (app_empresa_id(), 'almacenes', 'ingreso', 'impostor-' || p_documento, p_documento, app_usuario_id()) RETURNING id INTO v;
                       RETURN v; END $$""")
        k.execute("ALTER FUNCTION prueba_impostor_compras(uuid) OWNER TO nexia_mod_compras")
        k.execute("""CREATE OR REPLACE FUNCTION prueba_id_impuesto(p_documento uuid, p_id uuid) RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
                     DECLARE v uuid; BEGIN
                       INSERT INTO operacion_fuente (id, empresa_id, modulo, tipo, referencia, documento_id, registrado_por)
                       VALUES (p_id, app_empresa_id(), 'almacenes', 'ingreso', 'id-impuesto-' || p_documento, p_documento, app_usuario_id()) RETURNING id INTO v;
                       RETURN v; END $$""")
        k.execute("ALTER FUNCTION prueba_id_impuesto(uuid,uuid) OWNER TO nexia_mod_almacenes")
        k.execute("GRANT EXECUTE ON FUNCTION prueba_impostor_compras(uuid), prueba_id_impuesto(uuid,uuid) TO nexia_app")
        a.commit(); a.close()
        d = nuevo(c, 'TL')
        decl = "SELECT documento_linea_declarar('almacenes',%s,'kardex','ing',1,'declarada',10,100,'almacenes.ingreso',%s)"
        r = espera_error(c, decl, (d, str(uuid.uuid4())), 'NX129', setup=lambda k: ctx(k)); res.append(f'UUID inventado como fuente: {r}')
        r = espera_error(c, "INSERT INTO operacion_fuente (empresa_id, modulo, tipo, referencia, documento_id, registrado_por) VALUES (%s,'almacenes','ingreso','directo',%s,%s)",
                         (u(EA), d, u(U1)), 'permission denied', setup=lambda k: ctx(k)); res.append('la aplicación inserta una fuente directamente: rechazado por privilegio')
        r = espera_error(c, "SELECT prueba_impostor_compras(%s)", (d,), 'NX129', setup=lambda k: ctx(k)); res.append(f'el rol de Compras registra una operación de Almacenes: {r}')
        r = espera_error(c, "SELECT prueba_fuente_contabilidad(%s,'asiento','x')", (d,), 'NX129',
                         setup=lambda k: (ctx(k), k.execute("INSERT INTO prueba_operacion_modulo VALUES (app_empresa_id(),'contabilidad','x')")))
        res.append(f'Contabilidad registra una operación sobre un documento de Almacenes: {r}')
        r = espera_error(c, "SELECT prueba_fuente_almacenes(%s,'ingreso','no-existe-en-el-modulo')", (d,), 'NX129', setup=lambda k: ctx(k))
        res.append(f'registro inexistente en la tabla del módulo: {r}')
        r = espera_error(c, "SELECT prueba_fuente_almacenes(%s,'ingreso','r1')", (d,), 'NX011', setup=lambda k: (ctx(k, EA, UL), k.execute("INSERT INTO prueba_operacion_modulo VALUES (app_empresa_id(),'almacenes','r1') ON CONFLICT DO NOTHING")))
        res.append(f'usuario sin permiso pide al módulo registrar: {r}')
        impuesto = str(uuid.uuid4())
        k = c.cursor(); ctx(k); k.execute("SELECT prueba_id_impuesto(%s,%s)", (d, impuesto)); real = str(k.fetchone()[0])
        f1 = registrar_fuente(k, d, 'ingreso', f'T121-{d}-1')
        k.execute("SELECT registrado_por::text, modulo, tipo FROM operacion_fuente WHERE id=%s", (f1,)); quien = k.fetchone(); c.commit()
        assert real != impuesto and quien == (str(u(U1)), 'almacenes', 'ingreso'), (real, impuesto, quien)
        res.append('el módulo intenta imponer el identificador: la base genera otro; la fuente queda con el usuario real, el módulo y el tipo')
        nau = admin("SELECT count(*) FROM auditoria WHERE tabla='operacion_fuente' AND registro_id=%s", (f1,), True)
        assert nau == 1, nau
        res.append('cada registro deja su fila de auditoría')
        r = espera_error(c, "SELECT prueba_fuente_almacenes(%s,'ingreso',%s)", (d, f'T121-{d}-1'), 'NX128', setup=lambda k: ctx(k)); res.append(f'el mismo registro del módulo dos veces: {r}')
        for texto, sql in (('UPDATE', "UPDATE operacion_fuente SET referencia='otra' WHERE id=%s"), ('DELETE', "DELETE FROM operacion_fuente WHERE id=%s")):
            espera_error(c, sql, (f1,), 'permission denied', setup=lambda k: ctx(k)); res.append(f'{texto} de una fuente: rechazado por privilegio')
        d2 = nuevo(c, 'TL')
        r = espera_error(c, decl, (d2, f1), 'NX129', setup=lambda k: ctx(k)); res.append(f'fuente registrada para otro documento: {r}')
        r = espera_error(c, "SELECT documento_linea_declarar('almacenes',%s,'kardex','ing',1,'declarada',10,100,'almacenes.otro_tipo',%s)", (d, f1), 'NX129', setup=lambda k: ctx(k))
        res.append(f'fuente existente con otro tipo declarado: {r}')
        k = c.cursor(); ctx(k, EB, UB); visible = escalar(k, "SELECT count(*) FROM operacion_fuente WHERE id=%s", (f1,)); c.commit()
        assert visible == 0, visible
        res.append('la fuente de EA es invisible desde EB (RLS); EB no puede referenciarla')
        k = c.cursor(); ctx(k); declarar(k, d, 'kardex', 'ing', 1, 10, 100, fuente=('ingreso', f1)); c.commit()
        # documento ya confirmado: no admite fuentes nuevas
        dc = nuevo(c, 'NI'); k = c.cursor(); ctx(k); k.execute("SELECT documento_transicionar(%s,'confirmado','N001')", (dc,)); c.commit()
        r = espera_error(c, "SELECT prueba_fuente_almacenes(%s,'ingreso','tarde')", (dc,), 'NX124',
                         setup=lambda k: (ctx(k), k.execute("INSERT INTO prueba_operacion_modulo VALUES (app_empresa_id(),'almacenes','tarde') ON CONFLICT DO NOTHING")))
        res.append(f'operación fuente para un documento ya confirmado: {r}')
        # concurrencia: el mismo registro del módulo, registrado a la vez por dos sesiones
        d3 = nuevo(c, 'TL'); ref = f'T121-{d3}-c'
        k = c.cursor(); ctx(k); k.execute("INSERT INTO prueba_operacion_modulo VALUES (app_empresa_id(),'almacenes',%s)", (ref,)); c.commit()
        def registra(espera, retiene):
            def f(kk):
                time.sleep(espera); x = kk.cursor(); ctx(x); x.execute("SELECT prueba_fuente_almacenes(%s,'ingreso',%s)", (d3, ref)); time.sleep(retiene)
            return f
        e = concurrentes([registra(0, 0.8), registra(0.3, 0)])
        n = admin("SELECT count(*) FROM operacion_fuente WHERE referencia=%s", (ref,), True)
        assert e[0] is None and 'NX128' in (e[1] or '') and n == 1, (e, n)
        res.append('el mismo registro del módulo a la vez en dos sesiones: la segunda espera al índice único y se rechaza (NX128); una sola fuente')
        # función real de Contabilidad
        k = c.cursor(); ctx(k); das = doc(k, 'AS'); c.commit()
        r = espera_error(c, "SELECT contabilidad_fuente_asiento_manual(%s)", (d,), 'NX129', setup=lambda k: ctx(k)); res.append(f'Contabilidad: fuente de asiento manual para un documento que no es AS: {r}')
        r = espera_error(c, "SELECT contabilidad_fuente_asiento_manual(%s)", (das,), 'NX011', setup=lambda k: ctx(k, EA, UL)); res.append(f'Contabilidad: usuario sin permiso de registrar asientos: {r}')
        k = c.cursor(); ctx(k); k.execute("SELECT contabilidad_fuente_asiento_manual(%s)", (das,)); fa = k.fetchone()[0]
        k.execute("SELECT modulo, tipo, referencia FROM operacion_fuente WHERE id=%s", (fa,)); fila = k.fetchone(); c.commit()
        assert fila == ('contabilidad', 'asiento_manual', str(das)), fila
        r = espera_error(c, "SELECT contabilidad_fuente_asiento_manual(%s)", (das,), 'NX128', setup=lambda k: ctx(k)); res.append(f'Contabilidad: la misma fuente dos veces: {r}')
        res.append('Contabilidad: el asiento manual registra su fuente contabilidad.asiento_manual con su rol')
        return '; '.join(res)

    # ------------------------------------------------------------------ 386
    @prueba('T122', '386', 'Fuente de costos: mismo UUID con otro tipo de fuente se rechaza al commit con rollback completo; comparación conjunta y segura frente a NULL')
    def _(c):
        res = []
        k = c.cursor(); ctx(k)
        k.execute("""SELECT ('compra'::text, %s::uuid) IS DISTINCT FROM ('conformidad'::text, %s::uuid),
                            (NULL::text, %s::uuid) IS DISTINCT FROM ('compra'::text, %s::uuid),
                            ('compra'::text, %s::uuid) IS DISTINCT FROM ('compra'::text, %s::uuid)""", (str(u(EA)),) * 6)
        dif_tipo, dif_nulo, igual = k.fetchone(); c.commit()
        assert dif_tipo and dif_nulo and not igual
        res.append('comparación de fila: otro tipo → distinta; NULL frente a tipo → distinta; mismo tipo e id → igual')
        def caso(tipo_operacion):
            def f(kk):
                ctx(kk)
                d_ = doc(kk, 'TL'); lt = lote(kk, f'L-386-{uuid.uuid4().hex[:6]}'); u1 = ubic(kk); o = objeto(kk, 'op', f'OP-386-{uuid.uuid4().hex[:6]}')
                declarar(kk, d_, 'kardex', 'ing', 1, 10, 100); declarar(kk, d_, 'costo', 'flete', 1, None, 7); declarar(kk, d_, 'asiento', 'total', 1, None, 107)
                from fuentes_v09 import fuente_de
                src = fuente_de(d_, 'costo', 'flete', 1)
                kk.execute("SELECT inv_registrar('ing:1',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d_, lt, u1))
                kk.execute("SELECT costo_acumular('flete',%s,NULL,'2026-11',%s,%s,%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),7)",
                           (d_, tipo_operacion, src, o))
                kk.execute("SELECT id FROM tercero WHERE empresa_id=app_empresa_id() LIMIT 1"); prov = str(kk.fetchone()[0])
                kk.execute("SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','fuente 386',%s)",
                           (f'k-{uuid.uuid4()}', d_, lineas(('241101', 100, 0, None, None, None), ('231201', 7, 0, 'objeto_costo', str(o), None), ('421201', 0, 107, 'tercero', prov, None))))
                kk.execute("SELECT documento_transicionar(%s,'confirmado','K001')", (d_,))
                caso.doc = d_
            return f
        # 9.ª instrucción del cierre de R4: también sin efectos residuales en kárdex, existencias, libro de costos ni asientos
        conteo = """SELECT json_build_object('documento', (SELECT count(*) FROM documento), 'operacion_fuente', (SELECT count(*) FROM operacion_fuente),
                                         'documento_linea', (SELECT count(*) FROM documento_linea), 'operacion_costo', (SELECT count(*) FROM operacion_costo),
                                         'movimiento_costo', (SELECT count(*) FROM movimiento_costo), 'movimiento_inventario', (SELECT count(*) FROM movimiento_inventario),
                                         'existencia', (SELECT coalesce(sum(cantidad_base), 0) || '|' || coalesce(sum(costo_total), 0) FROM existencia), 'lote', (SELECT count(*) FROM lote),
                                         'asiento', (SELECT count(*) FROM asiento), 'asiento_linea', (SELECT count(*) FROM asiento_linea),
                                         'documento_transicion', (SELECT count(*) FROM documento_transicion))::text"""
        n0 = admin(conteo, (), True)
        r = espera_error(c, "SELECT 1", (), 'NX128', setup=caso('conformidad'), commit=True)
        n1 = admin(conteo, (), True)
        assert n1 == n0, (n0, n1)
        res.append(f'la línea declara la fuente compra:<id> y la acumulación registra conformidad:<el mismo id>: {r} al commit; rollback completo: 0 filas nuevas en documento, fuente, líneas, operación y movimientos de costo, kárdex, lote, asiento y líneas del asiento, transición; existencias (cantidad y costo) sin cambio')
        k = c.cursor(); caso('compra')(k); c.commit()
        k = c.cursor(); ctx(k); est = escalar(k, "SELECT estado FROM documento WHERE id=%s", (caso.doc,)); c.commit()
        assert est == 'confirmado', est
        res.append('mismo tipo y mismo id: confirma')
        return '; '.join(res)
