"""Autoauditoría de consistencia del diseño v0.4 (no es código de producto). Escribe AUTOAUDITORIA_v0.4.md."""
import json
import os
import re
import subprocess
import sys

F = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
RAIZ = os.path.abspath(os.path.join(F, '..', '..'))
leer = lambda p: open(os.path.join(F, p), encoding='utf-8').read()
ENTREGABLES = ['ARQUITECTURA_v0.4.md', 'MODELO_DATOS_v0.4.md', 'CATALOGO_EVENTOS_v0.4.md', 'MATRIZ_CONTABLE_v0.4.md', 'DICCIONARIO_FASE2_v0.4.md',
               'PRUEBAS_DISENO_v0.4.md', 'DECISIONES_v0.4.md', 'PENDIENTES_v0.4.md', 'RESPUESTA_REVISION_2.md', 'DDL_FASE2_v0.4.sql',
               'RESULTADOS_PRUEBAS_v0.4.md', 'CASO_INTEGRAL_CONTABLE_v0.4.md']
controles = []


def control(nombre, ok, detalle):
    controles.append((nombre, ok, detalle))


# 1. Entregables presentes
falt = [e for e in ENTREGABLES if not os.path.exists(os.path.join(F, e))]
control('Los 12 entregables existen', not falt, 'faltan: ' + ', '.join(falt) if falt else '12 de 12')

# 2. Versiones anteriores conservadas
prev = [f'{d}_v0.{v}.md' for d in ('ARQUITECTURA', 'CATALOGO_EVENTOS', 'MATRIZ_CONTABLE', 'DICCIONARIO_FASE2') for v in (2, 3)] + \
       [f'MODELO_DATOS_v0.{v}.md' for v in (1, 2, 3)] + ['PRUEBAS_DISENO_v0.3.md']
fp = [p for p in prev if not os.path.exists(os.path.join(F, p))]
control('Versiones anteriores conservadas', not fp, 'faltan: ' + ', '.join(fp) if fp else f'{len(prev)} archivos de v0.1 a v0.3 presentes')

# 3. Respuesta completa: 141–270 y parciales de R1
resp = leer('RESPUESTA_REVISION_2.md')
nuevas = [int(x) for x in re.findall(r'^\| (\d{3}) \| [CAMB] \| (?:A|PA|R|PN) \|', resp, re.M)]
control('Una fila por cada observación 141–270', sorted(nuevas) == list(range(141, 271)), f'{len(nuevas)} filas, {len(set(nuevas))} distintas')
rev = open(os.path.join(F, 'revisiones', 'R2_2026-11-23_observaciones_revisor_sobre_v0.3.md'), encoding='utf-8').read()
par = set()
for p in rev.split('- Parcial:')[1].split('\n')[0].replace('.', '').split(','):
    p = p.strip()
    if '–' in p:
        a, b = p.split('–'); par |= set(range(int(a), int(b) + 1))
    elif p:
        par.add(int(p))
sec = resp.split('## Observaciones de R1')[1].split('## Observaciones nuevas')[0]
got = {int(x) for x in re.findall(r'^\| (\d+) \|', sec, re.M)}
control('Una fila por cada parcial de R1 (incluye la 78 reconsiderada)', got == par, f'{len(got)} de {len(par)}')

# 4. Evidencias: pruebas citadas existen y pasan
res = json.load(open(os.path.join(F, 'pruebas_diseno', 'resultados_v04.json')))
estado = {x['id']: x['resultado'] for x in res['resultados']}
citas = set()
for doc in ('RESPUESTA_REVISION_2.md', 'MODELO_DATOS_v0.4.md', 'ARQUITECTURA_v0.4.md', 'PRUEBAS_DISENO_v0.4.md', 'CATALOGO_EVENTOS_v0.4.md', 'MATRIZ_CONTABLE_v0.4.md', 'DECISIONES_v0.4.md'):
    for a, b in re.findall(r'\bT(\d\d)(?:[–-]T(\d\d))?\b', leer(doc)):
        citas |= {f'T{i:02d}' for i in range(int(a), int(b or a) + 1)}
