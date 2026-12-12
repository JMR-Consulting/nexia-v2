import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

PDF = b'%PDF-1.4 DAM de importacion 118-2026-10-054321'


def _subir(cliente, t, solicitud_id, contenido=PDF, nombre='DAM 054321.pdf', **campos):
    return cliente.post(f'/api/comercial/drawback/solicitudes/{solicitud_id}/sustentos', headers=cabecera(t), data=campos,
                        files={'archivo': (nombre, contenido, 'application/pdf')})


def test_adjunta_el_documento_que_pide_el_expediente_y_la_dam_de_importacion_se_guarda_una_vez(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarcado(cliente, url_admin_bd, e, t)
    i = comercial.insumo(cliente, url_admin_bd, e, t)
    s = comercial.drawback(cliente, t, x['id'], i)
    r = _subir(cliente, t, s['id'], nombre='C:\\Aduanas\\DAM 054321.pdf', clase='dam_importacion', embarque_id=x['id'], referencia='118-2026-10-054321')
    d = r.json()
    assert (r.status_code, d['completo'], d['faltan'], d['documentos'][3]) == (201, False, 4, {
        'clase': 'dam_importacion', 'embarque_id': x['id'], 'embarque': 'EMB-1', 'referencia': '118-2026-10-054321',
        'archivos': [{'id': d['documentos'][3]['archivos'][0]['id'], 'nombre': 'DAM 054321.pdf'}]})
    # la misma DAM de importación ampara otra solicitud: el archivo se guarda una sola vez
    y = cliente.post(f"/api/comercial/pedidos/{x['pedido_id']}/embarques", json={**comercial.EMBARQUE, 'contenedor': 'MSCU7654321', 'cajas': [
        {**comercial.CAJA, 'desde': 33, 'hasta': 40, 'estilo': 'POLO-B01', 'color': 'BLANCO', 'talla': 'L'}]}, headers=cabecera(t)).json()
    assert cliente.put(f"/api/comercial/embarques/{y['id']}/dam", json={**comercial.DAM_DRAWBACK, 'dam': '118-2026-40-012346'}, headers=cabecera(t)).status_code == 200
    s2 = comercial.drawback(cliente, t, y['id'], i, solicitud='118-2026-13-000124', lineas=[{**comercial.LINEA_DRAWBACK, 'embarque_id': y['id'], 'insumos': [i]}])
    r = _subir(cliente, t, s2['id'], nombre='copia.pdf', clase='dam_importacion', embarque_id=y['id'], referencia='118-2026-10-054321')
    assert (r.status_code, r.json()['documentos'][3]['archivos'][0]['nombre']) == (201, 'DAM 054321.pdf')
    assert ejecutar(url_admin_bd, 'SELECT count(*), max(sha256) FROM com_drawback_archivo WHERE empresa_id = %s', (e['id'],)) == [
        (1, '7ce97c2c82c5f46ad581b048ce0729a8ac798dcd095e6bcfceefd6e857e86452')]
    # la auditoría registra los documentos del expediente y no copia el archivo
    assert ejecutar(url_admin_bd, """SELECT tabla, count(*) FROM auditoria WHERE empresa_id = %s AND tabla IN ('com_drawback_sustento','com_drawback_archivo')
                                     GROUP BY tabla""", (e['id'],)) == [('com_drawback_sustento', 2)]


def test_solo_lo_que_pide_el_expediente_sin_repetir_y_de_tipo_reconocido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarcado(cliente, url_admin_bd, e, t)
    s = comercial.drawback(cliente, t, x['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    no_pide = {'codigo': 'DATOS', 'mensaje': 'el expediente de la solicitud no pide ese documento: revise la clase, el embarque y la referencia'}
    for campos in ({'clase': 'factura_taller', 'embarque_id': x['id']}, {'clase': 'dam_importacion', 'embarque_id': x['id'], 'referencia': '118-2026-10-099999'},
                   {'clase': 'dam_exportacion'}, {'clase': 'solicitud', 'embarque_id': x['id']}, {'clase': 'vale_almacen', 'embarque_id': str(uuid.uuid4()), 'referencia': 'VS-1'}):
        r = _subir(cliente, t, s['id'], **campos)
        assert (r.status_code, r.json()) == (422, no_pide), campos
    assert _subir(cliente, t, s['id'], clase='vale_almacen', embarque_id=x['id'], referencia='vs-1').status_code == 201
    r = _subir(cliente, t, s['id'], clase='solicitud')
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ese archivo ya está en el expediente de la solicitud'})
    r = _subir(cliente, t, s['id'], b'MZ\x90\x00 ejecutable', 'dam.pdf', clase='solicitud')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'solo se aceptan PDF, JPEG, PNG, XML y correos (.eml o .msg)'})
    r = _subir(cliente, t, s['id'], b'', clase='solicitud')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el archivo va de 1 byte a 10 MB'})
    r = _subir(cliente, t, s['id'], b'%PDF-' + b'0' * (10 * 1024 * 1024), clase='solicitud')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el archivo va de 1 byte a 10 MB'})
    assert ejecutar(url_admin_bd, 'SELECT clase, referencia FROM com_drawback_sustento WHERE documento_id = %s', (s['id'],)) == [('vale_almacen', 'VS-1')]


def test_campos_invalidos_422_inexistente_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarcado(cliente, url_admin_bd, e, t)
    s = comercial.drawback(cliente, t, x['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    for campos in ({'clase': 'contrato'}, {}, {'clase': 'dam_exportacion', 'embarque_id': 'x'}, {'clase': 'vale_almacen', 'embarque_id': x['id'], 'referencia': "VS-1' OR 1=1"},
                   {'clase': 'vale_almacen', 'embarque_id': x['id'], 'referencia': 'V' * 41}):
        r = _subir(cliente, t, s['id'], **campos)
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), campos
    r = _subir(cliente, t, uuid.uuid4(), clase='solicitud')
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'solicitud de drawback inexistente'})
    assert _subir(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), s['id'], clase='solicitud').status_code == 403
    r = cliente.post(f"/api/comercial/drawback/solicitudes/{s['id']}/sustentos", data={'clase': 'solicitud'}, files={'archivo': ('a.pdf', PDF, 'application/pdf')})
    assert r.status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_drawback_sustento WHERE documento_id = %s', (s['id'],)) == [(0,)]
