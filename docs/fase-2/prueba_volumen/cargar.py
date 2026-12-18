"""Prueba de volumen: un año (2026) de una empresa mediana cargado por los servicios del sistema (base local nexia_volumen).
Datos de carga generados para medir tiempos; no representan a ninguna empresa. Registra la latencia de cada alta."""
import json
import os
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal

import psycopg2
import requests

API = 'http://localhost:8770/api'
random.seed(2026)
s = requests.Session()
s.mount('http://', requests.adapters.HTTPAdapter(pool_connections=8, pool_maxsize=8))
s.headers['Authorization'] = 'Bearer ' + s.post(API + '/auth/login', json={'correo': 'vol@nexia.pe', 'clave': os.environ['NEXIA_VOLUMEN_CLAVE']}).json()['token']
db = psycopg2.connect(os.environ['NEXIA_VOLUMEN_BD']); db.autocommit = True
k = db.cursor()
k.execute('SELECT id::text FROM empresa'); E = k.fetchone()[0]
LAT = {}
ESTADO = 'estado.json'
est = json.load(open(ESTADO)) if len(sys.argv) > 1 and sys.argv[1] == 'seguir' else {}



def guardar():
    json.dump(est, open(ESTADO, 'w'))


def post(ruta, cuerpo, clave=None):
    t = time.perf_counter()
    r = s.post(API + ruta, json=cuerpo, timeout=120)
    LAT.setdefault(clave or ruta, []).append(time.perf_counter() - t)
    assert r.status_code in (200, 201), (ruta, r.status_code, r.text[:500], cuerpo)
    return r.json()


def ruc(base):
    p = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)
    d = f'20{base:08d}'
    return d + str((11 - sum(int(a) * b for a, b in zip(d, p)) % 11) % 10)


# 1. maestros
if 'clientes' not in est:
    terceros = [{'tipo_documento': '6', 'numero_documento': ruc(10000000 + i), 'nombre': f'Cliente {i:04d} S.A.C.', 'es_cliente': True} for i in range(400)]
    terceros += [{'tipo_documento': '6', 'numero_documento': ruc(30000000 + i), 'nombre': f'Proveedor {i:04d} S.A.C.', 'es_proveedor': True} for i in range(250)]
    k.execute('SELECT count(*) FROM tercero WHERE empresa_id = %s', (E,))
    if k.fetchone()[0] == 0:
        post('/terceros/importacion', {'terceros': terceros})
    k.execute('SELECT numero_documento, id::text, es_cliente FROM tercero WHERE empresa_id = %s', (E,))
    filas = k.fetchall()
    est['clientes'] = [i for n, i, c in filas if c]
    est['proveedores'] = [i for n, i, c in filas if not c]

    def rubro(cod, nom, venta=None, compra=None):
        k.execute("INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,%s,%s,false,'promedio') RETURNING id::text", (E, cod, nom))
        i = k.fetchone()[0]
        k.execute('INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_venta, cuenta_compra) VALUES (%s,%s,%s,%s)', (E, i, venta, compra))
        return i
    rv = [rubro('SV1', 'Servicios de mantenimiento', venta='704101'), rubro('SV2', 'Servicios de instalación', venta='704101')]
    rc = [rubro('GS1', 'Servicios de terceros', compra='639101'), rubro('GS2', 'Alquileres', compra='635101'),
          rubro('GS3', 'Suministros diversos', compra='656101'), rubro('GS4', 'Transporte recibido', compra='631101')]
    est['items_venta'], est['items_compra'] = [], []
    for j in range(40):
        k.execute("INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,%s,%s,'servicio','ZZ',%s) RETURNING id::text",
                  (E, f'V{j:03d}', f'Servicio de venta {j:03d}', rv[j % 2]))
        est['items_venta'].append(k.fetchone()[0])
    for j in range(30):
        k.execute("INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,%s,%s,'servicio','ZZ',%s) RETURNING id::text",
                  (E, f'C{j:03d}', f'Servicio de compra {j:03d}', rc[j % 4]))
        est['items_compra'].append(k.fetchone()[0])
    est['banco'] = post('/tesoreria/cuentas', {'codigo': 'BCP', 'nombre': 'Banco cta. cte. MN', 'tipo': 'banco', 'moneda': 'PEN',
                                               'cuenta_contable': '104101', 'saldo_inicial': '500000.00', 'fecha_inicial': '2026-01-01'})['id']
    guardar()

DIAS = [date(2026, 1, 1) + timedelta(d) for d in range(365)]
HABILES = [d for d in DIAS if d.weekday() < 5]


def lineas(items, cc):
    return [{'item_id': random.choice(items), 'cantidad': str(random.randint(1, 20)),
             'base': str(Decimal(random.randint(5000, 1200000)) / 100), **({'centro_costo': random.choice(cc)} if cc else {})}
            for _ in range(random.choices((1, 2, 3, 4, 6), (45, 25, 15, 10, 5))[0])]


