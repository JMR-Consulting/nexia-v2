import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_resume_auditorias_salidas_saldo_y_facturas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.aprobada(cliente, url_admin_bd, e, t)
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/salidas", headers=cabecera(t), json={'guia': 'T001-10', 'emisor': 'taller', 'fecha': '2026-11-27',
                 'lineas': [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 20}]})
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/entrega", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'estado': 'aprobada', 'facturas': [], 'prendas': {'utiles': 74, 'despachadas': 20, 'facturadas': 0},
        'auditorias': [{'numero': 1, 'fecha': '2026-11-25', 'auditor': 'María Torres', 'muestra': 20, 'resultado': 'aprobada', 'observacion': None, 'defectos': []}],
        'salidas': [{'registro': 'GSC-1', 'guia': 'T001-10', 'emisor': 'taller', 'fecha': '2026-11-27', 'recibe': None, 'lineas': [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 20}]}],
        'saldo': [{'color': 'BLANCO', 'talla': 'L', 'utiles': 25, 'despachadas': 0, 'por_despachar': 25}, {'color': 'NEGRO', 'talla': 'S', 'utiles': 24, 'despachadas': 20, 'por_despachar': 4},
                  {'color': 'NEGRO', 'talla': 'M', 'utiles': 25, 'despachadas': 0, 'por_despachar': 25}]})


def test_orden_ajena_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    o = confeccion.orden(cliente, url_admin_bd, b, token(cliente, b['admin']))
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/entrega", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}/entrega')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
