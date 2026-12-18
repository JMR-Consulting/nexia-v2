"""Revisión de seguridad: recorre las 435 operaciones de la API con tres identidades hostiles.
1) sin token, 2) usuario de la empresa sin ningún permiso, 3) administrador de otra empresa usando identificadores de la víctima."""
import json
import os
import re
import uuid
from collections import Counter, defaultdict

import psycopg2
import requests

API = 'http://localhost:8770'
d = json.load(open('openapi.json'))
db = psycopg2.connect(os.environ['NEXIA_VOLUMEN_BD']); k = db.cursor()


def token(correo, clave):
    return requests.post(API + '/api/auth/login', json={'correo': correo, 'clave': clave}).json()['token']


CERO = token('cero@nexia.pe', os.environ['NEXIA_SEG_CLAVE_CERO'])
AJENO = token('ajena@nexia.pe', os.environ['NEXIA_SEG_CLAVE_AJENA'])
k.execute("SELECT id FROM empresa WHERE ruc = '20600000099'"); A = k.fetchone()[0]
# un id real de la víctima por cada tabla con empresa_id y columna id uuid
k.execute("""SELECT c.table_name FROM information_schema.columns c JOIN information_schema.columns i ON i.table_name = c.table_name AND i.column_name = 'id'
             AND i.data_type = 'uuid' WHERE c.column_name = 'empresa_id' AND c.table_schema = 'public' AND i.table_schema = 'public'""")
IDS = {}
for (t,) in k.fetchall():
    k.execute(f'SELECT id::text FROM "{t}" WHERE empresa_id = %s LIMIT 1', (A,)); r = k.fetchone()
    if r: IDS[t] = r[0]
k.execute("SELECT id::text FROM documento WHERE empresa_id = %s LIMIT 1", (A,)); DOC = k.fetchone()[0]
VICTIMA = list(IDS.values()) + [DOC]
SENAL = re.compile(r'Cliente 0\d{3}|Proveedor 0\d{3}|20600000099|Empresa Volumen')


def relleno(nombre, ruta):
    n = nombre.lower()
    if 'periodo' in n: return '2026-06'
    if n in ('libro',): return '050100'
    if 'ruc' in n: return '20600000099'
    if 'anio' in n or 'año' in n: return '2026'
    return None


def candidatos(ruta, params):
    """Para el ataque cruzado prueba cada id de la víctima en el primer parámetro uuid (las demás quedan con el primero)."""
    out = []
    base = {p: relleno(p, ruta) for p in params}
    uu = [p for p in params if base[p] is None]
    if not uu:
        return [base]
    for v in VICTIMA:
        b = dict(base); b.update({p: v for p in uu}); out.append(b)
    return out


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
        if prof > 4: return {}
        return {c: ejemplo(v, c, prof + 1) for c, v in esq.get('properties', {}).items() if c in esq.get('required', [])}
    if t == 'array':
        return [ejemplo(esq.get('items', {}), nombre, prof + 1)] if prof < 4 else []
    if t == 'boolean': return False
    if t in ('integer', 'number'): return max(1, esq.get('minimum', 1))
    if esq.get('format') == 'uuid' or n.endswith('_id') or n == 'id': return VICTIMA_DEF
    if esq.get('format') == 'date' or 'fecha' in n or n in ('desde', 'hasta', 'corte', 'emision', 'vencimiento'): return '2026-06-15'
    if 'periodo' in n: return '2026-06'
    if 'ruc' in n or 'numero_documento' in n: return '20100000017'
    if 'correo' in n: return 'x@nexia.pe'
    if 'cuenta' in n: return '104101'
    pat = esq.get('pattern')
    if pat and re.fullmatch(pat, '1'): return '1'
    if pat and re.fullmatch(pat, '01'): return '01'
    if pat and re.fullmatch(pat, 'F001'): return 'F001'
    return 'Prueba de seguridad'[: esq.get('maxLength', 40)] if esq.get('minLength', 1) <= 19 else 'x' * esq['minLength']


def cuerpo_de(op):
    c = op.get('requestBody', {}).get('content', {}).get('application/json')
    return ejemplo(c['schema']) if c else None


VICTIMA_DEF = DOC
resultados = defaultdict(list)
for ruta, ops in d['paths'].items():
    if not ruta.startswith('/api/') or ruta.startswith(('/api/auth/login', '/api/auth/logout', '/api/auth/empresa')) and ruta != '/api/auth/empresas':
        continue
    params = re.findall(r'{(\w+)}', ruta)
    for metodo in ('get', 'post', 'put', 'delete', 'patch'):
        if metodo not in ops:
            continue
        cuerpo = cuerpo_de(ops[metodo]) if metodo in ('post', 'put', 'patch') else None
        # 1) sin token y 2) sin permisos: un solo intento con uuid aleatorio
        u = ruta
        for p in params:
            u = u.replace('{' + p + '}', relleno(p, ruta) or str(uuid.uuid4()))
        for quien, cab in (('sin_token', {}), ('sin_permisos', {'Authorization': 'Bearer ' + CERO})):
            r = requests.request(metodo, API + u, headers=cab, json=cuerpo, timeout=60)
            resultados[quien].append((metodo.upper(), ruta, r.status_code, bool(SENAL.search(r.text)) if r.status_code < 300 else False))
        # 3) otra empresa con los identificadores de la víctima
        peor = None
        for b in (candidatos(ruta, params) if params else [{}]):
            u = ruta
            for p, v in b.items():
                u = u.replace('{' + p + '}', v)
            r = requests.request(metodo, API + u, headers={'Authorization': 'Bearer ' + AJENO}, json=cuerpo, timeout=60)
            fuga = r.status_code < 300 and bool(SENAL.search(r.text))
            if peor is None or fuga or (r.status_code < 300 and not peor[3]) or r.status_code >= 500:
                peor = (metodo.upper(), u, r.status_code, fuga)
            if fuga or r.status_code >= 500:
                break
        resultados['otra_empresa'].append(peor)
json.dump(resultados, open('ataque.json', 'w'), indent=0)
for quien, filas in resultados.items():
    print(quien, Counter(f[2] for f in filas).most_common())
    for f in filas:
        if f[3] or f[2] >= 500 or (quien == 'sin_token' and f[2] < 400):
            print('   !!', f)
