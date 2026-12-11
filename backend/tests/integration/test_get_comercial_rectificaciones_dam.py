from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/comercial/rectificaciones-dam'


def test_notas_de_exportacion_con_su_embarque_dam_plazo_y_estado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    n = comercial.nota_exportacion(cliente, url_admin_bd, e, t)
    d = comercial.nota_exportacion(cliente, url_admin_bd, e, t, tipo='08', fecha='2026-12-31', base='75.50', previa=n)
    x = n['embarque']
    r = cliente.get(URL, params={'al': '2027-01-14'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    # Plazo interno de 15 días calendario desde la nota: la de crédito vence el 13/01 y al 14/01 está vencida
    assert (r.status_code, r.json()) == (200, {'resumen': {'notas': 2, 'pendientes': 2, 'solicitadas': 0, 'vencidas': 1}, 'notas': [
        {'nota_id': n['nota']['id'], 'tipo': '07', 'comprobante': 'FC01-1', 'factura': 'F001-9', 'fecha': '2026-12-29', 'motivo': '04', 'moneda': 'USD',
         'importe': '200.00', 'embarque_id': x['id'], 'embarque': 'EMB-1', 'dam': '118-2026-40-012345', 'limite': '2027-01-13', 'estado': 'pendiente',
         'solicitada': None, 'expediente': None, 'rectificada': None, 'dias': 16, 'vencida': True},
        {'nota_id': d['nota']['id'], 'tipo': '08', 'comprobante': 'FD01-1', 'factura': 'F001-9', 'fecha': '2026-12-31', 'motivo': '02', 'moneda': 'USD',
         'importe': '75.50', 'embarque_id': x['id'], 'embarque': 'EMB-1', 'dam': '118-2026-40-012345', 'limite': '2027-01-15', 'estado': 'pendiente',
         'solicitada': None, 'expediente': None, 'rectificada': None, 'dias': 14, 'vencida': False}]})


def test_filtro_por_estado_y_las_rectificadas_sin_plazo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    n = comercial.nota_exportacion(cliente, url_admin_bd, e, t)
    d = comercial.nota_exportacion(cliente, url_admin_bd, e, t, tipo='08', fecha='2026-12-31', previa=n)
    cliente.put(f"{URL}/{n['nota']['id']}", json={'estado': 'solicitada', 'fecha': '2026-12-30', 'expediente': 'RECT-2026-118'}, headers=cabecera(t))
    cliente.put(f"{URL}/{n['nota']['id']}", json={'estado': 'rectificada', 'fecha': '2027-01-04'}, headers=cabecera(t))
    ver = lambda estado: cliente.get(URL, params={'estado': estado, 'al': '2027-01-05'}, headers=cabecera(t)).json()
    assert [(x['comprobante'], x['estado'], x['dias'], x['vencida']) for x in ver('abiertas')['notas']] == [('FD01-1', 'pendiente', 5, False)]
    assert [(x['comprobante'], x['solicitada'], x['expediente'], x['rectificada'], x['dias'], x['vencida']) for x in ver('rectificada')['notas']] == [
        ('FC01-1', '2026-12-30', 'RECT-2026-118', '2027-01-04', None, False)]
    assert ver('solicitada') == {'resumen': {'notas': 0, 'pendientes': 0, 'solicitadas': 0, 'vencidas': 0}, 'notas': []}
    assert [x['nota_id'] for x in ver('todas')['notas']] == [n['nota']['id'], d['nota']['id']]


def test_otra_empresa_no_las_ve_sin_modulo_403_estado_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.nota_exportacion(cliente, url_admin_bd, e, token(cliente, e['admin']))
    otra = empresa(url_admin_bd)
    t = token(cliente, otra['admin'])
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Comercial y exportación'})
    comercial.activar(url_admin_bd, otra)
    r = cliente.get(URL, params={'estado': 'todas'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'resumen': {'notas': 0, 'pendientes': 0, 'solicitadas': 0, 'vencidas': 0}, 'notas': []})
    for params in ({'estado': 'vencida'}, {'al': '14/01/2027'}):
        r = cliente.get(URL, params=params, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), params
    assert cliente.get(URL).status_code == 401
