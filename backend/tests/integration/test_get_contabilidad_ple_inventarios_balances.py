from tests.integration.utils import almacenes
from tests.integration.utils.contable import balance_simple
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/contabilidad/ple/inventarios-balances/{}/{}'


def test_balance_de_comprobacion_3_17_al_31_de_diciembre(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    balance_simple(cliente, url_admin_bd, t, e['id'])
    r = cliente.get(URL.format('2026-12-31', '031700'), headers=cabecera(t))
    # cuentas a dos dígitos; las clases 1 a 5 en cuentas de balance y la 6 y la 7 en resultado por naturaleza
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (
        200, 'text/plain; charset=iso-8859-1', f'attachment; filename="LE{e["ruc"]}20261231031700011111.TXT"')
    assert r.text == ('20261231|10|0.00|0.00|500.00|300.00|500.00|300.00|200.00|0.00|0.00|0.00|200.00|0.00|0.00|0.00|||1|\r\n'
                      '20261231|12|0.00|0.00|1180.00|0.00|1180.00|0.00|1180.00|0.00|0.00|0.00|1180.00|0.00|0.00|0.00|||1|\r\n'
                      '20261231|40|0.00|0.00|0.00|180.00|0.00|180.00|0.00|180.00|0.00|0.00|0.00|180.00|0.00|0.00|||1|\r\n'
                      '20261231|50|0.00|0.00|0.00|500.00|0.00|500.00|0.00|500.00|0.00|0.00|0.00|500.00|0.00|0.00|||1|\r\n'
                      '20261231|63|0.00|0.00|300.00|0.00|300.00|0.00|300.00|0.00|0.00|0.00|0.00|0.00|300.00|0.00|||1|\r\n'
                      '20261231|70|0.00|0.00|0.00|1000.00|0.00|1000.00|0.00|1000.00|0.00|0.00|0.00|0.00|0.00|1000.00|||1|\r\n')


def test_estados_3_1_y_3_20_con_todos_los_rubros_de_la_tabla_34(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    balance_simple(cliente, url_admin_bd, t, e['id'])
    r = cliente.get(URL.format('2026-12-31', '030100'), headers=cabecera(t))
    lineas = r.text.split('\r\n')[:-1]
    assert (r.status_code, len(lineas), lineas[0], r.headers['content-disposition']) == (200, 66, '20261231|01|1D0109|500.00|1|',
                                                                                          f'attachment; filename="LE{e["ruc"]}20261231030100011111.TXT"')
    assert [x for x in lineas if x.split('|')[2] in ('1D020T', '1D0309', '1D0707', '1D070T')] == [
        '20261231|01|1D020T|1680.00|1|', '20261231|01|1D0309|300.00|1|', '20261231|01|1D0707|700.00|1|', '20261231|01|1D070T|1680.00|1|']
    r = cliente.get(URL.format('2026-12-31', '032000'), headers=cabecera(t))
    lineas = r.text.split('\r\n')[:-1]
    assert (len(lineas), lineas[0], lineas[4], lineas[-1]) == (21, '20261231|01|2D01ST|1000.00|1|', '20261231|01|2D0301|-300.00|1|', '20261231|01|2D07ST|700.00|1|')


def test_detalle_de_la_cuenta_12_por_cliente_y_comprobante_3_3(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    b = balance_simple(cliente, url_admin_bd, t, e['id'])
    r = cliente.get(URL.format('2026-12-31', '030300'), headers=cabecera(t))
    assert (r.status_code, r.text) == (200, f"20261231|{b['venta']['id']}|M1|6|20512345671|Cliente Uno S.A.C.|05/11/2026|1180.00|1|\r\n")
    # cancelada la cuenta por cobrar, no hay saldo que detallar
    cliente.post('/api/contabilidad/asientos', headers=cabecera(t), json={'fecha': '2026-12-10', 'glosa': 'Cobranza', 'lineas': [
        {'cuenta': '101101', 'cargo': '1180.00'}, {'cuenta': '121201', 'abono': '1180.00', 'anexo_tipo': 'tercero', 'anexo_id': b['cliente_id']}]})
    r = cliente.get(URL.format('2026-12-31', '030300'), headers=cabecera(t))
    assert (r.status_code, r.text, r.headers['content-disposition']) == (200, '', f'attachment; filename="LE{e["ruc"]}20261231030300011011.TXT"')
    r = cliente.get(URL.format('2026-11-30', '030300'), headers=cabecera(t))
    assert (r.text.count('\r\n'), r.headers['content-disposition']) == (1, f'attachment; filename="LE{e["ruc"]}20261130030300071111.TXT"')


def test_inventarios_3_7_con_el_costo_promedio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '10', '500.00', '1', '2026-11-02')
    almacenes.comprar(cliente, t, m, '10', '800.00', '2', '2026-11-06')
    r = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '1', 'fecha_emision': '2026-11-10',
                     'lineas': [{'item_id': m['mochila'], 'cantidad': '4', 'base': '400.00', 'almacen': 'PRINCIPAL'}]})
    assert r.status_code == 201, r.text
    r = cliente.get(URL.format('2026-12-31', '030700'), headers=cabecera(t), params={'oportunidad': '07'})
    assert (r.status_code, r.headers['content-disposition']) == (200, f'attachment; filename="LE{e["ruc"]}20261231030700071111.TXT"')
    assert r.text.split('|')[:3] + r.text.split('|')[6:13] == ['20261231', '9', '', 'Mochila escolar', 'NIU', '1', '16.00000000', '65.00000000', '1040.00', '1']


