import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/comercial/pedidos/{}/embarques'
CAJA = comercial.CAJA


def test_arma_el_packing_list_con_totales_y_valor_fob_por_linea(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.en_produccion(cliente, url_admin_bd, e, t)
    r = cliente.post(URL.format(p['id']), json={**comercial.EMBARQUE, 'contenedor': 'mscu1234567', 'cajas': [
        {**c, 'color': c['color'].lower()} for c in comercial.EMBARQUE['cajas']]}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (201, {
        'id': x['id'], 'registro': 'EMB-1', 'pedido_id': p['id'], 'pedido': 'PED-1', 'po_numero': 'PO-4501', 'cliente': 'Importadora del Norte S.A.C.', 'incoterm': 'FOB',
        'moneda': 'USD', 'fecha': '2026-12-28', 'puerto': 'Callao', 'destino': 'Miami', 'nave': 'MSC Lima', 'contenedor': 'MSCU1234567', 'flete': '0.00', 'seguro': '0.00',
        'dam': None, 'dam_numeracion': None, 'dam_embarque': None, 'estado': 'preparado', 'motivo_anulacion': None,
        'cajas': [{'desde': 1, 'hasta': 12, 'cajas': 12, 'estilo': 'POLO-B01', 'color': 'NEGRO', 'talla': 'S', 'prendas_caja': 25, 'prendas': 300, 'peso_neto': '5.200',
                   'peso_bruto': '5.800', 'largo': '60.0', 'ancho': '40.0', 'alto': '30.0'},
                  {'desde': 13, 'hasta': 32, 'cajas': 20, 'estilo': 'POLO-B01', 'color': 'NEGRO', 'talla': 'M', 'prendas_caja': 25, 'prendas': 500, 'peso_neto': '5.200',
                   'peso_bruto': '5.800', 'largo': '60.0', 'ancho': '40.0', 'alto': '30.0'}],
        'lineas': [{'estilo': 'POLO-B01', 'color': 'NEGRO', 'talla': 'S', 'cajas': 12, 'prendas': 300, 'precio': '4.2000', 'valor': '1260.00', 'fob': '1260.00'},
                   {'estilo': 'POLO-B01', 'color': 'NEGRO', 'talla': 'M', 'cajas': 20, 'prendas': 500, 'precio': '4.2000', 'valor': '2100.00', 'fob': '2100.00'}],
        'totales': {'cajas': 32, 'prendas': 800, 'peso_neto': '166.400', 'peso_bruto': '185.600', 'volumen': '2.304', 'valor': '3360.00', 'flete': '0.00',
                    'seguro': '0.00', 'fob': '3360.00'}})
    # Persistencia: documento EMB a nombre del cliente; el pedido sigue en producción hasta la DAM
    assert ejecutar(url_admin_bd, """SELECT d.estado, t.numero_documento, (SELECT count(*) FROM com_caja WHERE embarque_id = d.id), p.estado
                                     FROM documento d JOIN tercero t ON t.id = d.tercero_id JOIN com_embarque m ON m.documento_id = d.id
                                     JOIN com_pedido p ON p.documento_id = m.pedido_id WHERE d.id = %s""", (x['id'],)) == [('confirmado', '20100047218', 2, 'en_produccion')]


def test_con_cif_el_fob_resta_flete_y_seguro_prorrateados(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.en_produccion(cliente, url_admin_bd, e, t)
    ejecutar(url_admin_bd, "UPDATE com_pedido SET incoterm = 'CIF' WHERE documento_id = %s RETURNING 1", (p['id'],))
    r = cliente.post(URL.format(p['id']), json={**comercial.EMBARQUE, 'flete': '320.00', 'seguro': '16.80'}, headers=cabecera(t))
    assert (r.status_code, [x['fob'] for x in r.json()['lineas']], r.json()['totales']['fob']) == (201, ['1133.70', '1889.50'], '3023.20')
    r = cliente.post(URL.format(p['id']), json={**comercial.EMBARQUE, 'flete': '320.00', 'cajas': [{**CAJA, 'desde': 40, 'hasta': 40, 'estilo': 'CAM-22', 'color': 'AZUL',
                                                                                                    'talla': 'M'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'con Incoterm CIF se indica el seguro para obtener el valor FOB'})


def test_no_se_embarca_mas_de_lo_pedido_ni_se_repiten_cajas_del_pedido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    p = {'id': x['pedido_id']}
    r = cliente.post(URL.format(p['id']), json={**comercial.EMBARQUE, 'cajas': [{**CAJA, 'desde': 33, 'hasta': 33, 'estilo': 'POLO-B01', 'color': 'NEGRO', 'talla': 'S'}]},
                     headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'de POLO-B01 NEGRO S quedan 0 prendas por embarcar y el packing list trae 25'})
    r = cliente.post(URL.format(p['id']), json={**comercial.EMBARQUE, 'cajas': [{**CAJA, 'desde': 30, 'hasta': 37, 'estilo': 'POLO-B01', 'color': 'BLANCO', 'talla': 'L'}]},
                     headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'las cajas 30 a 32 ya están en otro embarque del pedido'})
    r = cliente.post(URL.format(p['id']), json={**comercial.EMBARQUE, 'cajas': [{**CAJA, 'desde': 33, 'hasta': 33, 'estilo': 'POLO-B01', 'color': 'ROJO', 'talla': 'S'}]},
                     headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'POLO-B01 ROJO S no está en el pedido'})
    r = cliente.post(URL.format(p['id']), json={**comercial.EMBARQUE, 'cajas': [{**CAJA, 'desde': 33, 'hasta': 40, 'estilo': 'POLO-B01', 'color': 'BLANCO', 'talla': 'L'}]},
                     headers=cabecera(t))
    assert (r.status_code, r.json()['totales']['prendas'], r.json()['registro']) == (201, 200, 'EMB-2')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_embarque WHERE pedido_id = %s', (p['id'],)) == [(2,)]


def test_pedido_en_negociacion_409_fecha_antes_de_la_aceptacion_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.aceptado(cliente, url_admin_bd, e, t)
    r = cliente.post(URL.format(p['id']), json={**comercial.EMBARQUE, 'fecha': '2026-11-04'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el embarque no puede ser anterior a la aceptación del pedido'})
    q = comercial.pedido(cliente, t, po_numero='PO-4502', lineas=comercial.MATRIZ)
    r = cliente.post(URL.format(q['id']), json=comercial.EMBARQUE, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el pedido PED-2 está negociacion: se embarca el pedido aceptado, en producción o embarcado en parte'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_embarque WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_cajas_cruzadas_pesos_y_formatos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.aceptado(cliente, url_admin_bd, e, t)
    c = {**CAJA, 'estilo': 'POLO-B01', 'color': 'NEGRO', 'talla': 'S'}
    for cuerpo in ({**comercial.EMBARQUE, 'cajas': [{**c, 'desde': 1, 'hasta': 5}, {**c, 'desde': 5, 'hasta': 6, 'talla': 'M'}]},
                   {**comercial.EMBARQUE, 'cajas': [{**c, 'desde': 5, 'hasta': 1}]}, {**comercial.EMBARQUE, 'cajas': [{**c, 'desde': 1, 'hasta': 1, 'peso_bruto': '5.000'}]},
                   {**comercial.EMBARQUE, 'contenedor': 'MSC-12345'}, {**comercial.EMBARQUE, 'cajas': []}, {**comercial.EMBARQUE, 'flete': '-1'},
                   {**comercial.EMBARQUE, 'dam': '118-2026-40-012345'}, {k: v for k, v in comercial.EMBARQUE.items() if k != 'destino'}):
        r = cliente.post(URL.format(p['id']), json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), str(cuerpo)[:100]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_embarque WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    p = comercial.aceptado(cliente, url_admin_bd, e, t)
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.post(URL.format(i), json=comercial.EMBARQUE, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'pedido inexistente'})
    r = cliente.post(URL.format(p['id']), json=comercial.EMBARQUE, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(URL.format(p['id']), json=comercial.EMBARQUE).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_embarque WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_con_tolerancia_del_cliente_se_embarca_hasta_su_porcentaje_sobre_lo_pedido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    ejecutar(url_admin_bd, """INSERT INTO com_tolerancia_cliente (empresa_id, cliente_id, porcentaje)
                              SELECT %s, id, 5 FROM tercero WHERE empresa_id = %s AND numero_documento = '20100047218' RETURNING 1""", (e['id'], e['id']))
    url = URL.format(x['pedido_id'])
    # NEGRO S: 300 pedidas y 300 embarcadas; con 5 % el tope es 315: entran 15 más, no 25
    r = cliente.post(url, json={**comercial.EMBARQUE, 'cajas': [{**CAJA, 'desde': 33, 'hasta': 33, 'estilo': 'POLO-B01', 'color': 'NEGRO', 'talla': 'S'}]},
                     headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'de POLO-B01 NEGRO S quedan 15 prendas por embarcar (con el 5.00 % de tolerancia del cliente) y el packing list trae 25'})
    r = cliente.post(url, json={**comercial.EMBARQUE, 'cajas': [{**CAJA, 'desde': 33, 'hasta': 33, 'prendas_caja': 15, 'estilo': 'POLO-B01', 'color': 'NEGRO', 'talla': 'S'}]},
                     headers=cabecera(t))
    assert (r.status_code, r.json()['totales']['prendas']) == (201, 15)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_embarque WHERE pedido_id = %s', (x['pedido_id'],)) == [(2,)]
