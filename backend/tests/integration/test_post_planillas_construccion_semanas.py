import uuid

from tests.integration.utils import planillas
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

SEMANA = '2026-11-16'


def test_cierra_la_semana_de_la_obra_con_asiento_y_neto_por_pagar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.obrero(url_admin_bd, e, obra, '45678901', 'Juan Huamán')
    planillas.obrero(url_admin_bd, e, obra, '45678902', 'Pedro Quispe', 'peon')
    cliente.put(f'/api/planillas/construccion/tareo/{obra}/{SEMANA}', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '6', 'horas_1': '2', 'horas_2': '1'}]})
    r = cliente.post('/api/planillas/construccion/semanas', headers=cabecera(t), json={'obra_id': obra, 'semana': SEMANA})
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'registro': 'PCC-1', 'obra': 'OB-01', 'semana': '2026-11-16', 'hasta': '2026-11-22', 'lineas': [
        {'contrato_id': k, 'numero_documento': '45678901', 'nombre': 'Juan Huamán', 'categoria': 'operario', 'pension': 'ONP', 'afp_nombre': None, 'dias': '6.0', 'jornal': '89.30',
         'basico': '535.80', 'dominical': '89.30', 'buc': '171.46', 'horas_extra': '58.05', 'movilidad': '51.60', 'afecta': '854.61', 'onp': '111.10', 'afp': '0.00',
         'conafovicer': '12.50', 'renta5': '0.00', 'neto': '782.61', 'essalud': '76.91', 'capacitacion': '2.41', 'cts': '80.37', 'vacaciones': '53.58',
         'gratificacion': '138.90', 'bonificacion': '12.50', 'altura': '0.00', 'bae': '0.00', 'feriados': '0.00', 'asfalto': '0.00'}],
        'totales': {'basico': '535.80', 'dominical': '89.30', 'buc': '171.46', 'horas_extra': '58.05', 'movilidad': '51.60', 'afecta': '854.61', 'onp': '111.10',
                    'afp': '0.00', 'conafovicer': '12.50', 'renta5': '0.00', 'neto': '782.61', 'essalud': '76.91', 'capacitacion': '2.41', 'cts': '80.37',
                    'vacaciones': '53.58', 'gratificacion': '138.90', 'bonificacion': '12.50', 'altura': '0.00', 'bae': '0.00', 'feriados': '0.00', 'asfalto': '0.00'}, 'asiento_id': x['asiento_id']})
    # horas extra al 60 % (2) y al 100 % (1) sobre 89.30/8; gratificación 22.22 % del básico y el dominical, con su bonificación de 9 %
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('621101', '854.61', '0.00', 'ADM'), ('621901', '51.60', '0.00', 'ADM'), ('627101', '76.91', '0.00', 'ADM'),
        ('627901', '2.41', '0.00', 'ADM'), ('621401', '151.40', '0.00', 'ADM'), ('629101', '80.37', '0.00', 'ADM'), ('621501', '53.58', '0.00', 'ADM'),
        ('411101', '0.00', '782.61', None), ('403201', '0.00', '111.10', None), ('469902', '0.00', '12.50', None), ('403101', '0.00', '76.91', None),
        ('469903', '0.00', '2.41', None), ('411401', '0.00', '151.40', None), ('415101', '0.00', '80.37', None), ('411501', '0.00', '53.58', None)]
    assert ejecutar(url_admin_bd, "SELECT clase, comprobante, total::text FROM tes_documento WHERE empresa_id = %s", (e['id'],)) == [
        ('remuneracion', 'Obra OB-01 2026-11-16', '782.61')]
    r = cliente.post('/api/planillas/construccion/semanas', headers=cabecera(t), json={'obra_id': obra, 'semana': SEMANA})
    assert (r.status_code, r.json()) == (409, {'codigo': 'CERRADA', 'mensaje': 'la planilla de la semana del 2026-11-16 ya está cerrada'})


def test_sin_tareo_no_cierra_y_la_semana_empieza_el_lunes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    planillas.obrero(url_admin_bd, e, obra, '45678901', 'Juan Huamán')
    t = token(cliente, e['admin'])
    r = cliente.post('/api/planillas/construccion/semanas', headers=cabecera(t), json={'obra_id': obra, 'semana': SEMANA})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_TAREO', 'mensaje': 'registre el tareo de la semana: ningún obrero tiene días laborados'})
    r = cliente.post('/api/planillas/construccion/semanas', headers=cabecera(t), json={'obra_id': obra, 'semana': '2026-11-18'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la semana de construcción civil empieza el lunes'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_cc_semana WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_obra_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, a)
    planillas.activar(url_admin_bd, b)
    obra = planillas.construccion(url_admin_bd, b)
    r = cliente.post('/api/planillas/construccion/semanas', headers=cabecera(token(cliente, a['admin'])), json={'obra_id': obra, 'semana': SEMANA})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'obra inexistente'})


def test_sin_permiso_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.post('/api/planillas/construccion/semanas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'obra_id': str(uuid.uuid4()), 'semana': SEMANA})
    assert r.status_code == 403


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/planillas/construccion/semanas', headers=cabecera(token(cliente, e['admin'])), json={'obra_id': 'x', 'semana': '2026-13-01', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['obra_id', 'semana', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/planillas/construccion/semanas', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
