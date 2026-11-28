import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_observada_con_descuento_del_cliente_al_costurero_y_luego_aprobada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.con_cupones(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/auditorias", headers=cabecera(t), json={'fecha': '2026-11-24', 'auditor': 'María Torres', 'muestra': 20,
                     'resultado': 'observada', 'observacion': 'Costuras abiertas en talla M', 'defectos': [
                         {'codigo': '0001002013', 'cantidad': 2, 'defecto': 'costura_salida', 'accion': 'reproceso', 'importe_cliente': '2.60'}]})
    assert (r.status_code, r.json()['estado'], r.json()['auditorias']) == (201, 'observada', [
        {'numero': 1, 'fecha': '2026-11-24', 'auditor': 'María Torres', 'muestra': 20, 'resultado': 'observada', 'observacion': 'Costuras abiertas en talla M',
         'defectos': [{'paquete': 2, 'tramo': 'Cerrar costados', 'cobrador': 'Ana', 'cantidad': 2, 'defecto': 'costura_salida', 'accion': 'reproceso', 'importe_cliente': '2.60'}]}])
    previa = cliente.get('/api/confeccion/planillas/previa', params={'desde': '2026-11-16', 'hasta': '2026-11-28'}, headers=cabecera(t)).json()
    assert (previa['lineas'][0]['nombre'], previa['lineas'][0]['descuento_defectos']) == ('Ana', '2.60')
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/auditorias", headers=cabecera(t), json={'fecha': '2026-11-26', 'auditor': 'María Torres', 'muestra': 20, 'resultado': 'aprobada'})
    assert (r.status_code, r.json()['estado'], [a['numero'] for a in r.json()['auditorias']]) == (201, 'aprobada', [1, 2])
    assert ejecutar(url_admin_bd, "SELECT origen, importe_cliente::text FROM conf_defecto WHERE orden_id = %s", (o['id'],)) == [('cliente', '2.60')]


def test_sin_costura_o_cupon_de_otra_orden_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/auditorias", headers=cabecera(t), json={'fecha': '2026-11-24', 'auditor': 'María', 'muestra': 5, 'resultado': 'aprobada'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden está recibida: la auditoría va con la costura en proceso u observada'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_auditoria WHERE orden_id = %s', (o['id'],)) == [(0,)]


def test_cupon_sin_cobrar_no_registra_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.con_cupones(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/auditorias", headers=cabecera(t), json={'fecha': '2026-11-24', 'auditor': 'María', 'muestra': 5, 'resultado': 'observada',
                     'defectos': [{'codigo': '0001003011', 'cantidad': 1, 'defecto': 'mancha', 'accion': 'segunda'}]})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_COBRO', 'mensaje': 'el cupón 0001-003-01-1 aún no está registrado: no se sabe quién lo cosió'})
    assert ejecutar(url_admin_bd, 'SELECT count(*), max(o.estado) FROM conf_auditoria a RIGHT JOIN conf_orden o ON o.documento_id = a.orden_id WHERE o.documento_id = %s', (o['id'],)) == [
        (1, 'en_proceso')]


def test_el_digitador_no_registra_auditorias(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.con_cupones(cliente, url_admin_bd, e, token(cliente, e['admin']))
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/auditorias", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'digitador'))),
                     json={'fecha': '2026-11-24', 'auditor': 'María', 'muestra': 5, 'resultado': 'aprobada'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/auditorias', headers=cabecera(token(cliente, e['admin'])),
                     json={'fecha': '2026-11-24', 'auditor': '', 'muestra': 0, 'resultado': 'rechazada', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['auditor', 'muestra', 'resultado', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/auditorias', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
