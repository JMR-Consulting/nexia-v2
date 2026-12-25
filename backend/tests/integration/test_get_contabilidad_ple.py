import uuid

from tests.integration.utils import almacenes
from tests.integration.utils.contable import asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.ventas import maestros

URL = '/api/contabilidad/ple/{}/{}'


def test_libro_diario_5_1_con_el_formato_del_anexo_2(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    tercero = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s, '6', '20512345671', 'Cliente Uno S.A.C.', true) RETURNING id::text",
                       (e['id'],))[0][0]
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(t), json={'fecha': '2026-11-05', 'glosa': 'Venta | al crédito / noviembre', 'lineas': [
        {'cuenta': '121201', 'cargo': '1180.00', 'anexo_tipo': 'tercero', 'anexo_id': tercero}, {'cuenta': '501101', 'abono': '1180.00'}]})
    assert r.status_code == 201, r.text
    a1 = r.json()
    a2 = asiento(cliente, t, fecha='2026-11-20', cargo='633101', abono='104101', importe='300.00', glosa='Servicio de tejido', cc='PRO')
    asiento(cliente, t, fecha='2026-10-15', importe='50.00', glosa='Otro periodo')
    r = cliente.get(URL.format('2026-11', '050100'), headers=cabecera(t))
    # la glosa pierde «|» y «/»; el cliente va en los campos 8 y 9; el documento interno en los campos 10 a 12; estado 1
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (
        200, 'text/plain; charset=iso-8859-1', f'attachment; filename="LE{e["ruc"]}20261100050100001111.TXT"')
    assert r.text == (
        f"20261100|{a1['id']}|M1|121201|||PEN|6|20512345671|00|{a1['serie']}|{a1['numero']}|05/11/2026||05/11/2026|Venta al crédito noviembre||1180.00|0.00||1|\r\n"
        f"20261100|{a1['id']}|M2|501101|||PEN|||00|{a1['serie']}|{a1['numero']}|05/11/2026||05/11/2026|Venta al crédito noviembre||0.00|1180.00||1|\r\n"
        f"20261100|{a2['id']}|M1|633101||PRO|PEN|||00|{a2['serie']}|{a2['numero']}|20/11/2026||20/11/2026|Servicio de tejido||300.00|0.00||1|\r\n"
        f"20261100|{a2['id']}|M2|104101|||PEN|||00|{a2['serie']}|{a2['numero']}|20/11/2026||20/11/2026|Servicio de tejido||0.00|300.00||1|\r\n")


def test_el_asiento_de_una_factura_lleva_el_comprobante_y_el_dato_estructurado_del_registro_de_ventas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    v = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '123', 'fecha_emision': '2026-11-28',
                     'fecha_contable': '2026-12-02', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00'}]}).json()
    r = cliente.get(URL.format('2026-12', '050100'), headers=cabecera(t))
    a = v['asiento_id']
    assert r.status_code == 200
    assert r.text == (
        f"20261200|{a}|M1|121201|||PEN|6|20131312955|01|F001|123|02/12/2026||28/11/2026|Factura F001-123 · Cliente S.A.C.||1180.00|0.00|140100&20261200&{a}&M1|1|\r\n"
        f"20261200|{a}|M2|401111|||PEN|||01|F001|123|02/12/2026||28/11/2026|Factura F001-123 · Cliente S.A.C.||0.00|180.00|140100&20261200&{a}&M1|1|\r\n"
        f"20261200|{a}|M3|703201|||PEN|6|20131312955|01|F001|123|02/12/2026||28/11/2026|Factura F001-123 · Cliente S.A.C.||0.00|1000.00|140100&20261200&{a}&M1|1|\r\n")


