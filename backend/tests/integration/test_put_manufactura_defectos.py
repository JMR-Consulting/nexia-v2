from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_da_de_alta_cambia_y_desactiva_defectos_de_la_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put('/api/manufactura/defectos', json={'defectos': [{'codigo': 'man', 'nombre': 'Mancha'}, {'codigo': 'COS', 'nombre': 'Costura abierta'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'COS', 'nombre': 'Costura abierta', 'activo': True}, {'codigo': 'MAN', 'nombre': 'Mancha', 'activo': True}])
    r = cliente.put('/api/manufactura/defectos', json={'defectos': [{'codigo': 'MAN', 'nombre': 'Mancha de aceite', 'activo': False}, {'codigo': 'MED', 'nombre': 'Fuera de medida'}]},
                    headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'COS', 'nombre': 'Costura abierta', 'activo': True}, {'codigo': 'MAN', 'nombre': 'Mancha de aceite', 'activo': False},
                                               {'codigo': 'MED', 'nombre': 'Fuera de medida', 'activo': True}])
    assert ejecutar(url_admin_bd, 'SELECT codigo, activo FROM mfg_defecto WHERE empresa_id = %s ORDER BY codigo', (e['id'],)) == [('COS', True), ('MAN', False), ('MED', True)]


def test_datos_invalidos_422_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for defectos in ([], [{'codigo': 'MAN', 'nombre': 'Mancha'}, {'codigo': 'man', 'nombre': 'Otra'}], [{'codigo': 'MAN', 'nombre': 'M'}],
                     [{'codigo': 'DEMASIADOLARGO', 'nombre': 'Mancha'}], [{'codigo': "M'--", 'nombre': 'Mancha'}], [{'codigo': 'MAN', 'nombre': 'Mancha', 'x': 1}]):
        assert (cliente.put('/api/manufactura/defectos', json={'defectos': defectos}, headers=cabecera(t)).status_code, defectos) == (422, defectos)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    assert cliente.put('/api/manufactura/defectos', json={'defectos': manufactura.DEFECTOS}, headers=cabecera(c)).status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.put('/api/manufactura/defectos', json={'defectos': manufactura.DEFECTOS}, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.put('/api/manufactura/defectos', json={'defectos': manufactura.DEFECTOS}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_defecto WHERE empresa_id = %s', (e['id'],)) == [(0,)]
