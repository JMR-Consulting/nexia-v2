from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

CAUSA = 'Incremento coyuntural de pedidos de exportación de la campaña 2027.'


def test_avisa_vencimientos_presentacion_pendiente_y_fin_de_prueba(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.perfil(url_admin_bd, e, dias=20)
    t = token(cliente, e['admin'])
    a = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-06-01', modalidad='necesidad_mercado', fin='2026-12-15', causa=CAUSA)
    b = planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe', ingreso='2026-03-01', modalidad='especifico', fin='2026-11-20', causa=CAUSA)
    c = planillas.contrato(url_admin_bd, e, '43456789', 'Rosa Díaz', ingreso='2026-09-10')
    planillas.contrato(url_admin_bd, e, '44567890', 'Juan Pérez', ingreso='2026-06-01', modalidad='necesidad_mercado', fin='2027-12-31', causa=CAUSA)
    cliente.put(f'/api/planillas/contratos/{a}/registro', headers=cabecera(t), json={'fecha': '2026-06-10'})
    cliente.put(f'/api/planillas/contratos/{b}/registro', headers=cabecera(t), json={'fecha': '2026-03-10'})
    r = cliente.get('/api/planillas/alertas', headers=cabecera(t), params={'fecha': '2026-11-29'})
    j = [y['contrato_id'] for y in r.json()['alertas'] if y['nombre'] == 'Juan Pérez'][0]
    assert (r.status_code, r.json()) == (200, {'fecha': '2026-11-29', 'dias_alerta': 20, 'alertas': [
        {'tipo': 'sin_registro', 'fecha': '2026-06-16', 'mensaje': 'contrato sin presentar a la Autoridad de Trabajo (plazo: 15 días naturales, art. 73)', 'contrato_id': j,
         'nombre': 'Juan Pérez', 'cargo': 'Operario', 'modalidad': 'necesidad_mercado', 'vence': '2027-12-31'},
        {'tipo': 'vencido', 'fecha': '2026-11-20', 'mensaje': 'venció sin cese ni prórroga: si sigue trabajando, el contrato se considera de duración indeterminada (art. 77)',
         'contrato_id': b, 'nombre': 'Luis Quispe', 'cargo': 'Operario', 'modalidad': 'especifico', 'vence': '2026-11-20'},
        {'tipo': 'fin_prueba', 'fecha': '2026-12-09', 'mensaje': 'termina su periodo de prueba de 3 meses', 'contrato_id': c, 'nombre': 'Rosa Díaz', 'cargo': 'Operario',
         'modalidad': 'indeterminado', 'vence': None},
        {'tipo': 'por_vencer', 'fecha': '2026-12-15', 'mensaje': 'vence en 16 días: prorróguelo o comunique su término', 'contrato_id': a, 'nombre': 'Ana Torres',
         'cargo': 'Operario', 'modalidad': 'necesidad_mercado', 'vence': '2026-12-15'}]})


def test_el_cese_apaga_los_avisos_y_sin_perfil_usa_30_dias(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-01-01', modalidad='necesidad_mercado', fin='2026-12-20', causa=CAUSA)
    x = cliente.get('/api/planillas/alertas', headers=cabecera(t), params={'fecha': '2026-11-29'}).json()
    assert (x['dias_alerta'], [y['tipo'] for y in x['alertas']]) == (30, ['sin_registro', 'por_vencer'])
    planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe', ingreso='2026-01-01', modalidad='necesidad_mercado', fin='2026-12-20', causa=CAUSA)
    ejecutar(url_admin_bd, "UPDATE pla_contrato SET cese = '2026-11-15' WHERE empresa_id = %s AND trabajador_id = (SELECT id FROM tercero WHERE empresa_id = %s AND numero_documento = '42345678') RETURNING 1",
             (e['id'], e['id']))
    x = cliente.get('/api/planillas/alertas', headers=cabecera(t), params={'fecha': '2026-11-29'}).json()
    assert [y['nombre'] for y in x['alertas']] == ['Ana Torres', 'Ana Torres']


def test_otra_empresa_no_ve_los_avisos(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, b)
    planillas.contrato(url_admin_bd, b, '41234567', 'Ana Torres', ingreso='2026-01-01', modalidad='necesidad_mercado', fin='2026-12-20', causa=CAUSA)
    assert cliente.get('/api/planillas/alertas', headers=cabecera(token(cliente, a['admin'])), params={'fecha': '2026-11-29'}).json()['alertas'] == []


def test_fecha_invalida_responde_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    assert cliente.get('/api/planillas/alertas', headers=cabecera(token(cliente, e['admin'])), params={'fecha': '2026-02-30'}).status_code == 422
    r = cliente.get('/api/planillas/alertas')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
