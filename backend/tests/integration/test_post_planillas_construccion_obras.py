from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

OBRA = {'codigo': 'OB-02', 'nombre': 'Condominio Las Lomas', 'ubicacion': 'Av. La Molina 500', 'valor': '1200000.00', 'renocc': 'R-2026-00451',
        'centro_costo': 'ADM', 'inicio': '2026-11-01'}


def test_registra_la_obra_de_mas_de_50_uit(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.perfil(url_admin_bd, e, sectores=('construccion',))
    r = cliente.post('/api/planillas/construccion/obras', headers=cabecera(token(cliente, e['admin'])), json=OBRA)
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'codigo': 'OB-02', 'nombre': 'Condominio Las Lomas', 'ubicacion': 'Av. La Molina 500', 'valor': '1200000.00',
                                        'renocc': 'R-2026-00451', 'centro_costo': 'ADM', 'inicio': '2026-11-01', 'fin': None, 'obreros': 0})
    assert ejecutar(url_admin_bd, 'SELECT codigo, valor::text FROM pla_obra WHERE empresa_id = %s', (e['id'],)) == [('OB-02', '1200000.00')]


def test_obra_de_hasta_50_uit_o_sin_el_sector_no_se_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/construccion/obras', headers=cabecera(t), json=OBRA)
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_SECTOR', 'mensaje': 'el régimen de construcción civil requiere el sector construcción en el perfil laboral'})
    planillas.perfil(url_admin_bd, e, sectores=('construccion',))
    r = cliente.post('/api/planillas/construccion/obras', headers=cabecera(t), json={**OBRA, 'valor': '275000.00'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la obra no supera 50 UIT (S/ 275,000.00): el régimen de construcción civil no aplica'})
    cliente.post('/api/planillas/construccion/obras', headers=cabecera(t), json=OBRA)
    r = cliente.post('/api/planillas/construccion/obras', headers=cabecera(t), json=OBRA)
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe la obra OB-02'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_obra WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_sin_permiso_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.post('/api/planillas/construccion/obras', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=OBRA)
    assert r.status_code == 403


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/construccion/obras', headers=cabecera(token(cliente, e['admin'])), json={**OBRA, 'codigo': 'ob 2', 'valor': '0', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['codigo', 'valor', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/planillas/construccion/obras', json=OBRA)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
