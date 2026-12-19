from tests.integration.utils import estudio
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/estudio/clientes'


def test_registra_el_cliente_con_su_tercero_regimen_obligaciones_responsable_y_honorario(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    resp = usuario_con_rol(url_admin_bd, e['id'], 'contador')
    r = cliente.post(URL, headers=cabecera(t), json={'ruc': estudio.RUC[0], 'nombre': 'Alfa <b>S.A.C.</b>', 'regimen': 'mype', 'buen_contribuyente': False,
                                                    'obligaciones': ['igv_renta', 'plame'], 'responsable': resp.upper(), 'honorario': '800.00'})
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'ruc': '20600000030', 'nombre': 'Alfa <b>S.A.C.</b>', 'regimen': 'mype', 'buen_contribuyente': False,
                                        'obligaciones': ['igv_renta', 'plame'], 'responsable': resp, 'responsable_nombre': 'contador', 'honorario': '800.00', 'activo': True})
    assert ejecutar(url_admin_bd, "SELECT numero_documento, es_cliente FROM tercero WHERE id = %s", (x['id'],)) == [('20600000030', True)]
    # un tercero que ya existe se toma por su RUC, sin nombre
    ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor) VALUES (%s,'6',%s,'Beta S.A.C.',true) RETURNING 1",
             (e['id'], estudio.RUC[1]))
    r = cliente.post(URL, headers=cabecera(t), json={'ruc': estudio.RUC[1], 'regimen': 'nrus', 'obligaciones': ['plame']})
    assert (r.status_code, r.json()['nombre'], r.json()['responsable'], r.json()['honorario']) == (201, 'Beta S.A.C.', None, None)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM est_cliente WHERE empresa_id = %s', (e['id'],)) == [(2,)]


def test_reglas_ruc_invalido_sin_nombre_repetido_nrus_responsable_ajeno(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd, es_estudio=True), empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    base = {'ruc': estudio.RUC[0], 'nombre': 'Alfa S.A.C.', 'regimen': 'general', 'obligaciones': ['igv_renta']}
    r = cliente.post(URL, headers=cabecera(t), json={**base, 'ruc': '20600000031'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el RUC 20600000031 no es válido: revise el dígito verificador'})
    r = cliente.post(URL, headers=cabecera(t), json={k: v for k, v in base.items() if k != 'nombre'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el RUC 20600000030 no está en los terceros: indique la razón social'})
    r = cliente.post(URL, headers=cabecera(t), json={**base, 'responsable': f['admin']})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'usuario del estudio inexistente'})
    assert cliente.post(URL, headers=cabecera(t), json=base).status_code == 201
    r = cliente.post(URL, headers=cabecera(t), json=base)
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'Alfa S.A.C. ya es cliente del estudio'})
    for cambio in ({'regimen': 'nrus'}, {'regimen': 'nrus', 'obligaciones': ['plame', 'registros']}, {'obligaciones': []}, {'obligaciones': ['igv_renta', 'igv_renta']}, {'obligaciones': ['renta_anual']}, {'ruc': '2060000003'},
                   {'ruc': '30600000030'}, {'honorario': '0'}, {'responsable': 'no-es-correo'}, {'regimen': 'otro'}, {'empresa_id': e['id']}):
        r = cliente.post(URL, headers=cabecera(t), json={**base, 'ruc': estudio.RUC[1], **cambio})
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cambio
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM est_cliente WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    base = {'ruc': estudio.RUC[0], 'nombre': 'Alfa S.A.C.', 'regimen': 'general', 'obligaciones': ['igv_renta']}
    assert cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=base).status_code == 403
    c = empresa(url_admin_bd, edicion='confeccion')
    r = cliente.post(URL, headers=cabecera(token(cliente, c['admin'])), json=base)
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Estudio contable'})
    assert cliente.post(URL, json=base).status_code == 401
    assert cliente.post(URL, headers={'Authorization': 'Bearer x.y.z'}, json=base).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM est_cliente WHERE empresa_id IN (%s, %s)', (e['id'], c['id'])) == [(0,)]
