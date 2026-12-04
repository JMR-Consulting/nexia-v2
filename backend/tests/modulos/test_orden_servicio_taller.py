"""D-181 y D-182: las tablas de la orden de servicio al taller y de los paquetes son de Manufactura, con RLS forzada, el control de módulo activo y auditoría."""
from tests.integration.utils.datos import ejecutar

TABLAS = ('mfg_clausula_taller', 'mfg_descuento_taller', 'mfg_orden_servicio', 'mfg_orden_servicio_descuento', 'mfg_orden_servicio_factura', 'mfg_orden_servicio_liquidacion',
          'mfg_paquete', 'mfg_paquete_taller')


def test_tablas_de_la_orden_de_servicio_con_su_contrato(url_admin_bd):
    assert ejecutar(url_admin_bd, """SELECT c.relname, obj_description(c.oid), c.relforcerowsecurity,
                                            (SELECT count(*) FROM pg_trigger g WHERE g.tgrelid = c.oid AND g.tgname IN ('modulo_activo', 'auditar_' || c.relname))
                                     FROM pg_class c WHERE c.relname = ANY(%s) ORDER BY c.relname""", (list(TABLAS),)) == [
        (t, 'capa=modulo;modulo=manufactura', True, 2) for t in TABLAS]


def test_una_sola_orden_vigente_por_etapa_de_la_op(url_admin_bd):
    assert ejecutar(url_admin_bd, "SELECT indexdef LIKE '%%UNIQUE%%' AND indexdef LIKE '%%estado <> ''anulada''%%' FROM pg_indexes WHERE indexname = 'mfg_orden_servicio_vigente'") == [(True,)]
