"""284 / criterio de la fase 2: la base creada por la cadena Alembic es equivalente a la del DDL aprobado.

Compara catálogo (tablas, columnas, restricciones, índices, triggers, políticas, funciones con su cuerpo y seguridad)
y privilegios de los roles nexia_* sobre tablas y funciones.
"""
import os
import subprocess

import psycopg2
from psycopg2 import sql

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DDL_APROBADO = os.path.join(RAIZ, '..', 'docs', 'fase-1', 'DDL_FASE2_v1.32.sql')
DDL_BASE = os.path.join(RAIZ, '..', 'docs', 'fase-1', 'DDL_FASE2_v0.9.sql')
DDL_MIGRACION = os.path.join(RAIZ, 'migrations', 'sql', '0001_esquema_fase2.sql')
MIGRACIONES = [os.path.join(RAIZ, 'migrations', 'sql', x) for x in ('0002_motor_plantillas.sql', '0003_padron_sunat.sql', '0004_alta_usuarios.sql', '0005_compras_base.sql', '0006_motor_lineas.sql', '0007_compras_registro.sql', '0008_sire.sql', '0009_ventas_registro.sql', '0010_kardex_costos.sql', '0011_confeccion_maestros.sql', '0012_confeccion_ordenes.sql', '0013_confeccion_recepcion.sql', '0014_confeccion_cupones.sql', '0015_confeccion_avios_calidad.sql', '0016_seguridad_operativa.sql', '0017_costos_mano_obra_cif.sql', '0018_confeccion_planilla_destajo.sql', '0019_confeccion_reposicion.sql', '0020_confeccion_auditoria_salida.sql', '0021_edicion_confeccion_ventas.sql', '0022_destino_costo_ordenes.sql', '0023_confeccion_cierre_orden.sql', '0024_tesoreria_minima.sql', '0025_planillas.sql', '0026_planillas_sis_cts.sql', '0027_planillas_destajo_pago.sql', '0028_planillas_contratos_trabajo.sql', '0029_avisos_correo.sql', '0030_construccion_civil.sql', '0031_regimen_agrario.sql', '0032_confeccion_subcontratos.sql', '0033_planillas_beneficios.sql', '0034_planillas_liquidacion.sql', '0035_planillas_liquidacion_completa.sql', '0036_planillas_vacaciones_gozadas.sql', '0037_construccion_civil_convenio.sql', '0038_planillas_eps_bonificaciones_obra.sql', '0039_confeccion_especificacion.sql', '0040_catalogo_comercial_exportacion.sql', '0041_comercial_pedidos.sql', '0042_expediente_tributario.sql', '0043_comercial_produccion.sql', '0044_comercial_embarque.sql', '0045_textil_hilo_partida.sql', '0046_textil_rollos_crudos.sql', '0047_textil_tenido_lavado.sql', '0048_textil_liquidacion.sql', '0049_catalogo_manufactura.sql', '0050_ajustes_pablo_30_11.sql', '0051_manufactura_op.sql', '0052_manufactura_corte.sql', '0053_manufactura_liquidacion.sql', '0054_corte_devoluciones.sql', '0055_manufactura_acabado.sql', '0056_manufactura_calidad.sql', '0057_manufactura_requerimiento.sql', '0058_catalogo_submodulos.sql', '0059_comercial_cajas_listas.sql', '0060_productos_en_proceso.sql', '0061_manufactura_p90.sql', '0062_usuarios_alertas.sql', '0063_tregistro_ficha.sql', '0064_tesoreria_sobregiro.sql', '0065_agro_recepcion_calidad.sql', '0066_agro_liquidacion_productor.sql', '0067_manufactura_orden_servicio_taller.sql', '0068_manufactura_paquetes_taller.sql', '0069_textil_segunda_visto_bueno.sql', '0070_agro_proceso_packing.sql', '0071_agro_pallets_despacho.sql', '0072_planillas_subsidios.sql', '0073_agro_campo_cosecha.sql', '0074_agro_cuentas_campana.sql', '0075_decisiones_pendientes.sql', '0076_plan_pcge_2026.sql', '0077_ventas_emision_electronica.sql', '0078_tesoreria_conciliacion_bancaria.sql', '0079_almacenes_inventario_fisico.sql', '0080_agro_fruta_propia.sql', '0081_rectificacion_dam_cargos_banco_empresa.sql', '0082_activo_fijo.sql', '0083_activo_fijo_movimientos.sql', '0084_transporte.sql', '0085_drawback.sql', '0086_requerimientos_sunat.sql', '0087_transporte_tarifas_mantenimiento.sql', '0088_asientos_configurables.sql', '0089_expediente_drawback.sql', '0090_viaje_facturado.sql', '0091_estudio_contable.sql', '0092_clave_sol_clientes.sql', '0093_honorarios_estudio.sql', '0094_registros_prorrogas.sql', '0095_construccion_nocturno_agua_escolaridad.sql', '0096_construccion_feriado_laborado.sql', '0097_guias_sin_factura.sql', '0098_cronograma_2027.sql', '0099_redondeo_moneda_extranjera.sql', '0100_seguridad_ingreso.sql', '0101_lectura_y_claves.sql', '0102_pago_tributos.sql', '0103_orden_compra_recepcion.sql', '0104_precio_y_cambio_contra_orden.sql', '0105_conciliacion_sin_falsos_positivos.sql', '0106_detraccion_027_y_libros_ple.sql', '0107_comunicacion_de_baja.sql', '0108_rubros_estados_financieros.sql', '0109_guia_remision_electronica.sql', '0110_guia_remision_transportista.sql', '0111_comprobante_retencion.sql', '0112_libro_inventarios_complementarios.sql', '0113_libro_inventarios_capital_titulos.sql', '0114_percepcion_y_reversion.sql', '0115_avisos_estudio.sql', '0116_caja_negocio.sql', '0117_cobranza_cuotas.sql', '0118_revision_choferes.sql', '0119_mi_puesto.sql', '0120_clientes_caja.sql', '0121_expediente_fehaciencia.sql', '0122_guia_transportista_secundarios.sql', '0123_visitas_campo.sql', '0124_tasa_especial_igv.sql')]
CATALOGO = {
    'columnas': """SELECT table_name, column_name, data_type, is_nullable, coalesce(column_default, ''), coalesce(generation_expression, '')
                   FROM information_schema.columns WHERE table_schema = 'public' AND table_name <> 'alembic_version' ORDER BY 1, 2""",
    'restricciones': """SELECT c.conrelid::regclass::text, c.conname, pg_get_constraintdef(c.oid) FROM pg_constraint c
                        JOIN pg_namespace n ON n.oid = c.connamespace WHERE n.nspname = 'public' AND c.conrelid::regclass::text <> 'alembic_version' ORDER BY 1, 2""",
    'indices': "SELECT tablename, indexname, indexdef FROM pg_indexes WHERE schemaname = 'public' AND tablename <> 'alembic_version' ORDER BY 1, 2",
    'triggers': "SELECT tgrelid::regclass::text, tgname, pg_get_triggerdef(oid) FROM pg_trigger WHERE NOT tgisinternal ORDER BY 1, 2",
    'politicas': "SELECT tablename, policyname, cmd, roles::text, coalesce(qual, ''), coalesce(with_check, '') FROM pg_policies ORDER BY 1, 2",
    'funciones': """SELECT p.oid::regprocedure::text, md5(p.prosrc), p.prosecdef, pg_get_userbyid(p.proowner), coalesce(p.proconfig::text, '')
                    FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'public'
                    AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = p.oid AND d.deptype = 'e') ORDER BY 1""",
    'rls': "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'public' AND relkind = 'r' AND relname <> 'alembic_version' ORDER BY 1",
    'privilegios_tabla': """SELECT grantee, table_name, privilege_type FROM information_schema.role_table_grants
                            WHERE table_schema = 'public' AND grantee LIKE 'nexia_%%' AND table_name <> 'alembic_version' ORDER BY 1, 2, 3""",
    'privilegios_columna': """SELECT grantee, table_name, column_name, privilege_type FROM information_schema.column_privileges
                              WHERE table_schema = 'public' AND grantee LIKE 'nexia_%%' AND table_name <> 'alembic_version' ORDER BY 1, 2, 3, 4""",
    'privilegios_funcion': """SELECT r.rolname, p.oid::regprocedure::text, has_function_privilege(r.oid, p.oid, 'EXECUTE')
                              FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace CROSS JOIN pg_roles r
                              WHERE n.nspname = 'public' AND r.rolname LIKE 'nexia_%%' ORDER BY 1, 2""",
    'semillas': """SELECT 'permiso', codigo || sensible::text FROM permiso UNION ALL SELECT 'modulo', codigo FROM modulo
                   UNION ALL SELECT 'edicion_modulo', edicion || modulo || incluido::text FROM edicion_modulo
                   UNION ALL SELECT 'tipo_objeto_costo', codigo FROM tipo_objeto_costo ORDER BY 1, 2""",
}


