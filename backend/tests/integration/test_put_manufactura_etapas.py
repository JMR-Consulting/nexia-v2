from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/manufactura/etapas'


def test_reemplaza_y_reordena_las_etapas_sin_tocar_otra_empresa(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    manufactura.preparar(url_admin_bd, otra)
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put(URL, json={'etapas': [{'codigo': 'recepcion', 'nombre': 'Recepción'}, {'codigo': 'SELECCION', 'nombre': 'Selección'},
                                          {'codigo': 'ENVASADO', 'nombre': 'Envasado'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'RECEPCION', 'nombre': 'Recepción', 'orden': 1}, {'codigo': 'SELECCION', 'nombre': 'Selección', 'orden': 2},
                                               {'codigo': 'ENVASADO', 'nombre': 'Envasado', 'orden': 3}])
    r = cliente.put(URL, json={'etapas': [{'codigo': 'SELECCION', 'nombre': 'Selección y calibrado'}, {'codigo': 'RECEPCION', 'nombre': 'Recepción'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'SELECCION', 'nombre': 'Selección y calibrado', 'orden': 1}, {'codigo': 'RECEPCION', 'nombre': 'Recepción', 'orden': 2}])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_etapa WHERE empresa_id = %s', (otra['id'],)) == [(3,)]


def test_no_quita_la_etapa_usada_en_una_op(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    manufactura.op(cliente, t, m, ruta=[{'etapa': 'CORTE'}, {'etapa': 'COSTURA'}])
    r = cliente.put(URL, json={'etapas': [{'codigo': 'CORTE', 'nombre': 'Corte'}, {'codigo': 'ACABADO', 'nombre': 'Acabado'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EN_USO', 'mensaje': 'no se puede quitar COSTURA: ya está en la ruta de alguna OP'})
    r = cliente.put(URL, json={'etapas': [{'codigo': 'CORTE', 'nombre': 'Corte'}, {'codigo': 'COSTURA', 'nombre': 'Costura'}]}, headers=cabecera(t))
    assert (r.status_code, [x['codigo'] for x in r.json()]) == (200, ['CORTE', 'COSTURA'])


def test_repetidas_o_formatos_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for etapas in ([{'codigo': 'CORTE', 'nombre': 'Corte'}, {'codigo': 'corte', 'nombre': 'Otra'}], [{'codigo': 'C', 'nombre': 'Corte'}], [{'codigo': 'CORTE', 'nombre': 'C'}],
                   [{'codigo': 'CORTE-1', 'nombre': 'Corte'}], [{'codigo': 'CORTE'}], [{'codigo': 'CORTE', 'nombre': 'Corte', 'x': 1}]):
        r = cliente.put(URL, json={'etapas': etapas}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), etapas
    assert cliente.put(URL, json={'etapas': []}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.put(URL, json={'etapas': []}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_etapa WHERE empresa_id = %s', (e['id'],)) == [(0,)]
