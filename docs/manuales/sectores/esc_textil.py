"""Escenario de MAN-NX-16: partida liquidada (tejido, teñido y lavado) y una segunda partida en proceso con un rollo observado."""
RAZON, N = 'Tejidos Demostración S.A.C.', 2
def cargar(c, url, e, token, cabecera, ejecutar):
    from tests.integration.utils import textil as tx
    tx.defectos(url, e)
    p, t, m = tx.lista_para_liquidar(c, url, e)
    r = c.post(f"/api/textil/partidas/{p['id']}/liquidacion", json={'fecha': '2026-11-21', 'item_id': m['tela'], 'almacen': 'PRINCIPAL', 'metros': '1263.00'}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    # segunda partida en curso: ingreso nuevo de hilo, tejido en planta con un rollo observado
    mm = {'hilo': ejecutar(url, "SELECT id::text FROM item WHERE empresa_id=%s AND codigo='HIL-30-1'", (e['id'],))[0][0]}
    l2 = tx.ingreso(c, t, mm, guia='T001-4655', lote='L-2612', fecha='2026-12-02', peso_bruto='812.400', tara='12.400', bultos=16, conos=192)
    p2 = tx.partida(c, t, [{'lote_id': l2['id'], 'kilos': '500'}], fecha='2026-12-03', descripcion='Jersey 30/1 pima crudo, pedido diciembre')
    tx.proceso(c, t, p2, 'envios', {'fecha': '2026-12-04', 'guia': 'T001-201', 'destino': 'tercero', 'ruc_taller': '20512345671', 'kilos': '500'})
    rr = tx.recepcion(c, t, p2, [{'numero': 'R-11', 'kilos': '247.100'}, {'numero': 'R-12', 'kilos': '244.800'}], fecha='2026-12-09', guia='R001-31')
    rol = rr['rollos'][1]['id']
    r = c.put(f"/api/textil/rollos/{rol}/auditoria", json={'dictamen': 'observado', 'defectos': [{'codigo': 'HUE', 'cantidad': 3}, {'codigo': 'BAR', 'cantidad': 1}]}, headers=cabecera(t))
    print('auditoria', r.status_code, r.text[:200])
    c.put(f"/api/textil/rollos/{rr['rollos'][0]['id']}/auditoria", json={'dictamen': 'conforme'}, headers=cabecera(t))
