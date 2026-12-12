from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/comercial/drawback/tasas'
TASA = {'desde': '2027-07-01', 'tasa': '2.50', 'norma': 'D.S. 999-2027-EF'}


def test_registra_una_tasa_que_rige_desde_su_fecha(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    r = cliente.post(URL, json=TASA, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (201, [{'desde': '2026-01-01', 'tasa': '3.00', 'norma': 'D.S. 104-95-EF y modificatorias'}, TASA])
    assert ejecutar(url_admin_bd, 'SELECT desde::text, tasa::text FROM com_drawback_tasa WHERE empresa_id = %s ORDER BY desde', (e['id'],)) == [
        ('2026-01-01', '3.00'), ('2027-07-01', '2.50')]


def test_no_repite_vigencia_ni_cambia_la_de_una_solicitud_numerada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    r = cliente.post(URL, json={**TASA, 'desde': '2026-01-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'ya hay una tasa desde el 2026-01-01'})
    r = cliente.post(URL, json={**TASA, 'desde': '2026-11-15'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la solicitud 118-2026-13-000123 ya se numeró con la tasa anterior en esa vigencia: '
                                                                              'la nueva tasa va desde una fecha posterior'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_drawback_tasa WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_cuerpo_invalido_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for cambio in ({'tasa': '-1'}, {'tasa': '101'}, {'tasa': '3.123'}, {'desde': '2027-02-30'}, {'norma': 'DS'}, {'x': 1}):
        r = cliente.post(URL, json={**TASA, **cambio}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cambio
    assert cliente.post(URL, json=TASA, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(URL, json=TASA).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_drawback_tasa WHERE empresa_id = %s', (e['id'],)) == [(1,)]
