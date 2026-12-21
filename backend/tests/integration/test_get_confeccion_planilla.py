import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token


def test_devuelve_la_planilla_con_sus_lineas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    confeccion.con_planillas(url_admin_bd, e)
    p = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json={'desde': '2026-11-16', 'hasta': '2026-11-21'}).json()
    r = cliente.get(f"/api/confeccion/planillas/{p['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'id': p['id'], 'registro': 'PLD-1', 'desde': '2026-11-16', 'hasta': '2026-11-21', 'total': '14.70', 'costureros': 1, 'lineas': [
        {'ficha': 1, 'codigo': 'O1', 'nombre': 'Ana', 'dni': '40000001', 'horas': '0.00', 'cupones': 2, 'prendas': 49, 'minutos': '98.000', 'destajo': '14.70', 'parte_modulo': '0.00',
         'descuento_defectos': '0.00', 'descuentos': '0.00', 'adelantos': '0.00', 'neto': '14.70', 'eficiencia': None}]})


def test_planilla_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    t = token(cliente, b['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, b, t)
    confeccion.con_planillas(url_admin_bd, b)
    p = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json={'desde': '2026-11-16', 'hasta': '2026-11-21'}).json()
    r = cliente.get(f"/api/confeccion/planillas/{p['id']}", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'planilla inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/planillas/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
