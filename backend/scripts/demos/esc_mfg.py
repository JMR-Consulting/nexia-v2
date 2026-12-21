"""Escenario de MAN-NX-15: pedido mandado a producir, OP cortada, en taller, inspeccionada, empacada y liquidada, una OP en proceso y el cierre de la 23."""
RAZON, N = 'Confecciones Demostración S.A.C.', 3
def cargar(c, url, e, token, cabecera, ejecutar):
    from tests.integration.utils import manufactura as mf
    def ok(r, *cod):
        assert r.status_code in (cod or (200, 201)), r.text
        return r.json()
    t = token(c, e['admin'])
    m = mf.requerimientos(c, url, e, t)
    mf.con_defectos(c, t); mf.con_descuentos_taller(c, t)
    x = mf.con_tela_cortada(c, url, e, t, m)
    mf.con_tallas(c, t, x)
    mf.orden_servicio(c, t, x)
    H = cabecera(t); A = f"/api/manufactura/ops/{x['id']}"
    ok(c.post(A + '/avances', json={'fecha': '2026-12-03', 'etapa': 'CORTE', 'entra': '1000', 'sale': '1000'}, headers=H))
    ok(c.post(A + '/avances', json={'fecha': '2026-12-04', 'etapa': 'COSTURA', 'entra': '1000', 'guia': 'T001-15'}, headers=H))
    ok(c.post(A + '/inspecciones', json={'fecha': '2026-12-07', 'etapa': 'COSTURA', 'inspector': 'Q-01', 'revisadas': 200, 'resultado': 'observado', 'observacion': 'Primer lote del taller',
         'defectos': [{'defecto': 'COS', 'cantidad': 12, 'destino': 'reproceso'}, {'defecto': 'MAN', 'cantidad': 5, 'destino': 'segunda'}, {'defecto': 'MED', 'cantidad': 2, 'destino': 'merma'}]}, headers=H))
    ok(c.post(A + '/avances', json={'fecha': '2026-12-08', 'etapa': 'COSTURA', 'sale': '980', 'segunda': '8', 'merma': '5', 'guia': 'EG01-88'}, headers=H))
    ok(c.post(A + '/avances', json={'fecha': '2026-12-09', 'etapa': 'ACABADO', 'entra': '980', 'sale': '970', 'segunda': '10'}, headers=H))
    ok(c.post(A + '/inspecciones', json={'fecha': '2026-12-09', 'etapa': 'ACABADO', 'inspector': 'Q-02', 'revisadas': 150, 'resultado': 'aprobado', 'defectos': []}, headers=H), 201, 422)
    ok(c.post(A + '/cajas', json={'fecha': '2026-12-09', 'cajas': [mf.caja(1, 12, 'S', 25), mf.caja(13, 27, 'M', 24), mf.caja(28, 39, 'L', 24)]}, headers=H))
    y = mf.op(c, t, m, fecha='2026-12-05', entrega='2026-12-28', cantidad='800', pedido='PO-4517')
    ok(c.post(f"/api/manufactura/ops/{y['id']}/avances", json={'fecha': '2026-12-10', 'etapa': 'CORTE', 'entra': '800', 'sale': '520', 'merma': '4'}, headers=H))
    for f, et, ls in (('2026-12-03', 'CORTE', [('C-201', 'MESA 1', x, '420'), ('C-202', 'MESA 1', x, '400'), ('C-203', 'MESA 2', None, '60')]),
                      ('2026-12-09', 'ACABADO', [('A-101', 'MOD 1', x, '480'), ('A-102', 'MOD 1', x, '450.5'), ('A-103', 'MOD 2', x, '470')]),
                      ('2026-12-10', 'CORTE', [('C-201', 'MESA 1', y, '460'), ('C-202', 'MESA 1', y, '455')])):
        ok(c.post('/api/manufactura/minutos', json={'fecha': f, 'etapa': et, 'lineas': [{'trabajador': w, 'linea': l, 'minutos': mi, **({'op_id': o['id']} if o else {})} for w, l, o, mi in ls]}, headers=H))
    ok(c.post('/api/manufactura/mano-obra', json={'periodo': '2026-12', 'importe': '6500.00', 'observacion': 'Planilla de diciembre de corte y acabado con beneficios sociales'}, headers=H))
    ok(c.post(A + '/liquidacion', json={'fecha': '2026-12-12', 'almacen': 'PRINCIPAL', 'observacion': 'Cierre de la OP del pedido PO-4501'}, headers=H))
    ok(c.post('/api/manufactura/proceso', json={'fecha': '2026-12-15'}, headers=H))
