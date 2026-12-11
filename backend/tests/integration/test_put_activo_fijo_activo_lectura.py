import uuid

from tests.integration.utils import activo_fijo as af
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/activos'
TRACTO = {'codigo': 'TRA', 'nombre': 'Tractos por kilómetro', 'cuenta_activo': '334101', 'cuenta_acumulada': '395141', 'cuenta_gasto': '683141',
          'metodo': 'unidades', 'vida_util_meses': 96, 'unidad': 'km', 'tasa_tributaria': '20.00'}


def test_registra_y_corrige_los_km_del_mes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.post('/api/activo-fijo/clases', json=TRACTO, headers=cabecera(t))
    a = af.activo(cliente, t, clase='TRA', unidades_vida='900000')
    url = f"{URL}/{a['id']}/lecturas"
    r = cliente.put(f'{url}/2026-01', json={'unidades': '8500.50'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    assert (r.status_code, r.json()['lecturas'], r.json()['unidad']) == (200, [{'periodo': '2026-01', 'unidades': '8500.50'}], 'km')
    cliente.put(f'{url}/2026-01', json={'unidades': '9000'}, headers=cabecera(t))
    r = cliente.put(f'{url}/2026-02', json={'unidades': '0'}, headers=cabecera(t))
    assert r.json()['lecturas'] == [{'periodo': '2026-01', 'unidades': '9000.00'}, {'periodo': '2026-02', 'unidades': '0.00'}]
    assert ejecutar(url_admin_bd, 'SELECT periodo, unidades::text FROM af_lectura WHERE activo_id = %s ORDER BY periodo', (a['id'],)) == [
        ('2026-01', '9000.00'), ('2026-02', '0.00')]


def test_periodo_ya_depreciado_409_bien_sin_unidades_422_inexistente_404_datos_422_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.post('/api/activo-fijo/clases', json=TRACTO, headers=cabecera(t))
    a = af.activo(cliente, t, clase='TRA', unidades_vida='900000')
    m = af.activo(cliente, t, codigo='MAQ-001', descripcion='Remalladora', clase='MAQ', placa=None, costo='12000', residual='0')
    cliente.put(f"{URL}/{a['id']}/lecturas/2026-01", json={'unidades': '9000'}, headers=cabecera(t))
    af.depreciar(cliente, t, '2026-01')
    r = cliente.put(f"{URL}/{a['id']}/lecturas/2026-01", json={'unidades': '9500'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el periodo 2026-01 ya está depreciado: anule su depreciación para corregir la lectura'})
    r = cliente.put(f"{URL}/{m['id']}/lecturas/2026-02", json={'unidades': '100'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el activo MAQ-001 no se deprecia por unidades de producción'})
    r = cliente.put(f'{URL}/{uuid.uuid4()}/lecturas/2026-02', json={'unidades': '100'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'activo inexistente'})
    url = f"{URL}/{a['id']}/lecturas"
    for ruta, cuerpo in ((f'{url}/2026-02', {'unidades': '-1'}), (f'{url}/2026-02', {'unidades': '1', 'x': 1}), (f'{url}/2026-13', {'unidades': '1'}),
                         (f'{url}/202602', {'unidades': '1'})):
        assert cliente.put(ruta, json=cuerpo, headers=cabecera(t)).status_code == 422, (ruta, cuerpo)
    r = cliente.put(f'{url}/2026-02', json={'unidades': '100'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.put(f'{url}/2026-02', json={'unidades': '100'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT periodo, unidades::text FROM af_lectura WHERE activo_id = %s', (a['id'],)) == [('2026-01', '9000.00')]
