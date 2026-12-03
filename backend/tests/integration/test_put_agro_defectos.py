from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/agro/defectos'


def test_guarda_y_reemplaza_la_tabla_de_defectos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put(URL, json={'defectos': [{'codigo': 'hongo', 'nombre': 'Hongo'}, {'codigo': 'QUEMADO', 'nombre': 'Quemado de sol'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'HONGO', 'nombre': 'Hongo'}, {'codigo': 'QUEMADO', 'nombre': 'Quemado de sol'}])
    r = cliente.put(URL, json={'defectos': [{'codigo': 'HONGO', 'nombre': 'Hongo o moho'}, {'codigo': 'PARTIDO', 'nombre': 'Partido'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'HONGO', 'nombre': 'Hongo o moho'}, {'codigo': 'PARTIDO', 'nombre': 'Partido'}])
    assert ejecutar(url_admin_bd, 'SELECT codigo FROM agr_defecto WHERE empresa_id = %s ORDER BY codigo', (e['id'],)) == [('HONGO',), ('PARTIDO',)]


def test_no_quita_el_defecto_ya_usado_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    rec = agro.recepcion(cliente, t, m)
    cliente.put(f"/api/agro/recepciones/{rec['id']}/calidad", json={'fecha': '2026-12-02', 'muestra': '5', 'dictamen': 'rechazado', 'observacion': 'Hongo visible',
                'defectos': [{'codigo': 'HONGO', 'porcentaje': '12.5'}]}, headers=cabecera(t))
    r = cliente.put(URL, json={'defectos': [{'codigo': 'MANCHA', 'nombre': 'Mancha'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EN_USO', 'mensaje': 'no se puede quitar HONGO: ya se registró en la calidad de una recepción'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_defecto WHERE empresa_id = %s', (e['id'],)) == [(3,)]


def test_datos_invalidos_422_sin_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for cuerpo in ({'defectos': [{'codigo': 'A', 'nombre': 'Uno'}, {'codigo': 'a', 'nombre': 'Dos'}]}, {'defectos': [{'codigo': 'A-1', 'nombre': 'Uno'}]},
                   {'defectos': [{'codigo': 'A', 'nombre': 'U'}]}, {}, {'defectos': [], 'x': 1}):
        r = cliente.put(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.put(URL, json=agro.DEFECTOS, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.put(URL, json=agro.DEFECTOS).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_defecto WHERE empresa_id = %s', (e['id'],)) == [(0,)]
