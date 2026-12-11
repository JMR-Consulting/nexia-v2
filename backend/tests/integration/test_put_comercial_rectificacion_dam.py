import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/comercial/rectificaciones-dam'


def test_pendiente_solicitada_y_rectificada_con_sus_fechas_y_expediente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    n = comercial.nota_exportacion(cliente, url_admin_bd, e, t)
    otra = comercial.nota_exportacion(cliente, url_admin_bd, e, t, numero='2', previa=n)
    url = f"{URL}/{n['nota']['id']}"
    base = {'nota_id': n['nota']['id'], 'tipo': '07', 'comprobante': 'FC01-1', 'factura': 'F001-9', 'fecha': '2026-12-29', 'motivo': '04', 'moneda': 'USD',
            'importe': '200.00', 'embarque_id': n['embarque']['id'], 'embarque': 'EMB-1', 'dam': '118-2026-40-012345', 'limite': '2027-01-13'}
    r = cliente.put(url, json={'estado': 'solicitada', 'fecha': '2026-12-30', 'expediente': 'RECT-2026-118'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**base, 'estado': 'solicitada', 'solicitada': '2026-12-30', 'expediente': 'RECT-2026-118', 'rectificada': None,
                                               'dias': 1, 'vencida': False})
    r = cliente.put(url, json={'estado': 'rectificada', 'fecha': '2027-01-20'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**base, 'estado': 'rectificada', 'solicitada': '2026-12-30', 'expediente': 'RECT-2026-118', 'rectificada': '2027-01-20',
                                               'dias': None, 'vencida': False})
    assert ejecutar(url_admin_bd, 'SELECT nota_id::text, estado, solicitada::text, expediente, rectificada::text FROM com_dam_rectificacion WHERE empresa_id = %s ORDER BY comprobante',
                    (e['id'],)) == [(n['nota']['id'], 'rectificada', '2026-12-30', 'RECT-2026-118', '2027-01-20'), (otra['nota']['id'], 'pendiente', None, None, None)]


def test_rectificada_sin_solicitud_registrada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    n = comercial.nota_exportacion(cliente, url_admin_bd, e, t)
    r = cliente.put(f"{URL}/{n['nota']['id']}", json={'estado': 'rectificada', 'fecha': '2027-01-04', 'expediente': 'RECT-2027-003'}, headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], r.json()['solicitada'], r.json()['expediente'], r.json()['rectificada']) == (
        200, 'rectificada', None, 'RECT-2027-003', '2027-01-04')


def test_estado_ya_avanzado_409_fecha_anterior_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    n = comercial.nota_exportacion(cliente, url_admin_bd, e, t)
    url = f"{URL}/{n['nota']['id']}"
    r = cliente.put(url, json={'estado': 'solicitada', 'fecha': '2026-12-28'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser anterior al 2026-12-29'})
    cliente.put(url, json={'estado': 'solicitada', 'fecha': '2027-01-05'}, headers=cabecera(t))
    r = cliente.put(url, json={'estado': 'solicitada', 'fecha': '2027-01-06'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la rectificación de la nota FC01-1 ya está solicitada'})
    r = cliente.put(url, json={'estado': 'rectificada', 'fecha': '2027-01-04'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser anterior al 2027-01-05'})
    cliente.put(url, json={'estado': 'rectificada', 'fecha': '2027-01-08'}, headers=cabecera(t))
    r = cliente.put(url, json={'estado': 'rectificada', 'fecha': '2027-01-09'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la rectificación de la nota FC01-1 ya está rectificada'})
    assert ejecutar(url_admin_bd, 'SELECT solicitada::text, rectificada::text FROM com_dam_rectificacion WHERE nota_id = %s', (n['nota']['id'],)) == [
        ('2027-01-05', '2027-01-08')]


def test_datos_invalidos_422_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    n = comercial.nota_exportacion(cliente, url_admin_bd, e, t)
    url = f"{URL}/{n['nota']['id']}"
    bueno = {'estado': 'solicitada', 'fecha': '2027-01-05'}
    for cuerpo in ({**bueno, 'estado': 'pendiente'}, {**bueno, 'fecha': '05/01/2027'}, {**bueno, 'expediente': 'X1'}, {**bueno, 'expediente': 'E' * 41},
                   {**bueno, 'extra': 1}, {'estado': 'solicitada'}):
        r = cliente.put(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.put(f'{URL}/FC01-1', json=bueno, headers=cabecera(t))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'nota_id')
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    for i in (n['nota']['id'], n['factura']['id'], str(uuid.uuid4())):
        r = cliente.put(f'{URL}/{i}', json=bueno, headers=cabecera(token(cliente, otra['admin'] if i == n['nota']['id'] else e['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'nota de exportación inexistente'})
    r = cliente.put(url, json=bueno, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.put(url, json=bueno).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM com_dam_rectificacion WHERE nota_id = %s', (n['nota']['id'],)) == [('pendiente',)]
