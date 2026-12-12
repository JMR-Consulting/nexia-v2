import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/comercial/drawback/solicitudes'


def _asiento(url, doc):
    return ejecutar(url, """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento_linea l JOIN asiento a ON a.id = l.asiento_id JOIN evento v ON v.id = a.evento_id
                            JOIN cuenta c ON c.id = l.cuenta_id WHERE v.documento_id = %s ORDER BY l.orden""", (doc,))


def test_numera_la_solicitud_provisiona_el_drawback_y_lo_lleva_a_la_cartera(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarcado(cliente, url_admin_bd, e, t)
    i = comercial.insumo(cliente, url_admin_bd, e, t)
    r = cliente.post(URL, json={**comercial.SOLICITUD, 'lineas': [{**comercial.LINEA_DRAWBACK, 'embarque_id': x['id'], 'insumos': [i]}]}, headers=cabecera(t))
    s = r.json()
    # 3 % de US$ 3,360.00 = 100.80 (el 50 % del costo, 1,250.00, no limita); al 3.75: S/ 378.00
    assert (r.status_code, s) == (201, {'id': s['id'], 'registro': 'SDR-1', 'solicitud': '118-2026-13-000123', 'fecha': '2026-12-01', 'tasa': '3.00', 'tipo_cambio': '3.7500',
                                        'estado': 'numerada', 'resolucion': None, 'fecha_resolucion': None, 'aprobado': None, 'fob': '3360.00', 'restitucion': '100.80',
                                        'soles': '378.00', 'lineas': [{'embarque_id': x['id'], 'embarque': 'EMB-1', 'dam': '118-2026-40-012345', 'dam_embarque': '2026-11-21',
                                                                       'subpartida': '6109100031', 'fob': '3360.00', 'costo_produccion': '2500.00', 'por_encargo': False,
                                                                       'restitucion': '100.80', 'insumos': [{'dam': '118-2026-10-054321', 'numeracion': '2026-10-15',
                                                                                                             'serie': 1, 'descripcion': 'Hilado de algodón peinado 30/1',
                                                                                                             'ad_valorem': '45.00', 'vale_id': i['vale_id'], 'vale': 'VS-1'}]}]})
    assert _asiento(url_admin_bd, s['id']) == [('169902', '378.00', '0.00'), ('759903', '0.00', '378.00')]
    assert ejecutar(url_admin_bd, """SELECT d.clase, d.comprobante, t.numero_documento, d.total::text FROM tes_documento d JOIN tercero t ON t.id = d.tercero_id
                                     WHERE d.id = %s""", (s['id'],)) == [('drawback', 'DRAWBACK 118-2026-13-000123', '20131312955', '378.00')]


def test_el_tope_del_50_por_ciento_del_costo_de_produccion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarcado(cliente, url_admin_bd, e, t)
    i = comercial.insumo(cliente, url_admin_bd, e, t)
    s = comercial.drawback(cliente, t, x['id'], i, lineas=[{**comercial.LINEA_DRAWBACK, 'embarque_id': x['id'], 'costo_produccion': '150.00', 'insumos': [i]}])
    assert (s['restitucion'], s['soles']) == ('75.00', '281.25')


def test_reglas_de_fecha_plazo_tasa_duplicado_estado_y_moneda(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarcado(cliente, url_admin_bd, e, t)
    i = comercial.insumo(cliente, url_admin_bd, e, t)
    pedir = lambda emb=x['id'], **c: cliente.post(URL, json={**comercial.SOLICITUD, 'lineas': [{**comercial.LINEA_DRAWBACK, 'embarque_id': emb, 'insumos': [i]}], **c},
                                                  headers=cabecera(t))
    r = pedir(fecha='2026-11-20')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la solicitud es anterior al embarque EMB-1 (2026-11-21)'})
    ejecutar(url_admin_bd, "UPDATE com_embarque SET dam_numeracion = '2026-01-02', dam_embarque = '2026-01-02' WHERE documento_id = %s RETURNING 1", (x['id'],))
    # 180 días hábiles desde el 02/01/2026 vencen el 24/09/2026
    r = pedir(fecha='2026-09-25')
    assert (r.status_code, r.json()) == (409, {'codigo': 'PLAZO', 'mensaje': 'el plazo del embarque EMB-1 venció el 2026-09-24 (180 días hábiles desde el embarque del 2026-01-02)'})
    ejecutar(url_admin_bd, "UPDATE com_embarque SET dam_numeracion = '2026-11-20', dam_embarque = '2026-11-21' WHERE documento_id = %s RETURNING 1", (x['id'],))
    ejecutar(url_admin_bd, 'DELETE FROM com_drawback_tasa WHERE empresa_id = %s RETURNING 1', (e['id'],))
    r = pedir()
    assert (r.status_code, r.json()) == (409, {'codigo': 'CONFIGURACION', 'mensaje': 'no hay tasa de restitución vigente al 2026-12-01: regístrela en las tasas del drawback'})
    assert cliente.post('/api/comercial/drawback/tasas', json={'desde': '2026-01-01', 'tasa': '3.00', 'norma': 'D.S. 104-95-EF'}, headers=cabecera(t)).status_code == 201
    ejecutar(url_admin_bd, "UPDATE com_pedido SET moneda = 'PEN' WHERE empresa_id = %s RETURNING 1", (e['id'],))
    r = pedir()
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el embarque EMB-1 está en PEN: el drawback se calcula sobre el FOB en dólares'})
    ejecutar(url_admin_bd, "UPDATE com_pedido SET moneda = 'USD' WHERE empresa_id = %s RETURNING 1", (e['id'],))
    assert pedir().status_code == 201
    r = pedir(solicitud='118-2026-13-000124')
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'el embarque EMB-1 ya está en la solicitud 118-2026-13-000123'})
    r = pedir()
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'la solicitud 118-2026-13-000123 ya está registrada'})
    y = cliente.post(f"/api/comercial/pedidos/{x['pedido_id']}/embarques", json={**comercial.EMBARQUE, 'contenedor': 'MSCU7654321', 'cajas': [
        {**comercial.CAJA, 'desde': 33, 'hasta': 40, 'estilo': 'POLO-B01', 'color': 'BLANCO', 'talla': 'L'}]}, headers=cabecera(t)).json()
    r = pedir(y['id'], solicitud='118-2026-13-000125')
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el embarque EMB-2 no está embarcado con su DAM'})
    assert ejecutar(url_admin_bd, 'SELECT solicitud FROM com_drawback WHERE empresa_id = %s', (e['id'],)) == [('118-2026-13-000123',)]


