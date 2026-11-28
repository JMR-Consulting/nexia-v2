import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_cotiza_costo_precio_minimo_margen_y_detraccion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.parametros(url_admin_bd, e)
    m = confeccion.polo(url_admin_bd, e)
    r = cliente.post('/api/confeccion/cotizar', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'modelo_id': m, 'cantidad': 1000, 'precio': '1.3000'})
    assert (r.status_code, r.json()) == (200, {'modelo': 'POLO-B01', 'cantidad': 1000, 'minutos_prenda': '3.200', 'minutos_orden': '3200.000', 'destajo_prenda': '0.4500',
                                              'costo_prenda': '1.0000', 'precio_minimo': '1.2500', 'costo_orden': '1000.00', 'precio': '1.3000', 'margen_prenda': '0.3000',
                                              'margen_pct': '23.08', 'valor_venta': '1300.00', 'igv': '234.00', 'total': '1534.00', 'detraccion': '153.40',
                                              'cubre_margen': True})


def test_sin_parametros_del_taller_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    m = confeccion.polo(url_admin_bd, e)
    r = cliente.post('/api/confeccion/cotizar', headers=cabecera(token(cliente, e['admin'])), json={'modelo_id': m, 'cantidad': 10})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_PARAMETROS', 'mensaje': 'registre primero el costo minuto, la eficiencia y el margen del taller en «Parámetros del taller»'})


def test_modelo_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    confeccion.activar(url_admin_bd, b)
    confeccion.parametros(url_admin_bd, a)
    m = confeccion.polo(url_admin_bd, b)
    r = cliente.post('/api/confeccion/cotizar', headers=cabecera(token(cliente, a['admin'])), json={'modelo_id': m, 'cantidad': 10})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'modelo inexistente'})


def test_cantidad_invalida_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/confeccion/cotizar', headers=cabecera(token(cliente, e['admin'])), json={'modelo_id': str(uuid.uuid4()), 'cantidad': 0, 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['cantidad', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/confeccion/cotizar', json={'modelo_id': str(uuid.uuid4()), 'cantidad': 1})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