def test_libro_mayor_6_1_ordenado_por_cuenta_y_plan_5_3(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = asiento(cliente, t, fecha='2026-11-03', importe='1000.00', glosa='Aporte de capital')
    r = cliente.get(URL.format('2026-11', '060100'), headers=cabecera(t))
    assert (r.status_code, r.headers['content-disposition'], [x.split('|')[3] for x in r.text.split('\r\n') if x]) == (
        200, f'attachment; filename="LE{e["ruc"]}20261100060100001111.TXT"', ['104101', '501101'])
    assert r.text.startswith(f"20261100|{a['id']}|M1|104101|")
    r = cliente.get(URL.format('2026-11', '050300'), headers=cabecera(t))
    lineas = [x for x in r.text.split('\r\n') if x]
    assert (r.status_code, r.headers['content-disposition'], lineas[0]) == (200, f'attachment; filename="LE{e["ruc"]}20261100050300001111.TXT"',
                                                                         '20261100|101|Caja|01||||1|')
    assert len(lineas) == ejecutar(url_admin_bd, 'SELECT count(*) FROM cuenta WHERE empresa_id = %s AND length(codigo) >= 3', (e['id'],))[0][0]


def test_periodo_sin_asientos_va_vacio_con_indicador_0(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(URL.format('2026-09', '050100'), headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.headers['content-disposition'], r.text) == (200, f'attachment; filename="LE{e["ruc"]}20260900050100001011.TXT"', '')


def test_no_lleva_asientos_de_otra_empresa(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    asiento(cliente, token(cliente, otra['admin']), fecha='2026-11-03')
    r = cliente.get(URL.format('2026-11', '050100'), headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.text) == (200, '')


def test_libro_o_periodo_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.get(URL.format('2026-13', '050100'), headers=cabecera(t))
    assert [x['campo'] for x in r.json()['detalle']] == ['periodo']
    r = cliente.get(URL.format('2026-11', '140100'), headers=cabecera(t))
    assert [x['campo'] for x in r.json()['detalle']] == ['libro']


def test_sin_token_responde_401(cliente):
    r = cliente.get(URL.format('2026-11', '050100'))
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_registro_del_inventario_permanente_valorizado_13_1(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    ejecutar(url_admin_bd, "UPDATE rubro SET tipo_existencia = '01' WHERE empresa_id = %s AND codigo = 'MERC' RETURNING 1", (e['id'],))
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '10', '1000.00', numero='1', fecha='2026-10-20')
    b = almacenes.comprar(cliente, t, m, '5', '600.00', numero='2', fecha='2026-11-05')
    v = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '7', 'fecha_emision': '2026-11-10',
                     'lineas': [{'item_id': m['mochila'], 'cantidad': '3', 'base': '450.00', 'almacen': 'PRINCIPAL'}]}).json()
    r = cliente.get(URL.format('2026-11', '130100'), headers=cabecera(t))
    # primera tupla: saldo inicial de octubre (16); compra con su factura (02); venta con su factura y la salida en negativo (01)
    assert (r.status_code, r.headers['content-disposition'], r.text) == (200, f'attachment; filename="LE{e["ruc"]}20261100130100001111.TXT"',
        '20261100|SI-2026-11-PRINCIPAL|A1|0000001|9|01|MOC-01|||01/11/2026|00|0|0|16|Mochila escolar|NIU|1|10.00000000|100.00000000|1000.00|0.00000000|0.00000000|0.00|'
        '10.00000000|100.00000000|1000.00|1|\r\n'
        f"20261100|{b['asiento_id']}|M2|0000001|9|01|MOC-01|||05/11/2026|01|F001|2|02|Mochila escolar|NIU|1|5.00000000|120.00000000|600.00|0.00000000|0.00000000|"
        '0.00|15.00000000|106.66666667|1600.00|1|\r\n'
        f"20261100|{v['asiento_id']}|M3|0000001|9|01|MOC-01|||10/11/2026|01|F001|7|01|Mochila escolar|NIU|1|0.00000000|0.00000000|0.00|-3.00000000|106.66666667|"
        '-320.00|12.00000000|106.66666667|1280.00|1|\r\n')


def test_la_transferencia_sale_de_un_almacen_y_entra_al_otro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    almacenes.almacen(url_admin_bd, e, 'TIENDA')
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '10', '1000.00', numero='1', fecha='2026-11-02')
    r = cliente.post('/api/almacenes/transferencias', headers=cabecera(t), json={'fecha': '2026-11-03', 'origen': 'PRINCIPAL', 'destino': 'TIENDA',
                     'lineas': [{'item_id': m['mochila'], 'cantidad': '4'}]})
    assert r.status_code == 201, r.text
    filas = [x.split('|') for x in cliente.get(URL.format('2026-11', '130100'), headers=cabecera(t)).text.split('\r\n') if x]
    assert [(f[3], f[13], f[17], f[20], f[23], f[25]) for f in filas] == [
        ('0000001', '16', '0.00000000', '0.00000000', '0.00000000', '0.00'), ('0000001', '02', '10.00000000', '0.00000000', '10.00000000', '1000.00'),
        ('0000001', '11', '0.00000000', '-4.00000000', '6.00000000', '600.00'),
        ('0000002', '16', '0.00000000', '0.00000000', '0.00000000', '0.00'), ('0000002', '21', '4.00000000', '0.00000000', '4.00000000', '400.00')]
