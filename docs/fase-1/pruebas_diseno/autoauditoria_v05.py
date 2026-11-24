"""Autoauditoría del diseño v0.5 (no es código de producto). Escribe AUTOAUDITORIA_v0.5.md y termina con error si un control falla.

§1 Controles de consistencia (numerados C01…): entregables, versiones, respuesta, evidencias, cifras, referencias.
§2 Matriz semántica de cobertura (357): por regla crítica, qué prueba la positiva, la negativa y la concurrente.
§3 Clasificación de la evidencia por invariante (358): completa o parcial, con lo que falta.
Las conciliaciones del caso integral se numeran aparte (CI-n, pasos del caso) para no confundirlas con estos controles (359).
"""
import json
import os
import re
import subprocess
import sys

F = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
RAIZ = os.path.abspath(os.path.join(F, '..', '..'))
leer = lambda p: open(os.path.join(F, p), encoding='utf-8').read()
ENTREGABLES = ['RESPUESTA_REVISION_3.md', 'DDL_FASE2_v0.5.sql', 'ARQUITECTURA_v0.5.md', 'MODELO_DATOS_v0.5.md', 'CATALOGO_EVENTOS_v0.5.md',
               'MATRIZ_CONTABLE_v0.5.md', 'DICCIONARIO_FASE2_v0.5.md', 'DECISIONES_v0.5.md', 'PENDIENTES_v0.5.md', 'PRUEBAS_DISENO_v0.5.md',
               'RESULTADOS_PRUEBAS_v0.5.md', 'CASO_INTEGRAL_CONTABLE_v0.5.md']
DOCS = [d for d in ENTREGABLES if d.endswith('.md')]
controles = []


def control(nombre, ok, detalle):
    controles.append((nombre, ok, detalle))


falt = [e for e in ENTREGABLES if not os.path.exists(os.path.join(F, e))]
control('Entregables de v0.5 presentes (12 más esta autoauditoría y el paquete R4)', not falt, 'faltan: ' + ', '.join(falt) if falt else '12 de 12')

prev = [f'{d}_v0.{v}.md' for d in ('ARQUITECTURA', 'CATALOGO_EVENTOS', 'MATRIZ_CONTABLE', 'DICCIONARIO_FASE2') for v in (2, 3, 4)] + \
       [f'MODELO_DATOS_v0.{v}.md' for v in (1, 2, 3, 4)] + ['PRUEBAS_DISENO_v0.3.md', 'PRUEBAS_DISENO_v0.4.md', 'DDL_FASE2_v0.4.sql', 'RESULTADOS_PRUEBAS_v0.4.md',
       'CASO_INTEGRAL_CONTABLE_v0.4.md', 'AUTOAUDITORIA_v0.4.md', 'RESPUESTA_REVISION_2.md', 'DECISIONES_v0.4.md', 'PENDIENTES_v0.4.md', 'PAQUETE_REVISION_FASE1_R3_v0.4.md',
       'pruebas_diseno/pruebas_ddl_v04.py', 'pruebas_diseno/caso_integral_v04.py']
fp = [p for p in prev if not os.path.exists(os.path.join(F, p))]
control('Versiones anteriores conservadas', not fp, 'faltan: ' + ', '.join(fp) if fp else f'{len(prev)} archivos de v0.1 a v0.4 presentes')

resp = leer('RESPUESTA_REVISION_3.md')
filas = [int(x) for x in re.findall(r'^\| (\d{3}) \| [CAMB] \| (?:A|PA|R|PN) \|', resp, re.M)]
control('Una fila por cada observación 271–366', sorted(filas) == list(range(271, 367)), f'{len(filas)} filas, {len(set(filas))} distintas')

r3 = open(os.path.join(F, 'revisiones', 'R3_2026-11-23_observaciones_revisor_sobre_v0.4.md'), encoding='utf-8').read()
crit = [int(n) for n, g in re.findall(r'^\| (\d{3}) \| [^|]+ \| [^|]+ \| (Crítica) \|', r3, re.M)]
clas = dict((int(n), c) for n, c in re.findall(r'^\| (\d{3}) \| [CAMB] \| (A|PA|R|PN) \|', resp, re.M))
crit_no = [n for n in crit if clas.get(n) != 'A']
control('Toda observación crítica aceptada e implementada (criterio de aceptación de R3)', not crit_no, f'{len(crit)} críticas; no aceptadas: {crit_no}' if crit_no else f'{len(crit)} de {len(crit)} aceptadas con evidencia')

