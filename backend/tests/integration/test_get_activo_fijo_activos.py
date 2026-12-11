from tests.integration.utils import activo_fijo as af
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/activos'


def test_lista_por_codigo_y_filtra_por_clase_y_estado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    v = af.activo(cliente, t)
    m = af.activo(cliente, t, codigo='MAQ-001', descripcion='Remalladora Juki', clase='MAQ', marca='Juki', modelo='MO-6714', placa=None, costo='12000.00',
                  residual='0', comprobante=None)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get(URL, headers=cabecera(c))
    assert (r.status_code, [(x['id'], x['codigo'], x['clase'], x['costo'], x['estado']) for x in r.json()]) == (200, [
        (m['id'], 'MAQ-001', 'MAQ', '12000.00', 'activo'), (v['id'], 'VEH-001', 'VEH', '360000.00', 'activo')])
    assert set(r.json()[0]) == {'id', 'codigo', 'descripcion', 'clase', 'clase_nombre', 'marca', 'modelo', 'serie', 'placa', 'ubicacion', 'centro_costo',
                                'comprobante', 'adquisicion', 'inicio', 'costo', 'residual', 'metodo', 'vida_util_meses', 'unidad', 'unidades_vida',
                                'tasa_tributaria', 'leasing', 'corte', 'acumulada_inicial', 'tributaria_inicial', 'unidades_iniciales', 'estado', 'retiro'}
    assert [x['codigo'] for x in cliente.get(URL, params={'clase': 'VEH'}, headers=cabecera(c)).json()] == ['VEH-001']
    assert cliente.get(URL, params={'estado': 'baja'}, headers=cabecera(c)).json() == []


def test_otra_empresa_no_los_ve_clase_inexistente_404_filtro_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    af.activo(cliente, token(cliente, e['admin']))
    t = token(cliente, empresa(url_admin_bd)['admin'])
    assert cliente.get(URL, headers=cabecera(t)).json() == []
    r = cliente.get(URL, params={'clase': 'XYZ'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'clase de activo inexistente'})
    for params in ({'clase': "VEH' OR 1=1--"}, {'estado': 'perdido'}):
        assert cliente.get(URL, params=params, headers=cabecera(t)).status_code == 422, params
    assert cliente.get(URL).status_code == 401
