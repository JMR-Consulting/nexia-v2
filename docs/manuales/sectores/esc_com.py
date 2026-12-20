"""Escenario de MAN-NX-17: pedido embarcado en parte con su DAM, factura de exportación y nota de crédito, drawback con expediente completo y un pedido en negociación."""
RAZON, N = 'Exportadora Demostración S.A.C.', 4
def cargar(c, url, e, token, cabecera, ejecutar):
    from tests.integration.utils import comercial as co
    from tests.integration.utils.ventas import maestros
    t = token(c, e['admin']); H = cabecera(t)
    x = co.embarcado(c, url, e, t)
    ejecutar(url, "UPDATE com_embarque SET fecha = '2026-11-18' WHERE documento_id = %s RETURNING 1", (x['id'],))   # antes de su DAM
    m = maestros(url, e)
    p = c.get(f"/api/comercial/embarques/{x['id']}/factura-exportacion", headers=H).json()
    r = c.post('/api/ventas', headers=H, json={'tipo': '01', 'cliente_id': p['cliente_id'], 'serie': 'F001', 'numero': '9', 'fecha_emision': '2026-11-22', 'moneda': 'USD', 'tipo_cambio': '3.750',
        'embarque_id': x['id'], 'lineas': [{'item_id': m['polo'], 'descripcion': l['descripcion'], 'cantidad': str(l['cantidad']), 'afectacion': '40', 'base': l['valor']} for l in p['lineas']]})
    assert r.status_code == 201, r.text
    f = {'factura': r.json(), 'maestros': m}
    co.nota_exportacion(c, url, e, t, fecha='2026-12-02', base='120.00', previa=f)
    ins = co.insumo(c, url, e, t)
    s = co.drawback(c, t, x['id'], ins)
    co.expediente_completo(c, t, s['id'])
    # segundo pedido en negociación
    co.pedido(c, t, po_numero='PO-4590', po_fecha='2026-12-10', embarque='2027-02-20', lineas=[{'estilo': 'POLO-P10', 'descripcion': 'Polo pima cuello V', 'color': 'BLANCO', 'talla': 'M', 'cantidad': 600, 'precio': '6.8000'},
                            {'estilo': 'POLO-P10', 'descripcion': 'Polo pima cuello V', 'color': 'BLANCO', 'talla': 'L', 'cantidad': 400, 'precio': '6.8000'}])
