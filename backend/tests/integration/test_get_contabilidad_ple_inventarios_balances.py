from tests.integration.utils import almacenes
from tests.integration.utils.contable import balance_simple, saldos_segunda_parte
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


def test_cuentas_19_30_37_49_y_capital_3_6_3_8_3_15_y_3_16(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    b = balance_simple(cliente, url_admin_bd, t, e['id'])
    s = saldos_segunda_parte(cliente, url_admin_bd, t, e['id'], b['cliente_id'])
    cliente.put('/api/contabilidad/eeff/titulos', headers=cabecera(t), json={'titulos': [{'cuenta': '301101', 'emisor_id': s['emisor_id'], 'tipo': '06',
                                                                                         'valor_nominal': '10.00', 'cantidad': 200}]})
    cliente.put('/api/contabilidad/eeff/capital', headers=cabecera(t), json={'capital': {'valor_nominal': '1.00', 'suscritas': 500, 'pagadas': 400},
                                                                            'accionistas': [{'tercero_id': s['emisor_id'], 'tipo': '01', 'acciones': 300},
                                                                                            {'tercero_id': b['cliente_id'], 'tipo': '02', 'acciones': 200}]})
    texto = lambda libro: cliente.get(URL.format('2026-12-31', libro), headers=cabecera(t)).text
    assert texto('030600') == f'20261231|{s["provision"]}|M2|6|20512345671|Cliente Uno S.A.C.|00|-|-|28/11/2026|100.00|1|\r\n'
    assert texto('030800') == f'20261231|{s["inversion"]}|M1|6|20100047218|Emisora S.A.A.|06|10.00|200|2000.00|0.00|1|\r\n'
    assert texto('031500') == (f'20261231|{s["diferido"]}|M1|00|-|-|371101|Impuesto diferido|80.00|1|\r\n'
                               f'20261231|{s["diferido"]}|M2|00|-|-|494301|Impuesto diferido|80.00|1|\r\n')
    assert texto('031601') == '20261231|500.00|1.00|500.00|400.00|1|\r\n'
    assert texto('031602') == ('20261231|6|20100047218|01|Emisora S.A.A.|300|60.00000000|1|\r\n'
                               '20261231|6|20512345671|02|Cliente Uno S.A.C.|200|40.00000000|1|\r\n')
    r = cliente.get(URL.format('2026-12-31', '031602'), headers=cabecera(t))
    assert r.headers['content-disposition'] == f'attachment; filename="LE{e["ruc"]}20261231031602011111.TXT"'
    # otra empresa no ve los títulos ni los accionistas
    otra = token(cliente, empresa(url_admin_bd)['admin'])
    assert [cliente.get(URL.format('2026-12-31', x), headers=cabecera(otra)).text for x in ('030800', '031602', '030600')] == ['', '', '']
