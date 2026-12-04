"""Datos de apoyo para las pruebas de Manufactura (D-161)."""
from tests.integration.utils.datos import cabecera, ejecutar


def activar(url: str, e: dict, submodulos: tuple = ('corte', 'acabado', 'calidad')) -> None:
    """Manufactura activa con sus submódulos Corte, Acabado y Calidad (D-168), salvo los que se excluyan."""
    for m in ('manufactura',) + tuple(submodulos):
        ejecutar(url, """INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                         VALUES (%s, %s, 'manufactura', 'activo', '2026-01-01', daterange('2026-01-01', NULL)) RETURNING modulo""", (e['id'], m))


def sin_submodulo(url: str, e: dict, modulo: str) -> None:
    """Desmonta un submódulo de Manufactura de la empresa (D-168)."""
    ejecutar(url, "DELETE FROM modulo_empresa WHERE empresa_id = %s AND modulo = %s RETURNING modulo", (e['id'], modulo))


def preparar(url: str, e: dict) -> dict:
    """Manufactura activa; etapas CORTE, COSTURA, ACABADO; la prenda POLO-PIMA, la tela TEL-JER y el avío ETQ; el taller Confecciones Norte (RUC 20512345671)."""
    activar(url, e)
    for i, (c, n) in enumerate((('CORTE', 'Corte'), ('COSTURA', 'Costura'), ('ACABADO', 'Acabado')), 1):
        ejecutar(url, 'INSERT INTO mfg_etapa (empresa_id, codigo, nombre, orden) VALUES (%s,%s,%s,%s) RETURNING codigo', (e['id'], c, n, i))
    rubro = ejecutar(url, "INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'MPR','Materiales y productos',false,'promedio') RETURNING id::text",
                     (e['id'],))[0][0]
    item = lambda codigo, desc, tipo, unidad: ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,%s,%s,%s,%s,%s)
                                                              RETURNING id::text""", (e['id'], codigo, desc, tipo, unidad, rubro))[0][0]
    taller = ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor) VALUES (%s,'6','20512345671','Confecciones Norte S.A.C.',true)
                              RETURNING id::text""", (e['id'],))[0][0]
    return {'polo': item('POLO-PIMA', 'Polo pima manga corta', 'prenda', 'NIU'), 'tela': item('TEL-JER', 'Jersey 30/1 pima', 'tela', 'KGM'),
            'etiqueta': item('ETQ', 'Etiqueta de marca', 'avio', 'NIU'), 'taller': taller}


OP = {'fecha': '2026-12-01', 'entrega': '2026-12-20', 'cantidad': '1000', 'pedido': 'PO-4501'}


def op(cliente_http, t: str, m: dict, **cambios) -> dict:
    """OP de 1,000 POLO-PIMA para el pedido PO-4501, con Costura en el taller Confecciones Norte y receta de 250 kg de tela y 1,000 etiquetas."""
    cuerpo = {**OP, 'item_id': m['polo'], 'ruta': [{'etapa': 'CORTE'}, {'etapa': 'COSTURA', 'destino': 'tercero', 'ruc_taller': '20512345671'}, {'etapa': 'ACABADO'}],
              'materiales': [{'item_id': m['tela'], 'cantidad': '250'}, {'item_id': m['etiqueta'], 'cantidad': '1000'}], **cambios}
    r = cliente_http.post('/api/manufactura/ops', json=cuerpo, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def tela_almacen(cliente_http, url: str, e: dict, t: str) -> str:
    """Almacenes activo con el almacén PRINCIPAL; rubro TELA (existencia 241101, consumo 612101) con la tela TEL-ALM y 300 kg de saldo a S/ 18.00
    el kilo; el centro PRO con destino 921101."""
    from tests.integration.utils import almacenes
    almacenes.activar(url, e)
    almacenes.almacen(url, e)
    ejecutar(url, "UPDATE centro_costo SET cuenta_destino = '921101' WHERE empresa_id = %s AND codigo = 'PRO' RETURNING id", (e['id'],))
    rubro = ejecutar(url, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'TELA','Telas',true,'promedio') RETURNING id)
                             INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra, cuenta_existencia, cuenta_variacion, cuenta_consumo)
                             SELECT %s, id, '602101', '241101', '612101', '612101' FROM r RETURNING rubro_id::text""", (e['id'], e['id']))[0][0]
    tela = ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,'TEL-ALM','Jersey 30/1 pima navy','tela','KGM',%s)
                            RETURNING id::text""", (e['id'], rubro))[0][0]
    r = cliente_http.post('/api/almacenes/saldo-inicial', json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL', 'lineas': [{'item_id': tela, 'cantidad': '300',
                          'costo_total': '5400.00'}]}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return tela


