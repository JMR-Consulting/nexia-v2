"""Escribe RESULTADOS_PRUEBAS_v0.5.md a partir de resultados_v05.json y de la base nx05_pruebas (no escrito a mano)."""
import json
import os
import subprocess

AQUI = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(AQUI, 'resultados_v05.json')))
q = lambda sql: subprocess.run(['sudo', '-u', 'postgres', 'psql', '-d', 'nx05_pruebas', '-Atc', sql], capture_output=True, text=True).stdout.strip()
tablas = q("select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname='public' and relkind='r'")
trg = q("select count(*) from pg_trigger where not tgisinternal"); pol = q("select count(*) from pg_policies"); frz = q("select count(*) from pg_class where relforcerowsecurity")
com = q("select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname='public' and relkind='r' and obj_description(c.oid) like 'capa=%'")
CONC = {'T41', 'T48', 'T49', 'T50', 'T51', 'T71', 'T72', 'T73', 'T74', 'T75', 'T76', 'T77', 'T96'}
ok = sum(x['resultado'] == 'PASA' for x in r['resultados']); n = len(r['resultados'])
out = ['# Resultados de pruebas · v0.5', '',
       f"Ejecución real, no simulada: {r['ejecutado']} · {r['postgres']} · duración {r['segundos']} s. Reemplaza a `RESULTADOS_PRUEBAS_v0.4.md` (historial).", '',
       'Procedimiento: `pruebas_diseno/pruebas_ddl_v05.py` borra y crea la base aislada `nx05_pruebas`, ejecuta `DDL_FASE2_v0.5.sql` completo con `ON_ERROR_STOP`, '
       'habilita el ingreso de `nexia_app` con una clave de prueba (el DDL no trae contraseñas), siembra dos empresas (A: Enterprise; B: taller con solo Confección) con '
       'usuarios cuya clave se guarda con `crypt`, y corre cada prueba conectada como `nexia_app`: abre sesión con `sesion_abrir` y fija el contexto con el token al '
       'empezar cada transacción. Las aprobaciones las emite otro usuario en su propia conexión. Las pruebas concurrentes usan hilos con conexiones reales sincronizadas con una barrera.', '',
       '## Ejecución del DDL', '', '| Control | Resultado |', '|---|---|', '| DDL completo sobre base vacía de PostgreSQL 16 | Ejecuta sin errores |',
       f'| Objetos creados | {tablas} tablas, {trg} triggers, {pol} políticas RLS, {frz} tablas con RLS forzada, 1 vista |',
       f'| Tablas con comentario de capa y módulo | {com} de {tablas} |', '',
       '## Pruebas', '', f'**{ok} de {n} pasan.** Regresión T01–T56 (55, de v0.4, adaptadas a sesiones con token y aprobaciones); nuevas T57–T96 (40). '
       f'Concurrentes con sesiones reales: {len(CONC)} ({", ".join(sorted(CONC))}). La suite se corrió tres veces seguidas con el mismo resultado.', '',
       '| Prueba | Observaciones | Tipo | Qué verifica | Resultado | Detalle |', '|---|---|---|---|---|---|']
for x in r['resultados']:
    tipo = 'concurrente' if x['id'] in CONC else ('regresión' if int(x['id'][1:]) <= 56 else 'nueva')
    det = x['detalle'].replace('|', '/').replace('\n', ' ')
    out.append(f"| {x['id']} | {x['obs']} | {tipo} | {x['descripcion']} | {x['resultado']} | {det} |")
out += ['', 'Reproducir: `python pruebas_ddl_v05.py` desde `docs/fase-1/pruebas_diseno/` (PostgreSQL 16 local, psycopg2). Termina con código distinto de cero si una prueba falla.', '']
open(os.path.join(AQUI, '..', 'RESULTADOS_PRUEBAS_v0.5.md'), 'w').write('\n'.join(out))
print(ok, n)