def test_no_lleva_saldos_de_otra_empresa(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    balance_simple(cliente, url_admin_bd, token(cliente, a['admin']), a['id'])
    b = empresa(url_admin_bd)
    r = cliente.get(URL.format('2026-12-31', '031700'), headers=cabecera(token(cliente, b['admin'])))
    assert (r.status_code, r.text) == (200, '')


def test_fecha_libro_u_oportunidad_invalidos_422_sin_modulo_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.get(URL.format('2026-02-30', '031700'), headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha del balance no existe'})
    r = cliente.get(URL.format('2026-12-31', '031000'), headers=cabecera(t))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'libro')
    r = cliente.get(URL.format('2026-12-31', '031700'), headers=cabecera(t), params={'oportunidad': '09'})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'oportunidad')
    f = empresa(url_admin_bd, edicion='confeccion')
    r = cliente.get(URL.format('2026-12-31', '031700'), headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Contabilidad'})
    r = cliente.get(URL.format('2026-12-31', '031700'))
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_flujos_patrimonio_e_integrales_3_18_3_19_3_24_y_3_25(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    balance_simple(cliente, url_admin_bd, t, e['id'])
    lineas = lambda libro: cliente.get(URL.format('2026-12-31', libro), headers=cabecera(t)).text.split('\r\n')[:-1]
    directo, indirecto, integrales, patrimonio = lineas('031800'), lineas('032500'), lineas('032400'), lineas('031900')
    assert (len(directo), directo[0], directo[-1]) == (65, '20261231|01|3D0101|0.00|1|', '20261231|01|3D04ST|200.00|1|')
    assert (len(indirecto), indirecto[0], indirecto[-1]) == (77, '20261231|01|3D05ST|700.00|1|', '20261231|01|3D04ST|200.00|1|')
    assert (len(integrales), integrales[0], integrales[-1]) == (21, '20261231|01|5D0101|700.00|1|', '20261231|01|5D04ST|700.00|1|')
    assert (len(patrimonio), patrimonio[-1]) == (34, '20261231|01|4D02ST|500.00|0.00|0.00|0.00|0.00|0.00|0.00|0.00|0.00|700.00|0.00|1200.00|1|')
    r = cliente.get(URL.format('2026-12-31', '031900'), headers=cabecera(t))
    assert r.headers['content-disposition'] == f'attachment; filename="LE{e["ruc"]}20261231031900011111.TXT"'
