"""Utilidad: empresa con el módulo Textil activo, hilos, remitentes y talleres (no son lo que se prueba)."""
from tests.integration.utils.datos import cabecera, ejecutar, token


def activar(url: str, e: dict) -> None:
    ejecutar(url, """INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s, 'textil', 'textil', 'activo', '2026-01-01', daterange('2026-01-01', NULL)) RETURNING modulo""", (e['id'],))


def tercero(url: str, e: dict, ruc: str, nombre: str) -> str:
    return ejecutar(url, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor, es_cliente) VALUES (%s,'6',%s,%s,true,true) RETURNING id::text",
                    (e['id'], ruc, nombre))[0][0]


def hilo(url: str, e: dict, codigo: str = 'HIL-30-1', descripcion: str = 'Hilo algodón pima 30/1 peinado') -> str:
    r = ejecutar(url, """INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'HILO','Hilados',false,'promedio')
                         ON CONFLICT (empresa_id, codigo) DO UPDATE SET nombre = EXCLUDED.nombre RETURNING id::text""", (e['id'],))[0][0]
    return ejecutar(url, "INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,%s,%s,'hilo','KGM',%s) RETURNING id::text",
                    (e['id'], codigo, descripcion, r))[0][0]


def preparar(url: str, e: dict) -> dict:
    """Textil activo; hilo HIL-30-1; Hilados del Sur (proveedor, RUC 20131312955), Confecciones Andinas (cliente dueño, RUC 20100047218) y
    Tejidos Rímac (tejeduría, RUC 20512345671)."""
    activar(url, e)
    return {'hilo': hilo(url, e), 'proveedor': tercero(url, e, '20131312955', 'Hilados del Sur S.A.C.'),
            'cliente': tercero(url, e, '20100047218', 'Confecciones Andinas S.A.C.'), 'taller': tercero(url, e, '20512345671', 'Tejidos Rímac S.A.C.')}


INGRESO = {'fecha': '2026-11-10', 'guia': 'T001-4587', 'ruc_remitente': '20131312955', 'dueno': 'propio', 'lote': 'L-2611', 'bultos': 20, 'conos': 240,
           'peso_bruto': '1015.500', 'tara': '15.500'}


