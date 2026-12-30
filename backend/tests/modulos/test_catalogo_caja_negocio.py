"""D-259: Caja del negocio entra al catálogo como microapp; la edición NEXIA Microapps y Enterprise la incluyen; en las demás es adicional."""
from tests.integration.utils.datos import ejecutar


def test_caja_del_negocio_en_el_catalogo_con_su_edicion_tablas_y_permisos(url_admin_bd):
    assert ejecutar(url_admin_bd, "SELECT codigo, nombre, capa, padre FROM modulo WHERE codigo = 'caja_negocio'") == [('caja_negocio', 'Caja del negocio', 'modulo', None)]
    assert ejecutar(url_admin_bd, "SELECT edicion FROM edicion_modulo WHERE modulo = 'caja_negocio' AND incluido ORDER BY edicion") == [('enterprise',), ('micro',)]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM edicion_modulo WHERE modulo = 'caja_negocio'") == ejecutar(url_admin_bd, 'SELECT count(*) FROM edicion')
    assert ejecutar(url_admin_bd, "SELECT modulo FROM edicion_modulo WHERE edicion = 'micro' AND incluido ORDER BY modulo") == [('caja_negocio',), ('cobranza_cuotas',), ('mi_puesto',)]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM edicion_modulo WHERE edicion = 'micro'") == ejecutar(url_admin_bd, "SELECT count(*) FROM modulo WHERE capa = 'modulo'")
    assert ejecutar(url_admin_bd, """SELECT count(*), count(*) FILTER (WHERE obj_description(c.oid) = 'capa=modulo;modulo=caja_negocio' AND c.relforcerowsecurity)
                                     FROM pg_class c WHERE left(c.relname, 4) = 'cjn_' AND c.relkind = 'r'""") == [(6, 6)]
    assert ejecutar(url_admin_bd, "SELECT codigo, sensible FROM permiso WHERE modulo = 'caja_negocio' ORDER BY codigo") == [
        ('caja_negocio.maestro.administrar', False), ('caja_negocio.movimiento.anular', False), ('caja_negocio.movimiento.registrar', False)]
