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


def factura_exportada(cliente_http, url: str, e: dict, t: str, dam: bool = True) -> dict:
    """Embarque EMB-1 (ver embarque), con su DAM 118-2026-40-012345 si dam=True, facturado en Ventas con la factura de exportación F001-9 en dólares
    al 2026-12-28 (US$ 3,360.00, todas sus líneas con afectación 40). Devuelve el embarque, la factura y los maestros de Ventas."""
    from tests.integration.utils.ventas import maestros
    x = embarque(cliente_http, url, e, t)
    if dam:
        r = cliente_http.put(f"/api/comercial/embarques/{x['id']}/dam", json={'dam': '118-2026-40-012345', 'numeracion': '2026-12-27', 'embarque': '2026-12-28'},
                             headers=cabecera(t))
        assert r.status_code == 200, r.text
    m = maestros(url, e)
    p = cliente_http.get(f"/api/comercial/embarques/{x['id']}/factura-exportacion", headers=cabecera(t)).json()
    r = cliente_http.post('/api/ventas', headers=cabecera(t), json={
        'tipo': '01', 'cliente_id': p['cliente_id'], 'serie': 'F001', 'numero': '9', 'fecha_emision': '2026-12-28', 'moneda': 'USD', 'tipo_cambio': '3.750',
        'embarque_id': x['id'], 'lineas': [{'item_id': m['polo'], 'descripcion': l['descripcion'], 'cantidad': str(l['cantidad']), 'afectacion': '40', 'base': l['valor']}
                                           for l in p['lineas']]})
    assert r.status_code == 201, r.text
    return {'embarque': x, 'factura': r.json(), 'maestros': m}


def nota_exportacion(cliente_http, url: str, e: dict, t: str, tipo: str = '07', numero: str = '1', fecha: str = '2026-12-29', base: str = '200.00',
                     dam: bool = True, previa: dict | None = None) -> dict:
    """Nota de crédito (07, motivo 04 descuento) o de débito (08, motivo 02 aumento de valor) en dólares sobre la factura de exportación F001-9
    (ver factura_exportada; con `previa` se reutiliza). Devuelve la factura de exportación (con su embarque) y la nota registrada."""
    f = previa or factura_exportada(cliente_http, url, e, t, dam)
    r = cliente_http.post('/api/ventas', headers=cabecera(t), json={
        'tipo': tipo, 'cliente_id': f['factura']['cliente_id'], 'serie': 'FC01' if tipo == '07' else 'FD01', 'numero': numero, 'fecha_emision': fecha, 'moneda': 'USD',
        'tipo_cambio': '3.760', 'referencia_id': f['factura']['id'], 'motivo': '04' if tipo == '07' else '02',
        'lineas': [{'item_id': f['maestros']['polo'], 'cantidad': '1', 'afectacion': '40', 'base': base}]})
    assert r.status_code == 201, r.text
    return {**f, 'nota': r.json()}


DAM_DRAWBACK = {'dam': '118-2026-40-012345', 'numeracion': '2026-11-20', 'embarque': '2026-11-21'}
SOLICITUD = {'solicitud': '118-2026-13-000123', 'fecha': '2026-12-01', 'tipo_cambio': '3.7500'}
LINEA_DRAWBACK = {'subpartida': '6109100031', 'costo_produccion': '2500.00'}
INSUMO = {'dam': '118-2026-10-054321', 'numeracion': '2026-10-15', 'serie': 1, 'descripcion': 'Hilado de algodón peinado 30/1', 'ad_valorem': '45.00'}


def insumo(cliente_http, url: str, e: dict, t: str) -> dict:
    """Insumo importado con la DAM 118-2026-10-054321 (serie 1, ad valorem US$ 45.00) consumido con el vale VS-1 del 2026-11-10: saldo inicial
    de 10 kg de hilado HIL-30 (S/ 120.00) y salida de 3 kg al proyecto PRY-001. Sin terceros: el RUC de SUNAT queda para el drawback."""
    from tests.integration.utils import almacenes
    almacenes.activar(url, e)
    almacenes.almacen(url, e)
    ejecutar(url, "UPDATE centro_costo SET cuenta_destino = '941101' WHERE empresa_id = %s AND codigo = 'ADM' RETURNING id", (e['id'],))
    rubro = ejecutar(url, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'MP','MP',true,'promedio') RETURNING id)
                             INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra, cuenta_existencia, cuenta_variacion, cuenta_consumo)
                             SELECT %s, id, '602101', '241101', '612101', '656101' FROM r RETURNING rubro_id::text""", (e['id'], e['id']))[0][0]
    hilo = ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,'HIL-30','Hilado 30/1 importado','otro','KGM',%s)
                            RETURNING id::text""", (e['id'], rubro))[0][0]
    o = almacenes.objeto(url, e)
    r = cliente_http.post('/api/almacenes/saldo-inicial', headers=cabecera(t), json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL',
                          'lineas': [{'item_id': hilo, 'cantidad': '10', 'costo_total': '120.00'}]})
    assert r.status_code == 201, r.text
    r = cliente_http.post('/api/almacenes/salidas', headers=cabecera(t), json={'fecha': '2026-11-10', 'almacen': 'PRINCIPAL', 'objeto_id': o,
                          'lineas': [{'item_id': hilo, 'cantidad': '3'}]})
    assert r.status_code == 201, r.text
    return {**INSUMO, 'vale_id': r.json()['id']}


def embarcado(cliente_http, url: str, e: dict, t: str) -> dict:
    """Embarque EMB-1 (ver embarque) embarcado con la DAM 118-2026-40-012345 del 21/11/2026: FOB US$ 3,360.00."""
    x = embarque(cliente_http, url, e, t)
    r = cliente_http.put(f"/api/comercial/embarques/{x['id']}/dam", json=DAM_DRAWBACK, headers=cabecera(t))
    assert r.status_code == 200, r.text
    return r.json()


def drawback(cliente_http, t: str, embarque_id: str, insumo_: dict, **cambios) -> dict:
    r = cliente_http.post('/api/comercial/drawback/solicitudes', json={**SOLICITUD, 'lineas': [{**LINEA_DRAWBACK, 'embarque_id': embarque_id, 'insumos': [insumo_]}],
                                                                        **cambios}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def expediente_completo(cliente_http, t: str, solicitud_id: str) -> dict:
    """Sube un PDF distinto por cada documento que pide el expediente de la solicitud."""
    url = f'/api/comercial/drawback/solicitudes/{solicitud_id}'
    x = cliente_http.get(f'{url}/expediente', headers=cabecera(t)).json()
    for n, d in enumerate(x['documentos'], 1):
        datos = {'clase': d['clase'], **({'embarque_id': d['embarque_id']} if d['embarque_id'] else {}), **({'referencia': d['referencia']} if d['referencia'] else {})}
        r = cliente_http.post(f'{url}/sustentos', headers=cabecera(t), data=datos, files={'archivo': (f"{d['clase']}.pdf", b'%PDF-1.4 expediente ' + str(n).encode(), 'application/pdf')})
        assert r.status_code == 201, r.text
        x = r.json()
    return x