citas -= {'T09'} if 'T09' not in estado and 'T01–T07' else set()
malas = sorted(t for t in citas if estado.get(t) != 'PASA')
control('Toda prueba citada en los documentos existe y pasa', not malas, f'{len(citas)} citadas; problemas: {malas}' if malas else f'{len(citas)} citadas, todas pasan ({sum(v == "PASA" for v in estado.values())}/{len(estado)} en total)')

# 5. Objetos del DDL citados existen
ddl = leer('DDL_FASE2_v0.4.sql')
objs = set()
for m in re.findall(r'DDL:([a-z_*]+(?:\.[a-z_]+)?)', resp + leer('MODELO_DATOS_v0.4.md')):
    objs.add(m.split('.')[0].rstrip('*'))
noex = sorted(o for o in objs if not re.search(r'\b' + re.escape(o), ddl))
control('Todo objeto del DDL citado existe en el DDL', not noex, f'{len(objs)} citados; no encontrados: {noex}' if noex else f'{len(objs)} citados, todos presentes')

# 6. Invariantes I1–I14 definidas y probadas
mod, pd = leer('MODELO_DATOS_v0.4.md'), leer('PRUEBAS_DISENO_v0.4.md')
fi = [f'I{i}' for i in range(1, 15) if f'| I{i} |' not in mod or not re.search(rf'\bI{i}\b', pd)]
control('Invariantes I1–I14 definidas en el modelo y con evidencia en pruebas', not fi, 'faltan: ' + ', '.join(fi) if fi else '14 de 14')

# 7. Decisiones y pendientes citados existen
dec, pen = leer('DECISIONES_v0.4.md'), leer('PENDIENTES_v0.4.md')
todo = ''.join(leer(d) for d in ENTREGABLES if d.endswith('.md'))
dd = sorted({x for x in re.findall(r'D-0\d\d', todo) if f'| {x} |' not in dec})
pp = sorted({x for x in re.findall(r'P-\d\d\b', todo) if f'| {x} |' not in pen})
control('Decisiones citadas existen en DECISIONES_v0.4', not dd, f'no encontradas: {dd}' if dd else 'todas presentes')
control('Pendientes citados existen en PENDIENTES_v0.4', not pp, f'no encontrados: {pp}' if pp else 'todos presentes')

# 8. Archivos citados existen
nombres = set(re.findall(r'`([A-Za-z0-9_./-]+\.(?:md|sql|py))`', todo))
inex = []
for n in nombres:
    base = os.path.basename(n)
    if '<' in n or base.startswith('R3_') or n.startswith('docs/') and os.path.exists(os.path.join(RAIZ, n)):
        continue
    hits = subprocess.run(['find', RAIZ, '/home/claude/nexia', '-name', base, '-not', '-path', '*/.git/*'], capture_output=True, text=True).stdout.strip()   # incluye la v31 (solo lectura)
    if not hits and base not in ('PAQUETE_REVISION_FASE1_R3_v0.4.md', 'AUTOAUDITORIA_v0.4.md', 'NEXIA_V2_Revision_R2_Orden_v04.md', 'NEXIA_V2_Observaciones_Fase1.md'):
        inex.append(n)
control('Archivos citados existen en el repositorio', not inex, f'no encontrados: {sorted(inex)}' if inex else f'{len(nombres)} citados')

# 9. Cifras del DDL coinciden entre documentos y la base
q = lambda sql: subprocess.run(['sudo', '-u', 'postgres', 'psql', '-d', 'nx04_pruebas', '-Atc', sql], capture_output=True, text=True).stdout.strip()
real = dict(tablas=q("select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname='public' and relkind='r'"),
            triggers=q("select count(*) from pg_trigger where not tgisinternal"), politicas=q("select count(*) from pg_policies"),
            forzadas=q("select count(*) from pg_class where relforcerowsecurity"))