def test_tope_anual_de_20_millones_de_fob_por_subpartida(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarcado(cliente, url_admin_bd, e, t)
    i = comercial.insumo(cliente, url_admin_bd, e, t)
    comercial.drawback(cliente, t, x['id'], i)
    ejecutar(url_admin_bd, 'UPDATE com_drawback_linea SET fob = 19999500 WHERE embarque_id = %s RETURNING 1', (x['id'],))
    y = cliente.post(f"/api/comercial/pedidos/{x['pedido_id']}/embarques", json={**comercial.EMBARQUE, 'contenedor': 'MSCU7654321', 'cajas': [
        {**comercial.CAJA, 'desde': 33, 'hasta': 40, 'estilo': 'POLO-B01', 'color': 'BLANCO', 'talla': 'L'}]}, headers=cabecera(t)).json()
    assert cliente.put(f"/api/comercial/embarques/{y['id']}/dam", json={**comercial.DAM_DRAWBACK, 'dam': '118-2026-40-012346'}, headers=cabecera(t)).status_code == 200
    # EMB-2: 200 prendas a US$ 4.20 = 840.00; con los 19,999,500.00 ya pedidos la subpartida pasaría el tope
    r = cliente.post(URL, json={**comercial.SOLICITUD, 'solicitud': '118-2026-13-000124', 'lineas': [{**comercial.LINEA_DRAWBACK, 'embarque_id': y['id'], 'insumos': [i]}]},
                     headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'TOPE', 'mensaje': 'la subpartida 6109100031 llegaría a US$ 20,000,340.00 de FOB en 2026: el tope anual es US$ 20,000,000.00'})
    r = cliente.post(URL, json={**comercial.SOLICITUD, 'solicitud': '118-2026-13-000124', 'lineas': [{**comercial.LINEA_DRAWBACK, 'embarque_id': y['id'], 'subpartida': '6109100039',
                                                                                                    'insumos': [i]}]},
                     headers=cabecera(t))
    assert (r.status_code, r.json()['restitucion']) == (201, '25.20')


