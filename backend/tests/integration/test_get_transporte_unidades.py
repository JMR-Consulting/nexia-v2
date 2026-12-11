from tests.integration.utils import transporte as tr
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/transporte/unidades'


def test_lista_las_unidades_por_placa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    tr.centro(cliente, t, 'U02')
    w = tr.unidad(cliente, t, placa='AAA-111', tipo='furgon', descripcion='Furgón Isuzu NQR', capacidad_t=None, centro_costo='U02', odometro='8000.5')
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [
        {'id': w['id'], 'placa': 'AAA-111', 'tipo': 'furgon', 'descripcion': 'Furgón Isuzu NQR', 'capacidad_t': None, 'centro_costo': 'U02', 'odometro': '8000.5', 'activa': True},
        {'id': u['id'], 'placa': 'ABC-123', 'tipo': 'tracto', 'descripcion': 'Tracto Volvo FH 460', 'capacidad_t': '30.00', 'centro_costo': 'U01', 'odometro': '120000.0', 'activa': True}])


def test_otra_empresa_no_ve_la_flota(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd), empresa(url_admin_bd)
    tr.flota(url_admin_bd, cliente, e, token(cliente, e['admin']))
    tr.activar(url_admin_bd, f)
    r = cliente.get(URL, headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_sin_modulo_403_sin_token_401_token_invalido_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(URL, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Transporte'})
    assert cliente.get(URL).status_code == 401
    assert cliente.get(URL, headers=cabecera('token.invalido')).status_code == 401
