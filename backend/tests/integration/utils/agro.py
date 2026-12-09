"""Utilidad: empresa con Agroexportación activa, productos agrícolas, productores, fundos, lotes, campañas, ficha y defectos (no son lo que
se prueba)."""
from tests.integration.utils.datos import cabecera, ejecutar

FICHA = {'calibres': [{'codigo': 'G', 'nombre': 'Grande'}, {'codigo': 'M', 'nombre': 'Mediano'}, {'codigo': 'C', 'nombre': 'Chico'}],
         'categorias': [{'codigo': 'EXTRA', 'nombre': 'Extra'}, {'codigo': 'PRIMERA', 'nombre': 'Primera'}, {'codigo': 'SEGUNDA', 'nombre': 'Segunda'}],
         'parametros': [{'codigo': 'HUMEDAD', 'nombre': 'Humedad', 'unidad': '%', 'minimo': None, 'maximo': '14.000'},
                        {'codigo': 'ASTA', 'nombre': 'Color ASTA', 'unidad': 'ASTA', 'minimo': '120.000', 'maximo': None}]}
DEFECTOS = {'defectos': [{'codigo': 'HONGO', 'nombre': 'Hongo'}, {'codigo': 'MANCHA', 'nombre': 'Mancha'}, {'codigo': 'IMPUREZA', 'nombre': 'Impurezas'}]}
ACOPIO = {'fecha': '2026-12-02', 'origen': 'acopio', 'productor_documento': '41234567', 'guia': 'EG01-125', 'placa': 'ABC-123', 'envase': 'Sacos',
          'envases': 40, 'peso_bruto': '2050.000', 'tara': '50.000'}


def activar(url: str, e: dict) -> None:
    ejecutar(url, """INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s, 'agro', 'enterprise', 'activo', '2026-01-01', daterange('2026-01-01', NULL)) RETURNING modulo""", (e['id'],))


