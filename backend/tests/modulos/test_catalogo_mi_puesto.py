"""D-264: Mi Puesto entra al catálogo como microapp; NEXIA Microapps y Enterprise la incluyen; en las demás es adicional."""
from tests.integration.utils.datos import ejecutar


def test_mi_puesto_en_el_catalogo_con_sus_tablas_y_permisos(url_admin_bd):
    assert ejecutar(url_admin_bd, "SELECT codigo, nombre, capa, padre FROM modulo WHERE codigo = 'mi_puesto'") == [('mi_puesto', 'Mi Puesto', 'modulo', None)]
    assert ejecutar(url_admin_bd, "SELECT edicion FROM edicion_modulo WHERE modulo = 'mi_puesto' AND incluido ORDER BY edicion") == [('enterprise',), ('micro',)]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM edicion_modulo WHERE modulo = 'mi_puesto'") == ejecutar(url_admin_bd, 'SELECT count(*) FROM edicion')
    assert ejecutar(url_admin_bd, """SELECT count(*), count(*) FILTER (WHERE obj_description(c.oid) = 'capa=modulo;modulo=mi_puesto' AND c.relforcerowsecurity)
                                     FROM pg_class c WHERE left(c.relname, 4) = 'mpt_' AND c.relkind = 'r'""") == [(5, 5)]
    assert ejecutar(url_admin_bd, "SELECT codigo, sensible FROM permiso WHERE modulo = 'mi_puesto' ORDER BY codigo") == [
        ('mi_puesto.cierre.anular', False), ('mi_puesto.cierre.registrar', False), ('mi_puesto.maestro.administrar', False)]
