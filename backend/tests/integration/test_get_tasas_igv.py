"""GET /api/tasas-igv: composición de la tasa del IGV (Ley 32387) y tasa especial de la MYPE de restaurantes y hoteles (Ley 31556, Ley 32219) (D-271)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/tasas-igv'


def test_composicion_por_anio_y_la_que_aplica_la_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get(URL, params={'fecha': '2027-03-15'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'fecha': '2027-03-15', 'empresa_usa_especial': False, 'aplica': 'general',
        'general': {'total': '18.00', 'igv': '15.00', 'ipm': '3.00', 'base_legal': 'TUO de la Ley del IGV (D.S. 055-99-EF), art. 17; Ley 29666'},
        'especial': {'total': '15.00', 'igv': '12.00', 'ipm': '3.00', 'base_legal': 'Ley 31556, art. 3; Ley 32219 (IGV 12 %); Ley 32387 (IPM 3 %)'}})
    assert [(x['general']['igv'], x['general']['ipm'], x['especial'] and x['especial']['total']) for x in
            (cliente.get(URL, params={'fecha': f}, headers=cabecera(t)).json() for f in ('2025-06-30', '2026-12-31', '2028-01-01', '2030-01-01'))] == [
        ('16.00', '2.00', '10.00'), ('15.50', '2.50', '10.50'), ('14.50', '3.50', None), ('14.00', '4.00', None)]
    ejecutar(url_admin_bd, """INSERT INTO empresa_perfil (empresa_id, domicilio, representante, representante_documento, representante_cargo, igv_tasa_especial)
                              VALUES (%s, 'Av. Grau 100, Barranco', 'Ana Díaz', '40111222', 'Gerente General', true) RETURNING empresa_id""", (e['id'],))
    x = cliente.get(URL, params={'fecha': '2027-03-15'}, headers=cabecera(t)).json()
    assert (x['empresa_usa_especial'], x['aplica']) == (True, 'especial')
    x = cliente.get(URL, params={'fecha': '2028-03-15'}, headers=cabecera(t)).json()
    assert (x['empresa_usa_especial'], x['aplica'], x['especial']) == (True, 'general', None)


def test_fecha_sin_tasas_fecha_invalida_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.get(URL, params={'fecha': '2010-01-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'no hay tasas del IGV registradas para el 2010-01-01'})
    assert cliente.get(URL, params={'fecha': '2027-02-30'}, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, params={'fecha': "2027-01-01' OR 1=1"}, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, params={'fecha': '2027-01-01'}).status_code == 401
    assert cliente.get(URL, headers=cabecera('x.y.z')).status_code == 401


def test_sin_fecha_usa_el_dia_de_lima(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    hoy = ejecutar(url_admin_bd, "SELECT ((now() AT TIME ZONE 'America/Lima')::date)::text")[0][0]
    r = cliente.get(URL, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['fecha'], r.json()['general']['total']) == (200, hoy, '18.00')
