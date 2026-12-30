"""PUT /api/caja-negocio/clientes/{id}: cambia el nombre o el WhatsApp del cliente, o lo desactiva (D-265)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/caja-negocio/clientes/{}'


def test_cambia_quita_el_whatsapp_y_desactiva_sin_tocar_a_otros(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    a = cliente.post('/api/caja-negocio/clientes', headers=cabecera(t), json={'nombre': 'Jorge', 'telefono': '51987654321'}).json()
    cliente.post('/api/caja-negocio/clientes', headers=cabecera(t), json={'nombre': 'Pedro', 'telefono': '51911111111'})
    r = cliente.put(URL.format(a['id']), headers=cabecera(t), json={'nombre': 'Jorge R.', 'telefono': '51999888777', 'activo': True})
    assert (r.status_code, r.json()) == (200, {'id': a['id'], 'nombre': 'Jorge R.', 'telefono': '51999888777', 'activo': True})
    r = cliente.put(URL.format(a['id']), headers=cabecera(t), json={'nombre': 'Jorge R.', 'activo': False})
    assert (r.status_code, r.json()) == (200, {'id': a['id'], 'nombre': 'Jorge R.', 'telefono': None, 'activo': False})
    r = cliente.put(URL.format(a['id']), headers=cabecera(t), json={'nombre': 'PEDRO', 'activo': True})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el cliente PEDRO'})
    assert ejecutar(url_admin_bd, 'SELECT nombre, telefono, activo FROM cjn_cliente WHERE empresa_id = %s ORDER BY nombre', (e['id'],)) == [
        ('Jorge R.', None, False), ('Pedro', '51911111111', True)]


def test_de_otra_empresa_404_datos_invalidos_y_permisos(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    a = cliente.post('/api/caja-negocio/clientes', headers=cabecera(t), json={'nombre': 'Jorge'}).json()
    t2 = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.put(URL.format(a['id']), headers=cabecera(t2), json={'nombre': 'Otro', 'activo': True})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cliente inexistente'})
    for cuerpo in ({'nombre': 'Jorge'}, {'nombre': 'J', 'activo': True}, {'nombre': 'Jorge', 'telefono': 'abc', 'activo': True},
                   {'nombre': 'Jorge', 'activo': True, 'extra': 1}):
        assert cliente.put(URL.format(a['id']), headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    assert cliente.put(URL.format('no-es-uuid'), headers=cabecera(t), json={'nombre': 'Jorge', 'activo': True}).status_code == 422
    r = cliente.put(URL.format(a['id']), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'nombre': 'Jorge', 'activo': False})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.put(URL.format(a['id']), json={'nombre': 'Jorge', 'activo': False}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT nombre, telefono, activo FROM cjn_cliente WHERE id = %s', (a['id'],)) == [('Jorge', None, True)]
