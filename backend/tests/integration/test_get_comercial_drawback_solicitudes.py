from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/comercial/drawback/solicitudes'


def test_lista_y_filtra_por_estado_y_anio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    resumen = {k: v for k, v in s.items() if k != 'lineas'}
    r = cliente.get(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [resumen])
    assert cliente.get(URL, params={'estado': 'numerada', 'anio': 2026}, headers=cabecera(t)).json() == [resumen]
    assert cliente.get(URL, params={'estado': 'aprobada'}, headers=cabecera(t)).json() == []
    assert cliente.get(URL, params={'anio': 2027}, headers=cabecera(t)).json() == []


def test_filtro_invalido_422_otra_empresa_no_ve_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    for q in ({'estado': 'cobrada'}, {'anio': 1999}, {'anio': 'x'}):
        r = cliente.get(URL, params=q, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), q
    comercial.activar(url_admin_bd, f)
    assert cliente.get(URL, headers=cabecera(token(cliente, f['admin']))).json() == []
    assert cliente.get(URL).status_code == 401
