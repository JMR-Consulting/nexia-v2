import uuid

from tests.integration.utils import compras, textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def _factura(cliente, t, url, e, p, ruc, numero, kilos, base, servicio):
    proveedor = ejecutar(url, "SELECT id::text FROM tercero WHERE empresa_id = %s AND numero_documento = %s", (e['id'], ruc))[0][0]
    objeto = ejecutar(url, 'SELECT objeto_costo_id::text FROM tex_partida WHERE documento_id = %s', (p['id'],))[0][0]
    r = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': proveedor, 'serie': 'F001', 'numero': numero, 'fecha_emision': '2026-11-20',
                     'lineas': [{'item_id': servicio, 'cantidad': kilos, 'base': base, 'centro_costo': 'PRO', 'objeto_id': objeto}]})
    assert r.status_code == 201, r.text


def test_cada_taller_cobra_los_kilos_que_recibio_al_precio_pactado_contra_su_factura(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t, _ = textil.lista_para_liquidar(cliente, url_admin_bd, e)
    m = compras.maestros(url_admin_bd, e, ruc='20999999991')
    # La tintorería factura bien: 394.5 kg × S/ 6.00 = S/ 2,367.00. Rímac factura 410 kg por S/ 1,100 (pactado: 400 kg × S/ 2.50 = S/ 1,000)
    _factura(cliente, t, url_admin_bd, e, p, '20547896321', '31', '394.5', '2367.00', m['servicio'])
    _factura(cliente, t, url_admin_bd, e, p, '20512345671', '32', '410', '1100.00', m['servicio'])
    r = cliente.get(f"/api/textil/partidas/{p['id']}/talleres", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [
        {'ruc': '20512345671', 'taller': 'Tejidos Rímac S.A.C.', 'etapas': ['tejido'], 'kilos_cobrables': '400.000', 'pactado': '1000.00', 'kilos_facturados': '410.000',
         'facturado': '1100.00', 'comprobantes': 1, 'por_facturar': '0.000', 'alertas': ['facturó 10.000 kg más de los que recibió', 'facturó S/ 100.00 más que el precio pactado']},
        {'ruc': '20547896321', 'taller': 'Tintorería Lima S.A.C.', 'etapas': ['tenido'], 'kilos_cobrables': '394.500', 'pactado': '2367.00', 'kilos_facturados': '394.500',
         'facturado': '2367.00', 'comprobantes': 1, 'por_facturar': '0.000', 'alertas': []}])
    # Persistencia: la factura llegó por el evento de Compras; la planta (lavado) no cobra
    assert ejecutar(url_admin_bd, 'SELECT comprobante, cantidad::text, importe::text FROM tex_servicio_factura WHERE partida_id = %s ORDER BY importe', (p['id'],)) == [
        ('F001-32', '410.000', '1100.00'), ('F001-31', '394.500', '2367.00')]


def test_sin_factura_queda_todo_por_facturar_y_sin_precio_no_hay_pactado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.enviada(cliente, url_admin_bd, e)
    r = cliente.get(f"/api/textil/partidas/{p['id']}/talleres", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'ruc': '20512345671', 'taller': 'Tejidos Rímac S.A.C.', 'etapas': ['tejido'], 'kilos_cobrables': '400.000', 'pactado': None,
                                                'kilos_facturados': '0.000', 'facturado': '0.00', 'comprobantes': 0, 'por_facturar': '400.000', 'alertas': []}])


def test_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, _ = textil.enviada(cliente, url_admin_bd, e)
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    to = token(cliente, otra['admin'])
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/textil/partidas/{i}/talleres', headers=cabecera(to))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'partida inexistente'})
    assert cliente.get('/api/textil/partidas/PTX-1/talleres', headers=cabecera(to)).status_code == 422
    assert cliente.get(f"/api/textil/partidas/{p['id']}/talleres").status_code == 401