def corte(cliente_http, t: str, op_: dict, telas: list[dict], **cambios) -> dict:
    """Orden de corte del 02/12 para 1,000 prendas con las telas dadas."""
    r = cliente_http.post(f"/api/manufactura/ops/{op_['id']}/cortes", json={'fecha': '2026-12-02', 'prendas': 1000, 'telas': telas, **cambios}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def sin_movimiento(linea: int, componente: str, item_id: str, tela: str, descripcion: str, partida: str | None, programado: str) -> dict:
    """Línea de tela de una orden de corte recién creada."""
    cero = '0.000'
    return {'linea': linea, 'componente': componente, 'item_id': item_id, 'tela': tela, 'descripcion': descripcion, 'partida': partida, 'programado': programado,
            'atendido': cero, 'bultos': 0, 'costo': '0.00', 'tendido': cero, 'panos': 0, 'piezas': 0, 'retazo': cero, 'punta': cero, 'entrecorte': cero,
            'fallada': cero, 'devolucion_primera': cero, 'devolucion_segunda': cero, 'sin_explicar': cero, 'rebajado': '0.00'}


def producto_almacen(url: str, e: dict) -> str:
    """Rubro PTER almacenable por identificación específica (existencia 211101, variación 711101, venta 702111, costo de ventas 692111) con la
    prenda POLO-ALM. Requiere el almacén PRINCIPAL (tela_almacen)."""
    rubro = ejecutar(url, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'PTER','Productos terminados',true,'identificacion_especifica')
                                       RETURNING id)
                             INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra, cuenta_existencia, cuenta_variacion, cuenta_venta, cuenta_costo_venta)
                             SELECT %s, id, '601111', '211101', '711101', '702111', '692111' FROM r RETURNING rubro_id::text""", (e['id'], e['id']))[0][0]
    return ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,'POLO-ALM','Polo pima navy','prenda','NIU',%s)
                            RETURNING id::text""", (e['id'], rubro))[0][0]


def segundas_almacen(url: str, e: dict) -> str:
    """Rubro PSEG almacenable a promedio (existencia 211103, productos terminados de segunda) con la prenda POLO-SEG (D-172)."""
    rubro = ejecutar(url, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'PSEG','Productos de segunda',true,'promedio')
                                       RETURNING id)
                             INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra, cuenta_existencia, cuenta_variacion, cuenta_venta, cuenta_costo_venta)
                             SELECT %s, id, '601111', '211103', '711101', '702111', '692111' FROM r RETURNING rubro_id::text""", (e['id'], e['id']))[0][0]
    return ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,'POLO-SEG','Polo pima navy de segunda','prenda','NIU',%s)
                            RETURNING id::text""", (e['id'], rubro))[0][0]


def terminada(cliente_http, t: str, op_: dict) -> None:
    """Avance completo de la OP de 1,000: Corte 1,000 → 990 (merma 10); Costura 990 → 970 (segunda 15, merma 5); Acabado 970 → 960 (segunda 10)."""
    for etapa, entra, sale, merma, segunda in (('CORTE', '1000', '990', '10', '0'), ('COSTURA', '990', '970', '5', '15'), ('ACABADO', '970', '960', '0', '10')):
        r = cliente_http.post(f"/api/manufactura/ops/{op_['id']}/avances", json={'fecha': '2026-12-05', 'etapa': etapa, 'entra': entra, 'sale': sale, 'merma': merma,
                              'segunda': segunda}, headers=cabecera(t))
        assert r.status_code == 201, r.text


def con_tela_cortada(cliente_http, url: str, e: dict, t: str, m: dict) -> dict:
    """OP de 1,000 POLO-ALM con la orden de corte OCO-1 cerrada: 210 kg de TEL-ALM atendidos a S/ 18.00 (S/ 3,780.00 cargados a la OP), 200 tendidos y
    10 de entrecorte (sin valor)."""
    tela = tela_almacen(cliente_http, url, e, t)
    x = op(cliente_http, t, m, item_id=producto_almacen(url, e), materiales=[])
    c = corte(cliente_http, t, x, [{'componente': 'CUERPO', 'item_id': tela, 'programado': '210'}])
    for ruta, cuerpo in (('atenciones', {'linea': 1, 'almacen': 'PRINCIPAL', 'kilos': '210'}), ('tendidos', {'linea': 1, 'kilos': '200', 'panos': 300, 'largo': '1.2',
                         'ancho': '1.4', 'piezas_pano': 4}), ('mermas', {'linea': 1, 'tipo': 'entrecorte', 'kilos': '10'}), ('cierre', {})):
        r = cliente_http.post(f"/api/manufactura/cortes/{c['id']}/{ruta}", json={'fecha': '2026-12-03', **cuerpo}, headers=cabecera(t))
        assert r.status_code in (200, 201), r.text
    return x


