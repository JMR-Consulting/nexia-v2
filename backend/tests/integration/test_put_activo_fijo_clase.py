import uuid

from tests.integration.utils import activo_fijo as af
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/clases'
VEH = {'nombre': 'Unidades de transporte', 'cuenta_activo': '334101', 'cuenta_acumulada': '395141', 'cuenta_gasto': '683141', 'metodo': 'linea_recta',
       'vida_util_meses': 60, 'tasa_tributaria': '20.00'}


def _id(cliente, t, codigo):
    return next(c['id'] for c in cliente.get(URL, headers=cabecera(t)).json() if c['codigo'] == codigo)


def test_cambia_los_valores_por_defecto_y_los_bienes_ya_registrados_conservan_los_suyos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = af.activo(cliente, t)
    i = _id(cliente, t, 'VEH')
    r = cliente.put(f'{URL}/{i}', json={**VEH, 'nombre': 'Flota de carga', 'metodo': 'unidades', 'unidad': 'km', 'vida_util_meses': 96}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'id': i, 'codigo': 'VEH', 'nombre': 'Flota de carga', 'cuenta_activo': '334101', 'deprecia': True,
                                               'cuenta_acumulada': '395141', 'cuenta_gasto': '683141', 'metodo': 'unidades', 'vida_util_meses': 96,
                                               'unidad': 'km', 'tasa_tributaria': '20.00', 'activa': True})
    assert ejecutar(url_admin_bd, 'SELECT metodo, vida_util_meses FROM af_activo WHERE id = %s', (a['id'],)) == [('linea_recta', 60)]


def test_con_bienes_no_cambia_si_se_deprecia_409_inexistente_404_datos_422_permiso_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    af.activo(cliente, t)
    i = _id(cliente, t, 'VEH')
    r = cliente.put(f'{URL}/{i}', json={'nombre': 'Unidades', 'cuenta_activo': '334101', 'deprecia': False}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la clase VEH ya tiene bienes: no cambia si se deprecia o no'})
    r = cliente.put(f'{URL}/{uuid.uuid4()}', json=VEH, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'clase de activo inexistente'})
    for cuerpo in ({**VEH, 'codigo': 'VEH2'}, {**VEH, 'vida_util_meses': 0}, {**VEH, 'activa': 'quizá'}):
        assert cliente.put(f'{URL}/{i}', json=cuerpo, headers=cabecera(t)).status_code == 422, cuerpo
    r = cliente.put(f'{URL}/{i}', json=VEH, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    assert r.status_code == 403
    assert cliente.put(f'{URL}/{i}', json=VEH).status_code == 401
    assert ejecutar(url_admin_bd, "SELECT nombre, deprecia FROM af_clase WHERE id = %s", (i,)) == [('Unidades de transporte', True)]
