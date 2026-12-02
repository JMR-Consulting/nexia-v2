"""D-168: Corte, Acabado y Calidad son submódulos de Manufactura en el catálogo; exigen Manufactura; la edición Manufactura los incluye."""
from tests.integration.utils.datos import ejecutar


def test_submodulos_de_manufactura_en_el_catalogo(url_admin_bd):
    assert ejecutar(url_admin_bd, "SELECT codigo, nombre, padre FROM modulo WHERE padre = 'manufactura' ORDER BY codigo") == [
        ('acabado', 'Acabado', 'manufactura'), ('calidad', 'Calidad', 'manufactura'), ('confeccion', 'Costura', 'manufactura'), ('corte', 'Corte', 'manufactura')]
    assert ejecutar(url_admin_bd, "SELECT modulo, requiere, obligatoria FROM modulo_dependencia WHERE modulo IN ('corte', 'acabado', 'calidad') ORDER BY modulo") == [
        ('acabado', 'manufactura', True), ('calidad', 'manufactura', True), ('corte', 'manufactura', True)]
    assert ejecutar(url_admin_bd, """SELECT edicion, string_agg(modulo, ',' ORDER BY modulo) FROM edicion_modulo WHERE incluido AND modulo IN ('corte', 'acabado', 'calidad')
                                     GROUP BY edicion ORDER BY edicion""") == [('enterprise', 'acabado,calidad,corte'), ('manufactura', 'acabado,calidad,corte')]


def test_cada_tabla_del_submodulo_valida_su_propio_contrato(url_admin_bd):
    assert ejecutar(url_admin_bd, """SELECT c.relname, obj_description(c.oid) FROM pg_class c WHERE c.relname IN ('mfg_corte', 'mfg_caja', 'mfg_inspeccion', 'mfg_op_talla')
                                     ORDER BY c.relname""") == [('mfg_caja', 'capa=modulo;modulo=acabado'), ('mfg_corte', 'capa=modulo;modulo=corte'),
                                                                ('mfg_inspeccion', 'capa=modulo;modulo=calidad'), ('mfg_op_talla', 'capa=modulo;modulo=manufactura')]