def desperdicio(url: str, e: dict) -> str:
    """Rubro DESP almacenable (existencia 222101, variación 712101) con el ítem RET-TEL, retazo de tela en kilos."""
    rubro = ejecutar(url, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'DESP','Desechos y desperdicios',true,'promedio')
                                       RETURNING id)
                             INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra, cuenta_existencia, cuenta_variacion, cuenta_venta, cuenta_costo_venta)
                             SELECT %s, id, '601111', '222101', '712101', '702111', '692111' FROM r RETURNING rubro_id::text""", (e['id'], e['id']))[0][0]
    return ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,'RET-TEL','Retazo de tela de punto','otro','KGM',%s)
                            RETURNING id::text""", (e['id'], rubro))[0][0]


TALLAS = [{'color': 'NAVY', 'talla': 'S', 'cantidad': 300}, {'color': 'NAVY', 'talla': 'M', 'cantidad': 400}, {'color': 'NAVY', 'talla': 'L', 'cantidad': 300}]


def caja(desde: int, hasta: int, talla: str = 'M', prendas_caja: int = 24, color: str = 'NAVY') -> dict:
    """Rango de cajas iguales de 24 polos: 6.5 kg netos, 7.1 brutos, 60 × 40 × 30 cm."""
    return {'desde': desde, 'hasta': hasta, 'color': color, 'talla': talla, 'prendas_caja': prendas_caja, 'peso_neto': '6.5', 'peso_bruto': '7.1', 'largo': '60',
            'ancho': '40', 'alto': '30'}


def con_tallas(cliente_http, t: str, op_: dict) -> None:
    """Distribución de la OP de 1,000: NAVY S 300, M 400, L 300."""
    r = cliente_http.put(f"/api/manufactura/ops/{op_['id']}/tallas", json={'tallas': TALLAS}, headers=cabecera(t))
    assert r.status_code == 200, r.text


DEFECTOS = [{'codigo': 'MAN', 'nombre': 'Mancha'}, {'codigo': 'COS', 'nombre': 'Costura abierta'}, {'codigo': 'MED', 'nombre': 'Fuera de medida'}]


def con_defectos(cliente_http, t: str) -> None:
    """Tabla de defectos de la empresa: MAN Mancha, COS Costura abierta, MED Fuera de medida."""
    r = cliente_http.put('/api/manufactura/defectos', json={'defectos': DEFECTOS}, headers=cabecera(t))
    assert r.status_code == 200, r.text


def requerimientos(cliente_http, url: str, e: dict, t: str) -> dict:
    """Manufactura preparada (ver preparar) y Comercial con el pedido PED-1 aceptado y mandado a producir sin Confección: POLO-B01 a planta (NEGRO S 300,
    NEGRO M 500, BLANCO L 200; entrega 2026-12-20) y CAM-22 al taller (AZUL M 400; entrega 2026-12-28). Devuelve los ítems de preparar y el pedido."""
    from tests.integration.utils import comercial
    m = preparar(url, e)
    p = comercial.aceptado(cliente_http, url, e, t, confeccion_activa=False)
    r = cliente_http.post(f"/api/comercial/pedidos/{p['id']}/produccion", json=comercial.PLANTA_Y_TERCERO, headers=cabecera(t))
    assert r.status_code == 200, r.text
    return {**m, 'pedido': p}


# ---- D-181: orden de servicio al taller ----
DESCUENTOS_TALLER = [{'codigo': 'FALTANTE', 'nombre': 'Prendas faltantes', 'base': 'fob'},
                     {'codigo': 'FALLADA', 'nombre': 'Prendas falladas', 'base': 'fob', 'con_tolerancia': True},
                     {'codigo': 'MANCHA_LEVE', 'nombre': 'Manchas leves', 'base': 'prenda', 'valor': '0.05', 'moneda': 'USD'},
                     {'codigo': 'MANCHA_ACEITE', 'nombre': 'Manchas de aceite o grasa', 'base': 'prenda', 'valor': '0.08', 'moneda': 'USD'}]
