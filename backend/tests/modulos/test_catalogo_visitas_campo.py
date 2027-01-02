"""D-270: Visitas de campo entra al catálogo como módulo; todas las ediciones lo incluyen salvo NEXIA Microapps y NEXIA Confección (el taller de servicio), donde es adicional."""
from tests.integration.utils.datos import ejecutar


def test_visitas_campo_en_el_catalogo_con_sus_tablas_y_permisos(url_admin_bd):
    assert ejecutar(url_admin_bd, "SELECT codigo, nombre, capa, padre FROM modulo WHERE codigo = 'visitas_campo'") == [('visitas_campo', 'Visitas de campo', 'modulo', None)]
    assert ejecutar(url_admin_bd, "SELECT edicion FROM edicion_modulo WHERE modulo = 'visitas_campo' AND incluido ORDER BY edicion") == ejecutar(
        url_admin_bd, "SELECT codigo FROM edicion WHERE codigo NOT IN ('micro', 'confeccion') ORDER BY codigo")
    assert ejecutar(url_admin_bd, "SELECT edicion FROM edicion_modulo WHERE modulo = 'visitas_campo' AND NOT incluido ORDER BY edicion") == [('confeccion',), ('micro',)]
    assert ejecutar(url_admin_bd, """SELECT count(*), count(*) FILTER (WHERE obj_description(c.oid) = 'capa=modulo;modulo=visitas_campo' AND c.relforcerowsecurity)
                                     FROM pg_class c WHERE left(c.relname, 4) = 'vsc_' AND c.relkind = 'r'""") == [(5, 5)]
    assert ejecutar(url_admin_bd, "SELECT codigo, sensible FROM permiso WHERE modulo = 'visitas_campo' ORDER BY codigo") == [
        ('visitas_campo.maestro.administrar', False), ('visitas_campo.tablero.ver', True), ('visitas_campo.visita.marcar', False)]
    # las posiciones no se auditan (son muchas y no cambian); las demás tablas sí
    assert ejecutar(url_admin_bd, """SELECT c.relname FROM pg_class c WHERE left(c.relname, 4) = 'vsc_' AND c.relkind = 'r'
                                     AND NOT EXISTS (SELECT 1 FROM pg_trigger g WHERE g.tgrelid = c.oid AND g.tgname = 'auditar_' || c.relname)""") == [('vsc_posicion',)]