def test_cuerpo_invalido_422_embarque_inexistente_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarcado(cliente, url_admin_bd, e, t)
    ins = {**comercial.INSUMO, 'vale_id': str(uuid.uuid4())}
    linea = {**comercial.LINEA_DRAWBACK, 'embarque_id': x['id'], 'insumos': [ins]}
    # la DAM de importación debe ser de importación para el consumo (régimen 10, no admisión temporal 20) y con ad valorem pagado
    for cambio in ({'solicitud': 'abc'}, {'tipo_cambio': '0'}, {'fecha': '2026-13-01'}, {'lineas': []}, {'lineas': [linea, linea]},
                   {'lineas': [{**linea, 'subpartida': '61091000'}]}, {'lineas': [{**linea, 'costo_produccion': '0'}]}, {'lineas': [{**linea, 'insumos': []}]},
                   {'lineas': [{**linea, 'insumos': [{**ins, 'dam': '118-2026-20-054321'}]}]}, {'lineas': [{**linea, 'insumos': [{**ins, 'ad_valorem': '0'}]}]},
                   {'lineas': [{**linea, 'insumos': [{**ins, 'vale_id': 'x'}]}]}, {'lineas': [{**linea, 'insumos': [{k: v for k, v in ins.items() if k != 'serie'}]}]},
                   {'lineas': [{**linea, 'insumo': 'DAM 118-2026-10-054321'}]}, {'lineas': [{**linea, 'embarque_id': 'x'}]}, {'x': 1}):
        r = cliente.post(URL, json={**comercial.SOLICITUD, 'lineas': [linea], **cambio}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cambio
    r = cliente.post(URL, json={**comercial.SOLICITUD, 'lineas': [{**linea, 'embarque_id': str(uuid.uuid4())}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'embarque inexistente'})
    r = cliente.post(URL, json={**comercial.SOLICITUD, 'lineas': [linea]}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(URL, json={**comercial.SOLICITUD, 'lineas': [linea]}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_drawback WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_insumo_importado_dentro_de_36_meses_y_consumido_con_vale_de_almacen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarcado(cliente, url_admin_bd, e, t)
    i = comercial.insumo(cliente, url_admin_bd, e, t)
    pedir = lambda *ins: cliente.post(URL, json={**comercial.SOLICITUD, 'lineas': [{**comercial.LINEA_DRAWBACK, 'embarque_id': x['id'], 'insumos': list(ins)}]},
                                      headers=cabecera(t))
    r = pedir(i, {**i, 'descripcion': 'Otra descripción'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la serie 1 de la DAM 118-2026-10-054321 se repite en el embarque EMB-1'})
    r = pedir({**i, 'numeracion': '2026-11-22'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la DAM de importación 118-2026-10-054321 es posterior al embarque EMB-1 (2026-11-21)'})
    # embarque del 21/11/2026: el insumo vale si la DAM de importación se numeró desde el 21/11/2023
    r = pedir({**i, 'numeracion': '2023-11-20'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'PLAZO', 'mensaje': 'la DAM de importación 118-2026-10-054321 se numeró el 2023-11-20: el insumo debe importarse '
                                                                     'dentro de los 36 meses anteriores al embarque del 2026-11-21 (art. 4 del D.S. 104-95-EF)'})
    r = pedir({**i, 'vale_id': str(uuid.uuid4())})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'vale de almacén inexistente'})
    r = pedir({**i, 'vale_id': x['id']})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'vale de almacén inexistente'})
    ejecutar(url_admin_bd, "UPDATE com_embarque SET dam_numeracion = '2026-11-08', dam_embarque = '2026-11-09' WHERE documento_id = %s RETURNING 1", (x['id'],))
    r = pedir(i)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el vale VS-1 es posterior al embarque EMB-1 (2026-11-09)'})
    ejecutar(url_admin_bd, "UPDATE com_embarque SET dam_numeracion = '2026-11-20', dam_embarque = '2026-11-21' WHERE documento_id = %s RETURNING 1", (x['id'],))
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_drawback WHERE empresa_id = %s', (e['id'],)) == [(0,)]
    r = pedir({**i, 'numeracion': '2023-11-21'}, {**i, 'serie': 2, 'descripcion': 'Elastano', 'ad_valorem': '12.30'})
    assert r.status_code == 201
    assert ejecutar(url_admin_bd, """SELECT linea, dam, numeracion::text, serie, descripcion, ad_valorem::text, vale_id::text FROM com_drawback_insumo
                                     WHERE documento_id = %s ORDER BY linea""", (r.json()['id'],)) == [
        (1, '118-2026-10-054321', '2023-11-21', 1, 'Hilado de algodón peinado 30/1', '45.00', i['vale_id']),
        (2, '118-2026-10-054321', '2026-10-15', 2, 'Elastano', '12.30', i['vale_id'])]
