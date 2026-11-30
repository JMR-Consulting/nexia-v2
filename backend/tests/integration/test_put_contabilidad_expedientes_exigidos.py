from tests.integration.utils import expedientes as x
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/expedientes/exigidos'


def test_reemplaza_lo_exigido_y_cambia_lo_que_falta_sin_tocar_otra_empresa(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    reglas = [{'lado': 'compra', 'tipo': '01', 'clase': 'contrato'}, {'lado': 'compra', 'tipo': '01', 'clase': 'guia_transportista'}]
    r = cliente.put(URL, json={'reglas': reglas}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'lado': 'compra', 'tipo': '01', 'clase': 'guia_transportista'}, {'lado': 'compra', 'tipo': '01', 'clase': 'contrato'}])
    assert cliente.get(f"/api/contabilidad/expedientes/{c['id']}", headers=cabecera(t)).json()['faltantes'] == ['guia_transportista', 'contrato']
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_sustento_exigido WHERE empresa_id = %s', (otra['id'],)) == [(6,)]
    r = cliente.put(URL, json={'reglas': []}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [])


def test_regla_repetida_o_invalida_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    regla = {'lado': 'compra', 'tipo': '01', 'clase': 'contrato'}
    for cuerpo in ({'reglas': [regla, regla]}, {'reglas': [{**regla, 'tipo': '04'}]}, {'reglas': [{**regla, 'clase': 'factura'}]}, {}, {'reglas': [], 'x': 1}):
        r = cliente.put(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.put(URL, json={'reglas': []}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.put(URL, json={'reglas': []}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_sustento_exigido WHERE empresa_id = %s', (e['id'],)) == [(6,)]