def tercero(url: str, e: dict, tipo: str, numero: str, nombre: str) -> str:
    return ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor, es_cliente)
                            VALUES (%s,%s,%s,%s,true,false) RETURNING id::text""", (e['id'], tipo, numero, nombre))[0][0]


def producto(url: str, e: dict, codigo: str, descripcion: str, tipo: str = 'agricola') -> str:
    r = ejecutar(url, """INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'AGRO','Productos agrícolas',false,'promedio')
                         ON CONFLICT (empresa_id, codigo) DO UPDATE SET nombre = EXCLUDED.nombre RETURNING id::text""", (e['id'],))[0][0]
    return ejecutar(url, "INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,%s,%s,%s,'KGM',%s) RETURNING id::text",
                    (e['id'], codigo, descripcion, tipo, r))[0][0]


def preparar(url: str, e: dict) -> dict:
    """Agroexportación activa; páprika PAP-SEC y ajo AJO-NAP (agrícolas); productor con DNI 41234567 y arrendador con RUC 20512345671."""
    activar(url, e)
    return {'paprika': producto(url, e, 'PAP-SEC', 'Páprika seca entera'), 'ajo': producto(url, e, 'AJO-NAP', 'Ajo napuri'),
            'productor': tercero(url, e, '1', '41234567', 'Productor Uno'), 'arrendador': tercero(url, e, '6', '20512345671', 'Agrícola Valle Sur S.A.C.')}


def fundo(cliente_http, t: str, codigo: str = 'F-01', tenencia: str = 'alquilado', documento: str | None = '20512345671') -> dict:
    r = cliente_http.post('/api/agro/fundos', json={'codigo': codigo, 'nombre': f'Fundo {codigo}', 'tenencia': tenencia, 'tercero_documento': documento,
                                                    'ubicacion': 'Supe, Barranca', 'hectareas': '25.00'}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def campana(cliente_http, t: str, m: dict, item: str = 'paprika') -> dict:
    """Fundo alquilado F-01 con el lote L-01 (10 ha del producto) y su campaña 2026 abierta (siembra 2026-04-01). Devuelve los ids."""
    f = fundo(cliente_http, t)
    r = cliente_http.post(f"/api/agro/fundos/{f['id']}/lotes", json={'codigo': 'L-01', 'item_id': m[item], 'variedad': 'Papri King', 'hectareas': '10.00'},
                          headers=cabecera(t))
    assert r.status_code == 201, r.text
    lote = r.json()['lotes'][0]['id']
    r = cliente_http.post(f'/api/agro/lotes/{lote}/campanas', json={'codigo': '2026', 'siembra': '2026-04-01'}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return {'fundo': f['id'], 'lote': lote, 'campana': r.json()['lotes'][0]['campanas'][0]['id']}


def ficha(cliente_http, t: str, m: dict, item: str = 'paprika') -> None:
    r = cliente_http.put(f'/api/agro/productos/{m[item]}/ficha', json=FICHA, headers=cabecera(t))
    assert r.status_code == 200, r.text
    r = cliente_http.put('/api/agro/defectos', json=DEFECTOS, headers=cabecera(t))
    assert r.status_code == 200, r.text


def recepcion(cliente_http, t: str, m: dict, **cambios) -> dict:
    """Acopio de 2,000 kg netos de páprika (bruto 2,050; tara 50) del productor 41234567 con la guía EG01-125."""
    r = cliente_http.post('/api/agro/recepciones', json={**ACOPIO, 'item_id': m['paprika'], **cambios}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def cuentas_rubro(url: str, e: dict, afecta_almacen: bool = False) -> None:
    """Cuentas de referencia del rubro AGRO: compra 602101, existencia 241101 y variación 612101 (D-180)."""
    ejecutar(url, "UPDATE rubro SET afecta_almacen = %s WHERE empresa_id = %s AND codigo = 'AGRO' RETURNING 1", (afecta_almacen, e['id']))
    ejecutar(url, """INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra, cuenta_existencia, cuenta_variacion)
                     SELECT empresa_id, id, '602101', '241101', '612101' FROM rubro WHERE empresa_id = %s AND codigo = 'AGRO' RETURNING 1""", (e['id'],))


PRECIOS = {'desde': '2026-11-01', 'precios': [{'calibre': 'G', 'categoria': 'EXTRA', 'precio': '12.5000'}, {'calibre': 'M', 'categoria': 'PRIMERA', 'precio': '10.0000'},
                                              {'calibre': 'C', 'categoria': 'SEGUNDA', 'precio': '6.0000'}]}
CALIDAD = {'fecha': '2026-12-02', 'muestra': '5', 'dictamen': 'aceptado',
           'clases': [{'calibre': 'G', 'categoria': 'EXTRA', 'porcentaje': '60'}, {'calibre': 'M', 'categoria': 'PRIMERA', 'porcentaje': '30'},
                      {'calibre': 'C', 'categoria': 'SEGUNDA', 'porcentaje': '10'}]}


def aceptada(cliente_http, t: str, m: dict, calidad: dict | None = None, **cambios) -> dict:
    """Recepción de 2,000 kg netos de páprika con su calidad aceptada: 1,200 kg G/EXTRA, 600 kg M/PRIMERA y 200 kg C/SEGUNDA."""
    rec = recepcion(cliente_http, t, m, **cambios)
    r = cliente_http.put(f"/api/agro/recepciones/{rec['id']}/calidad", json=calidad or CALIDAD, headers=cabecera(t))
    assert r.status_code == 200, r.text
    return r.json()


def preparar_liquidacion(url: str, cliente_http, e: dict, t: str) -> dict:
    """preparar + ficha, defectos, precios desde 2026-11-01 y cuentas del rubro; el productor 41234567 y el acopiador con RUC 20512345671."""
    m = preparar(url, e)
    ficha(cliente_http, t, m)
    r = cliente_http.put(f"/api/agro/productos/{m['paprika']}/precios", json=PRECIOS, headers=cabecera(t))
    assert r.status_code == 200, r.text
    cuentas_rubro(url, e)
    return m


# ---- D-184: orden de proceso ----
def _rubro_item(url: str, e: dict, rubro: str, existencia: str, variacion: str, codigo: str, descripcion: str, unidad: str) -> str:
    r = ejecutar(url, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,%s,%s,true,'promedio') RETURNING id)
                         INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra, cuenta_existencia, cuenta_variacion, cuenta_venta, cuenta_costo_venta)
                         SELECT %s, id, '601111', %s, %s, '702111', '692111' FROM r RETURNING rubro_id::text""", (e['id'], rubro, rubro, e['id'], existencia, variacion))[0][0]
    return ejecutar(url, "INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,%s,%s,'agricola',%s,%s) RETURNING id::text",
                    (e['id'], codigo, descripcion, unidad, r))[0][0]


PRESENTACIONES = lambda m: {'presentaciones': [{'codigo': 'CJ-25', 'nombre': 'Caja de 25 kg', 'item_id': m['caja25'], 'kilos_caja': '25'},
                                                {'codigo': 'CJ-10', 'nombre': 'Caja de 10 kg', 'item_id': m['caja10'], 'kilos_caja': '10'}]}


