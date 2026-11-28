from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _ops(url, e):
    return (confeccion.operacion(url, e, 'CER-HOM', 'Cerrar hombros', 'remalladora', '0.350', '0.0500'),
            confeccion.operacion(url, e, 'PEG-CUE', 'Pegar cuello', 'recubridora', '0.600', '0.0900'))


def test_crea_el_modelo_con_su_ruta_y_totales_por_prenda(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    a, b = _ops(url_admin_bd, e)
    cli = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6','20100047218','Exportadora S.A.C.',true) RETURNING id::text",
                   (e['id'],))[0][0]
    r = cliente.post('/api/confeccion/modelos', headers=cabecera(token(cliente, e['admin'])), json={'codigo': 'POLO-B01', 'nombre': 'Polo básico cuello redondo',
                     'cliente_id': cli, 'tallas': ['s', 'M', 'L'], 'ruta': [{'operacion_id': a}, {'operacion_id': b, 'minutos': '0.700', 'tarifa': '0.1000'}]})
    m = r.json()
    assert r.status_code == 201
    assert m == {'id': m['id'], 'codigo': 'POLO-B01', 'nombre': 'Polo básico cuello redondo', 'cliente_id': cli, 'cliente': 'Exportadora S.A.C.', 'tallas': ['S', 'M', 'L'],
                 'activo': True, 'operaciones': 2, 'minutos': '1.050', 'tarifa': '0.1500',
                 'ruta': [{'secuencia': 1, 'operacion_id': a, 'codigo': 'CER-HOM', 'nombre': 'Cerrar hombros', 'maquina': 'remalladora', 'minutos': '0.350', 'tarifa': '0.0500'},
                          {'secuencia': 2, 'operacion_id': b, 'codigo': 'PEG-CUE', 'nombre': 'Pegar cuello', 'maquina': 'recubridora', 'minutos': '0.700', 'tarifa': '0.1000'}]}


def test_operacion_repetida_inexistente_o_de_otra_empresa_no_crea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    otra = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.activar(url_admin_bd, otra)
    a, _ = _ops(url_admin_bd, e)
    ajena = confeccion.operacion(url_admin_bd, otra, 'X', 'Ajena')
    t = token(cliente, e['admin'])
    r = cliente.post('/api/confeccion/modelos', headers=cabecera(t), json={'codigo': 'P1', 'nombre': 'P', 'tallas': ['M'], 'ruta': [{'operacion_id': a}, {'operacion_id': a}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, una operación va una sola vez en la ruta del modelo'}])
    r = cliente.post('/api/confeccion/modelos', headers=cabecera(t), json={'codigo': 'P1', 'nombre': 'P', 'tallas': ['M'], 'ruta': [{'operacion_id': ajena}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f'operación inexistente: {ajena}'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_modelo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_tallas_repetidas_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/confeccion/modelos', headers=cabecera(token(cliente, e['admin'])),
                     json={'codigo': 'P1', 'nombre': 'P', 'tallas': ['M', 'm'], 'ruta': [{'operacion_id': '00000000-0000-0000-0000-000000000000'}]})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, las tallas van sin repetir y de hasta 8 caracteres'}])


def test_sin_permiso_no_crea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    a, _ = _ops(url_admin_bd, e)
    r = cliente.post('/api/confeccion/modelos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'codigo': 'P1', 'nombre': 'P', 'tallas': ['M'], 'ruta': [{'operacion_id': a}]})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_modelo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/confeccion/modelos', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
