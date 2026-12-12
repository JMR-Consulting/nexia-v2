import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_pide_la_solicitud_y_por_embarque_dam_factura_dam_de_importacion_vale_y_factura_del_taller(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarcado(cliente, url_admin_bd, e, t)
    i = comercial.insumo(cliente, url_admin_bd, e, t)
    s = comercial.drawback(cliente, t, x['id'], i, lineas=[{**comercial.LINEA_DRAWBACK, 'embarque_id': x['id'], 'por_encargo': True,
                                                           'insumos': [i, {**i, 'serie': 2}, {**i, 'dam': '118-2026-10-054399', 'serie': 1}]}])
    r = cliente.get(f"/api/comercial/drawback/solicitudes/{s['id']}/expediente", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    # dos series de la misma DAM piden una sola DAM; el mismo vale se pide una vez; por encargo se pide la factura del taller
    assert (r.status_code, r.json()) == (200, {'solicitud_id': s['id'], 'solicitud': '118-2026-13-000123', 'completo': False, 'faltan': 7, 'documentos': [
        {'clase': 'solicitud', 'embarque_id': None, 'embarque': None, 'referencia': None, 'archivos': []},
        {'clase': 'dam_exportacion', 'embarque_id': x['id'], 'embarque': 'EMB-1', 'referencia': None, 'archivos': []},
        {'clase': 'factura_exportacion', 'embarque_id': x['id'], 'embarque': 'EMB-1', 'referencia': None, 'archivos': []},
        {'clase': 'dam_importacion', 'embarque_id': x['id'], 'embarque': 'EMB-1', 'referencia': '118-2026-10-054321', 'archivos': []},
        {'clase': 'dam_importacion', 'embarque_id': x['id'], 'embarque': 'EMB-1', 'referencia': '118-2026-10-054399', 'archivos': []},
        {'clase': 'vale_almacen', 'embarque_id': x['id'], 'embarque': 'EMB-1', 'referencia': 'VS-1', 'archivos': []},
        {'clase': 'factura_taller', 'embarque_id': x['id'], 'embarque': 'EMB-1', 'referencia': None, 'archivos': []}]})
    c = comercial.expediente_completo(cliente, t, s['id'])
    r = cliente.get(f"/api/comercial/drawback/solicitudes/{s['id']}/expediente", headers=cabecera(t))
    assert (r.status_code, r.json(), r.json()['completo'], r.json()['faltan']) == (200, c, True, 0)
    assert [(d['clase'], [a['nombre'] for a in d['archivos']]) for d in r.json()['documentos']] == [
        ('solicitud', ['solicitud.pdf']), ('dam_exportacion', ['dam_exportacion.pdf']), ('factura_exportacion', ['factura_exportacion.pdf']),
        ('dam_importacion', ['dam_importacion.pdf']), ('dam_importacion', ['dam_importacion.pdf']), ('vale_almacen', ['vale_almacen.pdf']),
        ('factura_taller', ['factura_taller.pdf'])]


def test_inexistente_o_ajena_404_id_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    url = f"/api/comercial/drawback/solicitudes/{s['id']}/expediente"
    r = cliente.get(f'/api/comercial/drawback/solicitudes/{uuid.uuid4()}/expediente', headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'solicitud de drawback inexistente'})
    r = cliente.get(url, headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Comercial y exportación'})
    comercial.activar(url_admin_bd, f)
    r = cliente.get(url, headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'solicitud de drawback inexistente'})
    assert cliente.get("/api/comercial/drawback/solicitudes/1' OR '1'='1/expediente", headers=cabecera(t)).status_code == 422
    assert cliente.get(url, headers={'Authorization': 'Bearer x.y.z'}).status_code == 401
    assert cliente.get(url).status_code == 401