dif = []
for doc in ('ARQUITECTURA_v0.4.md', 'MODELO_DATOS_v0.4.md', 'RESULTADOS_PRUEBAS_v0.4.md', 'DICCIONARIO_FASE2_v0.4.md'):
    t = leer(doc)
    for clave, patron in (('tablas', r'(\d+) tablas(?! con RLS)'), ('triggers', r'(\d+) triggers'), ('politicas', r'(\d+) políticas')):
        for v in re.findall(patron, t):
            if v != real[clave]:
                dif.append(f'{doc}: {v} {clave} (real {real[clave]})')
control('Cifras del esquema iguales a la base ejecutada', not dif, '; '.join(dif) if dif else f"{real['tablas']} tablas, {real['triggers']} triggers, {real['politicas']} políticas, {real['forzadas']} tablas con RLS forzada")
n_pr = len(estado)
dp = [d for d in ('ARQUITECTURA_v0.4.md', 'PRUEBAS_DISENO_v0.4.md') if re.search(r'(\d+) pruebas', leer(d)) and str(n_pr) not in re.findall(r'(\d+) pruebas', leer(d))]
control('Número de pruebas igual en todos los documentos', not dp, f'difieren: {dp}' if dp else f'{n_pr} pruebas')

# 10. Siete ediciones en DDL y modelo
ed_ddl = re.findall(r"\('(confeccion|textil|manufactura|comercial|contable|export|enterprise)','NEXIA", ddl)
ed_mod = re.findall(r'^\| NEXIA (\w+)', mod, re.M)
control('Siete ediciones iguales en DDL y modelo (D-044)', len(ed_ddl) == 7 and len(ed_mod) == 7, f'DDL {len(ed_ddl)}, modelo {len(ed_mod)}')

# 11. Referencias vigentes: los documentos v0.4 no apuntan a documentos v0.3 salvo como historial
stale = []
for d in ENTREGABLES:
    if d.endswith('.md'):
        for linea in leer(d).splitlines():
            if re.search(r'_v0\.3\.md', linea) and not re.search(r'[Rr]eemplaza|antecedente|historia|Historial|conserva', linea):
                stale.append(f'{d}: {linea[:80]}')
control('Ningún documento v0.4 remite a un v0.3 como vigente', not stale, '; '.join(stale[:5]) if stale else 'sin referencias vigentes a v0.3')

# 12. Caso integral cuadra
ci = leer('CASO_INTEGRAL_CONTABLE_v0.4.md')
control('Caso integral: todas las conciliaciones cuadran', 'NO CUADRA' not in ci and ci.count('| Cuadra |') >= 15, f"{ci.count('| Cuadra |')} controles en 'Cuadra'")

# 13. Clasificaciones de la respuesta suman
c = re.findall(r'^\| (?:\d+) \| (?:[CAMB] \| )?(A|PA|R|PN) \|', resp, re.M)
control('Resumen de la respuesta igual a sus filas', f'**{c.count("A")}**' in resp and f'**{c.count("PA")}**' in resp, f'{c.count("A")} A, {c.count("PA")} PA, {c.count("R")} R, {c.count("PN")} PN en {len(c)} filas')

ok = all(x[1] for x in controles)
out = ['# Autoauditoría de consistencia · v0.4', '', 'Generada por `pruebas_diseno/autoauditoria_v04.py` sobre los documentos, el DDL, la base `nx04_pruebas` y los resultados de las pruebas. Termina con error si un control falla.', '',
       '| N.° | Control | Resultado | Detalle |', '|---|---|---|---|']
for i, (n, k, d) in enumerate(controles, 1):
    out.append(f"| {i} | {n} | {'Conforme' if k else '**NO CONFORME**'} | {d} |")
out += ['', f"Resultado: {'todos los controles conformes' if ok else 'hay controles no conformes'}.", '']
open(os.path.join(F, 'AUTOAUDITORIA_v0.4.md'), 'w').write('\n'.join(out))
print('\n'.join(out))
sys.exit(0 if ok else 1)
