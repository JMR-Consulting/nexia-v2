import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CUERPO = {k: v for k, v in comercial.PEDIDO.items() if k != 'ruc_cliente'}
ANTERIOR = {'po_numero': 'PO-4501', 'po_fecha': '2026-11-02', 'incoterm': 'FOB', 'puerto': 'Callao', 'moneda': 'USD', 'embarque': '2027-01-15',
            'condiciones': 'Pago a 60 días de la fecha de embarque; tolerancia de cantidad 3%',
            'lineas': [{'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'M', 'cantidad': 1200, 'precio': '6.5000'},
                       {'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'L', 'cantidad': 800, 'precio': '6.5000'}]}


def test_revision_negociada_guarda_lo_anterior_con_su_motivo_y_reemplaza_el_pedido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = comercial.pedido(cliente, t)
    r = cliente.put(f"/api/comercial/pedidos/{p['id']}", json={**CUERPO, 'incoterm': 'CIF', 'puerto': 'Miami', 'embarque': '2027-01-30', 'motivo': 'Cliente pide CIF y baja precio',
                                                              'lineas': [{**comercial.LINEAS[0], 'precio': '6.2500'}, {**comercial.LINEAS[1], 'cantidad': 1000, 'precio': '6.2500'},
                                                                         {**comercial.LINEAS[1], 'talla': 'XL', 'cantidad': 300, 'precio': '6.7500'}]}, headers=cabecera(t))
    registrado = ejecutar(url_admin_bd, 'SELECT registrado::text FROM com_pedido_revision WHERE pedido_id = %s', (p['id'],))[0][0]
    assert (r.status_code, r.json()) == (200, {**{k: v for k, v in p.items() if k not in ('lineas', 'produccion', 'embarques', 'revisiones')}, 'incoterm': 'CIF', 'puerto': 'Miami',
                                               'embarque': '2027-01-30', 'revision': 1, 'prendas': 2500, 'valor': '15775.00',
                                               'lineas': [{'linea': 1, 'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'M',
                                                           'cantidad': 1200, 'precio': '6.2500', 'importe': '7500.00'},
                                                          {'linea': 2, 'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'L',
                                                           'cantidad': 1000, 'precio': '6.2500', 'importe': '6250.00'},
                                                          {'linea': 3, 'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'XL',
                                                           'cantidad': 300, 'precio': '6.7500', 'importe': '2025.00'}],
                                               'revisiones': [{'revision': 1, 'registrado': registrado, 'usuario': 'Administrador',
                                                               'motivo': 'Cliente pide CIF y baja precio', 'anterior': ANTERIOR}], 'produccion': [], 'embarques': []})
    # Persistencia: una revisión, tres líneas vigentes; el documento no cambia
    assert ejecutar(url_admin_bd, """SELECT (SELECT count(*) FROM com_pedido_revision WHERE pedido_id = %s), (SELECT count(*) FROM com_pedido_linea WHERE pedido_id = %s),
                                            (SELECT fecha_operativa::text FROM documento WHERE id = %s)""", (p['id'], p['id'], p['id'])) == [(1, 3, '2026-11-02')]


def test_segunda_revision_numera_y_no_toca_otros_pedidos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = comercial.pedido(cliente, t)
    q = comercial.pedido(cliente, t, po_numero='PO-4502')
    cliente.put(f"/api/comercial/pedidos/{p['id']}", json={**CUERPO, 'embarque': '2027-02-01', 'motivo': 'Primera'}, headers=cabecera(t))
    r = cliente.put(f"/api/comercial/pedidos/{p['id']}", json={**CUERPO, 'embarque': '2027-02-10', 'motivo': 'Segunda'}, headers=cabecera(t))
    assert (r.status_code, r.json()['revision'], [(x['revision'], x['motivo'], x['anterior']['embarque']) for x in r.json()['revisiones']]) == (
        200, 2, [(2, 'Segunda', '2027-02-01'), (1, 'Primera', '2027-01-15')])
    assert cliente.get(f"/api/comercial/pedidos/{q['id']}", headers=cabecera(t)).json() == q


def test_sin_cambios_409_y_po_de_otro_pedido_del_cliente_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = comercial.pedido(cliente, t)
    comercial.pedido(cliente, t, po_numero='PO-4502')
    r = cliente.put(f"/api/comercial/pedidos/{p['id']}", json={**CUERPO, 'motivo': 'Nada'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CAMBIOS', 'mensaje': 'la revisión no cambia nada del pedido'})
    r = cliente.put(f"/api/comercial/pedidos/{p['id']}", json={**CUERPO, 'po_numero': 'PO-4502', 'motivo': 'Renumerar'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la PO PO-4502 de Importadora del Norte S.A.C. ya está registrada en PED-2'})
    assert ejecutar(url_admin_bd, 'SELECT revision, po_numero FROM com_pedido WHERE documento_id = %s', (p['id'],)) == [(0, 'PO-4501')]


def test_pedido_aceptado_ya_no_se_revisa_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = comercial.pedido(cliente, t)
    cliente.post(f"/api/comercial/pedidos/{p['id']}/aceptacion", json={'fecha': '2026-11-05'}, headers=cabecera(t))
    r = cliente.put(f"/api/comercial/pedidos/{p['id']}", json={**CUERPO, 'embarque': '2027-03-01', 'motivo': 'Tarde'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el pedido PED-1 está aceptado: solo se revisa en negociación'})
    assert ejecutar(url_admin_bd, 'SELECT embarque::text, revision FROM com_pedido WHERE documento_id = %s', (p['id'],)) == [('2027-01-15', 0)]


def test_sin_motivo_campo_extra_o_uuid_invalido_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = comercial.pedido(cliente, t)
    for cuerpo in (CUERPO, {**CUERPO, 'motivo': 'ok'}, {**CUERPO, 'motivo': 'Cambio', 'ruc_cliente': '20100047218'}):
        r = cliente.put(f"/api/comercial/pedidos/{p['id']}", json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    r = cliente.put('/api/comercial/pedidos/no-es-uuid', json={**CUERPO, 'motivo': 'Cambio'}, headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')


def test_otra_empresa_404_rol_consulta_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    p = comercial.pedido(cliente, token(cliente, e['admin']))
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    cuerpo = {**CUERPO, 'embarque': '2027-02-01', 'motivo': 'Cambio'}
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.put(f'/api/comercial/pedidos/{i}', json=cuerpo, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'pedido inexistente'})
    r = cliente.put(f"/api/comercial/pedidos/{p['id']}", json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.put(f"/api/comercial/pedidos/{p['id']}", json=cuerpo).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT revision FROM com_pedido WHERE documento_id = %s', (p['id'],)) == [(0,)]
