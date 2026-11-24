"""Respaldo y restauración: la base restaurada es igual a la original en datos, objetos y seguridad."""
import os
import sys
import tempfile

import psycopg2
from psycopg2 import sql

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'scripts'))
import respaldo  # noqa: E402

from tests.integration.utils.contable import asiento  # noqa: E402
from tests.integration.utils.datos import empresa, token  # noqa: E402

FOTO = """SELECT json_build_object(
  'filas', (SELECT json_object_agg(t, n) FROM (SELECT c.relname AS t, (xpath('/row/n/text()', query_to_xml(format('SELECT count(*) AS n FROM %I', c.relname), false, true, '')))[1]::text AS n
                                            FROM pg_class c JOIN pg_namespace s ON s.oid = c.relnamespace WHERE s.nspname = 'public' AND c.relkind = 'r' ORDER BY 1) x),
  'rls_forzada', (SELECT count(*) FROM pg_class c JOIN pg_namespace s ON s.oid = c.relnamespace WHERE s.nspname = 'public' AND c.relforcerowsecurity),
  'politicas', (SELECT count(*) FROM pg_policies WHERE schemaname = 'public'),
  'triggers', (SELECT count(*) FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid JOIN pg_namespace s ON s.oid = c.relnamespace WHERE s.nspname = 'public' AND NOT t.tgisinternal),
  'funciones_definer', (SELECT json_agg(p.proname || ':' || pg_get_userbyid(p.proowner) ORDER BY p.proname, pg_get_userbyid(p.proowner)) FROM pg_proc p JOIN pg_namespace s ON s.oid = p.pronamespace WHERE s.nspname = 'public' AND p.prosecdef),
  'privilegios_app', (SELECT json_agg(table_name || ':' || privilege_type ORDER BY table_name, privilege_type) FROM information_schema.role_table_grants WHERE grantee = 'nexia_app'),
  'asientos', (SELECT json_agg(json_build_array(a.clave_idempotente, a.estado, l.orden, l.cargo::text, l.abono::text) ORDER BY a.clave_idempotente, l.orden)
               FROM asiento a JOIN asiento_linea l ON l.asiento_id = a.id),
  'auditoria', (SELECT count(*) FROM auditoria))::text"""


def test_respaldo_y_restauracion_conservan_datos_objetos_y_seguridad(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    asiento(cliente, token(cliente, e['admin']), importe='1234.56', glosa='Antes del respaldo')
    destino = 'nexia_restaurada_prueba'
    admin = url_admin_bd.rsplit('/', 1)[0] + '/postgres'
    c = psycopg2.connect(admin); c.autocommit = True
    c.cursor().execute(sql.SQL('DROP DATABASE IF EXISTS {} WITH (FORCE)').format(sql.Identifier(destino)))
    c.close()
    with tempfile.TemporaryDirectory() as d:
        archivo = respaldo.respaldar(os.path.join(d, 'nexia.dump'), url=url_admin_bd)
        url_restaurada = respaldo.restaurar(archivo, destino, url=admin)
    o = psycopg2.connect(url_admin_bd); k = o.cursor(); k.execute(FOTO); original = k.fetchone()[0]; o.close()
    r = psycopg2.connect(url_restaurada); k = r.cursor(); k.execute(FOTO); restaurada = k.fetchone()[0]; r.close()
    assert restaurada == original
    assert '1234.56' in restaurada
    c = psycopg2.connect(admin); c.autocommit = True
    c.cursor().execute(sql.SQL('DROP DATABASE {} WITH (FORCE)').format(sql.Identifier(destino)))
    c.close()
