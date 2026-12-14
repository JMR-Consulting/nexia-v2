import uuid

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_muestra_la_semana_cerrada_con_sus_obreros(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    obra = planillas.construccion(url_admin_bd, e)
    k = planillas.obrero(url_admin_bd, e, obra, '45678902', 'Pedro Quispe', 'peon')
    t = token(cliente, e['admin'])
    cliente.put(f'/api/planillas/construccion/tareo/{obra}/2026-11-16', headers=cabecera(t), json={'lineas': [{'contrato_id': k, 'dias': '3'}]})
    s = cliente.post('/api/planillas/construccion/semanas', headers=cabecera(t), json={'obra_id': obra, 'semana': '2026-11-16'}).json()
    r = cliente.get(f"/api/planillas/construccion/semanas/{s['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'id': s['id'], 'registro': 'PCC-1', 'obra': 'OB-01', 'semana': '2026-11-16', 'hasta': '2026-11-22', 'lineas': [
        {'contrato_id': k, 'numero_documento': '45678902', 'nombre': 'Pedro Quispe', 'categoria': 'peon', 'pension': 'ONP', 'afp_nombre': None, 'dias': '3.0', 'jornal': '62.80',
         'basico': '188.40', 'dominical': '31.40', 'buc': '56.52', 'horas_extra': '0.00', 'movilidad': '25.80', 'afecta': '276.32', 'onp': '35.92', 'afp': '0.00',
         'conafovicer': '4.40', 'neto': '261.80', 'essalud': '24.87', 'capacitacion': '0.85', 'cts': '28.26', 'vacaciones': '18.84', 'gratificacion': '48.84',
         'bonificacion': '4.40', 'renta5': '0.00', 'altura': '0.00', 'bae': '0.00', 'feriados': '0.00', 'asfalto': '0.00',
         'nocturno': '0.00', 'agua': '0.00', 'escolaridad': '0.00', 'feriado_laborado': '0.00'}]})


def test_semana_de_otra_empresa_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(f'/api/planillas/construccion/semanas/{uuid.uuid4()}', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'planilla semanal inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/planillas/construccion/semanas/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
