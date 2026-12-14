"""Genera DICCIONARIO_FASE2_v1.05.md del catálogo de PostgreSQL tras ejecutar DDL_FASE2_v1.05.sql en una base vacía.

No se escribe a mano: la fuente de verdad es el DDL. Uso: python generar_diccionario_v105.py
"""
import os
import subprocess
import sys
from collections import defaultdict

import psycopg2

AQUI = os.path.dirname(os.path.abspath(__file__))
DDL = os.path.join(AQUI, '..', 'DDL_FASE2_v1.05.sql')
SALIDA = os.path.join(AQUI, '..', 'DICCIONARIO_FASE2_v1.05.md')
BD = 'nx34_diccionario'


def psql(*a):
    return subprocess.run(['sudo', '-u', 'postgres', 'psql', '-q', '-v', 'ON_ERROR_STOP=1', *a], capture_output=True, text=True)


def main():
    psql('-c', f'DROP DATABASE IF EXISTS {BD}'); psql('-c', f'CREATE DATABASE {BD}')
    r = psql('-d', BD, '-f', DDL)
    if r.returncode:
        sys.exit(r.stderr)
    k = psycopg2.connect(dbname=BD, user='postgres', password='pg_pruebas', host='127.0.0.1'); c = k.cursor()
    c.execute("SELECT version()"); ver = c.fetchone()[0].split(' on ')[0]
    c.execute("""SELECT c.relname, coalesce(obj_description(c.oid), ''), c.relrowsecurity AND c.relforcerowsecurity, c.relpersistence
                 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'public' AND c.relkind = 'r' ORDER BY 1""")
    tablas = c.fetchall()
    grupos = defaultdict(list); meta = {}
    for t, com, rls, pers in tablas:
        d = dict(x.split('=', 1) for x in com.split(';') if '=' in x)
        capa, mod = d.get('capa', 'seguridad'), d.get('modulo', 'seguridad')
        grupos[f'{capa} · {mod}'].append(t); meta[t] = (capa, mod, rls, pers)
    c.execute("SELECT count(*) FROM pg_policies WHERE schemaname='public'"); npol = c.fetchone()[0]
    c.execute("SELECT count(*) FROM pg_trigger t JOIN pg_class r ON r.oid=t.tgrelid JOIN pg_namespace n ON n.oid=r.relnamespace WHERE n.nspname='public' AND NOT t.tgisinternal"); ntrg = c.fetchone()[0]
    out = ['# Diccionario de datos físico · Fase 2 · v1.05', '',
           f'Generado del catálogo de {ver} tras ejecutar `DDL_FASE2_v1.05.sql` en una base vacía con `pruebas_diseno/generar_diccionario_v105.py` (no escrito a mano). '
           'La fuente de verdad es el DDL; este documento lo describe. Reemplaza a `DICCIONARIO_FASE2_v1.01.md`.', '',
           'Convenciones: `id uuid` (UUID v7 en la aplicación; `gen_random_uuid()` en pruebas); `empresa_id` en toda tabla de negocio con RLS forzada; '
           'importes `numeric(18,2)`, cantidades `numeric(20,6)`, tipo de cambio `numeric(12,6)`; estados `text` con CHECK. Cada tabla declara capa y módulo dueño en su comentario. '
           '`sesion` y `contexto_transaccion` son de seguridad: solo las lee y escribe `nexia_seguridad` mediante sus funciones (271, 272).', '',
           '## Resumen', '', '| Capa · módulo | Tablas |', '|---|---|']
    for g in sorted(grupos):
        out.append(f"| {g} | {', '.join(f'`{t}`' for t in grupos[g])} |")
    nrls = sum(1 for t in meta if meta[t][2])
    out += ['', f'Totales: {len(tablas)} tablas, {nrls} con RLS forzada, {npol} políticas, {ntrg} triggers.', '']
    for g in sorted(grupos):
        for t in grupos[g]:
            capa, mod, rls, pers = meta[t]
            out += [f'## `{t}`', '', f"Capa: {capa} · módulo: {mod} · RLS: {'forzada' if rls else 'no (acceso por privilegios)'}{' · UNLOGGED' if pers == 'u' else ''}", '',
                    '| Columna | Tipo | Nulo | Por defecto / generado |', '|---|---|---|---|']
            c.execute("""SELECT a.attname, format_type(a.atttypid, a.atttypmod), NOT a.attnotnull, pg_get_expr(d.adbin, d.adrelid), a.attgenerated
                         FROM pg_attribute a LEFT JOIN pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
                         WHERE a.attrelid = %s::regclass AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum""", (t,))
            for n, tipo, nulo, dflt, gen in c.fetchall():
                out.append(f"| `{n}` | {tipo} | {'sí' if nulo else 'no'} | {('generado: ' if gen else '') + (f'`{dflt}`' if dflt else '')} |")
            c.execute("SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid = %s::regclass ORDER BY contype, conname", (t,))
            res = c.fetchall()
            c.execute("""SELECT indexname, indexdef FROM pg_indexes WHERE schemaname='public' AND tablename=%s
                         AND indexname NOT IN (SELECT conname FROM pg_constraint WHERE conrelid = %s::regclass) ORDER BY 1""", (t, t))
            idx = c.fetchall()
            c.execute("SELECT tgname FROM pg_trigger WHERE tgrelid = %s::regclass AND NOT tgisinternal ORDER BY 1", (t,))
            trg = [x[0] for x in c.fetchall()]
            if res or idx or trg:
                out += ['', 'Restricciones:', '']
                out += [f'- `{n}`: `{d}`' for n, d in res]
                out += [f'- índice `{n}`: `{d}`' for n, d in idx]
                if trg:
                    out.append(f"- triggers: {', '.join(f'`{x}`' for x in trg)}")
            out.append('')
    out += ['## Funciones', '', '| Función | Seguridad | Dueño | search_path fijo | EXECUTE para nexia_app |', '|---|---|---|---|---|']
    c.execute("""SELECT p.proname || '(' || pg_get_function_identity_arguments(p.oid) || ')', p.prosecdef, pg_get_userbyid(p.proowner),
                        EXISTS (SELECT 1 FROM unnest(p.proconfig) x WHERE x LIKE 'search_path=%%'), has_function_privilege('nexia_app', p.oid, 'EXECUTE'), p.prorettype = 'trigger'::regtype
                 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
                 WHERE n.nspname = 'public' AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = p.oid AND d.deptype = 'e') ORDER BY 1""")
    for f, sd, dueno, sp, app, trg in c.fetchall():
        out.append(f"| `{f}` | {'SECURITY DEFINER' if sd else 'invoker'} | {dueno} | {'sí' if sp else '—'} | {'trigger' if trg else ('sí' if app else 'no')} |")
    out += ['', '## Roles', '', '| Rol | LOGIN en el DDL | BYPASSRLS | Uso |', '|---|---|---|---|']
    uso = {'nexia_app': 'Aplicación: lee y escribe con RLS; no escribe libro de costos, kárdex, aprobaciones ni entregas; no lee hashes',
           'nexia_motor': 'Dueño de las funciones del motor (SECURITY DEFINER); sin sesiones ni contexto',
           'nexia_seguridad': 'Dueño de sesiones, contexto y credenciales; único que lee `clave_hash`'}
    c.execute("SELECT rolname, rolcanlogin, rolbypassrls FROM pg_roles WHERE rolname LIKE 'nexia_%%' ORDER BY 1")
    for n, lg, by in c.fetchall():
        out.append(f"| `{n}` | {'sí' if lg else 'no'} | {'sí' if by else 'no'} | {uso.get(n, '')} |")
    out += ['', 'Ningún rol se crea con contraseña: el arnés de pruebas habilita `nexia_app` con una clave de prueba; en producción la credencial la entrega el gestor de secretos (274).', '',
            '## Vistas', '', '- `inv_balance_lote` (security_invoker): ingresos, consumos, ventas y devoluciones, pérdidas, compensaciones y existencia por lote (161, I6).', '']
    with open(SALIDA, 'w') as f:
        f.write('\n'.join(out))
    k.close(); psql('-c', f'DROP DATABASE IF EXISTS {BD}')
    print(f'{SALIDA}: {len(tablas)} tablas, {nrls} RLS forzada, {npol} políticas, {ntrg} triggers')


if __name__ == '__main__':
    main()
