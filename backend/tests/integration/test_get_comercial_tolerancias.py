from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_lista_la_tolerancia_acordada_con_cada_cliente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    c = comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    assert cliente.get('/api/comercial/tolerancias', headers=cabecera(t)).json() == []
    ejecutar(url_admin_bd, 'INSERT INTO com_tolerancia_cliente (empresa_id, cliente_id, porcentaje) VALUES (%s,%s,3) RETURNING 1', (e['id'], c))
    r = cliente.get('/api/comercial/tolerancias', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'ruc': '20100047218', 'cliente': 'Importadora del Norte S.A.C.', 'porcentaje': '3.00'}])


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/comercial/tolerancias', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Comercial y exportación'})
    assert cliente.get('/api/comercial/tolerancias').status_code == 401
