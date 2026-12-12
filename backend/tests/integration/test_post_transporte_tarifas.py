from tests.integration.utils import transporte as tr
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/transporte/tarifas'
TARIFA = {'origen': 'Lima', 'destino': 'Arequipa', 'modalidad': 'tonelada', 'precio': '230.00', 'desde': '2026-01-01'}


def test_registra_la_tarifa_general_y_la_del_cliente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    tr.activar(url_admin_bd, e)
    r = cliente.post(URL, json=TARIFA, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'origen': 'Lima', 'destino': 'Arequipa', 'cliente_documento': None, 'cliente': None, 'modalidad': 'tonelada',
                                        'precio': '230.00', 'desde': '2026-01-01'})
    ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6','20100055237','Molinera Andina S.A.',true) RETURNING id",
             (e['id'],))
    r = cliente.post(URL, json={**TARIFA, 'cliente_documento': '20100055237', 'modalidad': 'viaje', 'precio': '6200.00'}, headers=cabecera(t))
    assert (r.status_code, r.json()['cliente'], r.json()['modalidad']) == (201, 'Molinera Andina S.A.', 'viaje')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM trp_tarifa WHERE empresa_id = %s', (e['id'],)) == [(2,)]


def test_repetida_409_cliente_inexistente_422_cuerpo_invalido_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    tr.activar(url_admin_bd, e)
    assert cliente.post(URL, json=TARIFA, headers=cabecera(t)).status_code == 201
    r = cliente.post(URL, json={**TARIFA, 'origen': 'LIMA', 'precio': '240.00'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'ya hay una tarifa LIMA - Arequipa desde el 2026-01-01 para ese cliente o general'})
    r = cliente.post(URL, json={**TARIFA, 'cliente_documento': '20999999991'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el cliente 20999999991 no está registrado como tercero'})
    for cambio in ({'modalidad': 'km'}, {'precio': '0'}, {'precio': '1.234'}, {'origen': 'L'}, {'desde': '2026-02-30'}, {'cliente_documento': '123'}, {'x': 1}):
        r = cliente.post(URL, json={**TARIFA, **cambio}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cambio
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM trp_tarifa WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(URL, json=TARIFA, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Transporte'})
    tr.activar(url_admin_bd, e)
    assert cliente.post(URL, json=TARIFA, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(URL, json=TARIFA).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM trp_tarifa WHERE empresa_id = %s', (e['id'],)) == [(0,)]
