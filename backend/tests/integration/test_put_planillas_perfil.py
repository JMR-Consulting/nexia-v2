from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CUERPO = {'sectores': ['textil', 'agrario'], 'remype': 'pequena', 'remype_desde': '2026-03-01', 'domicilio': 'Av. Los Próceres 123, Lima',
          'representante': 'Carla Ruiz Vega', 'representante_documento': '40111222', 'representante_cargo': 'Gerente General', 'dias_alerta': 45,
          'correos_avisos': ['RRHH@empresa.pe']}


def test_registra_y_corrige_el_perfil_con_los_regimenes_que_ofrece(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put('/api/planillas/perfil', headers=cabecera(t), json=CUERPO)
    x = r.json()
    assert (r.status_code, x) == (200, {'perfil': {'sectores': ['textil', 'agrario'], 'remype': 'pequena', 'remype_desde': '2026-03-01', 'domicilio': 'Av. Los Próceres 123, Lima',
        'representante': 'Carla Ruiz Vega', 'representante_documento': '40111222', 'representante_cargo': 'Gerente General', 'dias_alerta': 45, 'agraria_grande': False,
        'correos_avisos': ['rrhh@empresa.pe'], 'actualizado_en': x['perfil']['actualizado_en']}, 'regimenes': ['general', 'pequena', 'agrario'], 'pendientes': []})
    r = cliente.put('/api/planillas/perfil', headers=cabecera(t), json={**CUERPO, 'sectores': ['comercio'], 'remype': None, 'remype_desde': None})
    assert (r.json()['regimenes'], r.json()['pendientes']) == (['general'], [])
    assert ejecutar(url_admin_bd, 'SELECT sectores, remype FROM pla_perfil WHERE empresa_id = %s', (e['id'],)) == [(['comercio'], None)]


def test_remype_sin_fecha_o_sector_repetido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put('/api/planillas/perfil', headers=cabecera(t), json={**CUERPO, 'remype_desde': None})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, la condición REMYPE va con su fecha de acreditación'}])
    r = cliente.put('/api/planillas/perfil', headers=cabecera(t), json={**CUERPO, 'sectores': ['textil', 'textil']})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, cada sector va una sola vez'}])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_perfil WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put('/api/planillas/perfil', headers=cabecera(token(cliente, e['admin'])), json={**CUERPO, 'sectores': ['banca'], 'remype': 'mediana',
                    'representante_documento': '12', 'dias_alerta': 0, 'correos_avisos': ['rrhh'], 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['sectores.0', 'remype', 'representante_documento', 'dias_alerta', 'correos_avisos.0', 'x']


def test_sin_permiso_responde_403_y_sin_modulo_tambien(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.put('/api/planillas/perfil', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=CUERPO)
    assert r.status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.put('/api/planillas/perfil', headers=cabecera(token(cliente, sin['admin'])), json=CUERPO)
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Planillas'})


def test_sin_token_responde_401(cliente):
    r = cliente.put('/api/planillas/perfil', json=CUERPO)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