# 2. comprobantes: 11,700 facturas de venta, 300 notas de crédito, 9,000 compras
def venta(n):
    f = random.choice(HABILES)
    usd = random.random() < 0.08
    c = {'tipo': '01', 'cliente_id': random.choice(est['clientes']), 'serie': 'F001', 'numero': str(n), 'fecha_emision': f.isoformat(),
         'fecha_vencimiento': (f + timedelta(random.choice((0, 15, 30, 45, 60)))).isoformat(), 'lineas': lineas(est['items_venta'], None),
         **({'moneda': 'USD', 'tipo_cambio': '3.750000'} if usd else {})}
    r = post('/ventas', c, 'alta venta')
    return [r['id'], c['fecha_vencimiento'], c['fecha_emision'], usd]


def compra(n):
    f = random.choice(HABILES)
    c = {'tipo': '01', 'proveedor_id': random.choice(est['proveedores']), 'serie': f'F{random.randint(1, 99):03d}', 'numero': str(n),
         'fecha_emision': f.isoformat(), 'fecha_vencimiento': (f + timedelta(random.choice((0, 30, 60)))).isoformat(),
         'lineas': lineas(est['items_compra'], ('ADM', 'VEN', 'PRO'))}
    r = post('/compras', c, 'alta compra')
    return [r['id'], c['fecha_vencimiento'], c['fecha_emision'], False]


def lote(nombre, f, rango, previos=None):
    hechos = est.setdefault(nombre, {})
    if previos:
        k.execute(previos)
        for n, *r in k.fetchall():
            hechos.setdefault(n, r)
    pend = [n for n in rango if str(n) not in hechos]
    t = time.time()
    with ThreadPoolExecutor(4) as ex:
        for i, (n, r) in enumerate(zip(pend, ex.map(f, pend)), 1):
            hechos[str(n)] = r
            if i % 500 == 0:
                guardar(); print(nombre, i, len(pend), f'{time.time() - t:.0f}s', flush=True)
    guardar()


lote('ventas', venta, range(1, 11701), "SELECT v.numero, v.documento_id::text, v.fecha_vencimiento::text, v.fecha_emision::text, d.moneda = 'USD' FROM venta v JOIN documento d ON d.id = v.documento_id WHERE v.serie = 'F001'")
lote('compras', compra, range(100001, 109001), "SELECT numero, documento_id::text, fecha_vencimiento::text, fecha_emision::text, false FROM compra WHERE numero::int > 100000")


def nota(n):
    ref = est['ventas'][str(n - 20000)]
    k2 = db.cursor(); k2.execute('SELECT fecha_emision, cliente_id::text FROM venta WHERE documento_id = %s', (ref[0],))
    f, cli = k2.fetchone()
    c = {'tipo': '07', 'cliente_id': cli, 'serie': 'FC01', 'numero': str(n), 'fecha_emision': min(f + timedelta(5), date(2026, 12, 31)).isoformat(),
         'referencia_id': ref[0], 'motivo': '09', 'lineas': lineas(est['items_venta'], None)[:1]}
    c['lineas'][0]['base'] = '10.00'
    return [post('/ventas', c, 'alta nota de crédito')['id']]


lote('notas', nota, range(20001, 20301), "SELECT numero, documento_id::text FROM venta WHERE serie = 'FC01'")


# 3. tesorería: 6,000 cobros y 3,000 pagos de lo vencido
def mov(lado):
    def f(x):
        doc, venc, emi, usd = x
        fecha = min(max(date.fromisoformat(venc), date.fromisoformat(emi)) + timedelta(random.randint(0, 10)), date(2026, 12, 31))
        saldo = s.get(API + '/tesoreria/cartera/' + doc, timeout=60).json()['saldo']
        if Decimal(saldo) <= 0:
            return 0
        c = {'cuenta_id': est['banco_usd'] if usd else est['banco'], 'documento_id': doc, 'fecha': fecha.isoformat(), 'importe': str(saldo), **({'tipo_cambio': '3.760000'} if usd else {})}
        post('/tesoreria/' + ('cobros' if lado == 'cobrar' else 'pagos'), c, 'alta ' + ('cobro' if lado == 'cobrar' else 'pago'))
        return 1
    return f


ventas = [v for v in est['ventas'].values()]
compras = [v for v in est['compras'].values()]
random.shuffle(ventas); random.shuffle(compras)
est.setdefault('cobros_lista', [v for v in ventas[:6000]]); est.setdefault('pagos_lista', [v for v in compras[:3000]])
if 'banco_usd' not in est:
    est['banco_usd'] = post('/tesoreria/cuentas', {'codigo': 'BCPUS', 'nombre': 'Banco cta. cte. ME', 'tipo': 'banco', 'moneda': 'USD',
                                                   'cuenta_contable': '104102', 'saldo_inicial': '100000.00', 'fecha_inicial': '2026-01-01'})['id']
    guardar()
lote('cobros', lambda i: mov('cobrar')(est['cobros_lista'][i]), range(6000))
lote('pagos', lambda i: mov('pagar')(est['pagos_lista'][i]), range(3000))

json.dump({k: {'n': len(v), 'media_ms': round(1000 * sum(v) / len(v)), 'p95_ms': round(1000 * sorted(v)[int(len(v) * .95)]), 'max_ms': round(1000 * max(v))}
           for k, v in LAT.items()}, open('latencia_altas.json', 'w'), indent=1)
print('listo')
