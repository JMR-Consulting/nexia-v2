import uuid

from tests.integration.utils import transporte as tr
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/transporte/unidades'


def test_registra_la_unidad_con_su_centro_cif(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    tr.activar(url_admin_bd, e)
    tr.centro(cliente, t)
    r = cliente.post(URL, json=tr.UNIDAD, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'placa': 'ABC-123', 'tipo': 'tracto', 'descripcion': 'Tracto Volvo FH 460', 'capacidad_t': '30.00',
                                        'centro_costo': 'U01', 'odometro': '120000.0', 'activa': True})
    uuid.UUID(x['id'])
    assert ejecutar(url_admin_bd, """SELECT u.placa, c.codigo, u.odometro::text FROM trp_unidad u JOIN centro_costo c ON c.id = u.centro_costo_id
                                     WHERE u.empresa_id = %s""", (e['id'],)) == [('ABC-123', 'U01', '120000.0')]


def test_el_centro_debe_ser_cif_existir_y_ser_solo_suyo_y_la_placa_unica(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    tr.flota(url_admin_bd, cliente, e, t)
    r = cliente.post(URL, json={**tr.UNIDAD, 'placa': 'XYZ-999', 'centro_costo': 'PRO'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el centro de costo PRO no es de costos indirectos (CIF): márquelo como CIF para que '
                                                                             'su depreciación, seguros y mantenimiento lleguen al costo por kilómetro'})
    r = cliente.post(URL, json={**tr.UNIDAD, 'placa': 'XYZ-999', 'centro_costo': 'ZZZ'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el centro de costo ZZZ no existe'})
    r = cliente.post(URL, json={**tr.UNIDAD, 'placa': 'XYZ-999'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'el centro de costo U01 ya es de la unidad ABC-123: cada unidad lleva su propio centro'})
    r = cliente.post(URL, json=tr.UNIDAD, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'ya existe la unidad de placa ABC-123'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM trp_unidad WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_cuerpo_invalido_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    tr.activar(url_admin_bd, e)
    tr.centro(cliente, t)
    for cambio in ({'placa': 'abc 123'}, {'tipo': 'bus'}, {'descripcion': 'X'}, {'capacidad_t': '0'}, {'odometro': '-1'}, {'odometro': '10.25'},
                   {'centro_costo': 'u-01'}, {'x': 1}, {'descripcion': '<script>alert(1)</script>' * 10}):
        r = cliente.post(URL, json={**tr.UNIDAD, **cambio}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cambio
    r = cliente.post(URL, json={k: v for k, v in tr.UNIDAD.items() if k != 'placa'}, headers=cabecera(t))
    assert r.status_code == 422
    r = cliente.post(URL, json={**tr.UNIDAD, 'placa': "A'; DROP TABLE trp_unidad;--"}, headers=cabecera(t))
    assert r.status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM trp_unidad WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_contador_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, json=tr.UNIDAD, headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Transporte'})
    tr.activar(url_admin_bd, e)
    tr.centro(cliente, t)
    r = cliente.post(URL, json=tr.UNIDAD, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    assert r.status_code == 403
    assert cliente.post(URL, json=tr.UNIDAD).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM trp_unidad WHERE empresa_id = %s', (e['id'],)) == [(0,)]