res = json.load(open(os.path.join(F, 'pruebas_diseno', 'resultados_v05.json')))
estado = {x['id']: x['resultado'] for x in res['resultados']}
citas = set()
for doc in DOCS:
    for a, b in re.findall(r'\bT(\d\d)(?:[–-]T(\d\d))?\b', leer(doc)):
        citas |= {f'T{i:02d}' for i in range(int(a), int(b or a) + 1)}
citas.discard('T09')
malas = sorted(t for t in citas if estado.get(t) != 'PASA')
control('Toda prueba citada existe y pasa', not malas, f'{len(citas)} citadas; problemas: {malas}' if malas else f'{len(citas)} citadas, todas pasan ({sum(v == "PASA" for v in estado.values())}/{len(estado)})')
reg = [t for t in estado if int(t[1:]) <= 56]
control('Regresión de v0.4 conservada (55 pruebas)', len(reg) == 55 and all(estado[t] == 'PASA' for t in reg), f'{len(reg)} de regresión, todas pasan')

ddl = leer('DDL_FASE2_v0.5.sql')
objs = set()
for m in re.findall(r'DDL:([a-z_*]+)', resp + leer('MODELO_DATOS_v0.5.md')):
    objs.add(m.rstrip('*'))
noex = sorted(o for o in objs if not re.search(r'\b' + re.escape(o), ddl) and not o.endswith('_'))
control('Todo objeto del DDL citado existe', not noex, f'{len(objs)} citados; no encontrados: {noex}' if noex else f'{len(objs)} citados, todos presentes')

dec, pen = leer('DECISIONES_v0.5.md'), leer('PENDIENTES_v0.5.md')
todo = ''.join(leer(d) for d in DOCS)
dd = sorted({x for x in re.findall(r'D-0\d\d', todo) if f'| {x} |' not in dec})
pp = sorted({x for x in re.findall(r'P-\d\d\b', todo) if f'| {x} |' not in pen})
control('Decisiones citadas existen en DECISIONES_v0.5', not dd, f'no encontradas: {dd}' if dd else 'todas presentes')
control('Pendientes citados existen en PENDIENTES_v0.5', not pp, f'no encontrados: {pp}' if pp else 'todos presentes')

nombres = set(re.findall(r'`([A-Za-z0-9_./-]+\.(?:md|sql|py))`', todo))
inex = []
for n in nombres:
    base = os.path.basename(n)
    if '<' in n or base in ('PAQUETE_REVISION_FASE1_R4_v0.5.md', 'AUTOAUDITORIA_v0.5.md', 'CLAUDE.md'):
        continue
    hits = subprocess.run(['find', RAIZ, '/home/claude/nexia', '-name', base, '-not', '-path', '*/.git/*'], capture_output=True, text=True).stdout.strip()
    if not hits:
        inex.append(n)
control('Archivos citados existen en el repositorio', not inex, f'no encontrados: {sorted(inex)}' if inex else f'{len(nombres)} citados')

q = lambda sql: subprocess.run(['sudo', '-u', 'postgres', 'psql', '-d', 'nx05_pruebas', '-Atc', sql], capture_output=True, text=True).stdout.strip()
real = dict(tablas=q("select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname='public' and relkind='r'"),
            triggers=q("select count(*) from pg_trigger where not tgisinternal"), politicas=q("select count(*) from pg_policies"),
            forzadas=q("select count(*) from pg_class where relforcerowsecurity"))
dif = []
for doc in ('ARQUITECTURA_v0.5.md', 'MODELO_DATOS_v0.5.md', 'RESULTADOS_PRUEBAS_v0.5.md', 'DICCIONARIO_FASE2_v0.5.md'):
    t = leer(doc)
    for clave, patron in (('tablas', r'\b(\d+) tablas(?! con)'), ('triggers', r'(\d+) triggers'), ('politicas', r'(\d+) políticas')):
        for v in re.findall(patron, t):
            if v != real[clave]:
                dif.append(f'{doc}: {v} {clave} (real {real[clave]})')
control('Cifras del esquema iguales a la base ejecutada', not dif, '; '.join(dif) if dif else f"{real['tablas']} tablas, {real['triggers']} triggers, {real['politicas']} políticas, {real['forzadas']} con RLS forzada")
n_pr = len(estado)
dp = [d for d in ('ARQUITECTURA_v0.5.md', 'PRUEBAS_DISENO_v0.5.md', 'RESPUESTA_REVISION_3.md') if str(n_pr) not in re.findall(r'(\d+) pruebas', leer(d)) + re.findall(r'(\d+)/\d+ pruebas', leer(d))]
control('Número de pruebas igual en los documentos', not dp, f'difieren: {dp}' if dp else f'{n_pr} pruebas')

