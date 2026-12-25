from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/contabilidad/eeff/rubros-flujo'


def test_sin_asignacion_propia_rige_la_del_pcge(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(URL, headers=cabecera(token(cliente, e['admin'])))
    b = r.json()
    assert (r.status_code, b['propia'], len(b['rubros'])) == (200, False, 48)
    assert b['rubros'][0] == {'prefijo': '12', 'cobro': '3D0101', 'pago': '3D0101', 'nombre_cobro': 'Venta de Bienes y Prestación de Servicios',
                              'nombre_pago': 'Venta de Bienes y Prestación de Servicios'}


def test_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
