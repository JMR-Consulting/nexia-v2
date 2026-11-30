from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/textil/tolerancias'
REGLAS = [{'etapa': 'tenido', 'clase': 'Oscuro', 'minima': '8', 'maxima': '15'}, {'etapa': 'tenido', 'clase': 'claro', 'minima': '6', 'maxima': '10'},
          {'etapa': 'lavado', 'minima': '1', 'maxima': '4'}, {'etapa': 'tejido', 'minima': '0', 'maxima': '1.5'}]


def test_reemplaza_la_tabla_por_etapa_y_clase_sin_tocar_otra_empresa(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    e = empresa(url_admin_bd)
    textil.activar(url_admin_bd, e)
    r = cliente.put(URL, json={'reglas': REGLAS}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, [{'etapa': 'tejido', 'clase': 'general', 'minima': '0.00', 'maxima': '1.50'},
                                               {'etapa': 'tenido', 'clase': 'claro', 'minima': '6.00', 'maxima': '10.00'},
                                               {'etapa': 'tenido', 'clase': 'oscuro', 'minima': '8.00', 'maxima': '15.00'},
                                               {'etapa': 'lavado', 'clase': 'general', 'minima': '1.00', 'maxima': '4.00'}])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_tolerancia WHERE empresa_id = %s', (otra['id'],)) == [(2,)]


def test_rango_invertido_repetidas_o_etapa_invalida_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    textil.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for reglas in ([{'etapa': 'tenido', 'minima': '15', 'maxima': '6'}], [REGLAS[0], REGLAS[0]], [{'etapa': 'tenido', 'clase': 'oscuro', 'minima': '1', 'maxima': '2'},
                   {'etapa': 'tenido', 'clase': 'OSCURO', 'minima': '1', 'maxima': '2'}], [{'etapa': 'planchado', 'minima': '0', 'maxima': '1'}],
                   [{'etapa': 'tejido', 'minima': '0', 'maxima': '60'}]):
        r = cliente.put(URL, json={'reglas': reglas}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), reglas
    r = cliente.put(URL, json={'reglas': REGLAS}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.put(URL, json={'reglas': REGLAS}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_tolerancia WHERE empresa_id = %s', (e['id'],)) == [(2,)]
