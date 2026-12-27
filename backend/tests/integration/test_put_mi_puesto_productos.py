"""PUT /api/mi-puesto/productos/{id}: hay, queda poco o se acabó; nombre y activo (D-264)."""
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/mi-puesto/productos'


def test_cambia_estado_nombre_y_activo(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    p = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Arroz'}).json()['id']
    for estado in ('poco', 'acabo', 'hay'):
        r = cliente.put(f'{URL}/{p}', headers=cabecera(t), json={'nombre': 'Arroz', 'estado': estado, 'activo': True})
        assert (r.status_code, r.json()) == (200, {'id': p, 'nombre': 'Arroz', 'estado': estado, 'activo': True})
    r = cliente.put(f'{URL}/{p}', headers=cabecera(t), json={'nombre': 'Arroz extra', 'estado': 'hay', 'activo': False})
    assert (r.status_code, r.json()) == (200, {'id': p, 'nombre': 'Arroz extra', 'estado': 'hay', 'activo': False})


def test_nombre_repetido_inexistente_y_de_otra_empresa(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    a = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Arroz'}).json()['id']
    cliente.post(URL, headers=cabecera(t), json={'nombre': 'Aceite'})
    r = cliente.put(f'{URL}/{a}', headers=cabecera(t), json={'nombre': 'Aceite', 'estado': 'hay', 'activo': True})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el producto Aceite'})
    r = cliente.put(f'{URL}/00000000-0000-4000-8000-000000000000', headers=cabecera(t), json={'nombre': 'Sal', 'estado': 'hay', 'activo': True})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'producto inexistente'})
    otra = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    assert cliente.put(f'{URL}/{a}', headers=cabecera(otra), json={'nombre': 'Arroz', 'estado': 'poco', 'activo': True}).status_code == 404


def test_datos_invalidos_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    a = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Arroz'}).json()['id']
    r = cliente.put(f'{URL}/{a}', headers=cabecera(t), json={'nombre': 'Arroz', 'estado': 'agotado', 'activo': True})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'estado')
    assert cliente.put(f'{URL}/x', headers=cabecera(t), json={'nombre': 'Arroz', 'estado': 'hay', 'activo': True}).status_code == 422
    r = cliente.put(f'{URL}/{a}', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'nombre': 'Arroz', 'estado': 'hay', 'activo': True})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.put(f'{URL}/{a}', json={'nombre': 'Arroz', 'estado': 'hay', 'activo': True}).status_code == 401
