"""v0.9: copia de pruebas_r4_cierre_v08.py. En T120 las fuentes ya no son UUID libres sino operaciones registradas por
el módulo (385): «la misma operación en otro documento» se rechaza ahora por fuente de otro documento (NX129), antes
que por duplicado (NX128); la concurrencia de duplicados se prueba sobre dos líneas del mismo documento y en T121.

Pruebas del cierre definitivo de R4 sobre el DDL v0.8: T119 (observación 383) y T120 (observación 384).

T119: integridad de las líneas económicas. Cantidad obligatoria en kárdex, importe obligatorio cuando la línea es
declarada, forma de valorizar explícita (declarada, motor, sin valor), material del cliente sin capitalización,
importe cero válido distinto de importe no informado, diferencias económicas y rollback completo.
T120: autorización de la fuente económica. Declaración solo por función, permiso de confirmar, módulo dueño y
habilitado, fuente del módulo, sin escrituras directas, sin duplicados ni suplantación de la fuente, aislamiento entre
empresas y concurrencia con la confirmación y entre declaraciones.
"""
import time
import uuid

from fuentes_v09 import declarar, fuente_linea, registrar_fuente  # noqa: F401

UL = uuid.UUID(int=0x1EC)                    # usuario de EA sin el permiso de confirmar
EG, UG = uuid.UUID(int=0xE6), uuid.UUID(int=0x606)


