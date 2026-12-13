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
        'afp': 'INTEGRA', 'comision': 'mixta', 'cuspp': '612345ATRRO1', 'salud': 'essalud', 'ingreso': '2026-11-16', 'cese': None,
        'modalidad': 'indeterminado', 'fin': None, 'vence': None, 'prorrogas': 0, 'causa': None, 'funciones': None, 'jornada': 'completa', 'horas_semana': '48.0',
        'prueba_meses': 3, 'domicilio': None, 'registro_aat': None, 'categoria': None, 'especialidad': None, 'hijos_escolares': 0, 'obra': None, 'area': 'operativa', 'prorratea': True, 'cts_entidad': None, 'cts_cuenta': None})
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
    planillas.perfil(url_admin_bd, e, 'micro', '2026-01-01')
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
                     'nombre': 'An'}, 'regimen': 'pesquero', 'remuneracion': '-1', 'x': 1})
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


CAUSA = 'Incremento coyuntural de pedidos de exportación de la campaña 2027.'


def test_contrato_por_necesidades_del_mercado_con_su_causa_y_su_plazo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.post('/api/planillas/contratos', headers=cabecera(token(cliente, e['admin'])), json={**CUERPO, 'modalidad': 'necesidad_mercado', 'fin': '2027-05-15',
                     'causa': CAUSA, 'funciones': 'Registro de compras y conciliaciones', 'horas_semana': '20', 'prueba_meses': 6, 'domicilio': 'Jr. Lima 456, Ate'})
    x = r.json()
    assert (r.status_code, {k: x[k] for k in ('modalidad', 'fin', 'vence', 'prorrogas', 'causa', 'jornada', 'horas_semana', 'prueba_meses', 'domicilio', 'registro_aat')}) == (
        201, {'modalidad': 'necesidad_mercado', 'fin': '2027-05-15', 'vence': '2027-05-15', 'prorrogas': 0, 'causa': CAUSA, 'jornada': 'parcial', 'horas_semana': '20.0',
              'prueba_meses': 6, 'domicilio': 'Jr. Lima 456, Ate', 'registro_aat': None})
    assert ejecutar(url_admin_bd, 'SELECT modalidad, fin::text, jornada FROM pla_contrato WHERE empresa_id = %s', (e['id'],)) == [('necesidad_mercado', '2027-05-15', 'parcial')]


def test_la_modalidad_exige_causa_y_fin_y_respeta_su_plazo_maximo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'modalidad': 'ocasional', 'fin': '2027-01-31'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, el contrato sujeto a modalidad lleva su causa objetiva (art. 72)'}])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'modalidad': 'especifico', 'causa': CAUSA})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, el contrato sujeto a modalidad lleva su fecha de fin (salvo el intermitente)'}])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'fin': '2027-01-31'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, el contrato a plazo indeterminado no lleva fecha de fin ni causa objetiva'}])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'modalidad': 'ocasional', 'fin': '2027-05-16', 'causa': CAUSA})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el contrato ocasional dura como máximo 6 meses: hasta el 2027-05-15'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_contrato WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_el_regimen_de_la_mype_exige_el_remype_y_haber_ingresado_despues(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'regimen': 'pequena'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_REMYPE', 'mensaje': 'registre en el perfil laboral la acreditación de la empresa en el REMYPE para contratar en el régimen de la MYPE'})
    planillas.perfil(url_admin_bd, e, 'micro', '2026-12-01')
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'regimen': 'pequena'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la empresa está acreditada en el REMYPE como microempresa'})
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'regimen': 'micro'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'ingresó antes de la acreditación en el REMYPE (2026-12-01): va en el régimen general'})
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'regimen': 'micro', 'ingreso': '2026-12-01'})
    assert (r.status_code, r.json()['regimen']) == (201, 'micro')
    assert ejecutar(url_admin_bd, 'SELECT regimen FROM pla_contrato WHERE empresa_id = %s', (e['id'],)) == [('micro',)]


def test_obrero_de_construccion_civil_lleva_categoria_y_obra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cuerpo = {**CUERPO, 'regimen': 'construccion', 'pago': 'jornal', 'remuneracion': '0', 'categoria': 'oficial', 'especialidad': None, 'obra': 'OB-01', 'modalidad': 'especifico',
              'fin': '2027-06-30', 'causa': 'Ejecución de la obra Edificio Los Álamos hasta su culminación.'}
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**cuerpo, 'categoria': None})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, el obrero de construcción civil lleva su categoría, su obra y pago por jornal; los demás contratos, ninguno'}])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json=cuerpo)
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_SECTOR', 'mensaje': 'el régimen de construcción civil requiere el sector construcción en el perfil laboral'})
    planillas.construccion(url_admin_bd, e)
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json=cuerpo)
    assert (r.status_code, r.json()['regimen'], r.json()['categoria'], r.json()['obra']) == (201, 'construccion', 'oficial', 'OB-01')
    assert ejecutar(url_admin_bd, 'SELECT regimen, categoria, pago FROM pla_contrato WHERE empresa_id = %s', (e['id'],)) == [('construccion', 'oficial', 'jornal')]


def test_contrato_agrario_del_personal_operativo_con_la_rmv_como_piso(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cuerpo = {**CUERPO, 'regimen': 'agrario', 'remuneracion': '1300.00', 'prorratea': False}
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**cuerpo, 'area': 'administrativa'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, el personal administrativo y de soporte técnico no está comprendido en el régimen agrario (Ley 31110, art. 2)'}])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json=cuerpo)
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_SECTOR', 'mensaje': 'el régimen agrario requiere el sector agrario y agroindustrial en el perfil laboral'})
    planillas.perfil(url_admin_bd, e, sectores=('agrario',))
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**cuerpo, 'remuneracion': '1100.00'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la remuneración básica agraria no puede ser menor a la RMV (S/ 1,230.00)'})
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json=cuerpo)
    assert (r.status_code, r.json()['regimen'], r.json()['area'], r.json()['prorratea']) == (201, 'agrario', 'operativa', False)
    assert ejecutar(url_admin_bd, 'SELECT regimen, prorratea FROM pla_contrato WHERE empresa_id = %s', (e['id'],)) == [('agrario', False)]
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'prorratea': False})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, solo el régimen agrario prorratea o no la gratificación y la CTS'}])


def test_hijos_con_escolaridad_solo_en_el_obrero_de_construccion_civil(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.construccion(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**CUERPO, 'hijos_escolares': 2})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, la asignación por escolaridad (hijos_escolares) es del obrero de construcción civil'}])
    cuerpo = {**CUERPO, 'regimen': 'construccion', 'pago': 'jornal', 'remuneracion': '0', 'categoria': 'peon', 'obra': 'OB-01', 'modalidad': 'especifico',
              'fin': '2027-06-30', 'causa': 'Ejecución de la obra Edificio Los Álamos hasta su culminación.'}
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**cuerpo, 'hijos_escolares': 21})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'hijos_escolares', 'error': 'Input should be less than or equal to 20'}])
    r = cliente.post('/api/planillas/contratos', headers=cabecera(t), json={**cuerpo, 'hijos_escolares': 2})
    assert (r.status_code, r.json()['hijos_escolares']) == (201, 2)
    assert ejecutar(url_admin_bd, 'SELECT regimen, hijos_escolares FROM pla_contrato WHERE empresa_id = %s', (e['id'],)) == [('construccion', 2)]
