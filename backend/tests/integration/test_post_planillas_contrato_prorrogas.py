import uuid

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CAUSA = 'Continúa el incremento de pedidos de exportación de la campaña 2027.'


def test_prorroga_desde_el_dia_siguiente_al_vencimiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-06-01', modalidad='necesidad_mercado', fin='2026-11-30', causa=CAUSA)
    r = cliente.post(f'/api/planillas/contratos/{k}/prorrogas', headers=cabecera(t), json={'hasta': '2027-05-31', 'causa': CAUSA})
    x = r.json()
    assert (r.status_code, x['vence'], x['prorrogas'], x['detalle_prorrogas']) == (201, '2027-05-31', 1, [
        {'numero': 1, 'desde': '2026-12-01', 'hasta': '2027-05-31', 'causa': CAUSA, 'registro_aat': None, 'creado': x['detalle_prorrogas'][0]['creado']}])
    r = cliente.post(f'/api/planillas/contratos/{k}/prorrogas', headers=cabecera(t), json={'hasta': '2027-11-30', 'causa': CAUSA})
    assert (r.status_code, r.json()['detalle_prorrogas'][1]['desde']) == (201, '2027-06-01')
    assert ejecutar(url_admin_bd, 'SELECT numero, desde::text, hasta::text FROM pla_prorroga WHERE empresa_id = %s ORDER BY numero', (e['id'],)) == [
        (1, '2026-12-01', '2027-05-31'), (2, '2027-06-01', '2027-11-30')]


def test_no_pasa_el_plazo_maximo_de_la_modalidad_ni_prorroga_lo_indeterminado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-06-01', modalidad='ocasional', fin='2026-08-31', causa=CAUSA)
    r = cliente.post(f'/api/planillas/contratos/{k}/prorrogas', headers=cabecera(t), json={'hasta': '2026-12-31', 'causa': CAUSA})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el contrato ocasional dura como máximo 6 meses: hasta el 2026-11-30'})
    r = cliente.post(f'/api/planillas/contratos/{k}/prorrogas', headers=cabecera(t), json={'hasta': '2026-08-15', 'causa': CAUSA})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el contrato vence el 2026-08-31: la prórroga va del 2026-09-01 en adelante'})
    i = planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe')
    r = cliente.post(f'/api/planillas/contratos/{i}/prorrogas', headers=cabecera(t), json={'hasta': '2027-05-31', 'causa': CAUSA})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el contrato a plazo indeterminado no tiene plazo que prorrogar'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_prorroga WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_contrato_cesado_no_se_prorroga(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-06-01', modalidad='necesidad_mercado', fin='2026-11-30', causa=CAUSA)
    ejecutar(url_admin_bd, "UPDATE pla_contrato SET cese = '2026-11-30' WHERE id = %s RETURNING 1", (k,))
    r = cliente.post(f'/api/planillas/contratos/{k}/prorrogas', headers=cabecera(token(cliente, e['admin'])), json={'hasta': '2027-05-31', 'causa': CAUSA})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el contrato cesó el 2026-11-30'})


def test_contrato_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, a)
    planillas.activar(url_admin_bd, b)
    k = planillas.contrato(url_admin_bd, b, '41234567', 'Ana Torres', ingreso='2026-06-01', modalidad='necesidad_mercado', fin='2026-11-30', causa=CAUSA)
    r = cliente.post(f'/api/planillas/contratos/{k}/prorrogas', headers=cabecera(token(cliente, a['admin'])), json={'hasta': '2027-05-31', 'causa': CAUSA})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'contrato inexistente'})


def test_sin_permiso_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    r = cliente.post(f'/api/planillas/contratos/{uuid.uuid4()}/prorrogas', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'hasta': '2027-05-31', 'causa': CAUSA})
    assert r.status_code == 403


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/planillas/contratos/{uuid.uuid4()}/prorrogas', headers=cabecera(token(cliente, e['admin'])), json={'hasta': '2027-02-30', 'causa': 'corta', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['hasta', 'causa', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/planillas/contratos/{uuid.uuid4()}/prorrogas', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
