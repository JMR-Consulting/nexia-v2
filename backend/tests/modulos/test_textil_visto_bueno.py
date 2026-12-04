"""D-183: las tablas de la segunda del teñido y del visto bueno de calidad son de Textil, con RLS forzada, control de módulo y auditoría."""
from tests.integration.utils.datos import ejecutar

TABLAS = ('tex_configuracion', 'tex_recepcion_segunda', 'tex_visto_bueno')


def test_tablas_de_calidad_textil_con_su_contrato(url_admin_bd):
    assert ejecutar(url_admin_bd, """SELECT c.relname, obj_description(c.oid), c.relforcerowsecurity,
                                            (SELECT count(*) FROM pg_trigger g WHERE g.tgrelid = c.oid AND g.tgname IN ('modulo_activo', 'auditar_' || c.relname))
                                     FROM pg_class c WHERE c.relname = ANY(%s) ORDER BY c.relname""", (list(TABLAS),)) == [
        (t, 'capa=modulo;modulo=textil', True, 2) for t in TABLAS]
