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
