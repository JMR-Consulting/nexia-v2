import uuid

from tests.integration.utils import transporte as tr
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CAMBIO = {'tipo': 'tracto', 'descripcion': 'Tracto Volvo FH 460 (motor reparado)', 'capacidad_t': '32.00', 'centro_costo': 'U02', 'activa': True}


def test_cambia_datos_y_centro_sin_tocar_placa_ni_odometro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    tr.centro(cliente, t, 'U02')
    r = cliente.put(f"/api/transporte/unidades/{u['id']}", json=CAMBIO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'id': u['id'], 'placa': 'ABC-123', 'tipo': 'tracto', 'descripcion': 'Tracto Volvo FH 460 (motor reparado)',
                                               'capacidad_t': '32.00', 'centro_costo': 'U02', 'odometro': '120000.0', 'activa': True})
    assert ejecutar(url_admin_bd, """SELECT c.codigo, u.capacidad_t::text FROM trp_unidad u JOIN centro_costo c ON c.id = u.centro_costo_id
                                     WHERE u.id = %s""", (u['id'],)) == [('U02', '32.00')]


def test_no_se_da_de_baja_con_viaje_en_ruta_ni_toma_el_centro_de_otra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    tr.centro(cliente, t, 'U02')
    w = tr.unidad(cliente, t, placa='DEF-456', centro_costo='U02', odometro='0.0')
    tr.viaje(cliente, t, u['id'])
    r = cliente.put(f"/api/transporte/unidades/{u['id']}", json={**CAMBIO, 'centro_costo': 'U01', 'activa': False}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la unidad ABC-123 tiene en ruta el viaje VTR-1: ciérrelo antes de darla de baja'})
    r = cliente.put(f"/api/transporte/unidades/{u['id']}", json=CAMBIO, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'el centro de costo U02 ya es de la unidad DEF-456: cada unidad lleva su propio centro'})
    r = cliente.put(f"/api/transporte/unidades/{w['id']}", json={**CAMBIO, 'activa': False}, headers=cabecera(t))
    assert (r.status_code, r.json()['activa']) == (200, False)
    assert ejecutar(url_admin_bd, 'SELECT placa, activa FROM trp_unidad WHERE empresa_id = %s ORDER BY placa', (e['id'],)) == [('ABC-123', True), ('DEF-456', False)]


def test_inexistente_404_cuerpo_invalido_422_otra_empresa_404(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    r = cliente.put(f'/api/transporte/unidades/{uuid.uuid4()}', json={**CAMBIO, 'centro_costo': 'U01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'unidad inexistente'})
    assert cliente.put('/api/transporte/unidades/no-es-uuid', json=CAMBIO, headers=cabecera(t)).status_code == 422
    for cambio in ({'placa': 'XYZ-999'}, {'odometro': '1.0'}, {'activa': 'quizas'}, {'tipo': None}):
        r = cliente.put(f"/api/transporte/unidades/{u['id']}", json={**CAMBIO, **cambio}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cambio
    tr.activar(url_admin_bd, f)
    r = cliente.put(f"/api/transporte/unidades/{u['id']}", json={**CAMBIO, 'centro_costo': 'PRO'}, headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'unidad inexistente'})


def test_contador_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    r = cliente.put(f"/api/transporte/unidades/{u['id']}", json={**CAMBIO, 'centro_costo': 'U01'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    assert r.status_code == 403
    assert cliente.put(f"/api/transporte/unidades/{u['id']}", json=CAMBIO).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT descripcion FROM trp_unidad WHERE id = %s', (u['id'],)) == [('Tracto Volvo FH 460',)]
