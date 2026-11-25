import uuid

from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_las_plantillas_iniciales_de_la_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/contabilidad/plantillas', headers=cabecera(token(cliente, e['admin'])))
    cuerpo = r.json()
    assert r.status_code == 200
    assert cuerpo == [{'id': cuerpo[0]['id'], 'tipo_evento': 'contabilidad.reexpresion', 'version': 1, 'vigente_desde': '2000-01-01', 'publicada': True,
                       'datos': [], 'n_lineas': 4},
                      {'id': cuerpo[1]['id'], 'tipo_evento': 'contabilidad.servicio_por_pagar', 'version': 1, 'vigente_desde': '2000-01-01', 'publicada': True,
                       'datos': ['base', 'igv', 'total'], 'n_lineas': 3}]
    assert all(uuid.UUID(x['id']) for x in cuerpo)


def test_cada_empresa_ve_solo_sus_plantillas(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    ta, tb = token(cliente, a['admin']), token(cliente, b['admin'])
    ids_a = {x['id'] for x in cliente.get('/api/contabilidad/plantillas', headers=cabecera(ta)).json()}
    ids_b = {x['id'] for x in cliente.get('/api/contabilidad/plantillas', headers=cabecera(tb)).json()}
    assert len(ids_a) == 2 and len(ids_b) == 2 and not ids_a & ids_b


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/contabilidad/plantillas')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
