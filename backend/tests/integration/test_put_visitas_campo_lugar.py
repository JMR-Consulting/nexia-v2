"""PUT /api/visitas-campo/lugares/{id}: corrige la ubicación, el radio o desactiva un lugar (D-270)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.visitas_campo import TALLER_A, TALLER_B, lugar

URL = '/api/visitas-campo/lugares/'


def test_cambia_ubicacion_radio_y_estado_sin_tocar_otro_lugar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a, b = lugar(cliente, t, TALLER_A), lugar(cliente, t, TALLER_B)
    r = cliente.put(URL + a, headers=cabecera(t), json={'nombre': 'Taller A (San Juan)', 'direccion': 'Jr. Los Pinos 123', 'latitud': -12.15,
                                                       'longitud': -76.97, 'radio_m': 300, 'activo': False})
    assert (r.status_code, r.json()) == (200, {'id': a, 'nombre': 'Taller A (San Juan)', 'tercero_id': None, 'tercero': None, 'direccion': 'Jr. Los Pinos 123',
                                              'latitud': -12.15, 'longitud': -76.97, 'radio_m': 300, 'activo': False})
    assert ejecutar(url_admin_bd, 'SELECT nombre, latitud::text, radio_m, activo FROM vsc_lugar WHERE empresa_id = %s ORDER BY nombre', (e['id'],)) == [
        ('Taller A (San Juan)', '-12.150000', 300, False), ('Taller B', '-11.990000', 100, True)]


def test_no_repite_nombre_no_existe_y_otra_empresa(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a, _ = lugar(cliente, t, TALLER_A), lugar(cliente, t, TALLER_B)
    ajeno = lugar(cliente, token(cliente, otra['admin']), TALLER_A)
    cuerpo = {**TALLER_B, 'activo': True}
    r = cliente.put(URL + a, headers=cabecera(t), json=cuerpo)
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el lugar Taller B'})
    r = cliente.put(URL + ajeno, headers=cabecera(t), json={**TALLER_A, 'activo': True})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'lugar inexistente'})
    assert cliente.put(URL + 'no-es-uuid', headers=cabecera(t), json={**TALLER_A, 'activo': True}).status_code == 422
    assert cliente.put(URL + a, headers=cabecera(t), json=TALLER_A).status_code == 422
    assert cliente.put(URL + a, json={**TALLER_A, 'activo': True}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM vsc_lugar WHERE id = %s', (ajeno,)) == [('Taller A',)]
