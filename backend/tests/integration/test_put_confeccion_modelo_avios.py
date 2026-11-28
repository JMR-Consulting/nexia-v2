import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_reemplaza_los_avios_por_prenda_del_modelo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    m = confeccion.polo(url_admin_bd, e)
    hilo, boton = confeccion.avio(url_admin_bd, e, 'HIL-NEG', 'Hilo poliéster negro 40/2', 'hilo'), confeccion.avio(url_admin_bd, e, 'BOT-18', 'Botón 18L')
    t = token(cliente, e['admin'])
    r = cliente.put(f'/api/confeccion/modelos/{m}/avios', headers=cabecera(t), json={'avios': [{'item_id': hilo, 'consumo': '0.0200', 'merma': '5'}, {'item_id': boton, 'consumo': '3'}]})
    assert (r.status_code, r.json()) == (200, [{'item_id': boton, 'codigo': 'BOT-18', 'descripcion': 'Botón 18L', 'unidad': 'NIU', 'consumo': '3.0000', 'merma': '0.00'},
                                              {'item_id': hilo, 'codigo': 'HIL-NEG', 'descripcion': 'Hilo poliéster negro 40/2', 'unidad': 'NIU', 'consumo': '0.0200', 'merma': '5.00'}])
    r = cliente.put(f'/api/confeccion/modelos/{m}/avios', headers=cabecera(t), json={'avios': [{'item_id': boton, 'consumo': '4'}]})
    assert (r.status_code, [x['consumo'] for x in r.json()]) == (200, ['4.0000'])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_modelo_avio WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_item_que_no_es_hilo_ni_avio_o_repetido_no_cambia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    m = confeccion.polo(url_admin_bd, e)
    boton = confeccion.avio(url_admin_bd, e, 'BOT-18', 'Botón 18L')
    tela = confeccion.avio(url_admin_bd, e, 'TEL-01', 'Jersey 30/1', 'tela')
    t = token(cliente, e['admin'])
    r = cliente.put(f'/api/confeccion/modelos/{m}/avios', headers=cabecera(t), json={'avios': [{'item_id': tela, 'consumo': '0.3'}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem TEL-01 no es hilo ni avío'})
    r = cliente.put(f'/api/confeccion/modelos/{m}/avios', headers=cabecera(t), json={'avios': [{'item_id': boton, 'consumo': '1'}, {'item_id': boton, 'consumo': '2'}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, cada avío va una sola vez en el modelo'}])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_modelo_avio WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_no_cambia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    m = confeccion.polo(url_admin_bd, e)
    boton = confeccion.avio(url_admin_bd, e, 'BOT-18', 'Botón 18L')
    r = cliente.put(f'/api/confeccion/modelos/{m}/avios', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                    json={'avios': [{'item_id': boton, 'consumo': '3'}]})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_modelo_avio WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_modelo_o_item_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    confeccion.activar(url_admin_bd, b)
    m = confeccion.polo(url_admin_bd, a)
    t = token(cliente, a['admin'])
    r = cliente.put(f'/api/confeccion/modelos/{m}/avios', headers=cabecera(t), json={'avios': [{'item_id': confeccion.avio(url_admin_bd, b, 'BOT-18', 'Botón'), 'consumo': '3'}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'ítem inexistente'})
    r = cliente.put(f'/api/confeccion/modelos/{confeccion.polo(url_admin_bd, b)}/avios', headers=cabecera(t), json={'avios': []})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'modelo inexistente'})


def test_consumo_invalido_o_campo_extra_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(f'/api/confeccion/modelos/{uuid.uuid4()}/avios', headers=cabecera(token(cliente, e['admin'])),
                    json={'avios': [{'item_id': 'x', 'consumo': '0', 'merma': '100', 'precio': 1}]})
    assert [x['campo'] for x in r.json()['detalle']] == ['avios.0.item_id', 'avios.0.consumo', 'avios.0.merma', 'avios.0.precio']


def test_sin_token_responde_401(cliente):
    r = cliente.put(f'/api/confeccion/modelos/{uuid.uuid4()}/avios', json={'avios': []})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