ORDEN_SERVICIO = {'etapa': 'COSTURA', 'fecha': '2026-12-02', 'servicio': 'Servicio de confección', 'moneda': 'USD', 'precio': '1.34', 'precio_fob': '8.50',
                  'condicion_pago': 'Factura a 7 días', 'lugar_entrega': 'Av. Industrial 336, Barranco', 'entrega_desde': '2026-12-05', 'entrega_hasta': '2026-12-12'}


def con_descuentos_taller(cliente_http, t: str) -> None:
    """Tabla de descuentos al taller: faltantes y falladas al precio FOB (falladas con tolerancia), manchas leves US$ 0.05 y de aceite US$ 0.08."""
    r = cliente_http.put('/api/manufactura/descuentos-taller', json={'descuentos': DESCUENTOS_TALLER}, headers=cabecera(t))
    assert r.status_code == 200, r.text


def orden_servicio(cliente_http, t: str, op_: dict, **cambios) -> dict:
    """Orden de servicio de Costura al taller de la OP: confección a US$ 1.34 por prenda, FOB US$ 8.50, tolerancia 1 %."""
    r = cliente_http.post(f"/api/manufactura/ops/{op_['id']}/ordenes-servicio", json={**ORDEN_SERVICIO, **cambios}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def al_taller(cliente_http, t: str, op_: dict, enviadas: str = '1000', buenas: str = '0', segunda: str = '0', merma: str = '0') -> None:
    """Corte saca la OP completa; al taller entran las enviadas y vuelven las buenas, las de segunda y la merma (partes de avance)."""
    for cuerpo in ({'fecha': '2026-12-03', 'etapa': 'CORTE', 'entra': '1000', 'sale': '1000'}, {'fecha': '2026-12-04', 'etapa': 'COSTURA', 'entra': enviadas, 'guia': 'T001-15'},
                   {'fecha': '2026-12-08', 'etapa': 'COSTURA', 'sale': buenas, 'segunda': segunda, 'merma': merma, 'guia': 'EG01-88'}):
        if cuerpo['etapa'] == 'COSTURA' and 'sale' in cuerpo and buenas == segunda == merma == '0':
            continue
        r = cliente_http.post(f"/api/manufactura/ops/{op_['id']}/avances", json=cuerpo, headers=cabecera(t))
        assert r.status_code == 201, r.text


def orden_esperada(id_: str, op_: dict, **cambios) -> dict:
    """Cuerpo de la orden de servicio OST-1 recién emitida para la OP OPR-1 de 1,000 POLO-PIMA, sin tallas ni movimiento."""
    cero = '0.000'
    return {'id': id_, 'registro': 'OST-1', 'fecha': '2026-12-02', 'op_id': op_['id'], 'op': op_['registro'], 'pedido': 'PO-4501', 'producto': 'POLO-PIMA',
            'descripcion': 'Polo pima manga corta', 'cantidad': '1000.000', 'etapa': 'COSTURA', 'etapa_nombre': 'Costura', 'ruc': '20512345671',
            'taller': 'Confecciones Norte S.A.C.', 'servicio': 'Servicio de confección', 'moneda': 'USD', 'precio': '1.3400', 'precio_fob': '8.5000',
            'tolerancia': '1.00', 'condicion_pago': 'Factura a 7 días', 'lugar_entrega': 'Av. Industrial 336, Barranco', 'entrega_desde': '2026-12-05',
            'entrega_hasta': '2026-12-12', 'observacion': None, 'estado': 'emitida', 'motivo_anulacion': None, 'tallas': [], 'paquetes': [],
            'movimiento': {'enviadas': cero, 'buenas': cero, 'segunda': cero, 'merma': cero, 'en_taller': cero}, 'liquidacion': None, 'facturas': [],
            'control': {'facturado': '0.00', 'por_facturar': None, 'alertas': []}, **cambios}


def con_paquetes(cliente_http, t: str, op_: dict, tamano: int = 150) -> list[dict]:
    """La OP con tallas NAVY S 300, M 400, L 300 habilitada en paquetes de 150: siete paquetes, prendas 1 a 1,000, partida 94981."""
    con_tallas(cliente_http, t, op_)
    r = cliente_http.post(f"/api/manufactura/ops/{op_['id']}/paquetes", json={'fecha': '2026-12-02', 'tamano': tamano, 'partida': '94981'}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def cortado(cliente_http, t: str, op_: dict) -> None:
    """Corte saca la OP completa: las 1,000 prendas quedan listas para el taller."""
    r = cliente_http.post(f"/api/manufactura/ops/{op_['id']}/avances", json={'fecha': '2026-12-03', 'etapa': 'CORTE', 'entra': '1000', 'sale': '1000'}, headers=cabecera(t))
    assert r.status_code == 201, r.text
