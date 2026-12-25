from tests.integration.utils import activo_fijo as af
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/activo-fijo/ple/{}/validacion'


def test_el_registro_7_1_pasa_las_reglas_del_anexo_2(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    af.activo(cliente, t, adquisicion='2025-01-10', corte='2026-01', acumulada_inicial='65000.00', tributaria_inicial='78000.00')
    af.activo(cliente, t, codigo='MUE-001', descripcion='Escritorios', clase='MUE', placa=None, centro_costo='ADM', costo='12000.00', residual='0',
              adquisicion='2026-02-10')
    af.depreciar(cliente, t, '2026-02')
    r = cliente.get(URL.format('2026'), headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'libro': '070100', 'nombre_libro': 'Registro de Activos Fijos', 'periodo': '2026',
                                               'archivo': f'LE{e["ruc"]}20260000070100001111.TXT', 'registros': 2, 'observaciones': []})


def test_no_valida_bienes_de_otra_empresa(cliente, url_admin_bd):
    a, b = empresa(url_admin_bd), empresa(url_admin_bd)
    af.activo(cliente, token(cliente, a['admin']))
    r = cliente.get(URL.format('2026'), headers=cabecera(token(cliente, b['admin'])))
    assert (r.status_code, r.json()['registros'], r.json()['observaciones']) == (200, 0, [])


def test_sin_token_401_y_sin_modulo_403(cliente, url_admin_bd):
    assert cliente.get(URL.format('2026')).status_code == 401
    c = empresa(url_admin_bd, edicion='confeccion')
    assert cliente.get(URL.format('2026'), headers=cabecera(token(cliente, c['admin']))).status_code == 403
