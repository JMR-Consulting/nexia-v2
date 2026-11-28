import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _pedida(cliente, url, e, t):
    o = confeccion.recibida(cliente, url, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/reposiciones", headers=cabecera(t), json={'fecha': '2026-11-29', 'lineas': [
        {'paquete': 1, 'pieza': 'manga', 'motivo': 'fallada', 'cantidad': 1}, {'paquete': 2, 'pieza': 'cuello', 'motivo': 'faltante', 'cantidad': 3}]}).json()
    return o, r


def test_la_llegada_suma_al_paquete_y_atiende_la_solicitud(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o, s = _pedida(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/reposiciones/{s['id']}/entregas", headers=cabecera(t), json={'guia': 'eg01-77', 'fecha': '2026-11-30', 'lineas': [
        {'linea': 1, 'cantidad': 1}, {'linea': 2, 'cantidad': 2}]})
    assert (r.status_code, r.json()['estado'], r.json()['entregas'], [(x['recibida'], x['pendiente']) for x in r.json()['lineas']]) == (
        201, 'parcial', [{'guia': 'EG01-77', 'fecha': '2026-11-30'}], [(1, 0), (2, 1)])
    r = cliente.post(f"/api/confeccion/reposiciones/{s['id']}/entregas", headers=cabecera(t), json={'guia': 'EG01-78', 'fecha': '2026-12-01', 'lineas': [{'linea': 2, 'cantidad': 1}]})
    assert (r.status_code, r.json()['estado']) == (201, 'atendida')
    assert ejecutar(url_admin_bd, 'SELECT numero, recibidas - falladas - faltantes + repuestas FROM conf_paquete WHERE orden_id = %s ORDER BY numero', (o['id'],)) == [
        (1, 25), (2, 25), (3, 25)]


def test_no_recibe_mas_de_lo_pedido_ni_repite_la_guia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o, s = _pedida(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/reposiciones/{s['id']}/entregas", headers=cabecera(t), json={'guia': 'EG01-77', 'fecha': '2026-11-30', 'lineas': [{'linea': 2, 'cantidad': 4}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'a la línea 2 le faltan 3 piezas'})
    r = cliente.post(f"/api/confeccion/reposiciones/{s['id']}/entregas", headers=cabecera(t), json={'guia': 'EG01-77', 'fecha': '2026-11-30', 'lineas': [{'linea': 5, 'cantidad': 1}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la línea 5 no es de la solicitud SRP-1'})
    cliente.post(f"/api/confeccion/reposiciones/{s['id']}/entregas", headers=cabecera(t), json={'guia': 'EG01-77', 'fecha': '2026-11-30', 'lineas': [{'linea': 2, 'cantidad': 1}]})
    r = cliente.post(f"/api/confeccion/reposiciones/{s['id']}/entregas", headers=cabecera(t), json={'guia': 'EG01-77', 'fecha': '2026-11-30', 'lineas': [{'linea': 2, 'cantidad': 1}]})
    assert (r.status_code, r.json()['codigo']) == (409, 'DUPLICADO')
    assert ejecutar(url_admin_bd, 'SELECT sum(repuestas) FROM conf_paquete WHERE orden_id = %s', (o['id'],)) == [(1,)]


def test_sin_permiso_o_solicitud_ajena(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    o, s = _pedida(cliente, url_admin_bd, a, token(cliente, a['admin']))
    cuerpo = {'guia': 'EG01-77', 'fecha': '2026-11-30', 'lineas': [{'linea': 1, 'cantidad': 1}]}
    r = cliente.post(f"/api/confeccion/reposiciones/{s['id']}/entregas", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, a['id'], 'consulta'))), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(f"/api/confeccion/reposiciones/{s['id']}/entregas", headers=cabecera(token(cliente, b['admin'])), json=cuerpo)
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'solicitud de reposición inexistente'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/confeccion/reposiciones/{uuid.uuid4()}/entregas', headers=cabecera(token(cliente, e['admin'])), json={'guia': 'X', 'fecha': '2026-11-30', 'lineas': []})
    assert [x['campo'] for x in r.json()['detalle']] == ['guia', 'lineas']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/confeccion/reposiciones/{uuid.uuid4()}/entregas', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