def registrar_r4c(g):
    prueba, espera_error, ctx = g['prueba'], g['espera_error'], g['ctx']
    doc, objeto, lote, ubic, escalar, lineas, acumular = g['doc'], g['objeto'], g['lote'], g['ubic'], g['escalar'], g['lineas'], g['acumular']
    conn_admin, concurrentes = g['conn_admin'], g['concurrentes']
    EA, EB, U1, UB, u, CLAVE, CORREO = g['EA'], g['EB'], g['U1'], g['UB'], g['u'], g['CLAVE'], g['CORREO']

    def admin(sql, args=(), uno=False):
        a = conn_admin(); k = a.cursor(); k.execute(sql, args)
        r = k.fetchone() if uno else None
        a.commit(); a.close()
        return r[0] if r else None

    def preparar():
        a = conn_admin(); k = a.cursor(); e = u(EA)
        for cod, nom, anexo in (('24', 'Materias primas', None), ('241', 'MP manufactura', None), ('241101', 'Hilo', None),
                                ('23', 'Productos en proceso', None), ('231', 'PP manufactura', None), ('231201', 'OP en corte', 'objeto_costo')):
            k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo) VALUES (%s,%s,%s,'deudora',%s,%s) ON CONFLICT DO NOTHING",
                      (e, cod, nom, None if len(cod) == 2 else cod[:2] if len(cod) == 3 else cod[:3], anexo))
        k.execute("INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_existencia) SELECT %s, id, '241101' FROM rubro WHERE empresa_id=%s AND codigo='HIL' ON CONFLICT DO NOTHING", (e, e))
        for cod, efectos in (('TL', '{kardex,costo,asiento}'), ('TK', '{kardex}')):
            if not escalar(k, "SELECT count(*) FROM tipo_documento WHERE empresa_id=%s AND codigo=%s", (e, cod)):
                k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos) VALUES (%s,%s,'almacenes',%s) RETURNING id", (e, cod, efectos)); t = k.fetchone()[0]
                k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','documentos.documento.confirmar',false)", (e, t))
                k.execute("UPDATE tipo_documento SET maquina_publicada=1 WHERE id=%s", (t,))
        if not escalar(k, "SELECT count(*) FROM usuario WHERE id=%s", (u(UL),)):
            k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,'lector') ON CONFLICT DO NOTHING RETURNING id", (e,))
            k.execute("INSERT INTO usuario (id, correo, nombre, clave_hash) VALUES (%s,'lector@a.pe','Lector',crypt(%s, gen_salt('bf',4)))", (u(UL), CLAVE.format('lector@a.pe')))
            k.execute("INSERT INTO usuario_empresa_rol SELECT %s, %s, id FROM rol WHERE empresa_id=%s AND codigo='lector'", (e, u(UL), e))
        a.commit(); a.close()
        CORREO[UL] = 'lector@a.pe'

    def prov(k):
        return str(escalar(k, "SELECT id FROM tercero WHERE empresa_id=app_empresa_id() LIMIT 1"))

    def lote_cliente(k):
        k.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, propietario_tercero_id, fecha) SELECT app_empresa_id(), id, %s, 'cliente', %s, '2026-11-01' FROM item WHERE empresa_id=app_empresa_id() AND codigo='HIL-01' RETURNING id",
                  (f'L-CLI-{uuid.uuid4().hex[:6]}', prov(k)))
        return k.fetchone()[0]

    def filas_doc(k, d):
        return escalar(k, """SELECT (SELECT count(*) FROM documento_linea WHERE documento_id=%s) + (SELECT count(*) FROM movimiento_inventario WHERE documento_id=%s)
                                  + (SELECT count(*) FROM operacion_costo WHERE documento_id=%s) + (SELECT count(*) FROM asiento WHERE documento_id=%s)
                                  + (SELECT count(*) FROM documento_transicion WHERE documento_id=%s)""", (d, d, d, d, d))

    def confirmar_y_verificar(c, d, codigo, flujo, res, texto):
        """Ejecuta el flujo y la confirmación en una transacción; espera el rechazo y comprueba que no quedó nada."""
        r = espera_error(c, "SELECT documento_transicionar(%s,'confirmado','K001')", (d,), codigo, setup=lambda k: (ctx(k), flujo(k)), commit=True)
        k = c.cursor(); ctx(k); n = filas_doc(k, d); est = escalar(k, "SELECT estado FROM documento WHERE id=%s", (d,)); c.commit()
        assert n == 0 and est == 'borrador', (texto, n, est)
        res.append(f'{texto}: {r}; 0 filas, borrador')

    def nuevo(c, tipo):
        k = c.cursor(); ctx(k); d = doc(k, tipo); lt = lote(k, f'L-K-{uuid.uuid4().hex[:6]}'); u1 = ubic(k); o = objeto(k, 'op', f'OP-K-{uuid.uuid4().hex[:6]}'); c.commit()
        return d, lt, u1, o

    # ------------------------------------------------------------------ 383
    @prueba('T119', '383', 'Líneas económicas: cantidad e importe obligatorios según la forma de valorizar; cero válido frente a no informado; material del cliente sin capitalizar; diferencias y rollback completo')
    def _(c):
        preparar()
        res = []
        d, lt, u1, o = nuevo(c, 'TL')
        # (a) declaraciones incompletas o incoherentes: las rechaza la tabla al declarar
        for texto, args in (('kárdex sin cantidad', ('kardex', 'ing', 1, None, 10, 'declarada')),
                            ('declarada sin importe (no informado)', ('kardex', 'ing', 1, 5, None, 'declarada')),
                            ('motor con importe', ('kardex', 'ing', 1, 5, 10, 'motor')),
                            ('costo sin importe ni motor (sin_valor)', ('costo', 'flete', 1, None, None, 'sin_valor')),
                            ('costo declarado sin importe', ('costo', 'flete', 1, None, None, 'declarada')),
                            ('asiento calculado por el motor', ('asiento', 'total', 1, None, None, 'motor')),
                            ('asiento con importe cero', ('asiento', 'total', 1, None, 0, 'declarada'))):
            ef, con, lin, cant, imp, val = args
            espera_error(c, "SELECT 1", (), 'violates check constraint "documento_linea', setup=lambda k, ef=ef, con=con, lin=lin, cant=cant, imp=imp, val=val: (ctx(k), declarar(k, d, ef, con, lin, cant, imp, valorizacion=val)))
            res.append(f'{texto}: rechazado al declarar (CHECK de documento_linea)')
        # (b) cero informado es un importe válido; distinto del efecto se rechaza
        def cero(k, costo_kardex):
            ctx(k)
            declarar(k, d, 'kardex', 'ing', 1, 3, 0); declarar(k, d, 'costo', 'flete', 1, None, 7)
            declarar(k, d, 'asiento', 'total', 1, None, 7 + costo_kardex)
            k.execute("SELECT inv_registrar('ing:1',%s,NULL,'ingreso',%s,NULL,%s,NULL,3,'KGM',%s,'2026-11-10')", (d, lt, u1, costo_kardex))
            acumular(k, 'flete', d, o, 'servicio', 7)
            ls = ([('241101', costo_kardex, 0, None, None, None)] if costo_kardex else []) + [('231201', 7, 0, 'objeto_costo', str(o), None), ('421201', 0, 7 + costo_kardex, 'tercero', prov(k), None)]
            k.execute("SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','cero informado',%s)", (f'k-{uuid.uuid4()}', d, lineas(*ls)))
        confirmar_y_verificar(c, d, 'NX122', lambda k: cero(k, 4), res, 'línea declarada con importe 0 y kárdex 4 (cero informado ≠ otro valor)')
        k = c.cursor(); cero(k, 0); k.execute("SELECT documento_transicionar(%s,'confirmado','K001')", (d,)); c.commit()
        k = c.cursor(); ctx(k); v = escalar(k, "SELECT m.costo_total FROM movimiento_inventario m WHERE m.documento_id=%s", (d,)); c.commit()
        assert v == 0, v
        res.append('línea declarada con importe 0 y kárdex 0 (muestra sin costo): confirma')
        # (c) material del cliente y lote del libro de costos: sin valor en kárdex
        d2, _, u2, _ = nuevo(c, 'TK')
        k = c.cursor(); ctx(k); lc = lote_cliente(k); c.commit()
        def cliente(k, val, imp, lt_):
            ctx(k); declarar(k, d2, 'kardex', 'rec', 1, 5, imp, valorizacion=val)
            k.execute("SELECT inv_registrar('rec:1',%s,NULL,'ingreso',%s,NULL,%s,NULL,5,'KGM',%s,'2026-11-10')", (d2, lt_, u2, imp if imp else None))
        confirmar_y_verificar(c, d2, 'NX126', lambda k: cliente(k, 'declarada', 0, lc), res, 'material del cliente declarado como valorizado, aun con importe 0')
        k = c.cursor(); ctx(k); lp = lote(k, f'L-P-{uuid.uuid4().hex[:6]}'); c.commit()
        confirmar_y_verificar(c, d2, 'NX126', lambda k: cliente(k, 'sin_valor', None, lp), res, 'lote propio declarado sin valor (escaparía de la valorización)')
        confirmar_y_verificar(c, d2, 'NX126', lambda k: cliente(k, 'motor', None, lp), res, 'ingreso propio dejado al motor (un ingreso debe declarar su valor)')
        k = c.cursor(); cliente(k, 'sin_valor', None, lc); k.execute("SELECT documento_transicionar(%s,'confirmado','K001')", (d2,)); c.commit()
        k = c.cursor(); ctx(k)
        k.execute("SELECT m.costo_total, (SELECT count(*) FROM asiento WHERE documento_id=%s), e.costo_total FROM movimiento_inventario m JOIN existencia e ON e.lote_id=m.lote_id WHERE m.documento_id=%s", (d2, d2))
        cli = k.fetchone(); c.commit()
        assert cli == (0, 0, 0), cli
        res.append('material del cliente sin valor: confirma con kárdex 0, existencia valorizada en 0 y ningún asiento')
        # (d) salida valorizada por el motor: verificación de cantidad y del valor calculado
        k = c.cursor(); ctx(k); dn = doc(k); lm = lote(k, f'L-M-{uuid.uuid4().hex[:6]}')
        k.execute("SELECT inv_registrar('base',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (dn, lm, u2)); c.commit()
        d3, _, _, _ = nuevo(c, 'TK')
        def perdida(k, declarada, real):
            ctx(k); declarar(k, d3, 'kardex', 'merma', 1, declarada, None, valorizacion='motor')
            k.execute("SELECT inv_registrar('merma:1',%s,NULL,'perdida',%s,%s,NULL,NULL,%s,'KGM',NULL,'2026-11-11')", (d3, lm, u2, real))
        confirmar_y_verificar(c, d3, 'NX122', lambda k: perdida(k, 4, 3), res, 'salida al motor: declara 4 kg y el kárdex mueve 3')
        k = c.cursor(); perdida(k, 4, 4); k.execute("SELECT documento_transicionar(%s,'confirmado','K001')", (d3,)); c.commit()
        k = c.cursor(); ctx(k); mv = escalar(k, "SELECT costo_total FROM movimiento_inventario WHERE documento_id=%s", (d3,)); c.commit()
        assert mv == 40, mv
        res.append('salida al motor de 4 kg: confirma con el valor calculado por el motor (40.00)')
        # (e) costo por el motor solo para operaciones que el motor valoriza
        d4, lt4, u4, o4 = nuevo(c, 'TL')
        def acum_motor(k):
            ctx(k)
            declarar(k, d4, 'kardex', 'ing', 1, 10, 100); declarar(k, d4, 'costo', 'flete', 1, None, None, valorizacion='motor'); declarar(k, d4, 'asiento', 'total', 1, None, 107)
            k.execute("SELECT inv_registrar('ing:1',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d4, lt4, u4))
            acumular(k, 'flete', d4, o4, 'servicio', 7)
            k.execute("SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','motor indebido',%s)",
                      (f'k-{uuid.uuid4()}', d4, lineas(('241101', 100, 0, None, None, None), ('231201', 7, 0, 'objeto_costo', str(o4), None), ('421201', 0, 107, 'tercero', prov(k), None))))
        confirmar_y_verificar(c, d4, 'NX126', acum_motor, res, 'acumulación de un servicio dejada al motor (su importe lo fija el documento)')
        return '; '.join(res)

    # ------------------------------------------------------------------ 384
    @prueba('T120', '384', 'Fuente económica autorizada: función, permiso, módulo dueño y habilitado, fuente del módulo, sin escrituras directas, sin duplicados ni suplantación, aislamiento y concurrencia')
    def _(c):
        preparar()
        res = []
        d, lt, u1, o = nuevo(c, 'TL')
        k = c.cursor(); ctx(k); f1 = registrar_fuente(k, d, 'ingreso', f'T120-{d}-1'); c.commit()   # v0.9: operación registrada por el módulo
        k = c.cursor(); ctx(k)
        k.execute("SELECT documento_linea_declarar('almacenes',%s,'kardex','ing',1,'declarada',10,100,'almacenes.ingreso',%s)", (d, f1))
        k.execute("SELECT registrado_por, fuente_tipo, fuente_id::text FROM documento_linea WHERE documento_id=%s", (d,)); fila = k.fetchone(); c.rollback()
        assert fila == (u(U1), 'almacenes.ingreso', f1) or (str(fila[0]), fila[1], fila[2]) == (str(u(U1)), 'almacenes.ingreso', f1), fila
        res.append('usuario con permiso de confirmar, módulo dueño y fuente propia: declara; queda registrado con su usuario y la fuente')
        decl = "SELECT documento_linea_declarar(%s,%s,'kardex','ing',1,'declarada',10,100,%s,%s)"
        casos = (('usuario sin el permiso de confirmar', decl, ('almacenes', d, 'almacenes.ingreso', f1), 'NX011', (EA, UL)),
                 ('módulo que no es dueño (contabilidad declara en un documento de almacenes)', decl, ('contabilidad', d, 'contabilidad.asiento', f1), 'NX125', (EA, U1)),
                 ('módulo dueño con una fuente de otro módulo', decl, ('almacenes', d, 'compras.oc_linea', f1), 'NX125', (EA, U1)),
                 ('documento de otra empresa', decl, ('almacenes', d, 'almacenes.ingreso', f1), 'NX127', (EB, UB)),
                 ('efecto que el tipo no declara', "SELECT documento_linea_declarar(%s,%s,'costo','flete',1,'declarada',NULL,7,%s,%s)",
                  ('almacenes', nuevo(c, 'TK')[0], 'almacenes.flete', f1), 'NX125', (EA, U1)))
        for texto, sql, args, codigo, quien in casos:
            r = espera_error(c, sql, args, codigo, setup=lambda k, q=quien: ctx(k, *q))
            res.append(f'{texto}: {r}')
        k = c.cursor(); ctx(k); k.execute("SELECT documento_linea_declarar('almacenes',%s,'kardex','ing',1,'declarada',10,100,'almacenes.ingreso',%s)", (d, f1)); c.commit()
        for texto, sql, args in (('INSERT directo', "INSERT INTO documento_linea (empresa_id, documento_id, efecto, concepto, linea, valorizacion, cantidad, importe, fuente_tipo, fuente_id, registrado_por) VALUES (%s,%s,'kardex','ing',2,'declarada',1,1,'almacenes.x',gen_random_uuid(),%s)", (u(EA), d, u(U1))),
                                 ('UPDATE directo', "UPDATE documento_linea SET importe=1 WHERE documento_id=%s", (d,)),
                                 ('DELETE directo', "DELETE FROM documento_linea WHERE documento_id=%s", (d,))):
            r = espera_error(c, sql, args, 'permission denied', setup=lambda k: ctx(k))
            res.append(f'{texto}: rechazado por privilegio')
        d2, _, _, _ = nuevo(c, 'TL')
        r = espera_error(c, decl, ('almacenes', d2, 'almacenes.ingreso', f1), 'NX129', setup=lambda k: ctx(k))
        res.append(f'la misma operación fuente en otro documento: {r} (v0.9: la operación es de otro documento)')
        k = c.cursor(); ctx(k); f1b = registrar_fuente(k, d, 'ingreso', f'T120-{d}-2'); c.commit()
        r = espera_error(c, decl, ('almacenes', d, 'almacenes.ingreso', f1b), 'NX128', setup=lambda k: ctx(k))
        res.append(f'la misma línea declarada dos veces: {r}')
        # suplantación: la línea de costo declara una fuente y la operación registra otra
        d3, lt3, u3, o3 = nuevo(c, 'TL')
        def suplanta(k):
            ctx(k)
            declarar(k, d3, 'kardex', 'ing', 1, 10, 100); declarar(k, d3, 'costo', 'flete', 1, None, 7); declarar(k, d3, 'asiento', 'total', 1, None, 107)
            k.execute("SELECT inv_registrar('ing:1',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d3, lt3, u3))
            acumular(k, 'flete', d3, o3, 'servicio', 7, fuente=str(uuid.uuid4()))
            k.execute("SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','suplantación',%s)",
                      (f'k-{uuid.uuid4()}', d3, lineas(('241101', 100, 0, None, None, None), ('231201', 7, 0, 'objeto_costo', str(o3), None), ('421201', 0, 107, 'tercero', prov(k), None))))
            k.execute("SELECT documento_transicionar(%s,'confirmado','K001')", (d3,))
        r = espera_error(c, "SELECT 1", (), 'NX128', setup=suplanta, commit=True)
        k = c.cursor(); ctx(k); n = filas_doc(k, d3); c.commit()
        assert n == 0, n
        res.append(f'costo acumulado con una fuente distinta de la declarada: {r} al commit, 0 filas')
        # módulo dueño suspendido
        a_ = admin("SELECT count(*) FROM empresa WHERE id=%s", (u(EG),), True)
        if a_:
            k = c.cursor(); ctx(k, EG, UG)
            k.execute("INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda) SELECT %s, id, '2026-11-10', 'PEN' FROM tipo_documento WHERE empresa_id=%s AND codigo='AS' RETURNING id", (u(EG), u(EG)))
            dg = k.fetchone()[0]; c.commit()
            admin("UPDATE modulo_empresa SET estado='suspendido' WHERE empresa_id=%s AND modulo='contabilidad'", (u(EG),))
            try:
                r = espera_error(c, "SELECT documento_linea_declarar('contabilidad',%s,'asiento','total',1,'declarada',NULL,10,'contabilidad.asiento_manual',gen_random_uuid())", (dg,), 'NX125', setup=lambda k: ctx(k, EG, UG))
            finally:
                admin("UPDATE modulo_empresa SET estado='activo' WHERE empresa_id=%s AND modulo='contabilidad'", (u(EG),))
            res.append(f'módulo dueño suspendido (Contabilidad): {r}')
        # concurrencia: la misma fuente declarada a la vez en dos documentos
        # v0.9: una fuente pertenece a un solo documento; la carrera de duplicados se prueba con dos líneas del mismo
        # documento que declaran a la vez la misma operación (y en T121, el registro concurrente de la operación)
        d4, _, _, _ = nuevo(c, 'TL'); k = c.cursor(); ctx(k); f2 = registrar_fuente(k, d4, 'ingreso', f'T120-{d4}-c'); c.commit()
        def declara(lin, espera, retiene):
            def f(k):
                time.sleep(espera); x = k.cursor(); ctx(x)
                x.execute("SELECT documento_linea_declarar('almacenes',%s,'kardex','ing',%s,'declarada',10,100,'almacenes.ingreso',%s)", (d4, lin, f2)); time.sleep(retiene)
            return f
        e1 = concurrentes([declara(1, 0, 0.8), declara(2, 0.3, 0)])
        assert e1[0] is None and 'NX128' in (e1[1] or ''), e1
        res.append('la misma operación fuente declarada a la vez en dos líneas: la segunda espera al índice único y se rechaza (NX128); una sola línea')
        # concurrencia con la confirmación, en los dos órdenes
        def listo():
            dx, ltx, ux, ox = nuevo(c, 'TL'); k = c.cursor(); ctx(k)
            declarar(k, dx, 'kardex', 'ing', 1, 10, 100); declarar(k, dx, 'costo', 'flete', 1, None, 7); declarar(k, dx, 'asiento', 'total', 1, None, 107)
            k.execute("SELECT inv_registrar('ing:1',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (dx, ltx, ux))
            acumular(k, 'flete', dx, ox, 'servicio', 7)
            k.execute("SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','concurrencia',%s)",
                      (f'k-{uuid.uuid4()}', dx, lineas(('241101', 100, 0, None, None, None), ('231201', 7, 0, 'objeto_costo', str(ox), None), ('421201', 0, 107, 'tercero', prov(k), None))))
            c.commit()
            return dx
        def confirma(dx, espera):
            def f(k):
                time.sleep(espera); x = k.cursor(); ctx(x); x.execute("SELECT documento_transicionar(%s,'confirmado','K001')", (dx,)); time.sleep(0.8)
            return f
        def linea2(dx, espera):
            def f(k):
                time.sleep(espera); x = k.cursor(); ctx(x); declarar(x, dx, 'kardex', 'ing', 2, 5, 50); time.sleep(0.8)
            return f
        d6 = listo(); e2 = concurrentes([linea2(d6, 0), confirma(d6, 0.3)])
        d7 = listo(); e3 = concurrentes([confirma(d7, 0), linea2(d7, 0.3)])
        s6 = admin("SELECT estado FROM documento WHERE id=%s", (d6,), True); s7 = admin("SELECT estado FROM documento WHERE id=%s", (d7,), True)
        assert e2[0] is None and 'NX120' in (e2[1] or '') and s6 == 'borrador', (e2, s6)
        assert e3[0] is None and 'NX124' in (e3[1] or '') and s7 == 'confirmado', (e3, s7)
        res.append('declaración por función mientras otra sesión confirma: línea primero → la confirmación espera y se rechaza (NX120); confirmación primero → la declaración espera y se rechaza (NX124)')
        n = admin("SELECT count(*) FROM documento_linea WHERE fuente_id=%s", (f2,), True)
        assert n == 1, n
        return '; '.join(res)
