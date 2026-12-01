import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _rollos(cliente, url, e, destino='tercero'):
    p, t = textil.enviada(cliente, url, e, destino=destino)
    textil.defectos(url, e)
    extra = {} if destino == 'tercero' else {'destino': 'planta', 'ruc_taller': None}
    x = textil.recepcion(cliente, t, p, [{'numero': 'R-1', 'kilos': '198'}, {'numero': 'R-2', 'kilos': '197'}], **extra)
    return p, t, x['rollos']


def test_el_auditor_califica_con_la_tabla_y_el_rechazado_del_taller_queda_en_reclamo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t, rs = _rollos(cliente, url_admin_bd, e)
    r = cliente.put(f"/api/textil/rollos/{rs[0]['id']}/auditoria", json={'dictamen': 'conforme'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**rs[0], 'dictamen': 'conforme', 'auditor': 'Administrador'})
    r = cliente.put(f"/api/textil/rollos/{rs[1]['id']}/auditoria", json={'dictamen': 'rechazado', 'observacion': 'Manchas en toda la cara',
                    'defectos': [{'codigo': 'man', 'cantidad': 14}, {'codigo': 'HUE', 'cantidad': 3}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**rs[1], 'dictamen': 'rechazado', 'observacion': 'Manchas en toda la cara', 'auditor': 'Administrador',
                                               'reclamo': 'pendiente', 'accion': 'reclamo',
                                               'defectos': [{'codigo': 'HUE', 'nombre': 'Hueco', 'cantidad': 3}, {'codigo': 'MAN', 'nombre': 'Mancha de aceite', 'cantidad': 14}]})
    # La partida suma los kilos rechazados de esa tejeduría
    assert cliente.get(f"/api/textil/partidas/{p['id']}", headers=cabecera(t)).json()['tejido'][0]['rechazado'] == '197.000'
    # Reauditar reemplaza los defectos: queda observado, sin reclamo
    r = cliente.put(f"/api/textil/rollos/{rs[1]['id']}/auditoria", json={'dictamen': 'observado', 'defectos': [{'codigo': 'BAR', 'cantidad': 1}]}, headers=cabecera(t))
    assert (r.status_code, r.json()['reclamo'], r.json()['accion'], r.json()['defectos']) == (200, None, None, [{'codigo': 'BAR', 'nombre': 'Barrado', 'cantidad': 1}])
    assert ejecutar(url_admin_bd, 'SELECT defecto, cantidad FROM tex_rollo_defecto WHERE rollo_id = %s', (rs[1]['id'],)) == [('BAR', 1)]
    assert ejecutar(url_admin_bd, 'SELECT dictamen FROM tex_rollo WHERE id = %s', (rs[0]['id'],)) == [('conforme',)]


def test_el_rechazado_de_planta_propia_se_repone_sin_reclamo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    _, t, rs = _rollos(cliente, url_admin_bd, e, destino='planta')
    r = cliente.put(f"/api/textil/rollos/{rs[0]['id']}/auditoria", json={'dictamen': 'rechazado', 'defectos': [{'codigo': 'HUE', 'cantidad': 20}]}, headers=cabecera(t))
    assert (r.status_code, r.json()['reclamo'], r.json()['accion']) == (200, None, 'reposicion')


def test_sin_defectos_si_no_es_conforme_o_defecto_fuera_de_tabla_422_reclamo_atendido_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    _, t, rs = _rollos(cliente, url_admin_bd, e)
    url = f"/api/textil/rollos/{rs[0]['id']}/auditoria"
    for cuerpo in ({'dictamen': 'rechazado'}, {'dictamen': 'aprobado'}, {'dictamen': 'observado', 'defectos': [{'codigo': 'HUE', 'cantidad': 0}]},
                   {'dictamen': 'observado', 'defectos': [{'codigo': 'HUE', 'cantidad': 1}, {'codigo': 'hue', 'cantidad': 1}]}, {'dictamen': 'conforme', 'extra': 1},
                   {'dictamen': 'conforme', 'observacion': 'x' * 201}):
        r = cliente.put(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.put(url, json={'dictamen': 'observado', 'defectos': [{'codigo': 'NUD', 'cantidad': 1}, {'codigo': 'AGU', 'cantidad': 1}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'AGU, NUD no está en la tabla de defectos'})
    cliente.put(url, json={'dictamen': 'rechazado', 'defectos': [{'codigo': 'HUE', 'cantidad': 9}]}, headers=cabecera(t))
    cliente.put(f"/api/textil/rollos/{rs[0]['id']}/reclamo", json={'nota_credito': 'FC01-88', 'descuento': '450.00'}, headers=cabecera(t))
    r = cliente.put(url, json={'dictamen': 'conforme'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el reclamo del rollo R-1 ya se atendió con la nota de crédito FC01-88'})
    assert ejecutar(url_admin_bd, 'SELECT dictamen, reclamo FROM tex_rollo WHERE id = %s', (rs[0]['id'],)) == [('rechazado', 'atendido')]


def test_otra_empresa_404_sin_permiso_de_auditor_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    _, _, rs = _rollos(cliente, url_admin_bd, e)
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    for i in (rs[0]['id'], str(uuid.uuid4())):
        r = cliente.put(f'/api/textil/rollos/{i}/auditoria', json={'dictamen': 'conforme'}, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'rollo inexistente'})
    url = f"/api/textil/rollos/{rs[0]['id']}/auditoria"
    assert cliente.put('/api/textil/rollos/R-1/auditoria', json={'dictamen': 'conforme'}, headers=cabecera(token(cliente, e['admin']))).status_code == 422
    r = cliente.put(url, json={'dictamen': 'conforme'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'jefe_taller'))))
    assert r.status_code == 403
    assert cliente.put(url, json={'dictamen': 'conforme'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT dictamen FROM tex_rollo WHERE id = %s', (rs[0]['id'],)) == [(None,)]
