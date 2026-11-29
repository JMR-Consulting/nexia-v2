from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CUERPO = {'trabajador': {'tipo_documento': '1', 'numero_documento': '41234567', 'nombre': 'Ana Torres Ríos'}, 'regimen': 'general', 'cargo': 'Asistente contable',
          'centro_costo': 'ADM', 'pago': 'mensual', 'remuneracion': '3200.00', 'asignacion_familiar': True, 'pension': 'AFP', 'afp': 'INTEGRA', 'comision': 'mixta',
          'cuspp': '612345ATRRO1', 'ingreso': '2026-11-16'}


def test_crea_el_contrato_y_al_trabajador_como_tercero(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.post('/api/planillas/contratos', headers=cabecera(token(cliente, e['admin'])), json=CUERPO)
    k = r.json()
    assert (r.status_code, k) == (201, {'id': k['id'], 'trabajador_id': k['trabajador_id'], 'tipo_documento': '1', 'numero_documento': '41234567', 'nombre': 'Ana Torres Ríos',
        'regimen': 'general', 'cargo': 'Asistente contable', 'centro_costo': 'ADM', 'pago': 'mensual', 'remuneracion': '3200.00', 'asignacion_familiar': True, 'pension': 'AFP',
        'afp': 'INTEGRA', 'comision': 'mixta', 'cuspp': '612345ATRRO1', 'salud': 'essalud', 'ingreso': '2026-11-16', 'cese': None})
    assert ejecutar(url_admin_bd, 'SELECT es_trabajador, es_cliente FROM tercero WHERE id = %s', (k['trabajador_id'],)) == [(True, False)]


def test_el_tercero_existente_se_marca_como_trabajador_y_no_tiene_dos_contratos_vigentes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    ter = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s, '1', '41234567', 'Ana Torres Ríos', true) RETURNING id::text",
                   (e['id'],))[0][0]
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json=CUERPO)
    assert (r.status_code, r.json()['trabajador_id']) == (201, ter)
    assert ejecutar(url_admin_bd, 'SELECT es_trabajador, es_cliente FROM tercero WHERE id = %s', (ter,)) == [(True, True)]
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json=CUERPO)
    assert (r.status_code, r.json()['codigo']) == (409, 'DUPLICADO')


def test_centro_inexistente_o_afp_incompleta_no_crea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'centro_costo': 'XYZ'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el centro de costo XYZ no existe'})
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'afp': None})
    assert r.json()['detalle'] == [{'campo': '', 'error': 'Value error, el afiliado a AFP lleva su AFP y su tipo de comisión; el de ONP, ninguno'}]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_contrato WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_el_sis_solo_va_con_microempresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'salud': 'sis'})
    assert r.json()['detalle'] == [{'campo': '', 'error': 'Value error, el SIS semicontributivo es solo para trabajadores de microempresa'}]
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'regimen': 'micro', 'asignacion_familiar': False, 'salud': 'sis'})
    assert (r.status_code, r.json()['regimen'], r.json()['salud']) == (201, 'micro', 'sis')


def test_sin_permiso_o_sin_el_modulo_no_crea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/contratos', headers=cabecera(token(cliente, e['admin'])), json=CUERPO)
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Planillas'})
    planillas.activar(url_admin_bd, e)
    r = cliente.post('/api/planillas/contratos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=CUERPO)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/contratos', headers=cabecera(token(cliente, e['admin'])), json={**CUERPO, 'trabajador': {'tipo_documento': '6', 'numero_documento': '4123',
                     'nombre': 'An'}, 'regimen': 'agrario', 'remuneracion': '-1', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['trabajador.tipo_documento', 'trabajador.numero_documento', 'trabajador.nombre', 'regimen', 'remuneracion', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/planillas/contratos', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_contrato_a_destajo_va_con_remuneracion_cero(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'pago': 'destajo', 'remuneracion': '3200.00'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, el contrato mensual lleva su remuneración; el de destajo o a domicilio, 0: su remuneración es el destajo del mes'}])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'remuneracion': '0'})
    assert r.status_code == 422
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'pago': 'destajo', 'remuneracion': '0'})
    assert (r.status_code, r.json()['pago'], r.json()['remuneracion']) == (201, 'destajo', '0.00')
    assert ejecutar(url_admin_bd, 'SELECT pago, remuneracion::text FROM pla_contrato WHERE empresa_id = %s', (e['id'],)) == [('destajo', '0.00')]
