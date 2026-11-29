import uuid

from tests.integration.utils import compras, confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

RUC = '20512345671'
SERVICIO = {'ruc': RUC, 'servicio': 'Bordado de logo', 'precio': '0.3500'}


def test_registra_el_servicio_del_taller_externo_en_la_orden(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    compras.maestros(url_admin_bd, e, RUC)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/subcontratos", headers=cabecera(t), json=SERVICIO)
    x = r.json()
    assert (r.status_code, x) == (201, {'subcontratos': [{'id': x['subcontratos'][0]['id'], 'ruc': RUC, 'taller': 'Proveedor S.A.C.', 'servicio': 'Bordado de logo',
        'precio': '0.3500', 'enviadas': 0, 'recibidas': 0, 'defectuosas': 0, 'en_taller': 0, 'valor_recibido': '0.00', 'movimientos': []}],
        'talleres': [{'ruc': RUC, 'taller': 'Proveedor S.A.C.', 'recibidas': 0, 'valor_recibido': '0.00', 'facturado': '0.00', 'por_facturar': '0.00', 'alertas': []}],
        'facturas': []})
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/subcontratos", headers=cabecera(t), json={**SERVICIO, 'servicio': 'BORDADO DE LOGO'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la orden ya tiene el servicio «BORDADO DE LOGO» con ese taller'})
    assert ejecutar(url_admin_bd, 'SELECT servicio, precio::text FROM conf_subcontrato WHERE empresa_id = %s', (e['id'],)) == [('Bordado de logo', '0.3500')]


def test_taller_sin_registrar_u_orden_cerrada_no_se_acepta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/subcontratos", headers=cabecera(t), json=SERVICIO)
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f'no hay un proveedor con RUC {RUC}: regístrelo en Terceros'})
    compras.maestros(url_admin_bd, e, RUC)
    ejecutar(url_admin_bd, "UPDATE conf_orden SET estado = 'cerrada' WHERE documento_id = %s RETURNING 1", (o['id'],))
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/subcontratos", headers=cabecera(t), json=SERVICIO)
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden está cerrada'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_subcontrato WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_orden_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    confeccion.activar(url_admin_bd, b)
    o = confeccion.orden(cliente, url_admin_bd, b, token(cliente, b['admin']))
    r = cliente.post(f"/api/confeccion/ordenes/{o['id']}/subcontratos", headers=cabecera(token(cliente, a['admin'])), json=SERVICIO)
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})


def test_sin_permiso_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/subcontratos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=SERVICIO)
    assert r.status_code == 403


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/subcontratos', headers=cabecera(token(cliente, e['admin'])),
                     json={'ruc': '30512345671', 'servicio': 'x', 'precio': '0', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['ruc', 'servicio', 'precio', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/confeccion/ordenes/{uuid.uuid4()}/subcontratos', json=SERVICIO)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