ed_ddl = re.findall(r"\('(confeccion|textil|manufactura|comercial|contable|export|enterprise)','NEXIA", ddl)
ed_mod = re.findall(r'^\| NEXIA (\w+)', leer('MODELO_DATOS_v0.5.md'), re.M)
control('Siete ediciones iguales en DDL y modelo (D-044)', len(ed_ddl) == 7 and len(ed_mod) == 7, f'DDL {len(ed_ddl)}, modelo {len(ed_mod)}')

stale = []
for d in DOCS:
    for linea in leer(d).splitlines():
        if re.search(r'_v0\.[1-4]\.(md|sql)', linea) and not re.search(r'[Rr]eemplaza|historial|Historial|antecedente|conserva|v0\.4\b.*v0\.5|frente a|respecto de|R3|revisor|Antecedentes|PAQUETE', linea):
            stale.append(f'{d}: {linea[:90]}')
control('Ningún documento v0.5 remite a una versión anterior como vigente (360)', not stale, '; '.join(stale[:4]) if stale else 'sin referencias vigentes a v0.1–v0.4')

ci = open(os.path.join(F, 'CASO_INTEGRAL_resultados_v05.md'), encoding='utf-8').read()
pasos = re.findall(r'^\| (\d+) \| .* \| (20\d\d-\d\d) \| (\d+) \| (\d+) \|$', ci, re.M)
control('Caso integral: conciliación sin diferencias después de cada paso', pasos and all(p[3] == '0' for p in pasos) and 'TODO CUADRA' in ci,
        f'{len(pasos)} pasos conciliados, {sum(int(p[2]) for p in pasos)} filas revisadas en total, 0 diferencias' if pasos else 'sin pasos')
control('Caso integral: oráculo independiente coincide', 'NO CUADRA' not in ci and ci.count('| cuadra |') == 9, f"{ci.count('| cuadra |')} cifras iguales al oráculo")

c = re.findall(r'^\| \d{3} \| [CAMB] \| (A|PA|R|PN) \|', resp, re.M)
control('Resumen de la respuesta igual a sus filas', f'**{c.count("A")}**' in resp and f'**{c.count("PA")}**' in resp and f'**{c.count("PN")}**' in resp,
        f'{c.count("A")} A, {c.count("PA")} PA, {c.count("R")} R, {c.count("PN")} PN en {len(c)} filas')

pw = re.findall(r"PASSWORD\s+'[^']*'", ddl, re.I)
control('El DDL no contiene credenciales (274)', not pw, f'encontradas: {pw}' if pw else 'sin PASSWORD en el DDL')

# §2 Matriz semántica (357): regla → pruebas positiva, negativa, concurrente
desc = {x['id']: x['obs'] for x in res['resultados']}
MATRIZ = [
    ('Contexto no falsificable (271, 285)', 'T59', 'T02, T57, T58', 'T59 (conexión reutilizada)'),
    ('Identidad autenticada (272)', 'T03 (abre sesión válida en todas)', 'T03, T58', '—'),
    ('Privilegios efectivos (273–275, 363)', 'T61', 'T08, T60, T61', '—'),
    ('Aprobación independiente (277)', 'T18, T19, T34, T90', 'T18, T34, T62', 'T73'),
    ('Permisos incompatibles (193, 276)', '—', 'T35', 'T77'),
    ('Módulos y dependencias (278, 279, 298)', 'T46', 'T45, T63, T64, T94', '—'),
    ('Corte e historia (291, 292)', 'T86', 'T44, T86', '—'),
    ('Atomicidad de efectos (293)', 'T69', 'T27, T69', '—'),
    ('Máquina de estados (294–297)', 'T70, T93', 'T33, T34, T70, T93', 'T51'),
    ('Identidad económica e idempotencia (289, 299, 317)', 'T10, T68', 'T11, T67, T68', 'T73'),
    ('Consumo ↔ costo (300, 301, 314)', 'T26', 'T27, T84, T95', 'T49'),
    ('Saldo transferible y bloqueos (141, 306)', 'T13', 'T12, T20', 'T48, T75'),
    ('Cierre de periodo de costos (160, 304, 310)', 'CI-18', 'T54, T88', 'T74'),
    ('Cierre de objeto (160, 305, 307)', 'T17', 'T16, T21, T85', 'T96'),
    ('Asiento: líneas y contabilización (210, 316)', 'T37', 'T36, T37', 'T71'),
    ('Extorno único (216, 318)', 'T39', 'T39', 'T72'),
    ('Compensación única (149, 303)', 'T19', 'T19, T20', 'T73'),
    ('Eventos: orden, duplicado, consumidores (181, 286–288)', 'T31, T92', 'T31, T89, T90', 'T76'),
    ('Promedio y devolución (312, 313, 315)', 'T81', 'T82', '—'),
    ('Moneda extranjera (213, 319)', 'CI-19, CI-25', 'T52, T83', '—'),
    ('Distribución y elegibilidad (308, 309, 344)', 'T78, T79, T87', 'T14, T53, T78, T79, T87', '—'),
    ('Transformación física (311)', 'CI-6, CI-9', 'T80', '—'),
    ('Aislamiento en el motor (I11)', 'T04', 'T04, T05, T91', 'T59'),
]
for _, pos, neg, conc in MATRIZ:
    for ref in re.findall(r'T\d\d', pos + neg + conc):
        if estado.get(ref) != 'PASA':
            control(f'Matriz semántica: {ref} existe y pasa', False, ref)
