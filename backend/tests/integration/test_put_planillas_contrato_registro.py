import uuid

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

CAUSA = 'Incremento coyuntural de pedidos de exportación de la campaña 2027.'


def test_registra_la_presentacion_del_contrato_y_de_su_prorroga(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-06-01', modalidad='necesidad_mercado', fin='2026-11-30', causa=CAUSA)
    cliente.post(f'/api/planillas/contratos/{k}/prorrogas', headers=cabecera(t), json={'hasta': '2027-05-31', 'causa': CAUSA})
    r = cliente.put(f'/api/planillas/contratos/{k}/registro', headers=cabecera(t), json={'fecha': '2026-06-10'})
    assert (r.status_code, r.json()['registro_aat']) == (200, '2026-06-10')
    r = cliente.put(f'/api/planillas/contratos/{k}/registro', headers=cabecera(t), json={'fecha': '2026-12-05', 'prorroga': 1})
    assert (r.status_code, r.json()['detalle_prorrogas'][0]['registro_aat']) == (200, '2026-12-05')
    r = cliente.put(f'/api/planillas/contratos/{k}/registro', headers=cabecera(t), json={'fecha': '2026-12-05', 'prorroga': 7})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'el contrato no tiene la prórroga 7'})
    assert ejecutar(url_admin_bd, 'SELECT registro_aat::text FROM pla_contrato WHERE id = %s', (k,)) == [('2026-06-10',)]


def test_indeterminado_o_fecha_anterior_al_contrato_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    i = planillas.contrato(url_admin_bd, e, '42345678', 'Luis Quispe')
    r = cliente.put(f'/api/planillas/contratos/{i}/registro', headers=cabecera(t), json={'fecha': '2026-06-10'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el contrato a plazo indeterminado no se presenta a la Autoridad de Trabajo'})
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', ingreso='2026-06-01', modalidad='necesidad_mercado', fin='2026-11-30', causa=CAUSA)
    r = cliente.put(f'/api/planillas/contratos/{k}/registro', headers=cabecera(t), json={'fecha': '2026-05-31'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la presentación no puede ser anterior al contrato (2026-06-01)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_contrato WHERE empresa_id = %s AND registro_aat IS NOT NULL', (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(f'/api/planillas/contratos/{uuid.uuid4()}/registro', headers=cabecera(token(cliente, e['admin'])), json={'fecha': 'ayer', 'prorroga': 0, 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['fecha', 'prorroga', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.put(f'/api/planillas/contratos/{uuid.uuid4()}/registro', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
