"""D-178: Agroexportación entra al catálogo como módulo propio; Enterprise y la edición NEXIA Agro (D-190) lo incluyen; en las demás es adicional."""
from tests.integration.utils.datos import ejecutar


def test_agroexportacion_en_el_catalogo_y_sus_tablas_con_su_contrato(url_admin_bd):
    assert ejecutar(url_admin_bd, "SELECT codigo, nombre, capa, padre FROM modulo WHERE codigo = 'agro'") == [('agro', 'Agroexportación', 'modulo', None)]
    assert ejecutar(url_admin_bd, "SELECT edicion FROM edicion_modulo WHERE modulo = 'agro' AND incluido ORDER BY edicion") == [('agro',), ('enterprise',)]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM edicion_modulo WHERE modulo = 'agro'") == ejecutar(url_admin_bd, 'SELECT count(*) FROM edicion')
    assert ejecutar(url_admin_bd, """SELECT count(*), count(*) FILTER (WHERE obj_description(c.oid) = 'capa=modulo;modulo=agro' AND c.relforcerowsecurity)
                                     FROM pg_class c WHERE left(c.relname, 4) = 'agr_' AND c.relkind = 'r'""") == [(27, 27)]
    assert ejecutar(url_admin_bd, "SELECT codigo FROM permiso WHERE modulo = 'agro' ORDER BY codigo") == [
        ('agro.calidad.registrar',), ('agro.liquidacion.registrar',), ('agro.maestro.administrar',), ('agro.recepcion.registrar',)]
