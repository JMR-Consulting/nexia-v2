from tests.integration.utils import transporte as tr
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/transporte/viajes'


def test_filtra_por_estado_mes_y_unidad(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    tr.centro(cliente, t, 'U02')
    w = tr.unidad(cliente, t, placa='DEF-456', centro_costo='U02', odometro='50000.0')
    v1 = tr.viaje(cliente, t, u['id'])
    tr.cerrar(cliente, t, v1['id'], '2026-03-04', '121020.0')
    v2 = tr.viaje(cliente, t, u['id'], salida='2026-04-02', odometro_salida='121020.0')
    v3 = tr.viaje(cliente, t, w['id'], salida='2026-03-28', odometro_salida='50000.0')
    ver = lambda **q: [x['registro'] for x in cliente.get(URL, params=q, headers=cabecera(t)).json()]
    assert ver() == ['VTR-1', 'VTR-3', 'VTR-2']
    assert ver(estado='cerrado') == ['VTR-1']
    assert ver(periodo='2026-03') == ['VTR-1', 'VTR-3']
    assert ver(unidad_id=w['id']) == ['VTR-3']
    assert ver(estado='en_ruta', periodo='2026-04') == ['VTR-2']
    r = cliente.get(URL, params={'estado': 'cerrado'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{**v1, 'estado': 'cerrado', 'llegada': '2026-03-04', 'odometro_llegada': '121020.0', 'km': '1020.0', 'costo_km': '0.0000',
                                                'costo_tkm': '0.0000'}])
    assert v2['id'] and v3['id']


def test_filtro_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    tr.flota(url_admin_bd, cliente, e, t)
    for q in ({'estado': 'perdido'}, {'periodo': '2026-13'}, {'unidad_id': 'x'}):
        r = cliente.get(URL, params=q, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), q
    assert cliente.get(URL).status_code == 401