def ingreso(cliente_http, t: str, m: dict, **cambios) -> dict:
    """Lote de 1,000 kg netos de HIL-30-1 (bruto 1,015.5; tara 15.5) con la guía T001-4587, propio, de Hilados del Sur."""
    r = cliente_http.post('/api/textil/hilos', json={**INGRESO, 'item_id': m['hilo'], **cambios}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def partida(cliente_http, t: str, lotes: list[dict], **cambios) -> dict:
    r = cliente_http.post('/api/textil/partidas', json={'fecha': '2026-11-11', 'dueno': 'propio', 'descripcion': 'Jersey 30/1 pima crudo', 'tipo_tejido': 'jersey',
                                                       'galga': 24, 'diametro': 30, 'densidad': '150', 'ancho': '180', 'prenda': 'Polo', 'lotes': lotes, **cambios},
                          headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def enviada(cliente_http, url: str, e: dict, kilos: str = '400', destino: str = 'tercero') -> tuple[dict, str]:
    """Partida PTX-1 de 600 kg de hilo propio con `kilos` enviados a tejer (guía T001-90) a Tejidos Rímac o a planta."""
    m = preparar(url, e)
    t = token(cliente_http, e['admin'])
    p = partida(cliente_http, t, [{'lote_id': ingreso(cliente_http, t, m)['id'], 'kilos': '600'}])
    cuerpo = {'fecha': '2026-11-12', 'guia': 'T001-90', 'destino': destino, 'kilos': kilos, **({'ruc_taller': '20512345671'} if destino == 'tercero' else {})}
    r = cliente_http.post(f"/api/textil/partidas/{p['id']}/envios", json=cuerpo, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json(), t


def recepcion(cliente_http, t: str, p: dict, rollos: list[dict], **cambios) -> dict:
    cuerpo = {'fecha': '2026-11-14', 'guia': 'R001-15', 'destino': 'tercero', 'ruc_taller': '20512345671', 'cierra': True, 'rollos': rollos, **cambios}
    r = cliente_http.post(f"/api/textil/partidas/{p['id']}/recepciones", json=cuerpo, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def defectos(url: str, e: dict) -> None:
    """Tabla de defectos de la empresa: HUE hueco, MAN mancha de aceite, BAR barrado."""
    for c, n in (('HUE', 'Hueco'), ('MAN', 'Mancha de aceite'), ('BAR', 'Barrado')):
        ejecutar(url, 'INSERT INTO tex_defecto (empresa_id, codigo, nombre) VALUES (%s,%s,%s) RETURNING codigo', (e['id'], c, n))


def cruda(cliente_http, url: str, e: dict) -> tuple[dict, str]:
    """Partida PTX-1 tejida por Tejidos Rímac: 400 kg de hilo, 394.5 kg de crudo en los rollos R-1 (198.2) y R-2 (196.3), tejido cerrado.
    Además: Tintorería Lima (RUC 20547896321), Lavandería Industrial (RUC 20601478523) y tolerancias teñido oscuro 8–15 % y lavado 1–4 %."""
    p, t = enviada(cliente_http, url, e)
    tercero(url, e, '20547896321', 'Tintorería Lima S.A.C.')
    tercero(url, e, '20601478523', 'Lavandería Industrial S.A.C.')
    ejecutar(url, "INSERT INTO tex_tolerancia (empresa_id, etapa, clase, minima, maxima) VALUES (%s,'tenido','oscuro',8,15), (%s,'lavado','general',1,4) RETURNING 1",
             (e['id'], e['id']))
    return recepcion(cliente_http, t, p, [{'numero': 'R-1', 'kilos': '198.200'}, {'numero': 'R-2', 'kilos': '196.300'}]), t


def proceso(cliente_http, t: str, p: dict, ruta: str, cuerpo: dict) -> dict:
    r = cliente_http.post(f"/api/textil/partidas/{p['id']}/{ruta}", json=cuerpo, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def almacen_tela(url: str, e: dict) -> dict:
    """Almacenes activo con el almacén PRINCIPAL; rubro TELA (existencia 241101, consumo 612101) con la tela TEL-JER-NAV; rubro HILA
    almacenable con el hilo HIL-ALM y 600 kg de saldo a S/ 15.00 el kilo; el centro PRO con destino 921101."""
    from tests.integration.utils import almacenes
    almacenes.activar(url, e)
    almacenes.almacen(url, e)
    ejecutar(url, "UPDATE centro_costo SET cuenta_destino = '921101' WHERE empresa_id = %s AND codigo = 'PRO' RETURNING id", (e['id'],))
    rubro = lambda codigo: ejecutar(url, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,%s,%s,true,'promedio')
                                            RETURNING id)
                                            INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra, cuenta_existencia, cuenta_variacion, cuenta_consumo)
                                            SELECT %s, id, '602101', '241101', '612101', '612101' FROM r RETURNING rubro_id::text""", (e['id'], codigo, codigo, e['id']))[0][0]
    item = lambda codigo, desc, tipo, r: ejecutar(url, "INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,%s,%s,%s,'KGM',%s) RETURNING id::text",
                                                  (e['id'], codigo, desc, tipo, r))[0][0]
    return {'tela': item('TEL-JER-NAV', 'Jersey 30/1 pima navy acabado', 'tela', rubro('TELA')), 'hilo_almacen': item('HIL-ALM', 'Hilo pima 30/1 en almacén', 'hilo', rubro('HILA'))}


def lista_para_liquidar(cliente_http, url: str, e: dict) -> tuple[dict, str, dict]:
    """PTX-1 propia: 400 kg de hilo a Tejidos Rímac (a S/ 2.50 el kilo pactado), 394.5 de crudo conforme, teñido en Tintorería Lima (S/ 6.00 el
    kilo, clase oscuro) 394.5 → 350, lavado en planta 350 → 341; el hilo se cargó a la partida con un vale de 400 kg a S/ 15.00 (S/ 6,000.00)."""
    m = almacen_tela(url, e)
    p, t = cruda(cliente_http, url, e)
    ejecutar(url, "UPDATE tex_movimiento SET precio_kilo = 2.5 WHERE partida_id = %s AND tipo = 'envio' RETURNING 1", (p['id'],))
    ejecutar(url, 'UPDATE tex_partida_hilo SET kilos = 400 WHERE partida_id = %s RETURNING 1', (p['id'],))
    for r in p['rollos']:
        assert cliente_http.put(f"/api/textil/rollos/{r['id']}/auditoria", json={'dictamen': 'conforme'}, headers=cabecera(t)).status_code == 200
    proceso(cliente_http, t, p, 'envios', {'fecha': '2026-11-15', 'etapa': 'tenido', 'guia': 'T001-120', 'destino': 'tercero', 'ruc_taller': '20547896321',
                                           'kilos': '394.5', 'clase': 'oscuro', 'color': 'Navy', 'precio_kilo': '6', 'ruc_origen': '20512345671'})
    proceso(cliente_http, t, p, 'recepciones', {'fecha': '2026-11-18', 'etapa': 'tenido', 'guia': 'R005-77', 'destino': 'tercero', 'ruc_taller': '20547896321',
                                                'kilos': '350', 'cierra': True})
    proceso(cliente_http, t, p, 'envios', {'fecha': '2026-11-19', 'etapa': 'lavado', 'guia': 'T001-130', 'destino': 'planta', 'kilos': '350'})
    proceso(cliente_http, t, p, 'recepciones', {'fecha': '2026-11-20', 'etapa': 'lavado', 'guia': 'L010-5', 'destino': 'planta', 'kilos': '341', 'cierra': True})
    r = cliente_http.post('/api/almacenes/saldo-inicial', json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL', 'lineas': [{'item_id': m['hilo_almacen'], 'cantidad': '600',
                          'costo_total': '9000.00'}]}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    objeto = ejecutar(url, 'SELECT objeto_costo_id::text FROM tex_partida WHERE documento_id = %s', (p['id'],))[0][0]
    r = cliente_http.post('/api/almacenes/salidas', json={'fecha': '2026-11-12', 'almacen': 'PRINCIPAL', 'objeto_id': objeto, 'lineas': [{'item_id': m['hilo_almacen'],
                          'cantidad': '400'}]}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return p, t, m


def en_tintoreria(cliente_http, url: str, e: dict) -> tuple[dict, str]:
    """La partida cruda (394.5 kg) enviada a teñir a Tintorería Lima (guía T001-120, clase oscuro, color Navy)."""
    p, t = cruda(cliente_http, url, e)
    return proceso(cliente_http, t, p, 'envios', {'fecha': '2026-11-15', 'etapa': 'tenido', 'guia': 'T001-120', 'destino': 'tercero', 'ruc_taller': '20547896321',
                                                  'kilos': '394.5', 'clase': 'oscuro', 'color': 'Navy'}), t


def exige_visto_bueno(cliente_http, t: str) -> None:
    r = cliente_http.put('/api/textil/configuracion', json={'visto_bueno_despacho': True}, headers=cabecera(t))
    assert r.status_code == 200, r.text
