"""POST /api/mi-puesto/personas: agrega un cliente con fiado o un proveedor (D-264)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/mi-puesto/personas'


def test_agrega_cliente_y_proveedor(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'tipo': 'cliente', 'nombre': ' Rosa Quispe ', 'telefono': '51987654321'})
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {'tipo': 'cliente', 'nombre': 'Rosa Quispe', 'telefono': '51987654321',
                                                                                        'activo': True, 'saldo': '0'})
    r = cliente.post(URL, headers=cabecera(t), json={'tipo': 'proveedor', 'nombre': 'Rosa Quispe'})
    assert (r.status_code, r.json()['tipo'], r.json()['telefono']) == (201, 'proveedor', None)
    assert ejecutar(url_admin_bd, 'SELECT tipo, nombre FROM mpt_persona WHERE empresa_id = %s ORDER BY tipo', (e['id'],)) == [('cliente', 'Rosa Quispe'), ('proveedor', 'Rosa Quispe')]


def test_nombre_repetido_del_mismo_tipo_responde_409(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    cliente.post(URL, headers=cabecera(t), json={'tipo': 'cliente', 'nombre': 'Rosa'})
    r = cliente.post(URL, headers=cabecera(t), json={'tipo': 'cliente', 'nombre': 'ROSA'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el cliente ROSA'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    for cuerpo, campo in (({'tipo': 'socio', 'nombre': 'Rosa'}, 'tipo'), ({'tipo': 'cliente', 'nombre': 'R'}, 'nombre'),
                          ({'tipo': 'cliente', 'nombre': 'Rosa', 'telefono': '987'}, 'telefono'), ({'tipo': 'cliente', 'nombre': 'Rosa', 'extra': 1}, 'extra')):
        r = cliente.post(URL, headers=cabecera(t), json=cuerpo)
        assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, campo)


def test_texto_con_script_se_guarda_como_dato(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'tipo': 'cliente', 'nombre': "<script>x</script>'; DROP TABLE mpt_persona;--"})
    assert (r.status_code, r.json()['nombre']) == (201, "<script>x</script>'; DROP TABLE mpt_persona;--")


def test_sin_permiso_sin_modulo_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'tipo': 'cliente', 'nombre': 'Rosa'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json={'tipo': 'cliente', 'nombre': 'Rosa'})
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.post(URL, json={'tipo': 'cliente', 'nombre': 'Rosa'}).status_code == 401
