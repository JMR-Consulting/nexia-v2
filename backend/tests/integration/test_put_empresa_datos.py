from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/empresa/datos'
DATOS = {'nombre_comercial': 'Textiles del Sur', 'domicilio': 'Av. Los Próceres 123, Lima', 'ubigeo': '150101', 'regimen_tributario': 'general', 'ciiu': '1410',
         'representante': 'Carla Ruiz Vega', 'representante_documento': '40111222', 'representante_cargo': 'Gerente General', 'telefono': '(01) 555-1234',
         'correo': 'contabilidad@textilesdelsur.pe'}


def test_registra_y_corrige_los_datos_generales(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    ruc, razon = e['ruc'], e['razon_social']
    r = cliente.put(URL, json=DATOS, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'ruc': ruc, 'razon_social': razon, 'moneda_funcional': 'PEN', **DATOS, 'igv_tasa_especial': False})
    r = cliente.put(URL, json={**DATOS, 'nombre_comercial': None, 'telefono': None, 'correo': None, 'representante': 'Jorge Ruiz Vega'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'ruc': ruc, 'razon_social': razon, 'moneda_funcional': 'PEN', **DATOS, 'nombre_comercial': None, 'telefono': None,
                                               'correo': None, 'representante': 'Jorge Ruiz Vega', 'igv_tasa_especial': False})
    assert ejecutar(url_admin_bd, '''SELECT p.domicilio, p.representante, p.nombre_comercial, u.correo FROM empresa_perfil p JOIN usuario u ON u.id = p.actualizado_por
                                     WHERE p.empresa_id = %s''', (e['id'],)) == [('Av. Los Próceres 123, Lima', 'Jorge Ruiz Vega', None, e['admin'])]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM auditoria WHERE empresa_id = %s AND tabla = 'empresa_perfil'", (e['id'],)) == [(2,)]


def test_activa_y_desactiva_la_tasa_especial_del_igv_sin_tocar_otra_empresa(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.put(URL, json=DATOS, headers=cabecera(token(cliente, otra['admin'])))
    r = cliente.put(URL, json={**DATOS, 'igv_tasa_especial': True}, headers=cabecera(t))
    assert (r.status_code, r.json()['igv_tasa_especial']) == (200, True)
    assert ejecutar(url_admin_bd, 'SELECT empresa_id = %s, igv_tasa_especial FROM empresa_perfil WHERE empresa_id IN (%s, %s) ORDER BY 1', (e['id'], e['id'], otra['id'])) == [
        (False, False), (True, True)]
    r = cliente.put(URL, json=DATOS, headers=cabecera(t))
    assert (r.status_code, r.json()['igv_tasa_especial']) == (200, False)
    assert cliente.put(URL, json={**DATOS, 'igv_tasa_especial': 'quizá'}, headers=cabecera(t)).status_code == 422


def test_los_contratos_de_planillas_toman_el_domicilio_y_el_representante(cliente, url_admin_bd):
    from tests.integration.utils import planillas
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    assert cliente.get(f'/api/planillas/contratos/{k}/documento', headers=cabecera(t)).status_code == 409
    cliente.put(URL, json=DATOS, headers=cabecera(t))
    r = cliente.get(f'/api/planillas/contratos/{k}/documento', headers=cabecera(t))
    assert (r.status_code, r.headers['content-type']) == (200, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')


def test_datos_invalidos_422_sin_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for cuerpo in ({**DATOS, 'domicilio': 'Lima'}, {**DATOS, 'ubigeo': '1501'}, {**DATOS, 'regimen_tributario': 'rus'}, {**DATOS, 'ciiu': '14100'},
                   {**DATOS, 'representante_documento': '4011'}, {**DATOS, 'telefono': 'llamar'}, {**DATOS, 'correo': 'contabilidad'},
                   {**DATOS, 'ruc': '20100047218'}, {**DATOS, 'razon_social': 'Otra S.A.C.'}, {k: v for k, v in DATOS.items() if k != 'representante'}):
        r = cliente.put(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.put(URL, json=DATOS, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'cambiar empresa_perfil exige el permiso nucleo.maestro.administrar (367)'})
    assert cliente.put(URL, json=DATOS).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM empresa_perfil WHERE empresa_id = %s', (e['id'],)) == [(0,)]
