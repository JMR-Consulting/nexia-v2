import uuid

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_cesa_el_contrato_y_la_planilla_cuenta_los_dias_hasta_el_cese(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    r = cliente.put(f'/api/planillas/contratos/{k}/cese', headers=cabecera(t), json={'fecha': '2026-11-10'})
    assert (r.status_code, r.json()['cese']) == (200, '2026-11-10')
    previa = cliente.get('/api/planillas/planillas/previa', params={'periodo': '2026-11'}, headers=cabecera(t)).json()
    assert [(x['dias'], x['basica']) for x in previa['lineas']] == [('10.00', '1000.00')]
    r = cliente.put(f'/api/planillas/contratos/{k}/cese', headers=cabecera(t), json={'fecha': '2026-11-12'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el contrato ya cesó el 2026-11-10'})


def test_el_cese_guarda_su_motivo_de_la_tabla_17(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    for motivo in ('00', '21', '1', 'RE'):
        r = cliente.put(f'/api/planillas/contratos/{k}/cese', headers=cabecera(t), json={'fecha': '2026-11-10', 'motivo': motivo})
        assert (r.status_code, motivo) == (422, motivo)
    r = cliente.put(f'/api/planillas/contratos/{k}/cese', headers=cabecera(t), json={'fecha': '2026-11-10', 'motivo': '01'})
    assert (r.status_code, r.json()['cese']) == (200, '2026-11-10')
    assert ejecutar(url_admin_bd, 'SELECT cese::text, motivo_cese FROM pla_contrato WHERE id = %s', (k,)) == [('2026-11-10', '01')]


def test_no_cesa_en_un_mes_con_planilla_cerrada_ni_antes_del_ingreso(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-10-01')
    r = cliente.put(f'/api/planillas/contratos/{k}/cese', headers=cabecera(t), json={'fecha': '2026-09-30'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el cese no puede ser antes del ingreso (2026-10-01)'})
    cliente.post('/api/planillas/planillas', headers=cabecera(t), json={'periodo': '2026-11'})
    r = cliente.put(f'/api/planillas/contratos/{k}/cese', headers=cabecera(t), json={'fecha': '2026-11-20'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'CERRADA', 'mensaje': 'la planilla de 2026-11 ya está cerrada: el cese va en un mes posterior'})
    assert ejecutar(url_admin_bd, 'SELECT cese FROM pla_contrato WHERE id = %s', (k,)) == [(None,)]


def test_contrato_de_otra_empresa_responde_404(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.activar(url_admin_bd, otra)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres')
    r = cliente.put(f'/api/planillas/contratos/{k}/cese', headers=cabecera(token(cliente, otra['admin'])), json={'fecha': '2026-11-10'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'contrato inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.put(f'/api/planillas/contratos/{uuid.uuid4()}/cese', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