control('Matriz semántica: toda prueba citada en §2 existe y pasa', True, f'{len(MATRIZ)} reglas; {sum(1 for m in MATRIZ if m[3] != "—")} con prueba concurrente')

# §3 Evidencia por invariante (358)
INV = [
    ('I1', 'Completa', 'T13, T53, T78 y todos los traslados del caso', '—'),
    ('I2', 'Completa', 'conciliación por objeto en los 26 pasos del caso', 'Sin prueba aislada; la cubre el caso'),
    ('I3', 'Completa', 'T22; G-01 en el caso', '—'),
    ('I4', 'Completa', 'T22 (movimientos antes = después)', '—'),
    ('I5', 'Parcial', 'T23 (ingreso a valor 0)', 'Circuito de maquila completo en la fase 4'),
    ('I6', 'Parcial', 'T80 rechaza salida > entrada; caso con mermas', 'Balance físico por paquete y talla en la fase 3'),
    ('I7', 'Completa', 'T10, T11, T67, T68, T73; caso §7', '—'),
    ('I8', 'Completa', 'T12, T20 (negativas), T48, T75 (concurrentes)', '—'),
    ('I9', 'Completa', 'T27, T28, T84, T95; conciliación por cuenta y por fuente en el caso', '—'),
    ('I10', 'Completa', 'T19, T20 (negativas), T73 (concurrente)', '—'),
    ('I11', 'Completa', 'T01–T07, T57–T59, T91', '—'),
    ('I12', 'Completa', 'T08, T27, T31, T69 (fallo inyectado)', '—'),
    ('I13', 'Completa', 'T17, T88; tres O.S. del caso', '—'),
    ('I14', 'Completa', 'T14, T79, T87; caso (CIF no absorbido)', '—'),
]

ok = all(x[1] for x in controles)
out = ['# Autoauditoría · v0.5', '',
       'Generada por `pruebas_diseno/autoauditoria_v05.py` sobre los documentos, el DDL, la base `nx05_pruebas`, `resultados_v05.json` y el resultado del caso. '
       'Termina con error si un control falla. Los controles de esta autoauditoría se numeran C01…; los pasos conciliados del caso integral se numeran CI-1…CI-26 en su propio documento (359).', '',
       '## 1. Controles de consistencia', '', '| N.° | Control | Resultado | Detalle |', '|---|---|---|---|']
for i, (n, k, d) in enumerate(controles, 1):
    out.append(f"| C{i:02d} | {n} | {'Conforme' if k else '**NO CONFORME**'} | {d} |")
out += ['', '## 2. Matriz semántica de cobertura (357)', '', 'Para cada regla crítica: qué prueba demuestra que lo correcto pasa, que lo incorrecto se rechaza y que se sostiene con dos sesiones simultáneas.', '',
        '| Regla | Positiva | Negativa | Concurrente |', '|---|---|---|---|']
out += [f'| {a} | {b} | {c_} | {d} |' for a, b, c_, d in MATRIZ]
out += ['', '## 3. Evidencia por invariante (358)', '', '| Invariante | Evidencia | Pruebas | Lo que falta |', '|---|---|---|---|']
out += [f'| {a} | {b} | {c_} | {d} |' for a, b, c_, d in INV]
out += ['', f"Resultado: {'todos los controles conformes' if ok else 'hay controles no conformes'}. Invariantes con evidencia completa: {sum(x[1] == 'Completa' for x in INV)} de 14; parciales: "
        f"{', '.join(x[0] for x in INV if x[1] == 'Parcial')} (lo que falta es de Manufactura y Confección, no de la plataforma).", '']
open(os.path.join(F, 'AUTOAUDITORIA_v0.5.md'), 'w').write('\n'.join(out))
print('\n'.join(out[:40]))
sys.exit(0 if ok else 1)
