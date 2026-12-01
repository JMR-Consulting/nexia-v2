from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/textil/defectos'
TABLA = [{'codigo': 'hue', 'nombre': 'Hueco'}, {'codigo': 'MAN', 'nombre': 'Mancha de aceite'}, {'codigo': 'BAR', 'nombre': 'Barrado'}]


def test_reemplaza_la_tabla_sin_tocar_otra_empresa(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    textil.defectos(url_admin_bd, otra)
    e = empresa(url_admin_bd)
    textil.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put(URL, json={'defectos': TABLA}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'BAR', 'nombre': 'Barrado'}, {'codigo': 'HUE', 'nombre': 'Hueco'}, {'codigo': 'MAN', 'nombre': 'Mancha de aceite'}])
    r = cliente.put(URL, json={'defectos': [{'codigo': 'HUE', 'nombre': 'Hueco o agujero'}, {'codigo': 'AGU', 'nombre': 'Aguja rota'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'AGU', 'nombre': 'Aguja rota'}, {'codigo': 'HUE', 'nombre': 'Hueco o agujero'}])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_defecto WHERE empresa_id = %s', (otra['id'],)) == [(3,)]


def test_no_quita_un_defecto_ya_anotado_en_un_rollo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t = textil.enviada(cliente, url_admin_bd, e)
    textil.defectos(url_admin_bd, e)
    x = textil.recepcion(cliente, t, p, [{'numero': 'R-1', 'kilos': '195'}])
    r = cliente.put(f"/api/textil/rollos/{x['rollos'][0]['id']}/auditoria", json={'dictamen': 'observado', 'defectos': [{'codigo': 'MAN', 'cantidad': 2}]},
                    headers=cabecera(t))
    assert r.status_code == 200
    r = cliente.put(URL, json={'defectos': [{'codigo': 'HUE', 'nombre': 'Hueco'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EN_USO', 'mensaje': 'no se puede quitar MAN: ya está anotado en rollos auditados'})
    r = cliente.put(URL, json={'defectos': [{'codigo': 'MAN', 'nombre': 'Mancha'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'MAN', 'nombre': 'Mancha'}])


def test_repetidos_o_formatos_422_sin_permiso_de_auditor_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    textil.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for tabla in ([TABLA[0], {'codigo': 'HUE', 'nombre': 'Otro'}], [{'codigo': 'H U', 'nombre': 'Hueco'}], [{'codigo': 'HUECOSGRANDES', 'nombre': 'Hueco'}],
                  [{'codigo': 'HUE', 'nombre': 'H'}], [{'codigo': 'HUE', 'nombre': '<script>alert(1)</script>' * 3}], [{'codigo': 'HUE'}]):
        r = cliente.put(URL, json={'defectos': tabla}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), tabla
    r = cliente.put(URL, json={'defectos': TABLA}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'jefe_taller'))))
    assert r.status_code == 403
    assert cliente.put(URL, json={'defectos': TABLA}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_defecto WHERE empresa_id = %s', (e['id'],)) == [(0,)]