def en_planta(url: str, cliente_http, e: dict, t: str) -> dict:
    """preparar_liquidacion con Almacenes (almacén PRINCIPAL) y el rubro AGRO almacenable (consumo 612101) y el centro PRO con destino 921101: los 2,000 kg de páprika del acopiador (TBR-1) aceptados
    y liquidados con factura entran al kárdex a S/ 22,200.00 (S/ 11.10 el kilo). Cajas PAP-CJ25 y PAP-CJ10 (rubro PTER, 211101) en las
    presentaciones CJ-25 y CJ-10, y el descarte PAP-DES (rubro DESC, 222101). Devuelve los ids y la recepción."""
    from tests.integration.utils import almacenes
    m = preparar_liquidacion(url, cliente_http, e, t)
    ejecutar(url, "UPDATE rubro SET afecta_almacen = true WHERE empresa_id = %s AND codigo = 'AGRO' RETURNING 1", (e['id'],))
    ejecutar(url, """UPDATE rubro_cuenta c SET cuenta_consumo = '612101' FROM rubro r WHERE r.id = c.rubro_id AND r.empresa_id = %s AND r.codigo = 'AGRO'
                     RETURNING 1""", (e['id'],))
    ejecutar(url, "UPDATE centro_costo SET cuenta_destino = '921101' WHERE empresa_id = %s AND codigo = 'PRO' RETURNING id", (e['id'],))
    almacenes.activar(url, e)
    almacenes.almacen(url, e)
    rec = aceptada(cliente_http, t, m, productor_documento='20512345671')
    r = cliente_http.post('/api/agro/liquidaciones', json={'fecha': '2026-12-03', 'productor_documento': '20512345671', 'comprobante': '01', 'serie': 'E001',
                                                           'numero': '125', 'afectacion': 'gravado', 'detraccion_codigo': '032', 'almacen': 'PRINCIPAL',
                                                           'recepciones': [rec['id']]}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    m['caja25'] = _rubro_item(url, e, 'PTER', '211101', '711101', 'PAP-CJ25', 'Páprika entera caja 25 kg', 'NIU')
    m['caja10'] = ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id)
                                   SELECT %s, 'PAP-CJ10', 'Páprika entera caja 10 kg', 'agricola', 'NIU', id FROM rubro WHERE empresa_id = %s AND codigo = 'PTER'
                                   RETURNING id::text""", (e['id'], e['id']))[0][0]
    m['descarte'] = _rubro_item(url, e, 'DESC', '222101', '712101', 'PAP-DES', 'Páprika de descarte', 'KGM')
    r = cliente_http.put('/api/agro/presentaciones', json=PRESENTACIONES(m), headers=cabecera(t))
    assert r.status_code == 200, r.text
    m['recepcion'] = rec
    return m


def proceso(cliente_http, t: str, m: dict, kilos: str = '1000') -> dict:
    """Orden de proceso OPA-1 de páprika con `kilos` de TBR-1 desde el almacén PRINCIPAL (vale VFA-1 a S/ 11.10 el kilo)."""
    r = cliente_http.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': m['paprika']}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    p = r.json()
    r = cliente_http.post(f"/api/agro/procesos/{p['id']}/lotes", json={'fecha': '2026-12-04', 'recepcion_id': m['recepcion']['id'], 'kilos': kilos, 'almacen': 'PRINCIPAL'},
                          headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def producido(cliente_http, t: str, p: dict) -> dict:
    """Parte de OPA-1: 30 cajas CJ-25 G/EXTRA (750 kg), 15 cajas CJ-10 M/PRIMERA (150 kg), 60 kg de descarte nacional y 20 de desecho (merma 20 de 1,000)."""
    r = cliente_http.post(f"/api/agro/procesos/{p['id']}/produccion", json={'fecha': '2026-12-05', 'cajas': [
        {'presentacion': 'CJ-25', 'calibre': 'G', 'categoria': 'EXTRA', 'cajas': 30}, {'presentacion': 'CJ-10', 'calibre': 'M', 'categoria': 'PRIMERA', 'cajas': 15}],
        'descarte': [{'destino': 'nacional', 'kilos': '60'}, {'destino': 'desecho', 'kilos': '20'}]}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def proceso_esperado(p: dict, m: dict, **cambios) -> dict:
    """Cuerpo de OPA-1 con el vale VFA-1 de 1,000 kg de TBR-1 a S/ 11,100.00, sin producción ni cierre."""
    return {'id': p['id'], 'registro': 'OPA-1', 'fecha': '2026-12-04', 'item_id': m['paprika'], 'producto': 'PAP-SEC', 'descripcion': 'Páprika seca entera',
            'objeto_id': p['objeto_id'], 'observacion': None, 'estado': 'abierta', 'kilos_entrada': '1000.000', 'kilos_cajas': '0.000', 'kilos_descarte': '0.000',
            'lotes': [{'recepcion_id': m['recepcion']['id'], 'recepcion': 'TBR-1', 'vale': 'VFA-1', 'fecha': '2026-12-04', 'almacen': 'PRINCIPAL', 'kilos': '1000.000',
                       'costo': '11100.00'}], 'cajas': [], 'descarte': [], 'cierre': None, **cambios}


def cerrado(cliente_http, url: str, e: dict, t: str) -> tuple[dict, dict]:
    """en_planta + OPA-1 producida (30 cajas CJ-25 G/EXTRA y 15 CJ-10 M/PRIMERA) y cerrada el 2026-12-06 al costo real. Devuelve (m, proceso)."""
    m = en_planta(url, cliente_http, e, t)
    p = producido(cliente_http, t, proceso(cliente_http, t, m))
    r = cliente_http.post(f"/api/agro/procesos/{p['id']}/cierre", json={'fecha': '2026-12-06', 'almacen': 'PRINCIPAL', 'descarte_item_id': m['descarte'],
                                                                        'valor_kilo_nacional': '4.5'}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return m, r.json()


def pallet(cliente_http, t: str, p: dict, codigo: str = 'PL-001', cajas: int = 20) -> dict:
    """Pallet con `cajas` cajas CJ-25 G/EXTRA de la orden, armado el 2026-12-07 en la cámara C1."""
    r = cliente_http.post('/api/agro/pallets', json={'codigo': codigo, 'fecha': '2026-12-07', 'camara': 'C1', 'cajas': [
        {'proceso_id': p['id'], 'presentacion': 'CJ-25', 'calibre': 'G', 'categoria': 'EXTRA', 'cajas': cajas}]}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


DESPACHO = {'fecha': '2026-12-08', 'contenedor': 'msku1234567', 'precinto': 'pe-778899', 'termografo': 'tg-55', 'certificado_fitosanitario': 'SENASA-2026-1188',
            'certificado_origen': 'CO-2026-0451', 'cliente_documento': '20512345671', 'puerto_destino': 'Valencia, España'}


# ---- D-189: campo y cosecha propia ----
def campo(url: str, cliente_http, e: dict, t: str) -> dict:
    """en_planta + la campaña 2026 del lote L-01 (fundo alquilado F-01) y su cosecha de 2,000 kg netos de páprika en el ticket TBR-2 (origen propio,
    2026-12-02) con su calidad aceptada. Devuelve los ids con 'campana' y 'cosecha' (la recepción)."""
    m = en_planta(url, cliente_http, e, t)
    # D-200: la fruta propia va en su propio ítem (PAP-PRO, del mismo rubro AGRO) para no promediarse con la comprada
    m['propia'] = ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id)
                                  SELECT %s, 'PAP-PRO', 'Páprika seca de cosecha propia', 'agricola', 'KGM', id FROM rubro WHERE empresa_id = %s AND codigo = 'AGRO'
                                  RETURNING id::text""", (e['id'], e['id']))[0][0]
    ejecutar(url, "INSERT INTO agr_producto_propio (empresa_id, item_id, item_propio_id) VALUES (%s, %s, %s) RETURNING item_id", (e['id'], m['paprika'], m['propia']))
    m.update(campana(cliente_http, t, m))
    m['cosecha'] = aceptada(cliente_http, t, m, origen='propio', campana_id=m['campana'], productor_documento=None, guia=None)
    return m


def vale_campana(cliente_http, t: str, m: dict, fecha: str = '2026-12-03', kilos: str = '100') -> dict:
    """Vale de salida de `kilos` de páprika del almacén PRINCIPAL al objeto de costo de la campaña (a S/ 11.10 el kilo). Devuelve la campaña."""
    c = cliente_http.get(f"/api/agro/campanas/{m['campana']}/costo", headers=cabecera(t)).json()
    r = cliente_http.post('/api/almacenes/salidas', json={'fecha': fecha, 'almacen': 'PRINCIPAL', 'objeto_id': c['objeto_id'],
                                                          'lineas': [{'item_id': m['paprika'], 'cantidad': kilos}]}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return c
