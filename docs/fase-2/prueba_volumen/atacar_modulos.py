"""Segunda revisión de seguridad (D-245): las operaciones de la API, con todos los módulos, contra las siete empresas de demostración.
Tres identidades hostiles: 1) sin token, 2) usuario de la distribuidora sin ningún permiso, 3) administrador de otra empresa (edición
Enterprise, todos los módulos) usando identificadores reales de las víctimas. Una fuga es cualquier identificador o RUC de una víctima en
una respuesta exitosa que no estaba en la propia petición. Uso: NEXIA_ATAQUE_API, NEXIA_ATAQUE_BD, NEXIA_ATAQUE_CLAVES="ajena cero"."""
import json
import os
import re
import sys
import uuid
from collections import Counter, defaultdict

import psycopg2
import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'backend'))
from app.main import app  # noqa: E402  (solo para leer el esquema; la API se ataca por HTTP)

API = os.environ.get('NEXIA_ATAQUE_API', 'http://localhost:8771')
AJENA, CERO = os.environ['NEXIA_ATAQUE_CLAVES'].split()
d = app.openapi()
db = psycopg2.connect(os.environ['NEXIA_ATAQUE_BD']); k = db.cursor()


def token(correo, clave):
    r = requests.post(API + '/api/auth/login', json={'correo': correo, 'clave': clave})
    assert r.status_code == 200, r.text
    return r.json()['token']


T_CERO, T_AJENO = token('cero@nexia.pe', CERO), token('ajena@nexia.pe', AJENA)
k.execute("SELECT id, ruc FROM empresa WHERE ruc LIKE '2099999%'")
VICTIMAS = k.fetchall()
V_EMP = [str(x[0]) for x in VICTIMAS]
# todos los identificadores de las víctimas, por tabla con empresa_id e id uuid
k.execute("""SELECT c.table_name FROM information_schema.columns c JOIN information_schema.columns i ON i.table_name = c.table_name AND i.column_name = 'id'
             AND i.data_type = 'uuid' AND i.table_schema = 'public' WHERE c.column_name = 'empresa_id' AND c.table_schema = 'public' ORDER BY 1""")
TABLAS = [t for (t,) in k.fetchall()]
TODOS, MUESTRA = set(V_EMP), {}
for t in TABLAS:
    k.execute(f'SELECT id::text, empresa_id::text FROM "{t}" WHERE empresa_id::text = ANY(%s)', (V_EMP,))
    filas = k.fetchall()
    TODOS.update(i for i, _ in filas)
    if filas:
        MUESTRA[t] = filas[0][0]
VICTIMA = list(MUESTRA.values())
RUCS = re.compile('|'.join(r for _, r in VICTIMAS))
UUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')
print(f'{len(VICTIMAS)} empresas víctima, {len(TABLAS)} tablas con empresa, {len(TODOS)} identificadores, {len(VICTIMA)} usados en rutas')


def fuga(texto: str, pedido: str) -> bool:
    return bool(RUCS.search(texto)) or any(u in TODOS and u not in pedido for u in UUID.findall(texto))


def relleno(nombre):
    n = nombre.lower()
    if 'periodo' in n: return '2026-11'
    if n == 'libro': return '050100'
    if 'ruc' in n: return VICTIMAS[0][1]
    if 'anio' in n or 'año' in n: return '2026'
    return None


ESQ = d['components']['schemas']


