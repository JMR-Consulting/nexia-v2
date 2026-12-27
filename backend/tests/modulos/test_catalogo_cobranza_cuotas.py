"""D-260: Cobranza de cuotas entra al catálogo como microapp; NEXIA Microapps y Enterprise la incluyen; en las demás es adicional."""
from tests.integration.utils.datos import ejecutar


def test_cobranza_de_cuotas_en_el_catalogo_con_sus_tablas_y_permisos(url_admin_bd):
    assert ejecutar(url_admin_bd, "SELECT codigo, nombre, capa, padre FROM modulo WHERE codigo = 'cobranza_cuotas'") == [('cobranza_cuotas', 'Cobranza de cuotas', 'modulo', None)]
    assert ejecutar(url_admin_bd, "SELECT edicion FROM edicion_modulo WHERE modulo = 'cobranza_cuotas' AND incluido ORDER BY edicion") == [('enterprise',), ('micro',)]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM edicion_modulo WHERE modulo = 'cobranza_cuotas'") == ejecutar(url_admin_bd, 'SELECT count(*) FROM edicion')
    assert ejecutar(url_admin_bd, "SELECT modulo FROM edicion_modulo WHERE edicion = 'micro' AND incluido ORDER BY modulo") == [('caja_negocio',), ('cobranza_cuotas',), ('mi_puesto',)]
    assert ejecutar(url_admin_bd, """SELECT count(*), count(*) FILTER (WHERE obj_description(c.oid) = 'capa=modulo;modulo=cobranza_cuotas' AND c.relforcerowsecurity)
                                     FROM pg_class c WHERE left(c.relname, 4) = 'cbc_' AND c.relkind = 'r'""") == [(8, 8)]
    assert ejecutar(url_admin_bd, "SELECT codigo, sensible FROM permiso WHERE modulo = 'cobranza_cuotas' ORDER BY codigo") == [
        ('cobranza_cuotas.cobro.anular', False), ('cobranza_cuotas.cobro.registrar', False), ('cobranza_cuotas.maestro.administrar', False)]
