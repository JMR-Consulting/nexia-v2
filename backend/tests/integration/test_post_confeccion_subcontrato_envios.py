import uuid

from tests.integration.utils import compras, confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

RUC = '20512345671'


def _servicio(cliente, url, e, t):
    o = confeccion.orden(cliente, url, e, t)
    compras.maestros(url, e, RUC)
    s = cliente.post(f"/api/confeccion/ordenes/{o['id']}/subcontratos", headers=cabecera(t), json={'ruc': RUC, 'servicio': 'Bordado de logo', 'precio': '0.3500'}).json()
    return o, s['subcontratos'][0]['id']


def test_envia_prendas_al_taller_con_su_guia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o, sid = _servicio(cliente, url_admin_bd, e, t)
    r = cliente.post(f'/api/confeccion/subcontratos/{sid}/envios', headers=cabecera(t), json={'fecha': '2026-11-29', 'cantidad': 600, 'guia': 'T001-15'})
    x = r.json()['subcontratos'][0]
    assert (r.status_code, x['enviadas'], x['en_taller'], x['movimientos']) == (201, 600, 600, [
        {'tipo': 'envio', 'fecha': '2026-11-29', 'buenas': 600, 'defectuosas': 0, 'guia': 'T001-15'}])
    assert ejecutar(url_admin_bd, 'SELECT tipo, buenas FROM conf_subcontrato_movimiento WHERE empresa_id = %s', (e['id'],)) == [('envio', 600)]


def test_no_envia_mas_prendas_que_las_de_la_orden(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o, sid = _servicio(cliente, url_admin_bd, e, t)
    cliente.post(f'/api/confeccion/subcontratos/{sid}/envios', headers=cabecera(t), json={'fecha': '2026-11-29', 'cantidad': 900})
    r = cliente.post(f'/api/confeccion/subcontratos/{sid}/envios', headers=cabecera(t), json={'fecha': '2026-11-30', 'cantidad': 101})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la orden tiene 1000 prendas y ya se enviaron 900 a Proveedor S.A.C. para Bordado de logo'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_subcontrato_movimiento WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_servicio_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    confeccion.activar(url_admin_bd, b)
    _, sid = _servicio(cliente, url_admin_bd, b, token(cliente, b['admin']))
    r = cliente.post(f'/api/confeccion/subcontratos/{sid}/envios', headers=cabecera(token(cliente, a['admin'])), json={'fecha': '2026-11-29', 'cantidad': 1})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'servicio de taller externo inexistente'})


def test_sin_permiso_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.post(f'/api/confeccion/subcontratos/{uuid.uuid4()}/envios', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                     json={'fecha': '2026-11-29', 'cantidad': 1})
    assert r.status_code == 403


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/confeccion/subcontratos/{uuid.uuid4()}/envios', headers=cabecera(token(cliente, e['admin'])),
                     json={'fecha': 'hoy', 'cantidad': 0, 'guia': 'T-1-A', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['fecha', 'cantidad', 'guia', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/confeccion/subcontratos/{uuid.uuid4()}/envios', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
