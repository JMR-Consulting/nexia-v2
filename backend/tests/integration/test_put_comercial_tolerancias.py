from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/comercial/tolerancias'


def test_reemplaza_las_tolerancias_por_cliente_sin_tocar_otra_empresa(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    c = comercial.cliente(url_admin_bd, otra)
    ejecutar(url_admin_bd, 'INSERT INTO com_tolerancia_cliente (empresa_id, cliente_id, porcentaje) VALUES (%s,%s,3) RETURNING 1', (otra['id'], c))
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e, ruc='20601234567', nombre='Andes Apparel Inc.')
    t = token(cliente, e['admin'])
    r = cliente.put(URL, json={'clientes': [{'ruc': '20100047218', 'porcentaje': '3'}, {'ruc': '20601234567', 'porcentaje': '5'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'ruc': '20601234567', 'cliente': 'Andes Apparel Inc.', 'porcentaje': '5.00'},
                                               {'ruc': '20100047218', 'cliente': 'Importadora del Norte S.A.C.', 'porcentaje': '3.00'}])
    r = cliente.put(URL, json={'clientes': [{'ruc': '20601234567', 'porcentaje': '3'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'ruc': '20601234567', 'cliente': 'Andes Apparel Inc.', 'porcentaje': '3.00'}])
    assert ejecutar(url_admin_bd, 'SELECT porcentaje::text FROM com_tolerancia_cliente WHERE empresa_id = %s', (otra['id'],)) == [('3.00',)]


def test_mas_de_5_por_ciento_repetidos_o_cliente_inexistente_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for clientes in ([{'ruc': '20100047218', 'porcentaje': '5.01'}], [{'ruc': '20100047218', 'porcentaje': '0'}], [{'ruc': '201', 'porcentaje': '3'}],
                     [{'ruc': '20100047218', 'porcentaje': '3'}, {'ruc': '20100047218', 'porcentaje': '4'}], [{'ruc': '20100047218', 'porcentaje': '3', 'x': 1}]):
        r = cliente.put(URL, json={'clientes': clientes}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), clientes
    r = cliente.put(URL, json={'clientes': [{'ruc': '20999999991', 'porcentaje': '3'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el cliente con RUC 20999999991 no está registrado en Terceros'})
    assert cliente.put(URL, json={'clientes': []}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.put(URL, json={'clientes': []}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_tolerancia_cliente WHERE empresa_id = %s', (e['id'],)) == [(0,)]
