from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/expedientes/rubros-sin-guia'


def test_reemplaza_los_rubros_sin_guia_sin_tocar_otra_empresa(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    maestros(url_admin_bd, otra)
    ejecutar(url_admin_bd, "INSERT INTO ctb_rubro_sin_guia (empresa_id, rubro_id) SELECT empresa_id, id FROM rubro WHERE empresa_id = %s AND codigo = 'SRV' RETURNING 1", (otra['id'],))
    e = empresa(url_admin_bd)
    maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put(URL, json={'rubros': ['srv', 'ASE']}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'ASE', 'nombre': 'Asesoría'}, {'codigo': 'SRV', 'nombre': 'Servicios'}])
    r = cliente.put(URL, json={'rubros': []}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_rubro_sin_guia WHERE empresa_id = %s', (otra['id'],)) == [(1,)]


def test_rubro_inexistente_o_repetido_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put(URL, json={'rubros': ['SRV', 'XYZ']}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'rubro inexistente: XYZ'})
    for cuerpo in ({'rubros': ['SRV', 'srv']}, {'rubros': ['']}, {'rubros': ['X' * 21]}, {'rubros': 'SRV'}, {'rubros': [], 'x': 1}):
        r = cliente.put(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert cliente.put(URL, json={'rubros': ['SRV']}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.put(URL, json={'rubros': ['SRV']}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_rubro_sin_guia WHERE empresa_id = %s', (e['id'],)) == [(0,)]