def ejemplo(esq, nombre='', prof=0):
    if '$ref' in esq:
        esq = ESQ[esq['$ref'].split('/')[-1]]
    if 'anyOf' in esq:
        esq = next((x for x in esq['anyOf'] if x.get('type') != 'null'), esq['anyOf'][0])
    if 'allOf' in esq:
        esq = esq['allOf'][0]
    t = esq.get('type'); n = nombre.lower()
    if 'enum' in esq: return esq['enum'][0]
    if 'const' in esq: return esq['const']
    if t == 'object' or 'properties' in esq:
        return {} if prof > 4 else {c: ejemplo(v, c, prof + 1) for c, v in esq.get('properties', {}).items() if c in esq.get('required', [])}
    if t == 'array':
        return [ejemplo(esq.get('items', {}), nombre, prof + 1)] if prof < 4 else []
    if t == 'boolean': return False
    if t in ('integer', 'number'): return max(1, esq.get('minimum', 1))
    if esq.get('format') == 'uuid' or n.endswith('_id') or n == 'id': return VICTIMA_DEF
    if esq.get('format') == 'date' or 'fecha' in n or n in ('desde', 'hasta', 'corte', 'emision', 'vencimiento'): return '2026-11-15'
    if 'periodo' in n: return '2026-11'
    if 'ruc' in n or 'numero_documento' in n: return '20100000017'
    if 'correo' in n: return 'x@nexia.pe'
    if 'cuenta' in n: return '104101'
    pat = esq.get('pattern')
    for v in ('1', '01', 'F001'):
        if pat and re.fullmatch(pat, v): return v
    return 'Prueba de seguridad'[: esq.get('maxLength', 40)] if esq.get('minLength', 1) <= 19 else 'x' * esq['minLength']


k.execute("SELECT id::text FROM documento WHERE empresa_id::text = ANY(%s) LIMIT 1", (V_EMP,))
VICTIMA_DEF = k.fetchone()[0]
VICTIMA.append(VICTIMA_DEF)


def cuerpo_de(op):
    c = op.get('requestBody', {}).get('content', {}).get('application/json')
    return ejemplo(c['schema']) if c else None


def huella():
    """Filas de las víctimas por tabla: el barrido no debe agregar, cambiar ni borrar ninguna."""
    out = {}
    for t in TABLAS:
        k.execute(f'SELECT count(*), md5(coalesce(string_agg(x::text, \'\' ORDER BY x.id), \'\')) FROM "{t}" x WHERE empresa_id::text = ANY(%s)', (V_EMP,))
        out[t] = k.fetchone()
    db.rollback()
    return out


ANTES = huella()


resultados, ops = defaultdict(list), 0
for ruta, metodos in d['paths'].items():
    if not ruta.startswith('/api/') or ruta.startswith(('/api/auth/login', '/api/auth/logout', '/api/auth/empresa')) and ruta != '/api/auth/empresas':
        continue
    params = re.findall(r'{(\w+)}', ruta)
    for metodo in ('get', 'post', 'put', 'delete', 'patch'):
        if metodo not in metodos:
            continue
        ops += 1
        cuerpo = cuerpo_de(metodos[metodo]) if metodo in ('post', 'put', 'patch') else None
        u = ruta
        for p in params:
            u = u.replace('{' + p + '}', relleno(p) or str(uuid.uuid4()))
        for quien, cab in (('sin_token', {}), ('sin_permisos', {'Authorization': 'Bearer ' + T_CERO})):
            r = requests.request(metodo, API + u, headers=cab, json=cuerpo, timeout=120)
            resultados[quien].append((metodo.upper(), ruta, r.status_code, r.status_code < 300 and fuga(r.text, u + json.dumps(cuerpo))))
        peor = None
        for v in ([None] if not params else VICTIMA):
            u = ruta
            for p in params:
                u = u.replace('{' + p + '}', relleno(p) or v)
            r = requests.request(metodo, API + u, headers={'Authorization': 'Bearer ' + T_AJENO}, json=cuerpo, timeout=120)
            f = r.status_code < 300 and fuga(r.text, u + json.dumps(cuerpo))
            if peor is None or f or (r.status_code < 300 and not peor[3]) or r.status_code >= 500:
                peor = (metodo.upper(), u, r.status_code, f)
            if f or r.status_code >= 500:
                break
        resultados['otra_empresa'].append(peor)
DESPUES = huella()
cambios = [t for t in TABLAS if ANTES[t] != DESPUES[t]]
print('operaciones', ops, '· tablas de las víctimas modificadas por el barrido:', cambios or 'ninguna')
json.dump(resultados, open('ataque_modulos.json', 'w'), indent=0)
for quien, filas in resultados.items():
    print(quien, Counter(f[2] for f in filas).most_common())
    for f in filas:
        if f[3] or f[2] >= 500 or (quien == 'sin_token' and f[2] < 400 and f[1] != '/api/salud'):
            print('   !!', f)
