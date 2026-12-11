import uuid

from tests.integration.utils import activo_fijo as af
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/activos'
CAMION = {'codigo': 'VEH-001', 'descripcion': 'Camión Volvo FH 460', 'clase': 'VEH', 'marca': 'Volvo', 'modelo': 'FH 460', 'placa': 'ABC-123',
          'centro_costo': 'PRO', 'comprobante': 'F001-4512', 'adquisicion': '2026-01-15', 'costo': '360000.00', 'residual': '60000.00'}


def test_sin_depreciacion_corrige_todo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = af.activo(cliente, t)
    r = cliente.put(f"{URL}/{a['id']}", json={**CAMION, 'costo': '354000.00', 'vida_util_meses': 72, 'ubicacion': 'Sede Chillón', 'centro_costo': 'VEN'},
                    headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**a, 'costo': '354000.00', 'vida_util_meses': 72, 'ubicacion': 'Sede Chillón', 'centro_costo': 'VEN',
                                               'valor_neto': '354000.00'})
    assert ejecutar(url_admin_bd, 'SELECT costo::text, vida_util_meses, ubicacion FROM af_activo WHERE id = %s', (a['id'],)) == [('354000.00', 72, 'Sede Chillón')]


def test_con_depreciacion_solo_corrige_lo_descriptivo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = af.activo(cliente, t)
    af.depreciar(cliente, t, '2026-01')
    r = cliente.put(f"{URL}/{a['id']}", json={**CAMION, 'descripcion': 'Tracto Volvo FH 460 6x4', 'serie': 'YV2RT40A', 'centro_costo': 'VEN'}, headers=cabecera(t))
    assert (r.status_code, r.json()['descripcion'], r.json()['serie'], r.json()['centro_costo']) == (200, 'Tracto Volvo FH 460 6x4', 'YV2RT40A', 'VEN')
    for cambio, campo in (({'costo': '354000.00'}, 'costo'), ({'residual': '50000.00'}, 'residual'), ({'vida_util_meses': 72}, 'vida util meses'),
                          ({'clase': 'MAQ'}, 'clase'), ({'inicio': '2026-02-01'}, 'inicio'), ({'metodo': 'saldo_decreciente'}, 'metodo')):
        r = cliente.put(f"{URL}/{a['id']}", json={**CAMION, **cambio}, headers=cabecera(t))
        assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': f'el activo VEH-001 ya tiene depreciación registrada: no cambia {campo}'}), cambio
    assert ejecutar(url_admin_bd, 'SELECT costo::text, residual::text, vida_util_meses FROM af_activo WHERE id = %s', (a['id'],)) == [('360000.00', '60000.00', 60)]


def test_repetido_409_inexistente_404_datos_422_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = af.activo(cliente, t)
    af.activo(cliente, t, codigo='VEH-002', placa='DEF-456')
    r = cliente.put(f"{URL}/{a['id']}", json={**CAMION, 'placa': 'DEF-456'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe un activo con el placa DEF-456'})
    r = cliente.put(f'{URL}/{uuid.uuid4()}', json=CAMION, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'activo inexistente'})
    for cuerpo in ({**CAMION, 'residual': '400000'}, {**CAMION, 'extra': 1}, {**CAMION, 'clase': 'ZZZ'}):
        assert cliente.put(f"{URL}/{a['id']}", json=cuerpo, headers=cabecera(t)).status_code == 422, cuerpo
    r = cliente.put(f"{URL}/{a['id']}", json=CAMION, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    assert r.status_code == 403
    assert cliente.put(f"{URL}/{a['id']}", json=CAMION).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT placa FROM af_activo WHERE id = %s', (a['id'],)) == [('ABC-123',)]
