import uuid

from tests.integration.utils import estudio
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_cambia_regimen_obligaciones_responsable_honorario_y_lo_desactiva(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.', honorario='800.00')
    b = estudio.cliente(cliente, t, estudio.RUC[1], 'Beta S.A.C.')
    resp = usuario_con_rol(url_admin_bd, e['id'], 'contador')
    r = cliente.put(f"/api/estudio/clientes/{a['id']}", headers=cabecera(t), json={'regimen': 'especial', 'buen_contribuyente': True, 'obligaciones': ['plame'],
                                                                                     'responsable': resp, 'honorario': '950.50', 'activo': False})
    assert (r.status_code, r.json()) == (200, {**a, 'regimen': 'especial', 'buen_contribuyente': True, 'obligaciones': ['plame'], 'responsable': resp,
                                               'responsable_nombre': 'contador', 'honorario': '950.50', 'activo': False})
    # el otro cliente no cambia
    assert cliente.get('/api/estudio/clientes', params={'activo': 'true'}, headers=cabecera(t)).json() == [b]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM auditoria WHERE empresa_id = %s AND tabla = 'est_cliente' AND operacion = 'UPDATE'", (e['id'],)) == [(1,)]


def test_inexistente_o_ajeno_404_datos_invalidos_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd, es_estudio=True), empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.')
    ajeno = estudio.cliente(cliente, token(cliente, f['admin']), estudio.RUC[1], 'Beta S.A.C.')
    base = {'regimen': 'general', 'obligaciones': ['igv_renta']}
    for i in (ajeno['id'], str(uuid.uuid4())):
        r = cliente.put(f'/api/estudio/clientes/{i}', headers=cabecera(t), json=base)
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cliente del estudio inexistente'})
    for cambio in ({'regimen': 'nrus'}, {'obligaciones': []}, {'ruc': estudio.RUC[3]}, {'activo': 'tal vez'}):
        assert cliente.put(f"/api/estudio/clientes/{a['id']}", headers=cabecera(t), json={**base, **cambio}).status_code == 422, cambio
    assert cliente.put('/api/estudio/clientes/x', headers=cabecera(t), json=base).status_code == 422
    assert cliente.put(f"/api/estudio/clientes/{a['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=base).status_code == 403
    assert cliente.put(f"/api/estudio/clientes/{a['id']}", json=base).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT regimen, obligaciones FROM est_cliente WHERE tercero_id = %s', (a['id'],)) == [('general', ['igv_renta', 'plame'])]
