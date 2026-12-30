"""POST /api/caja-negocio/clientes: registra al cliente del negocio con su WhatsApp (D-265)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/caja-negocio/clientes'


def test_crea_con_y_sin_whatsapp_y_no_repite_nombres(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': ' Jorge Ramos ', 'telefono': '51987654321'})
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {'nombre': 'Jorge Ramos', 'telefono': '51987654321', 'activo': True})
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Pedro'})
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {'nombre': 'Pedro', 'telefono': None, 'activo': True})
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'jorge ramos'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el cliente jorge ramos'})
    assert ejecutar(url_admin_bd, 'SELECT nombre, telefono FROM cjn_cliente WHERE empresa_id = %s ORDER BY nombre', (e['id'],)) == [
        ('Jorge Ramos', '51987654321'), ('Pedro', None)]


def test_el_mismo_nombre_en_otra_empresa_no_choca_y_el_texto_se_guarda_tal_cual(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    otra = empresa(url_admin_bd, edicion='micro')
    assert cliente.post(URL, headers=cabecera(token(cliente, otra['admin'])), json={'nombre': 'Pedro'}).status_code == 201
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': 'Pedro'})
    assert r.status_code == 201
    r = cliente.post(URL, headers=cabecera(t), json={'nombre': "<b>O'Hara</b>; DROP"})
    assert (r.status_code, r.json()['nombre']) == (201, "<b>O'Hara</b>; DROP")
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cjn_cliente WHERE empresa_id = %s', (e['id'],)) == [(2,)]


def test_datos_invalidos_sin_modulo_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    for cuerpo in ({'nombre': 'P'}, {'nombre': 'x' * 61}, {}, {'nombre': 'Pedro', 'telefono': '987'}, {'nombre': 'Pedro', 'telefono': '0987654321'},
                   {'nombre': 'Pedro', 'telefono': '51 987 654 321'}, {'nombre': 'Pedro', 'activo': True}):
        assert cliente.post(URL, headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    r = cliente.post(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json={'nombre': 'Pedro'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratada la microapp Caja del negocio'})
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'nombre': 'Pedro'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(URL, json={'nombre': 'Pedro'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cjn_cliente WHERE empresa_id = %s', (e['id'],)) == [(0,)]
