"""PUT /api/mi-puesto/personas/{id}: cambia nombre, WhatsApp o lo desactiva (D-264)."""
from tests.integration.utils import mi_puesto
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/mi-puesto/personas/{}'


def test_cambia_y_desactiva_sin_perder_el_saldo(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    rosa = mi_puesto.persona(cliente, t, 'Rosa')
    mi_puesto.anotar(cliente, t, rosa, 'deuda', '25')
    r = cliente.put(URL.format(rosa), headers=cabecera(t), json={'nombre': 'Rosa Quispe', 'telefono': '51911222333', 'activo': False})
    assert (r.status_code, r.json()) == (200, {'id': rosa, 'tipo': 'cliente', 'nombre': 'Rosa Quispe', 'telefono': '51911222333', 'activo': False, 'saldo': '25.00'})


def test_nombre_repetido_inexistente_y_de_otra_empresa(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    rosa, juan = mi_puesto.persona(cliente, t, 'Rosa'), mi_puesto.persona(cliente, t, 'Juan')
    r = cliente.put(URL.format(juan), headers=cabecera(t), json={'nombre': 'rosa', 'activo': True})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el cliente rosa'})
    assert cliente.put(URL.format(rosa), headers=cabecera(t), json={'nombre': 'Rosa', 'activo': True}).status_code == 200
    r = cliente.put(URL.format('00000000-0000-4000-8000-000000000000'), headers=cabecera(t), json={'nombre': 'X Y', 'activo': True})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cliente o proveedor inexistente'})
    otra = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    assert cliente.put(URL.format(rosa), headers=cabecera(otra), json={'nombre': 'Rosa', 'activo': True}).status_code == 404


def test_datos_invalidos_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    rosa = mi_puesto.persona(cliente, t, 'Rosa')
    r = cliente.put(URL.format(rosa), headers=cabecera(t), json={'nombre': 'Rosa'})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'activo')
    r = cliente.put(URL.format(rosa), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'nombre': 'Rosa', 'activo': True})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.put(URL.format(rosa), json={'nombre': 'Rosa', 'activo': True}).status_code == 401
