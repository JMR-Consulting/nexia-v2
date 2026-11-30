from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_lista_lo_que_comercial_pidio_producir_por_fecha_de_entrega(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    comercial.en_produccion(cliente, url_admin_bd, e, t)
    ids = dict(ejecutar(url_admin_bd, 'SELECT estilo, id::text FROM conf_requerimiento WHERE empresa_id = %s', (e['id'],)))
    r = cliente.get('/api/confeccion/requerimientos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [
        {'id': ids['POLO-B01'], 'pedido': 'PED-1', 'po': 'PO-4501', 'cliente': 'Importadora del Norte S.A.C.', 'estilo': 'POLO-B01', 'descripcion': 'Polo básico',
         'destino': 'planta', 'ruc_taller': None, 'taller': None, 'servicio': None, 'precio_servicio': None, 'entrega': '2026-12-20',
         'lineas': [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 300}, {'color': 'NEGRO', 'talla': 'M', 'cantidad': 500}, {'color': 'BLANCO', 'talla': 'L', 'cantidad': 200}],
         'prendas': 1000, 'estado': 'pendiente', 'orden': None, 'orden_id': None},
        {'id': ids['CAM-22'], 'pedido': 'PED-1', 'po': 'PO-4501', 'cliente': 'Importadora del Norte S.A.C.', 'estilo': 'CAM-22', 'descripcion': 'Camisero piqué',
         'destino': 'tercero', 'ruc_taller': '20512345671', 'taller': 'Confecciones Rímac S.A.C.', 'servicio': 'Confección completa', 'precio_servicio': '2.8000',
         'entrega': '2026-12-28', 'lineas': [{'color': 'AZUL', 'talla': 'M', 'cantidad': 400}], 'prendas': 400, 'estado': 'pendiente', 'orden': None, 'orden_id': None}])
    r = cliente.get('/api/confeccion/requerimientos', params={'estado': 'atendido'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [])


def test_otra_empresa_no_los_ve_estado_invalido_422_sin_token_401(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    comercial.en_produccion(cliente, url_admin_bd, otra, token(cliente, otra['admin']))
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get('/api/confeccion/requerimientos', headers=cabecera(t)).json() == []
    r = cliente.get('/api/confeccion/requerimientos', params={'estado': 'anulado'}, headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert cliente.get('/api/confeccion/requerimientos').status_code == 401
