"""Pruebas del motor de plantillas (observación 382) sobre el DDL v0.10.

T123 Cuenta contable del objeto de costo: asignación, reclasificación con evento, validaciones, inmutabilidad, sin
     escritura directa de la aplicación y aislamiento entre empresas.
T124 asiento_proyectar: sin plantilla no hay asiento; sin hechos tampoco; con datos del evento genera un asiento
     cuadrado con anexo y centro de costo según la cuenta; repetir la proyección devuelve el mismo asiento.
T125 La cuenta del objeto es la vigente cuando ocurrió cada hecho del evento (antes y después de reclasificar).
T126 DSL cerrado: combinaciones de hecho, cuenta e importe inválidas se rechazan; una regla que no resuelve su cuenta
     detiene la proyección sin asiento.
T127 Moneda extranjera: la reexpresión exige documento en ME con TC de compra y venta y solo toca cuentas monetarias, por
     documento; la cancelación va al documento que señala el voucher, a su valor reexpresado, proporcional si es parcial;
     sin documento o por más de lo pendiente se rechaza.
T128 Otra empresa no proyecta ni ve los eventos, asientos y cuentas de objeto de la primera.
"""
import uuid

from psycopg2.extras import Json


def registrar_motor(g):
    prueba, espera_error, ctx = g['prueba'], g['espera_error'], g['ctx']
    doc, objeto, escalar, conn_admin = g['doc'], g['objeto'], g['escalar'], g['conn_admin']
    EA, EB, u = g['EA'], g['EB'], g['u']

    def admin(sql, args=()):
        a = conn_admin(); k = a.cursor(); k.execute(sql, args); a.commit(); a.close()

    preparado = []

    def preparar():
        """Cuentas de existencias producidas y de variación en A (la siembra general no las trae)."""
        if preparado:
            return
        for cod, nom, nat, anexo in (('23', 'Productos en proceso', 'deudora', None), ('231', 'PP', 'deudora', None),
                                     ('231101', 'PP en tejido', 'deudora', 'objeto_costo'), ('231102', 'PP en teñido', 'deudora', 'objeto_costo'),
                                     ('71', 'Variación', 'acreedora', None), ('713', 'Variación PP', 'acreedora', None),
                                     ('713101', 'Variación de productos en proceso', 'acreedora', None),
                                     ('12', 'Cuentas por cobrar', 'deudora', None), ('121', 'Facturas', 'deudora', None),
                                     ('121201', 'Facturas por cobrar', 'deudora', 'tercero'),
                                     ('70', 'Ventas', 'acreedora', None), ('702', 'Productos terminados', 'acreedora', None),
                                     ('702111', 'Venta de productos terminados', 'acreedora', None),
                                     ('77', 'Ingresos financieros', 'acreedora', None), ('776', 'Diferencia en cambio', 'acreedora', None),
                                     ('776101', 'Ganancia por diferencia en cambio', 'acreedora', None),
                                     ('67', 'Gastos financieros', 'deudora', None), ('676', 'Diferencia de cambio', 'deudora', None),
                                     ('676101', 'Pérdida por diferencia en cambio', 'deudora', None)):
            admin("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo) VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                  (u(EA), cod, nom, nat, None if len(cod) == 2 else cod[:2] if len(cod) == 3 else cod[:3], anexo))
        admin("UPDATE cuenta SET monetaria=true WHERE empresa_id=%s AND codigo IN ('104101','121201','421201')", (u(EA),))
        preparado.append(1)

    def confirmado(k, tipo='AS', fecha='2026-11-10', moneda='PEN', tc=None, tercero=True):
        d = doc(k, tipo, fecha=fecha, moneda=moneda, tc=tc)
        if tercero:
            k.execute("UPDATE documento SET tercero_id=(SELECT id FROM tercero WHERE empresa_id=%s LIMIT 1) WHERE id=%s", (u(EA), d))
        k.execute("SELECT documento_transicionar(%s,'confirmado',%s)", (d, 'S1'))
        return d

    def evento(k, d, tipo, datos=None):
        return escalar(k, "SELECT evento_publicar(%s,1,'documento',%s,%s,%s,ARRAY['contabilidad'])", (tipo, d, d, Json(datos or {})))

    def plantilla(k, tipo, reglas):
        """reglas: (lado, regla_cuenta, cuenta_fija, regla_importe, hecho, dato, filtro_tipo, regla_cc, cc_codigo)"""
        p = escalar(k, "INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,%s) RETURNING id", (u(EA), tipo))
        v = escalar(k, "INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,1,'[2026-01-01,)') RETURNING id", (u(EA), p))
        for i, r in enumerate(reglas, 1):
            lado, rc, fija, ri, hecho, dato, ft, rcc, cc = r[:9]
            k.execute("""INSERT INTO plantilla_linea (empresa_id, plantilla_version_id, orden, lado, regla_cuenta, cuenta_fija, regla_importe, hecho, dato,
                         filtro_tipo, regla_centro_costo, centro_costo_codigo, filtro_signo) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                      (u(EA), v, i, lado, rc, fija, ri, hecho, dato, ft, rcc, cc, r[9] if len(r) > 9 else None))
        k.execute("UPDATE plantilla_version SET publicada=true WHERE id=%s", (v,))
        return v

    # ------------------------------------------------------------------ T123
    @prueba('T123', '382', 'Cuenta contable del objeto: asignación, reclasificación solo con evento, cuenta válida, idempotencia, inmutabilidad, sin escritura directa, aislamiento')
    def _(c):
        preparar()
        k = c.cursor(); ctx(k)
        o = objeto(k, 'partida', 'T123-P')
        a1 = escalar(k, "SELECT objeto_costo_cuenta_asignar(%s,'231101',NULL)", (o,))
        a2 = escalar(k, "SELECT objeto_costo_cuenta_asignar(%s,'231101',NULL)", (o,))
        assert a1 == a2, 'la misma cuenta debe ser idempotente'
        c.commit()
        res = [espera_error(c, "SELECT objeto_costo_cuenta_asignar(%s,'231102',NULL)", (o,), 'NX136', setup=lambda x: ctx(x)),
               espera_error(c, "SELECT objeto_costo_cuenta_asignar(%s,'633301',NULL)", (o,), 'NX135', setup=lambda x: ctx(x)),
               espera_error(c, "SELECT objeto_costo_cuenta_asignar(gen_random_uuid(),'231101',NULL)", (), 'NX134', setup=lambda x: ctx(x)),
               espera_error(c, "INSERT INTO objeto_costo_cuenta (empresa_id, objeto_costo_id, cuenta, registrado_por) VALUES (%s,%s,'231102',%s)",
                            (u(EA), o, u(g['U1'])), '42501', setup=lambda x: ctx(x)),
               espera_error(c, "UPDATE objeto_costo_cuenta SET cuenta='231102' WHERE objeto_costo_id=%s", (o,), '42501', setup=lambda x: ctx(x))]
        a = conn_admin(); x = a.cursor()
        try:
            x.execute("UPDATE objeto_costo_cuenta SET cuenta='231102' WHERE objeto_costo_id=%s", (o,)); a.commit(); res.append('ACEPTÓ UPDATE del dueño')
        except Exception as ex:  # noqa: BLE001
            a.rollback(); res.append('dueño: ' + str(ex).split()[0])
        a.close()
        assert res[-1] == 'dueño: NX133', res
        k = c.cursor(); ctx(k); d = confirmado(k); ev = evento(k, d, 'prueba.reclasifica')
        escalar(k, "SELECT objeto_costo_cuenta_asignar(%s,'231102',%s)", (o, ev))
        n, ant = k.execute("SELECT count(*), max(cuenta_anterior) FROM objeto_costo_cuenta WHERE objeto_costo_id=%s", (o,)) or k.fetchone()
        c.commit()
        kb = c.cursor(); ctx(kb, EB, g['UB'])
        vb = escalar(kb, "SELECT count(*) FROM objeto_costo_cuenta"); c.rollback()
        assert (n, ant, vb) == (2, '231101', 0), (n, ant, vb)
        return f"{'; '.join(res)}; reclasificación con evento: 2 filas (anterior 231101); la empresa B ve {vb}"

    # ------------------------------------------------------------------ T124
    @prueba('T124', '382', 'asiento_proyectar: sin plantilla o sin hechos no hay asiento; con datos del evento genera un asiento cuadrado con anexo y centro de costo; idempotente')
    def _(c):
        preparar()
        k = c.cursor(); ctx(k)
        d = confirmado(k); ev = evento(k, d, 'prueba.sin_plantilla', {'total': 10})
        r1 = escalar(k, "SELECT asiento_proyectar(%s)", (ev,))
        plantilla(k, 'prueba.servicio', [('cargo', 'fija', '633301', 'dato', 'dato', 'base', None, 'fijo', 'COS'),
                                         ('abono', 'fija', '421201', 'dato', 'dato', 'base', None, None, None)])
        d2 = confirmado(k); ev2 = evento(k, d2, 'prueba.servicio', {})
        r2 = escalar(k, "SELECT asiento_proyectar(%s)", (ev2,))
        d3 = confirmado(k); ev3 = evento(k, d3, 'prueba.servicio', {'base': '118.50'})
        a = escalar(k, "SELECT asiento_proyectar(%s,'Servicio de prueba')", (ev3,))
        b = escalar(k, "SELECT asiento_proyectar(%s,'Servicio de prueba')", (ev3,))
        k.execute("""SELECT c.codigo, l.cargo, l.abono, l.anexo_tipo, cc.codigo FROM asiento_linea l JOIN cuenta c ON c.id=l.cuenta_id
                     LEFT JOIN centro_costo cc ON cc.id=l.centro_costo_id WHERE l.asiento_id=%s ORDER BY l.orden""", (a,))
        lin = [tuple(str(x) if x is not None else None for x in r) for r in k.fetchall()]
        est = escalar(k, "SELECT estado || '/' || origen || '/' || (plantilla_version_id IS NOT NULL) FROM asiento WHERE id=%s", (a,))
        n = escalar(k, "SELECT count(*) FROM asiento WHERE evento_id IN (%s,%s,%s)", (ev, ev2, ev3))
        c.commit()
        assert r1 is None and r2 is None and a == b and n == 1, (r1, r2, a, b, n)
        assert lin == [('633301', '118.50', '0.00', None, 'COS'), ('421201', '0.00', '118.50', 'tercero', None)], lin
        assert est == 'contabilizado/automatico/true', est
        return f'sin plantilla: NULL; sin hechos: NULL; con datos: {lin} ({est}); segunda proyección: el mismo asiento; asientos del evento: {n}'

    # ------------------------------------------------------------------ T125
    @prueba('T125', '382', 'La cuenta del objeto es la vigente cuando ocurrió cada hecho: acumulación antes y después de reclasificar en el mismo evento')
    def _(c):
        preparar()
        k = c.cursor(); ctx(k)
        o = objeto(k, 'partida', 'T125-P'); k.execute("SELECT objeto_costo_cuenta_asignar(%s,'231101',NULL)", (o,))
        plantilla(k, 'prueba.proceso', [('cargo', 'proceso_objeto', None, 'costo', 'costo', None, ['acumulacion'], None, None),
                                        ('abono', 'fija', '713101', 'costo', 'costo', None, ['acumulacion'], None, None),
                                        ('cargo', 'proceso_objeto', None, 'costo', 'reclasificacion', None, None, None, None),
                                        ('abono', 'cuenta_anterior', None, 'costo', 'reclasificacion', None, None, None, None)])
        d = confirmado(k, 'NI'); ev = evento(k, d, 'prueba.proceso')
        comp = escalar(k, "SELECT id FROM componente_costo WHERE empresa_id=%s AND codigo='servicio'", (u(EA),))
        k.execute("SELECT costo_acumular('a1',%s,%s,'2026-11','compra',%s,%s,%s,100)", (d, ev, str(uuid.uuid4()), o, comp))
        k.execute("SELECT objeto_costo_cuenta_asignar(%s,'231102',%s)", (o, ev))
        k.execute("SELECT costo_acumular('a2',%s,%s,'2026-11','compra',%s,%s,%s,30)", (d, ev, str(uuid.uuid4()), o, comp))
        a = escalar(k, "SELECT asiento_proyectar(%s)", (ev,))
        k.execute("SELECT c.codigo, l.cargo, l.abono FROM asiento_linea l JOIN cuenta c ON c.id=l.cuenta_id WHERE l.asiento_id=%s ORDER BY l.orden", (a,))
        lin = [(r[0], str(r[1]), str(r[2])) for r in k.fetchall()]
        k.execute("SELECT * FROM conciliacion('2026-11') WHERE clave LIKE %s AND diferencia <> 0", ('%T125-P%',)); malas = k.fetchall()
        c.commit()
        assert lin == [('231101', '100.00', '0.00'), ('231102', '30.00', '0.00'), ('713101', '0.00', '130.00'),
                       ('231102', '100.00', '0.00'), ('231101', '0.00', '100.00')], lin
        assert not malas, malas
        return f'líneas {lin}; la acumulación previa va a 231101 y la posterior a 231102; el saldo reclasificado (100) pasa de 231101 a 231102; conciliación del objeto sin diferencias'

    # ------------------------------------------------------------------ T126
    @prueba('T126', '382, 205', 'DSL cerrado: combinaciones inválidas de hecho, cuenta e importe se rechazan; una regla sin cuenta resoluble detiene la proyección sin asiento')
    def _(c):
        preparar()
        k = c.cursor(); ctx(k)
        p = escalar(k, "INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,'prueba.dsl') RETURNING id", (u(EA),))
        v = escalar(k, "INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,1,'[2026-01-01,)') RETURNING id", (u(EA), p))
        c.commit()
        ins = "INSERT INTO plantilla_linea (empresa_id, plantilla_version_id, orden, lado, regla_cuenta, cuenta_fija, regla_importe, hecho, dato) VALUES (%s,%s,1,'cargo',%s,%s,%s,%s,%s)"
        casos = [('fija', '633301', 'gastos', 'dato', None), ('proceso_objeto', None, 'valor_libros', 'dato', 'cobro'), ('cuenta_hecho', None, 'costo', 'costo', None),
                 ('rubro_compra', None, 'costo', 'costo', None), ('fija', '633301', 'tc_diferencia', 'costo', None), ('fija', '633301', 'dato', 'dato', None),
                 ('fija', '633301', 'importe * 2', 'dato', None)]
        res = [espera_error(c, ins, (u(EA), v) + x, '23514', setup=lambda y: ctx(y)) for x in casos]
        k = c.cursor(); ctx(k)
        plantilla(k, 'prueba.sin_cuenta', [('cargo', 'fija', '633301', 'dato', 'dato', 'base', None, 'fijo', 'COS'),
                                           ('abono', 'centro_costo_destino', None, 'gastos', 'calculo', None, None, 'fijo', 'COS')])
        d = confirmado(k); ev = evento(k, d, 'prueba.sin_cuenta', {'base': 50}); c.commit()
        res.append(espera_error(c, "SELECT asiento_proyectar(%s)", (ev,), 'NX141', setup=lambda y: ctx(y)))
        n = escalar(c.cursor(), "SELECT count(*) FROM asiento WHERE evento_id=%s", (ev,)); c.rollback()
        assert n == 0, n
        return f'{len(casos)} combinaciones inválidas rechazadas por CHECK; centro de costo sin cuenta de destino: {res[-1]} y 0 asientos'

    # ------------------------------------------------------------------ T127
    @prueba('T127', '382, 213–215', 'ME: reexpresión de cuentas monetarias por documento a TC compra/venta; cancelación del documento del voucher a su valor reexpresado, parcial proporcional; sin documento o por más de lo pendiente se rechaza')
    def _(c):
        preparar()
        k = c.cursor(); ctx(k)
        plantilla(k, 'prueba.venta_me', [('cargo', 'fija', '121201', 'dato', 'dato', 'total', None, None, None),
                                         ('abono', 'fija', '702111', 'dato', 'dato', 'total', None, None, None)])
        plantilla(k, 'prueba.compra_me', [('cargo', 'fija', '702111', 'dato', 'dato', 'total', None, None, None),
                                          ('abono', 'fija', '421201', 'dato', 'dato', 'total', None, None, None)])
        plantilla(k, 'prueba.reexpresion', [('cargo', 'cuenta_hecho', None, 'tc_diferencia', 'reexpresion', None, None, None, None, 'positivo'),
                                            ('abono', 'fija', '776101', 'tc_diferencia', 'reexpresion', None, None, None, None, 'positivo'),
                                            ('abono', 'cuenta_hecho', None, 'tc_diferencia', 'reexpresion', None, None, None, None, 'negativo'),
                                            ('cargo', 'fija', '676101', 'tc_diferencia', 'reexpresion', None, None, None, None, 'negativo')])
        plantilla(k, 'prueba.cobro_me', [('cargo', 'fija', '104101', 'dato', 'dato', 'cobro', None, None, None),
                                         ('abono', 'fija', '121201', 'valor_libros', 'dato', 'cobro', None, None, None),
                                         ('abono', 'fija', '776101', 'diferencia', 'calculo', None, None, None, None)])
        fe = {}
        for n, fecha, tc, me in (('A', '2026-11-05', '3.70', 100), ('B', '2026-11-12', '3.80', 50)):
            d = confirmado(k, fecha=fecha, moneda='USD', tc=tc); fe[n] = d
            k.execute("SELECT asiento_proyectar(%s)", (evento(k, d, 'prueba.venta_me', {'total': me}),))
        d = confirmado(k, fecha='2026-11-06', moneda='USD', tc='3.70'); fe['P'] = d      # deuda con el proveedor: 10 US$ a 3.70
        k.execute("SELECT asiento_proyectar(%s)", (evento(k, d, 'prueba.compra_me', {'total': 10}),))
        c.commit()
        k = c.cursor(); ctx(k)
        d = confirmado(k, fecha='2026-11-10'); ev = evento(k, d, 'prueba.reexpresion', {'tc_compra': '3.75', 'tc_venta': '3.76'}); c.commit()
        res = [espera_error(c, "SELECT asiento_proyectar(%s)", (ev,), 'NX140', setup=lambda y: ctx(y))]
        k = c.cursor(); ctx(k)
        d = confirmado(k, fecha='2026-11-10', moneda='USD', tc='3.75', tercero=False)    # cierre entre las dos ventas: solo A existe
        rx = escalar(k, "SELECT asiento_proyectar(%s)", (evento(k, d, 'prueba.reexpresion', {'tc_compra': '3.75', 'tc_venta': '3.76'}),))
        k.execute("""SELECT c.codigo, l.cargo, l.abono, l.documento_referencia_id FROM asiento_linea l JOIN cuenta c ON c.id=l.cuenta_id
                     WHERE l.asiento_id=%s ORDER BY c.codigo""", (rx,))
        reexp = [(r[0], str(r[1]), str(r[2]), {fe['A']: 'A', fe['P']: 'P'}.get(r[3])) for r in k.fetchall()]
        c.commit()
        def cobrar(fecha, me, cancela):
            k = c.cursor(); ctx(k)
            d = confirmado(k, fecha=fecha, moneda='USD', tc='3.90')
            datos = {'cobro': me}
            if cancela:
                datos['documento_cancelado'] = str(fe[cancela])
            ev = evento(k, d, 'prueba.cobro_me', datos); c.commit()
            return ev
        def lineas(ev):
            k = c.cursor(); ctx(k)
            a = escalar(k, "SELECT asiento_proyectar(%s)", (ev,))
            k.execute("""SELECT c.codigo, l.cargo, l.abono, l.importe_me, l.documento_referencia_id FROM asiento_linea l JOIN cuenta c ON c.id=l.cuenta_id
                         WHERE l.asiento_id=%s ORDER BY l.orden""", (a,))
            r = [(x[0], str(x[1]), str(x[2]), str(x[3]), {fe['A']: 'A', fe['B']: 'B'}.get(x[4])) for x in k.fetchall()]
            c.commit()
            return r
        cb = lineas(cobrar('2026-11-20', 50, 'B'))           # B no se reexpresó (posterior al cierre): 50 × 3.80
        ca = lineas(cobrar('2026-11-21', 40, 'A'))           # A reexpresado a 375.00: parcial 40/100 = 150.00
        res.append(espera_error(c, "SELECT asiento_proyectar(%s)", (cobrar('2026-11-22', 70, 'A'),), 'NX139', setup=lambda y: ctx(y)))
        res.append(espera_error(c, "SELECT asiento_proyectar(%s)", (cobrar('2026-11-22', 10, None),), 'NX142', setup=lambda y: ctx(y)))
        a = conn_admin(); x = a.cursor()                     # solo cuentas de activo y pasivo pueden ser monetarias
        try:
            x.execute("UPDATE cuenta SET monetaria=true WHERE empresa_id=%s AND codigo='702111'", (u(EA),)); a.commit(); res.append('ACEPTÓ 702111 monetaria')
        except Exception as ex:  # noqa: BLE001
            a.rollback(); res.append('702111 monetaria: ' + ('rechazado' if 'cuenta_monetaria_balance' in str(ex) else str(ex)[:80]))
        a.close()
        assert res[-1] == '702111 monetaria: rechazado', res
        # A (saldo deudor) a TC compra 3.75: +5.00; la deuda P (saldo acreedor) a TC venta 3.76: 37.60 − 37.00 = 0.60 de pérdida;
        # 702111 tiene líneas en US$ pero no es monetaria: no se reexpresa
        assert reexp == [('121201', '5.00', '0.00', 'A'), ('421201', '0.00', '0.60', 'P'), ('676101', '0.60', '0.00', None), ('776101', '0.00', '5.00', None)], reexp
        assert cb == [('104101', '195.00', '0.00', '50.00', None), ('121201', '0.00', '190.00', '50.00', 'B'), ('776101', '0.00', '5.00', 'None', None)], cb
        assert ca == [('104101', '156.00', '0.00', '40.00', None), ('121201', '0.00', '150.00', '40.00', 'A'), ('776101', '0.00', '6.00', 'None', None)], ca
        return (f"PEN: {res[0]}; reexpresión al 10/11 (compra 3.75 / venta 3.76): {reexp}; cobro de 50 que señala B: {cb}; "
                f"cobro parcial de 40 que señala A (reexpresado): {ca}; 70 más de A (quedan 60): {res[1]}; sin documento: {res[2]}; {res[3]} (solo activo y pasivo)")

    # ------------------------------------------------------------------ T128
    @prueba('T128', '382, 182', 'Otra empresa no proyecta ni ve los eventos, asientos y cuentas de objeto de la primera')
    def _(c):
        preparar()
        k = c.cursor(); ctx(k)
        d = confirmado(k); ev = evento(k, d, 'prueba.servicio', {'base': 7}); a = escalar(k, "SELECT asiento_proyectar(%s)", (ev,)); c.commit()
        r = espera_error(c, "SELECT asiento_proyectar(%s)", (ev,), 'NX137', setup=lambda y: ctx(y, EB, g['UB']))
        kb = c.cursor(); ctx(kb, EB, g['UB'])
        vis = escalar(kb, "SELECT (SELECT count(*) FROM asiento WHERE id=%s) + (SELECT count(*) FROM evento WHERE id=%s) + (SELECT count(*) FROM objeto_costo_cuenta)", (a, ev))
        c.rollback()
        assert vis == 0, vis
        return f'empresa B sobre el evento de A: {r}; filas de A visibles para B: {vis}'
