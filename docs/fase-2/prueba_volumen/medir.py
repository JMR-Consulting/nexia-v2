"""Mide los reportes de la edición Contable sobre la base de volumen: tres llamadas por reporte (la primera en frío)."""
import json
import os
import statistics
import time

import psycopg2
import requests

API = 'http://localhost:8770/api'
s = requests.Session()
s.headers['Authorization'] = 'Bearer ' + s.post(API + '/auth/login', json={'correo': 'vol@nexia.pe', 'clave': os.environ['NEXIA_VOLUMEN_CLAVE']}).json()['token']
db = psycopg2.connect(os.environ['NEXIA_VOLUMEN_BD'])
k = db.cursor()
k.execute("SELECT id::text FROM tes_cuenta LIMIT 1"); banco = k.fetchone()[0]
M = '2026-06'   # mes típico
REPORTES = [
    ('Contabilidad', 'Balance de comprobación (año acumulado a dic)', '/contabilidad/balance', {'periodo': '2026-12'}),
    ('Contabilidad', 'Balance de comprobación · Excel', '/contabilidad/balance', {'periodo': '2026-12', 'formato': 'xlsx'}),
    ('Contabilidad', 'Balance de comprobación · PDF', '/contabilidad/balance', {'periodo': '2026-12', 'formato': 'pdf'}),
    ('Contabilidad', 'Libro diario del mes', '/contabilidad/diario', {'periodo': M}),
    ('Contabilidad', 'Libro diario del mes · Excel', '/contabilidad/diario', {'periodo': M, 'formato': 'xlsx'}),
    ('Contabilidad', 'Libro diario del mes · PDF', '/contabilidad/diario', {'periodo': M, 'formato': 'pdf'}),
    ('Contabilidad', 'Libro mayor 121201 del mes', '/contabilidad/mayor', {'cuenta': '121201', 'periodo': M}),
    ('Contabilidad', 'Libro mayor 121201 · PDF', '/contabilidad/mayor', {'cuenta': '121201', 'periodo': M, 'formato': 'pdf'}),
    ('Contabilidad', 'Asientos del mes (lista)', '/contabilidad/asientos', {'periodo': M}),
    ('Contabilidad', 'PLE 5.1 Libro diario del mes', f'/contabilidad/ple/{M}/050100', {}),
    ('Contabilidad', 'PLE 5.3 Detalle del plan contable', f'/contabilidad/ple/{M}/050300', {}),
    ('Contabilidad', 'PLE 6.1 Libro mayor del mes', f'/contabilidad/ple/{M}/060100', {}),
    ('Contabilidad', 'Validación PLE 5.1 del mes (D-244)', f'/contabilidad/ple/{M}/050100/validacion', {}),
    ('Contabilidad', 'Validación PLE 6.1 del mes (D-244)', f'/contabilidad/ple/{M}/060100/validacion', {}),
    ('Contabilidad', 'Validación PLE 5.3 (D-244)', f'/contabilidad/ple/{M}/050300/validacion', {}),
    ('Contabilidad', 'Mis vencimientos (D-230)', '/contabilidad/vencimientos', {'anio': '2026'}),
    ('Controles', 'Conciliación entre módulos del mes (D-241)', '/conciliacion', {'periodo': M}),
    ('Contabilidad', 'Expediente tributario del mes', '/contabilidad/expedientes', {'periodo': M}),
    ('Contabilidad', 'Control de no habidos del mes', '/contabilidad/controles/no-habidos', {'periodo': M}),
    ('Contabilidad', 'Guías sin comprobante del mes', '/contabilidad/controles/guias-sin-factura', {'periodo': M}),
    ('Ventas', 'Registro de ventas del mes', '/ventas', {'periodo': M}),
    ('Compras', 'Registro de compras del mes', '/compras', {'periodo': M}),
    ('Tesorería', 'Cartera por cobrar pendiente', '/tesoreria/cartera', {'lado': 'cobrar', 'pendientes': 'true'}),
    ('Tesorería', 'Cartera por cobrar completa (año)', '/tesoreria/cartera', {'lado': 'cobrar'}),
    ('Tesorería', 'Cartera por pagar pendiente', '/tesoreria/cartera', {'lado': 'pagar', 'pendientes': 'true'}),
    ('Tesorería', 'Movimientos del banco (año)', '/tesoreria/movimientos', {'desde': '2026-01-01', 'hasta': '2026-12-31', 'cuenta_id': banco}),
    ('Tesorería', 'Cuentas con saldo', '/tesoreria/cuentas', {}),
    ('Tesorería', 'Bancarización del mes', '/tesoreria/controles/bancarizacion', {'periodo': M}),
    ('Controles', 'Cartera contra contabilidad al 31/12', '/controles/cartera', {'fecha': '2026-12-31'}),
    ('Núcleo', 'Búsqueda de terceros', '/terceros', {'buscar': 'Cliente 03'}),
    ('Estudio contable', 'Panel del estudio', '/estudio/panel', {'periodo': M}),
]


def medir(ruta, params):
    t = []
    for _ in range(3):
        a = time.perf_counter(); r = s.get(API + ruta, params=params, timeout=600); t.append(time.perf_counter() - a)
        assert r.status_code == 200, (ruta, params, r.status_code, r.text[:300])
    filas = None
    if 'json' in r.headers.get('content-type', ''):
        j = r.json()
        filas = len(j) if isinstance(j, list) else next((len(v) for v in j.values() if isinstance(v, list)), None) if isinstance(j, dict) else None
    return {'frio_ms': round(t[0] * 1000), 'mediana_ms': round(statistics.median(t) * 1000), 'kb': round(len(r.content) / 1024), 'filas': filas}


salida = []
for modulo, nombre, ruta, params in REPORTES:
    try:
        m = medir(ruta, params)
    except AssertionError as e:
        m = {'error': str(e)[:300]}
    salida.append({'modulo': modulo, 'reporte': nombre, **m}); print(salida[-1], flush=True)
k.execute("""SELECT (SELECT count(*) FROM venta), (SELECT count(*) FROM compra), (SELECT count(*) FROM asiento), (SELECT count(*) FROM asiento_linea),
                    (SELECT count(*) FROM tes_documento), (SELECT count(*) FROM evento), pg_size_pretty(pg_database_size('nexia_volumen'))""")
json.dump({'volumen': dict(zip(('ventas', 'compras', 'asientos', 'lineas_asiento', 'cartera', 'eventos', 'tamano_bd'), k.fetchone())), 'reportes': salida},
          open('medicion.json', 'w'), indent=1, default=str)
