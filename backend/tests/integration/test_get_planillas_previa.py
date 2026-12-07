from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_calcula_la_planilla_sin_cerrarla(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '1230.00', regimen='micro', ingreso='2026-11-16')
    r = cliente.get('/api/planillas/planillas/previa', params={'periodo': '2026-11'}, headers=cabecera(t))
    linea = {'contrato_id': k, 'numero_documento': '41234567', 'nombre': 'Ana Torres', 'cargo': 'Operario', 'regimen': 'micro', 'centro_costo': 'ADM', 'pension': 'ONP',
             'afp': None, 'dias': '15.00', 'basica': '615.00', 'asignacion': '0.00', 'horas_extra': '0.00', 'otros_ingresos': '0.00', 'faltas': '0.00', 'afecta': '615.00',
             'onp': '79.95', 'afp_aporte': '0.00', 'afp_prima': '0.00', 'afp_comision': '0.00', 'renta5': '0.00', 'adelantos': '0.00', 'destajo': '0.00', 'defectos': '0.00', 'a_cuenta': '0.00', 'por_retener': '0.00', 'beta': '0.00', 'grati_pagada': '0.00', 'cts_pagada': '0.00', 'neto': '535.05', 'essalud': '55.35', 'sis': '0.00',
             'gratificacion': '0.00', 'bonificacion': '0.00', 'cts': '0.00', 'vacaciones': '25.63', 'vacaciones_gozadas': '0.00', 'credito_eps': '0.00', 'dias_subsidio': '0.00', 'subsidio': '0.00'}
    assert (r.status_code, r.json()) == (200, {'periodo': '2026-11', 'lineas': [linea], 'totales': {'afecta': '615.00', 'onp': '79.95', 'afp_aporte': '0.00', 'afp_prima': '0.00',
        'afp_comision': '0.00', 'renta5': '0.00', 'adelantos': '0.00', 'destajo': '0.00', 'defectos': '0.00', 'a_cuenta': '0.00', 'por_retener': '0.00', 'beta': '0.00', 'grati_pagada': '0.00', 'cts_pagada': '0.00', 'neto': '535.05', 'essalud': '55.35', 'sis': '0.00', 'gratificacion': '0.00', 'bonificacion': '0.00', 'cts': '0.00',
        'vacaciones': '25.63', 'vacaciones_gozadas': '0.00', 'credito_eps': '0.00', 'subsidio': '0.00'}})


def test_periodo_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/planillas/planillas/previa', params={'periodo': '11-2026'}, headers=cabecera(token(cliente, e['admin'])))
    assert [x['campo'] for x in r.json()['detalle']] == ['periodo']


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/planillas/previa', params={'periodo': '2026-11'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