def _catalogo(url):
    c = psycopg2.connect(url); k = c.cursor(); r = {}
    for nombre, q in CATALOGO.items():
        k.execute(q); r[nombre] = k.fetchall()
    c.close()
    return r


def test_ddl_de_la_migracion_es_el_ddl_aprobado():
    """0001 es el DDL v0.9 fusionado a main sin cambios (D-069); el DDL v0.27 termina con las migraciones posteriores, en orden."""
    with open(DDL_BASE, encoding='utf-8') as a, open(DDL_MIGRACION, encoding='utf-8') as b:
        assert a.read() == b.read()
    with open(DDL_APROBADO, encoding='utf-8') as a:
        aprobado = a.read()
    cola = ''.join(open(m, encoding='utf-8').read() for m in MIGRACIONES)
    assert aprobado.endswith(cola)


def test_base_migrada_equivale_a_base_creada_con_el_ddl(url_admin_bd):
    base = url_admin_bd.rsplit('/', 1)[0]
    c = psycopg2.connect(base + '/postgres'); c.autocommit = True
    c.cursor().execute(sql.SQL('DROP DATABASE IF EXISTS nexia_pruebas_ddl WITH (FORCE)'))
    c.cursor().execute(sql.SQL('CREATE DATABASE nexia_pruebas_ddl'))
    c.close()
    d = psycopg2.connect(base + '/nexia_pruebas_ddl'); d.autocommit = True
    with open(DDL_APROBADO, encoding='utf-8') as f:
        d.cursor().execute(f.read())
    d.close()
    migrada, directa = _catalogo(url_admin_bd), _catalogo(base + '/nexia_pruebas_ddl')
    for nombre in CATALOGO:
        solo_migrada = sorted(set(migrada[nombre]) - set(directa[nombre]))
        solo_ddl = sorted(set(directa[nombre]) - set(migrada[nombre]))
        assert (nombre, solo_migrada, solo_ddl) == (nombre, [], [])
    assert len(migrada['funciones']) >= 79 and len(migrada['triggers']) >= 60
