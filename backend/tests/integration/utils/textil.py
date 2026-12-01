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
