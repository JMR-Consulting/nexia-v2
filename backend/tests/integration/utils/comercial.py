"""Utilidad: empresa con el módulo Comercial y exportación activo, su cliente del exterior y un pedido en negociación (no son lo que se prueba)."""
from tests.integration.utils.datos import cabecera, ejecutar

LINEAS = [{'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'M', 'cantidad': 1200, 'precio': '6.5000'},
          {'estilo': 'ST-100', 'descripcion': 'Polo jersey pima', 'color': 'NAVY', 'talla': 'L', 'cantidad': 800, 'precio': '6.5000'}]
PEDIDO = {'ruc_cliente': '20100047218', 'po_numero': 'PO-4501', 'po_fecha': '2026-11-02', 'incoterm': 'FOB', 'puerto': 'Callao', 'moneda': 'USD',
          'embarque': '2027-01-15', 'condiciones': 'Pago a 60 días de la fecha de embarque; tolerancia de cantidad 3%', 'lineas': LINEAS}


def activar(url: str, e: dict) -> None:
    ejecutar(url, """INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s, 'comercial', 'comercial', 'activo', '2026-01-01', daterange('2026-01-01', NULL)) RETURNING modulo""", (e['id'],))


def cliente(url: str, e: dict, ruc: str = '20100047218', nombre: str = 'Importadora del Norte S.A.C.') -> str:
    return ejecutar(url, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6',%s,%s,true) RETURNING id::text",
                    (e['id'], ruc, nombre))[0][0]


def pedido(cliente_http, t: str, **cambios) -> dict:
    r = cliente_http.post('/api/comercial/pedidos', json={**PEDIDO, **cambios}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


MATRIZ = [{'estilo': 'POLO-B01', 'descripcion': 'Polo básico', 'color': 'NEGRO', 'talla': 'S', 'cantidad': 300, 'precio': '4.2000'},
          {'estilo': 'POLO-B01', 'descripcion': 'Polo básico', 'color': 'NEGRO', 'talla': 'M', 'cantidad': 500, 'precio': '4.2000'},
          {'estilo': 'POLO-B01', 'descripcion': 'Polo básico', 'color': 'BLANCO', 'talla': 'L', 'cantidad': 200, 'precio': '4.2000'},
          {'estilo': 'CAM-22', 'descripcion': 'Camisero piqué', 'color': 'AZUL', 'talla': 'M', 'cantidad': 400, 'precio': '7.5000'}]


def aceptado(cliente_http, url: str, e: dict, t: str, confeccion_activa: bool = True) -> dict:
    """Pedido PED-1 aceptado el 2026-11-05 con dos estilos: POLO-B01 (NEGRO S 300, NEGRO M 500, BLANCO L 200) y CAM-22 (AZUL M 400);
    embarque 2027-01-15. Con Confección activa, el taller tiene sus parámetros y el modelo POLO-B01 (tallas S, M y L)."""
    from tests.integration.utils import confeccion
    activar(url, e)
    cliente(url, e)
    modelo = None
    if confeccion_activa:
        confeccion.activar(url, e)
        confeccion.parametros(url, e)
        modelo = confeccion.polo(url, e)
    p = pedido(cliente_http, t, lineas=MATRIZ)
    r = cliente_http.post(f"/api/comercial/pedidos/{p['id']}/aceptacion", json={'fecha': '2026-11-05'}, headers=cabecera(t))
    assert r.status_code == 200, r.text
    return {**r.json(), 'modelo': modelo}


def taller(url: str, e: dict, ruc: str = '20512345671', nombre: str = 'Confecciones Rímac S.A.C.') -> str:
    return ejecutar(url, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor) VALUES (%s,'6',%s,%s,true) RETURNING id::text",
                    (e['id'], ruc, nombre))[0][0]


PLANTA_Y_TERCERO = {'fecha': '2026-11-06', 'asignaciones': [
    {'estilo': 'POLO-B01', 'destino': 'planta', 'entrega': '2026-12-20'},
    {'estilo': 'CAM-22', 'destino': 'tercero', 'ruc_taller': '20512345671', 'servicio': 'Confección completa', 'precio': '2.8000', 'entrega': '2026-12-28'}]}


def en_produccion(cliente_http, url: str, e: dict, t: str) -> dict:
    """Pedido aceptado (ver aceptado) enviado a producción: POLO-B01 a planta y CAM-22 al taller Confecciones Rímac a S/ 2.80 por prenda."""
    p = aceptado(cliente_http, url, e, t)
    taller(url, e)
    r = cliente_http.post(f"/api/comercial/pedidos/{p['id']}/produccion", json=PLANTA_Y_TERCERO, headers=cabecera(t))
    assert r.status_code == 200, r.text
    return {**r.json(), 'modelo': p['modelo']}


def orden_aprobada(cliente_http, url: str, e: dict, t: str) -> dict:
    """Pedido en producción (ver en_produccion) cuyo estilo POLO-B01 ya es la orden OSC-1 del taller, recibida con la guía EG01-1, con cupones y
    con la auditoría del cliente aprobada: 74 prendas útiles (NEGRO S 24, NEGRO M 25, BLANCO L 25), como en utils.confeccion.aprobada."""
    from tests.integration.utils import confeccion
    p = en_produccion(cliente_http, url, e, t)
    h = cabecera(t)
    req = ejecutar(url, "SELECT id::text FROM conf_requerimiento WHERE empresa_id = %s AND estilo = 'POLO-B01'", (e['id'],))[0][0]
    o = cliente_http.post(f'/api/confeccion/requerimientos/{req}/orden', headers=h, json={'modelo_id': p['modelo'], 'precio': '1.3000',
                                                                                         'fecha_recepcion': '2026-11-10'}).json()['detalle_orden']
    cliente_http.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=h, json={'guia': 'EG01-1', 'fecha': '2026-11-29', 'paquetes': [
        {'color': 'NEGRO', 'talla': 'S', 'cantidad_guia': 25, 'recibidas': 25, 'falladas': 1}, {'color': 'NEGRO', 'talla': 'M', 'cantidad_guia': 25, 'recibidas': 25},
        {'color': 'BLANCO', 'talla': 'L', 'cantidad_guia': 25, 'recibidas': 25}]})
    ejecutar(url, "UPDATE conf_parametro SET cargas = 50 WHERE empresa_id = %s RETURNING 1", (e['id'],))
    confeccion.operario(url, e, 1, 'Ana')
    confeccion.operario(url, e, 3, 'Rosa', pago='jornal')
    for ficha, codigo in ((1, '0001001015'), (1, '0001002013'), (3, '0001001023')):
        cliente_http.post('/api/confeccion/cupones', headers=h, json={'ficha': ficha, 'codigo': codigo, 'fecha': '2026-11-20'})
    r = cliente_http.post(f"/api/confeccion/ordenes/{o['id']}/auditorias", headers=h, json={'fecha': '2026-11-25', 'auditor': 'María Torres', 'muestra': 20,
                                                                                          'resultado': 'aprobada'})
    assert r.status_code == 201, r.text
    return {'pedido': p, 'orden': o}


CAJA = {'prendas_caja': 25, 'peso_neto': '5.200', 'peso_bruto': '5.800', 'largo': '60.0', 'ancho': '40.0', 'alto': '30.0'}
EMBARQUE = {'fecha': '2026-12-28', 'puerto': 'Callao', 'destino': 'Miami', 'nave': 'MSC Lima', 'contenedor': 'MSCU1234567',
            'cajas': [{**CAJA, 'desde': 1, 'hasta': 12, 'estilo': 'POLO-B01', 'color': 'NEGRO', 'talla': 'S'},
                      {**CAJA, 'desde': 13, 'hasta': 32, 'estilo': 'POLO-B01', 'color': 'NEGRO', 'talla': 'M'}]}


def embarque(cliente_http, url: str, e: dict, t: str, **cambios) -> dict:
    """Pedido en producción (ver en_produccion) con el embarque EMB-1: cajas 1-12 NEGRO S y 13-32 NEGRO M de 25 prendas (800 prendas)."""
    p = en_produccion(cliente_http, url, e, t)
    r = cliente_http.post(f"/api/comercial/pedidos/{p['id']}/embarques", json={**EMBARQUE, **cambios}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()
