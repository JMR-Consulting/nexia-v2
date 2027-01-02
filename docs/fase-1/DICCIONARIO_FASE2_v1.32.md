# Diccionario de datos físico · Fase 2 · v1.32

Generado del catálogo de PostgreSQL 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1) tras ejecutar `DDL_FASE2_v1.32.sql` en una base vacía con `pruebas_diseno/generar_diccionario_v132.py` (no escrito a mano). La fuente de verdad es el DDL; este documento lo describe. Reemplaza a `DICCIONARIO_FASE2_v1.01.md`.

Convenciones: `id uuid` (UUID v7 en la aplicación; `gen_random_uuid()` en pruebas); `empresa_id` en toda tabla de negocio con RLS forzada; importes `numeric(18,2)`, cantidades `numeric(20,6)`, tipo de cambio `numeric(12,6)`; estados `text` con CHECK. Cada tabla declara capa y módulo dueño en su comentario. `sesion` y `contexto_transaccion` son de seguridad: solo las lee y escribe `nexia_seguridad` mediante sus funciones (271, 272).

## Resumen

| Capa · módulo | Tablas |
|---|---|
| modulo · acabado | `mfg_caja`, `mfg_saldo` |
| modulo · activo_fijo | `af_activo`, `af_clase`, `af_depreciacion`, `af_depreciacion_linea`, `af_lectura`, `af_movimiento` |
| modulo · agro | `agr_calidad`, `agr_calidad_clase`, `agr_calidad_defecto`, `agr_calidad_parametro`, `agr_campana`, `agr_campana_cierre`, `agr_campana_proceso`, `agr_clasificacion`, `agr_cosecha`, `agr_defecto`, `agr_despacho`, `agr_despacho_pallet`, `agr_fundo`, `agr_liquidacion`, `agr_liquidacion_linea`, `agr_lote_campo`, `agr_pallet`, `agr_pallet_caja`, `agr_parametro`, `agr_precio`, `agr_presentacion`, `agr_proceso`, `agr_proceso_caja`, `agr_proceso_cierre`, `agr_proceso_descarte`, `agr_proceso_lote`, `agr_producto_propio`, `agr_recepcion` |
| modulo · almacenes | `alm_inventario`, `alm_inventario_linea` |
| modulo · caja_negocio | `cjn_cierre`, `cjn_cliente`, `cjn_colaborador`, `cjn_concepto`, `cjn_config`, `cjn_movimiento` |
| modulo · calidad | `mfg_defecto`, `mfg_inspeccion`, `mfg_inspeccion_defecto` |
| modulo · cobranza_cuotas | `cbc_aplicacion`, `cbc_asociado`, `cbc_cargo`, `cbc_cobro`, `cbc_config`, `cbc_cuota`, `cbc_grupo`, `cbc_revision` |
| modulo · comercial | `com_caja`, `com_caja_lista`, `com_dam_rectificacion`, `com_drawback`, `com_drawback_archivo`, `com_drawback_insumo`, `com_drawback_linea`, `com_drawback_sustento`, `com_drawback_tasa`, `com_embarque`, `com_pedido`, `com_pedido_linea`, `com_pedido_produccion`, `com_pedido_revision`, `com_tolerancia_cliente` |
| modulo · compras | `compra`, `compra_linea`, `orden_compra`, `orden_compra_linea`, `recepcion_compra`, `recepcion_compra_linea` |
| modulo · confeccion | `conf_ajuste`, `conf_asistencia`, `conf_auditoria`, `conf_avance`, `conf_defecto`, `conf_devolucion`, `conf_devolucion_avio`, `conf_especificacion`, `conf_especificacion_medida`, `conf_linea`, `conf_modelo`, `conf_modelo_avio`, `conf_modelo_operacion`, `conf_operacion`, `conf_operario`, `conf_orden`, `conf_orden_archivo`, `conf_orden_cierre`, `conf_orden_factura`, `conf_orden_linea`, `conf_orden_operacion`, `conf_paquete`, `conf_parametro`, `conf_planilla`, `conf_planilla_linea`, `conf_recepcion`, `conf_recepcion_avio`, `conf_recibo`, `conf_reposicion`, `conf_reposicion_entrega`, `conf_reposicion_linea`, `conf_requerimiento`, `conf_salida`, `conf_salida_linea`, `conf_servicio_factura`, `conf_subcontrato`, `conf_subcontrato_movimiento`, `conf_suspension_cuarta`, `conf_tramo` |
| modulo · contabilidad | `asiento`, `asiento_linea`, `ctb_accionista`, `ctb_archivo`, `ctb_capital`, `ctb_comprobante`, `ctb_cuenta_efectivo`, `ctb_fehaciencia`, `ctb_guia`, `ctb_requerimiento`, `ctb_requerimiento_comprobante`, `ctb_rubro_eeff`, `ctb_rubro_flujo`, `ctb_rubro_sin_guia`, `ctb_sustento`, `ctb_sustento_exigido`, `ctb_titulo`, `cuenta`, `periodo_contable`, `plantilla_asiento`, `plantilla_linea`, `plantilla_version`, `rubro_cuenta` |
| modulo · corte | `mfg_corte`, `mfg_corte_atencion`, `mfg_corte_merma`, `mfg_corte_tela`, `mfg_tendido` |
| modulo · estudio | `est_aviso_config`, `est_aviso_enviado`, `est_aviso_telefono`, `est_clave_sol`, `est_cliente`, `est_declaracion`, `est_honorario`, `est_prorroga`, `est_tarea` |
| modulo · manufactura | `mfg_avance`, `mfg_clausula_taller`, `mfg_descuento_taller`, `mfg_etapa`, `mfg_ingreso_parcial`, `mfg_liquidacion`, `mfg_mano_obra`, `mfg_mano_obra_op`, `mfg_minutos`, `mfg_op`, `mfg_op_etapa`, `mfg_op_material`, `mfg_op_talla`, `mfg_orden_servicio`, `mfg_orden_servicio_descuento`, `mfg_orden_servicio_factura`, `mfg_orden_servicio_liquidacion`, `mfg_paquete`, `mfg_paquete_taller`, `mfg_proceso`, `mfg_requerimiento` |
| modulo · mi_puesto | `mpt_cierre`, `mpt_config`, `mpt_deuda`, `mpt_persona`, `mpt_producto` |
| modulo · planillas | `pla_afp`, `pla_aviso_enviado`, `pla_beneficio`, `pla_beneficio_linea`, `pla_cc_jornal`, `pla_cc_linea`, `pla_cc_semana`, `pla_cc_tareo`, `pla_cc_tasa`, `pla_contrato`, `pla_descanso`, `pla_destajo`, `pla_ficha`, `pla_liquidacion`, `pla_novedad`, `pla_obra`, `pla_parametro`, `pla_perfil`, `pla_planilla`, `pla_planilla_linea`, `pla_prorroga` |
| modulo · tesoreria | `tes_cuenta`, `tes_documento`, `tes_extracto`, `tes_extracto_linea`, `tes_movimiento`, `tes_tributo` |
| modulo · textil | `tex_configuracion`, `tex_defecto`, `tex_liquidacion`, `tex_lote_hilo`, `tex_movimiento`, `tex_partida`, `tex_partida_hilo`, `tex_recepcion_segunda`, `tex_reclamo_merma`, `tex_rollo`, `tex_rollo_defecto`, `tex_servicio_factura`, `tex_tolerancia`, `tex_visto_bueno` |
| modulo · transporte | `trp_liquidacion`, `trp_liquidacion_unidad`, `trp_mantenimiento`, `trp_tarifa`, `trp_unidad`, `trp_viaje`, `trp_viaje_factura` |
| modulo · ventas | `venta`, `venta_baja`, `venta_baja_linea`, `venta_cpe`, `venta_cpe_emisor`, `venta_gre_credencial`, `venta_guia`, `venta_guia_conductor`, `venta_guia_documento`, `venta_guia_linea`, `venta_guia_vehiculo`, `venta_linea`, `venta_percepcion`, `venta_percepcion_cobro`, `venta_retencion`, `venta_retencion_pago`, `venta_reversion`, `venta_reversion_linea` |
| modulo · visitas_campo | `vsc_jornada`, `vsc_lugar`, `vsc_posicion`, `vsc_ruta`, `vsc_visita` |
| nucleo · nucleo | `almacen`, `catalogo_sunat`, `centro_costo`, `cronograma_tributario`, `edicion`, `edicion_modulo`, `empresa`, `empresa_perfil`, `item`, `item_unidad`, `modulo`, `modulo_dependencia`, `modulo_empresa`, `padron_sunat`, `padron_sunat_carga`, `permiso`, `permiso_incompatible`, `rol`, `rol_permiso`, `rubro`, `sire_comprobante`, `sire_credencial`, `tasa_tributaria`, `tercero`, `ubicacion`, `unidad`, `usuario`, `usuario_empresa_rol` |
| nucleo · seguridad | `contexto_transaccion`, `intento_ingreso`, `sesion` |
| plataforma · costos | `componente_costo`, `movimiento_costo`, `objeto_costo`, `objeto_costo_cuenta`, `objeto_costo_pertenencia`, `operacion_costo`, `tipo_objeto_costo` |
| plataforma · documentos | `aprobacion`, `auditoria`, `correlativo`, `documento`, `documento_linea`, `documento_transicion`, `evento`, `evento_entrega`, `evidencia`, `evidencia_archivo`, `operacion_fuente`, `periodo_operativo`, `secuencia_agregado`, `suscriptor_cursor`, `tipo_documento`, `tipo_documento_transicion` |
| plataforma · inventario | `conteo`, `conteo_linea`, `existencia`, `item_promedio`, `lote`, `movimiento_inventario`, `transformacion`, `transformacion_entrada`, `transformacion_salida` |

Totales: 312 tablas, 296 con RLS forzada, 302 políticas, 548 triggers.

## `mfg_caja`

Capa: modulo · módulo: acabado · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `op_id` | uuid | no |  |
| `desde` | integer | no |  |
| `hasta` | integer | no |  |
| `fecha` | date | no |  |
| `color` | text | no |  |
| `talla` | text | no |  |
| `prendas_caja` | integer | no |  |
| `peso_neto` | numeric(9,3) | no |  |
| `peso_bruto` | numeric(9,3) | no |  |
| `largo` | numeric(6,1) | no |  |
| `ancho` | numeric(6,1) | no |  |
| `alto` | numeric(6,1) | no |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `mfg_caja_alto_check`: `CHECK ((alto > (0)::numeric))`
- `mfg_caja_ancho_check`: `CHECK ((ancho > (0)::numeric))`
- `mfg_caja_check`: `CHECK (((hasta >= desde) AND (hasta <= 99999)))`
- `mfg_caja_check1`: `CHECK ((peso_bruto >= peso_neto))`
- `mfg_caja_desde_check`: `CHECK ((desde >= 1))`
- `mfg_caja_largo_check`: `CHECK ((largo > (0)::numeric))`
- `mfg_caja_peso_bruto_check`: `CHECK ((peso_bruto > (0)::numeric))`
- `mfg_caja_peso_neto_check`: `CHECK ((peso_neto > (0)::numeric))`
- `mfg_caja_prendas_caja_check`: `CHECK (((prendas_caja >= 1) AND (prendas_caja <= 10000)))`
- `mfg_caja_empresa_id_op_id_color_talla_fkey`: `FOREIGN KEY (empresa_id, op_id, color, talla) REFERENCES mfg_op_talla(empresa_id, op_id, color, talla)`
- `mfg_caja_pkey`: `PRIMARY KEY (empresa_id, op_id, desde)`
- triggers: `auditar_mfg_caja`, `modulo_activo`

## `mfg_saldo`

Capa: modulo · módulo: acabado · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `op_id` | uuid | no |  |
| `fecha` | date | no |  |
| `color` | text | no |  |
| `talla` | text | no |  |
| `cantidad` | integer | no |  |
| `motivo` | text | sí |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `mfg_saldo_cantidad_check`: `CHECK ((cantidad > 0))`
- `mfg_saldo_motivo_check`: `CHECK (((length(motivo) >= 3) AND (length(motivo) <= 200)))`
- `mfg_saldo_empresa_id_op_id_color_talla_fkey`: `FOREIGN KEY (empresa_id, op_id, color, talla) REFERENCES mfg_op_talla(empresa_id, op_id, color, talla)`
- `mfg_saldo_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_mfg_saldo`, `modulo_activo`

## `af_activo`

Capa: modulo · módulo: activo_fijo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `codigo` | text | no |  |
| `descripcion` | text | no |  |
| `clase_id` | uuid | no |  |
| `marca` | text | sí |  |
| `modelo` | text | sí |  |
| `serie` | text | sí |  |
| `placa` | text | sí |  |
| `ubicacion` | text | sí |  |
| `centro_costo_id` | uuid | no |  |
| `comprobante` | text | sí |  |
| `adquisicion` | date | no |  |
| `inicio` | date | no |  |
| `costo` | numeric(18,2) | no |  |
| `residual` | numeric(18,2) | no | `0` |
| `metodo` | text | sí |  |
| `vida_util_meses` | integer | sí |  |
| `unidades_vida` | numeric(14,2) | sí |  |
| `tasa_tributaria` | numeric(5,2) | sí |  |
| `leasing` | boolean | no | `false` |
| `corte` | character(7) | sí |  |
| `acumulada_inicial` | numeric(18,2) | no | `0` |
| `tributaria_inicial` | numeric(18,2) | no | `0` |
| `unidades_iniciales` | numeric(14,2) | no | `0` |
| `estado` | text | no | `'activo'::text` |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `retiro` | date | sí |  |

Restricciones:

- `af_activo_acumulada_inicial_check`: `CHECK ((acumulada_inicial >= (0)::numeric))`
- `af_activo_check`: `CHECK ((inicio >= adquisicion))`
- `af_activo_check1`: `CHECK ((residual < costo))`
- `af_activo_check2`: `CHECK (((acumulada_inicial <= (costo - residual)) AND (tributaria_inicial <= costo)))`
- `af_activo_check3`: `CHECK (((corte IS NOT NULL) OR ((acumulada_inicial = (0)::numeric) AND (tributaria_inicial = (0)::numeric) AND (unidades_iniciales = (0)::numeric))))`
- `af_activo_check4`: `CHECK (((metodo IS NULL) = ((vida_util_meses IS NULL) AND (tasa_tributaria IS NULL))))`
- `af_activo_check5`: `CHECK (((COALESCE(metodo, ''::text) = 'unidades'::text) = (unidades_vida IS NOT NULL)))`
- `af_activo_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9-]{1,20}$'::text))`
- `af_activo_comprobante_check`: `CHECK (((length(comprobante) >= 3) AND (length(comprobante) <= 40)))`
- `af_activo_corte_check`: `CHECK ((corte ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `af_activo_costo_check`: `CHECK ((costo > (0)::numeric))`
- `af_activo_descripcion_check`: `CHECK (((length(descripcion) >= 2) AND (length(descripcion) <= 200)))`
- `af_activo_estado_check`: `CHECK ((estado = ANY (ARRAY['activo'::text, 'baja'::text, 'vendido'::text])))`
- `af_activo_marca_check`: `CHECK (((length(marca) >= 1) AND (length(marca) <= 60)))`
- `af_activo_metodo_check`: `CHECK ((metodo = ANY (ARRAY['linea_recta'::text, 'unidades'::text, 'saldo_decreciente'::text, 'suma_digitos'::text])))`
- `af_activo_modelo_check`: `CHECK (((length(modelo) >= 1) AND (length(modelo) <= 60)))`
- `af_activo_placa_check`: `CHECK ((placa ~ '^[A-Z0-9-]{3,10}$'::text))`
- `af_activo_residual_check`: `CHECK ((residual >= (0)::numeric))`
- `af_activo_retiro`: `CHECK (((estado = 'activo'::text) = (retiro IS NULL)))`
- `af_activo_serie_check`: `CHECK (((length(serie) >= 1) AND (length(serie) <= 60)))`
- `af_activo_tasa_tributaria_check`: `CHECK (((tasa_tributaria > (0)::numeric) AND (tasa_tributaria <= (100)::numeric)))`
- `af_activo_tributaria_inicial_check`: `CHECK ((tributaria_inicial >= (0)::numeric))`
- `af_activo_ubicacion_check`: `CHECK (((length(ubicacion) >= 2) AND (length(ubicacion) <= 80)))`
- `af_activo_unidades_iniciales_check`: `CHECK ((unidades_iniciales >= (0)::numeric))`
- `af_activo_unidades_vida_check`: `CHECK ((unidades_vida > (0)::numeric))`
- `af_activo_vida_util_meses_check`: `CHECK (((vida_util_meses >= 1) AND (vida_util_meses <= 1200)))`
- `af_activo_empresa_id_centro_costo_id_fkey`: `FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id)`
- `af_activo_empresa_id_clase_id_fkey`: `FOREIGN KEY (empresa_id, clase_id) REFERENCES af_clase(empresa_id, id)`
- `af_activo_pkey`: `PRIMARY KEY (empresa_id, id)`
- `af_activo_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- índice `af_activo_placa`: `CREATE UNIQUE INDEX af_activo_placa ON public.af_activo USING btree (empresa_id, placa) WHERE (placa IS NOT NULL)`
- triggers: `auditar_af_activo`, `modulo_activo`

## `af_clase`

Capa: modulo · módulo: activo_fijo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `cuenta_activo` | text | no |  |
| `deprecia` | boolean | no | `true` |
| `cuenta_acumulada` | text | sí |  |
| `cuenta_gasto` | text | sí |  |
| `metodo` | text | sí |  |
| `vida_util_meses` | integer | sí |  |
| `unidad` | text | sí |  |
| `tasa_tributaria` | numeric(5,2) | sí |  |
| `activa` | boolean | no | `true` |

Restricciones:

- `af_clase_check`: `CHECK ((deprecia = ((cuenta_acumulada IS NOT NULL) AND (cuenta_gasto IS NOT NULL) AND (metodo IS NOT NULL) AND (vida_util_meses IS NOT NULL) AND (tasa_tributaria IS NOT NULL))))`
- `af_clase_check1`: `CHECK (((COALESCE(metodo, ''::text) = 'unidades'::text) = (unidad IS NOT NULL)))`
- `af_clase_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9-]{2,10}$'::text))`
- `af_clase_cuenta_activo_check`: `CHECK ((cuenta_activo ~ '^[0-9]{6}$'::text))`
- `af_clase_cuenta_acumulada_check`: `CHECK ((cuenta_acumulada ~ '^[0-9]{6}$'::text))`
- `af_clase_cuenta_gasto_check`: `CHECK ((cuenta_gasto ~ '^[0-9]{6}$'::text))`
- `af_clase_metodo_check`: `CHECK ((metodo = ANY (ARRAY['linea_recta'::text, 'unidades'::text, 'saldo_decreciente'::text, 'suma_digitos'::text])))`
- `af_clase_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 80)))`
- `af_clase_tasa_tributaria_check`: `CHECK (((tasa_tributaria > (0)::numeric) AND (tasa_tributaria <= (100)::numeric)))`
- `af_clase_unidad_check`: `CHECK ((unidad = ANY (ARRAY['km'::text, 'hora'::text, 'tonelada'::text, 'unidad'::text, 'semana'::text])))`
- `af_clase_vida_util_meses_check`: `CHECK (((vida_util_meses >= 1) AND (vida_util_meses <= 1200)))`
- `af_clase_pkey`: `PRIMARY KEY (empresa_id, id)`
- `af_clase_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- triggers: `auditar_af_clase`, `config_sensible`

## `af_depreciacion`

Capa: modulo · módulo: activo_fijo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `periodo` | character(7) | no |  |
| `contable` | numeric(18,2) | no |  |
| `tributaria` | numeric(18,2) | no |  |
| `anulada` | boolean | no | `false` |

Restricciones:

- `af_depreciacion_contable_check`: `CHECK ((contable >= (0)::numeric))`
- `af_depreciacion_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `af_depreciacion_tributaria_check`: `CHECK ((tributaria >= (0)::numeric))`
- `af_depreciacion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `af_depreciacion_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- índice `af_depreciacion_periodo`: `CREATE UNIQUE INDEX af_depreciacion_periodo ON public.af_depreciacion USING btree (empresa_id, periodo) WHERE (NOT anulada)`
- triggers: `auditar_af_depreciacion`, `modulo_activo`

## `af_depreciacion_linea`

Capa: modulo · módulo: activo_fijo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `activo_id` | uuid | no |  |
| `unidades` | numeric(14,2) | sí |  |
| `contable` | numeric(18,2) | no |  |
| `tributaria` | numeric(18,2) | no |  |
| `acumulada` | numeric(18,2) | no |  |
| `tributaria_acumulada` | numeric(18,2) | no |  |

Restricciones:

- `af_depreciacion_linea_acumulada_check`: `CHECK ((acumulada >= (0)::numeric))`
- `af_depreciacion_linea_contable_check`: `CHECK ((contable >= (0)::numeric))`
- `af_depreciacion_linea_tributaria_acumulada_check`: `CHECK ((tributaria_acumulada >= (0)::numeric))`
- `af_depreciacion_linea_tributaria_check`: `CHECK ((tributaria >= (0)::numeric))`
- `af_depreciacion_linea_unidades_check`: `CHECK ((unidades >= (0)::numeric))`
- `af_depreciacion_linea_empresa_id_activo_id_fkey`: `FOREIGN KEY (empresa_id, activo_id) REFERENCES af_activo(empresa_id, id)`
- `af_depreciacion_linea_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES af_depreciacion(empresa_id, documento_id)`
- `af_depreciacion_linea_pkey`: `PRIMARY KEY (empresa_id, documento_id, activo_id)`
- índice `af_depreciacion_linea_activo`: `CREATE INDEX af_depreciacion_linea_activo ON public.af_depreciacion_linea USING btree (empresa_id, activo_id)`
- triggers: `auditar_af_depreciacion_linea`, `modulo_activo`

## `af_lectura`

Capa: modulo · módulo: activo_fijo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `activo_id` | uuid | no |  |
| `periodo` | character(7) | no |  |
| `unidades` | numeric(14,2) | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `af_lectura_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `af_lectura_unidades_check`: `CHECK ((unidades >= (0)::numeric))`
- `af_lectura_empresa_id_activo_id_fkey`: `FOREIGN KEY (empresa_id, activo_id) REFERENCES af_activo(empresa_id, id)`
- `af_lectura_pkey`: `PRIMARY KEY (empresa_id, activo_id, periodo)`
- triggers: `auditar_af_lectura`, `modulo_activo`

## `af_movimiento`

Capa: modulo · módulo: activo_fijo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `activo_id` | uuid | no |  |
| `tipo` | text | no |  |
| `fecha` | date | no |  |
| `importe` | numeric(18,2) | sí |  |
| `comprobante` | text | sí |  |
| `motivo` | text | no |  |
| `vida_util_meses` | integer | sí |  |
| `centro_costo_anterior_id` | uuid | sí |  |
| `centro_costo_id` | uuid | sí |  |
| `ubicacion_anterior` | text | sí |  |
| `ubicacion` | text | sí |  |
| `costo` | numeric(18,2) | no |  |
| `acumulada` | numeric(18,2) | no |  |
| `tributaria_acumulada` | numeric(18,2) | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `af_movimiento_acumulada_check`: `CHECK ((acumulada >= (0)::numeric))`
- `af_movimiento_check`: `CHECK (((tipo = ANY (ARRAY['mejora'::text, 'venta'::text])) = (importe IS NOT NULL)))`
- `af_movimiento_check1`: `CHECK (((tipo = 'mejora'::text) OR (vida_util_meses IS NULL)))`
- `af_movimiento_check2`: `CHECK (((tipo = 'traslado'::text) OR ((centro_costo_id IS NULL) AND (ubicacion IS NULL) AND (centro_costo_anterior_id IS NULL) AND (ubicacion_anterior IS NULL))))`
- `af_movimiento_check3`: `CHECK (((tipo <> 'traslado'::text) OR (centro_costo_id IS NOT NULL) OR (ubicacion IS NOT NULL)))`
- `af_movimiento_comprobante_check`: `CHECK (((length(comprobante) >= 3) AND (length(comprobante) <= 40)))`
- `af_movimiento_costo_check`: `CHECK ((costo > (0)::numeric))`
- `af_movimiento_importe_check`: `CHECK ((importe > (0)::numeric))`
- `af_movimiento_motivo_check`: `CHECK (((length(motivo) >= 3) AND (length(motivo) <= 200)))`
- `af_movimiento_tipo_check`: `CHECK ((tipo = ANY (ARRAY['mejora'::text, 'traslado'::text, 'baja'::text, 'venta'::text])))`
- `af_movimiento_tributaria_acumulada_check`: `CHECK ((tributaria_acumulada >= (0)::numeric))`
- `af_movimiento_ubicacion_check`: `CHECK (((length(ubicacion) >= 2) AND (length(ubicacion) <= 80)))`
- `af_movimiento_vida_util_meses_check`: `CHECK (((vida_util_meses >= 1) AND (vida_util_meses <= 1200)))`
- `af_movimiento_empresa_id_activo_id_fkey`: `FOREIGN KEY (empresa_id, activo_id) REFERENCES af_activo(empresa_id, id)`
- `af_movimiento_empresa_id_centro_costo_anterior_id_fkey`: `FOREIGN KEY (empresa_id, centro_costo_anterior_id) REFERENCES centro_costo(empresa_id, id)`
- `af_movimiento_empresa_id_centro_costo_id_fkey`: `FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id)`
- `af_movimiento_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `af_movimiento_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- índice `af_movimiento_activo`: `CREATE INDEX af_movimiento_activo ON public.af_movimiento USING btree (empresa_id, activo_id, fecha)`
- triggers: `auditar_af_movimiento`, `modulo_activo`

## `agr_calidad`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `recepcion_id` | uuid | no |  |
| `fecha` | date | no |  |
| `muestra` | numeric(10,3) | no |  |
| `dictamen` | text | no |  |
| `descuento` | numeric(5,2) | sí |  |
| `observacion` | text | sí |  |

Restricciones:

- `agr_calidad_check`: `CHECK (((dictamen = 'aceptado_descuento'::text) = (descuento IS NOT NULL)))`
- `agr_calidad_descuento_check`: `CHECK (((descuento > (0)::numeric) AND (descuento < (100)::numeric)))`
- `agr_calidad_dictamen_check`: `CHECK ((dictamen = ANY (ARRAY['aceptado'::text, 'aceptado_descuento'::text, 'rechazado'::text])))`
- `agr_calidad_muestra_check`: `CHECK ((muestra > (0)::numeric))`
- `agr_calidad_observacion_check`: `CHECK (((length(observacion) >= 2) AND (length(observacion) <= 200)))`
- `agr_calidad_empresa_id_recepcion_id_fkey`: `FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_recepcion(empresa_id, documento_id)`
- `agr_calidad_pkey`: `PRIMARY KEY (empresa_id, recepcion_id)`
- triggers: `auditar_agr_calidad`, `modulo_activo`

## `agr_calidad_clase`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `recepcion_id` | uuid | no |  |
| `calibre` | text | no |  |
| `categoria` | text | no |  |
| `porcentaje` | numeric(5,2) | no |  |

Restricciones:

- `agr_calidad_clase_porcentaje_check`: `CHECK (((porcentaje > (0)::numeric) AND (porcentaje <= (100)::numeric)))`
- `agr_calidad_clase_empresa_id_recepcion_id_fkey`: `FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_calidad(empresa_id, recepcion_id)`
- `agr_calidad_clase_pkey`: `PRIMARY KEY (empresa_id, recepcion_id, calibre, categoria)`
- triggers: `auditar_agr_calidad_clase`, `modulo_activo`

## `agr_calidad_defecto`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `recepcion_id` | uuid | no |  |
| `codigo` | text | no |  |
| `porcentaje` | numeric(5,2) | no |  |

Restricciones:

- `agr_calidad_defecto_porcentaje_check`: `CHECK (((porcentaje > (0)::numeric) AND (porcentaje <= (100)::numeric)))`
- `agr_calidad_defecto_empresa_id_codigo_fkey`: `FOREIGN KEY (empresa_id, codigo) REFERENCES agr_defecto(empresa_id, codigo)`
- `agr_calidad_defecto_empresa_id_recepcion_id_fkey`: `FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_calidad(empresa_id, recepcion_id)`
- `agr_calidad_defecto_pkey`: `PRIMARY KEY (empresa_id, recepcion_id, codigo)`
- triggers: `auditar_agr_calidad_defecto`, `modulo_activo`

## `agr_calidad_parametro`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `recepcion_id` | uuid | no |  |
| `codigo` | text | no |  |
| `valor` | numeric(12,3) | no |  |

Restricciones:

- `agr_calidad_parametro_empresa_id_recepcion_id_fkey`: `FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_calidad(empresa_id, recepcion_id)`
- `agr_calidad_parametro_pkey`: `PRIMARY KEY (empresa_id, recepcion_id, codigo)`
- triggers: `auditar_agr_calidad_parametro`, `modulo_activo`

## `agr_campana`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `lote_id` | uuid | no |  |
| `codigo` | text | no |  |
| `siembra` | date | no |  |
| `cosecha_desde` | date | sí |  |
| `estado` | text | no | `'abierta'::text` |
| `objeto_costo_id` | uuid | sí |  |

Restricciones:

- `agr_campana_check`: `CHECK ((cosecha_desde >= siembra))`
- `agr_campana_codigo_check`: `CHECK ((codigo ~ '^[0-9]{4}(-[A-Z0-9]{1,4})?$'::text))`
- `agr_campana_estado_check`: `CHECK ((estado = ANY (ARRAY['abierta'::text, 'cerrada'::text])))`
- `agr_campana_empresa_id_lote_id_fkey`: `FOREIGN KEY (empresa_id, lote_id) REFERENCES agr_lote_campo(empresa_id, id)`
- `agr_campana_objeto_costo`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `agr_campana_pkey`: `PRIMARY KEY (empresa_id, id)`
- `agr_campana_empresa_id_lote_id_codigo_key`: `UNIQUE (empresa_id, lote_id, codigo)`
- `agr_campana_objeto_unico`: `UNIQUE (empresa_id, objeto_costo_id)`
- índice `agr_campana_una_abierta`: `CREATE UNIQUE INDEX agr_campana_una_abierta ON public.agr_campana USING btree (empresa_id, lote_id) WHERE (estado = 'abierta'::text)`
- triggers: `auditar_agr_campana`, `modulo_activo`

## `agr_campana_cierre`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `campana_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `fecha` | date | no |  |
| `material` | numeric(14,2) | no |  |
| `mano_obra` | numeric(14,2) | no |  |
| `servicio` | numeric(14,2) | no |  |
| `cif_variable` | numeric(14,2) | no |  |
| `cif_fijo` | numeric(14,2) | no |  |
| `costo` | numeric(14,2) | no |  |
| `kilos` | numeric(14,3) | no |  |
| `valor` | numeric(14,2) | no |  |
| `resultado` | numeric(14,2) | no |  |

Restricciones:

- `agr_campana_cierre_check`: `CHECK (((costo = ((((material + mano_obra) + servicio) + cif_variable) + cif_fijo)) AND (resultado = (valor - costo))))`
- `agr_campana_cierre_empresa_id_campana_id_fkey`: `FOREIGN KEY (empresa_id, campana_id) REFERENCES agr_campana(empresa_id, id)`
- `agr_campana_cierre_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `agr_campana_cierre_pkey`: `PRIMARY KEY (empresa_id, campana_id)`
- `agr_campana_cierre_empresa_id_documento_id_key`: `UNIQUE (empresa_id, documento_id)`
- triggers: `auditar_agr_campana_cierre`, `modulo_activo`

## `agr_campana_proceso`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `campana_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `fecha` | date | no |  |
| `clase` | text | no |  |
| `importe` | numeric(14,2) | no |  |

Restricciones:

- `agr_campana_proceso_clase_check`: `CHECK ((clase = ANY (ARRAY['transitorio'::text, 'permanente'::text])))`
- `agr_campana_proceso_importe_check`: `CHECK ((importe <> (0)::numeric))`
- `agr_campana_proceso_empresa_id_campana_id_fkey`: `FOREIGN KEY (empresa_id, campana_id) REFERENCES agr_campana(empresa_id, id)`
- `agr_campana_proceso_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `agr_campana_proceso_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_agr_campana_proceso`, `modulo_activo`

## `agr_clasificacion`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `tipo` | text | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `orden` | smallint | no |  |

Restricciones:

- `agr_clasificacion_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9+-]{1,10}$'::text))`
- `agr_clasificacion_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 40)))`
- `agr_clasificacion_orden_check`: `CHECK (((orden >= 1) AND (orden <= 99)))`
- `agr_clasificacion_tipo_check`: `CHECK ((tipo = ANY (ARRAY['calibre'::text, 'categoria'::text])))`
- `agr_clasificacion_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `agr_clasificacion_pkey`: `PRIMARY KEY (empresa_id, item_id, tipo, codigo)`
- triggers: `auditar_agr_clasificacion`, `modulo_activo`

## `agr_cosecha`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `campana_id` | uuid | no |  |
| `recepcion_id` | uuid | no |  |
| `fecha` | date | no |  |
| `almacen` | text | no |  |
| `kilos` | numeric(12,3) | no |  |
| `valor_kilo` | numeric(12,4) | no |  |
| `valor` | numeric(14,2) | no |  |
| `costo` | numeric(14,2) | no | `0` |
| `item_id` | uuid | no |  |

Restricciones:

- `agr_cosecha_almacen_check`: `CHECK ((almacen ~ '^[A-Z0-9_-]{1,20}$'::text))`
- `agr_cosecha_costo_check`: `CHECK ((costo >= (0)::numeric))`
- `agr_cosecha_kilos_check`: `CHECK ((kilos > (0)::numeric))`
- `agr_cosecha_valor_check`: `CHECK ((valor > (0)::numeric))`
- `agr_cosecha_valor_kilo_check`: `CHECK ((valor_kilo > (0)::numeric))`
- `agr_cosecha_empresa_id_campana_id_fkey`: `FOREIGN KEY (empresa_id, campana_id) REFERENCES agr_campana(empresa_id, id)`
- `agr_cosecha_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `agr_cosecha_empresa_id_recepcion_id_fkey`: `FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_recepcion(empresa_id, documento_id)`
- `agr_cosecha_item_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `agr_cosecha_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `agr_cosecha_empresa_id_recepcion_id_key`: `UNIQUE (empresa_id, recepcion_id)`
- triggers: `auditar_agr_cosecha`, `modulo_activo`

## `agr_defecto`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |

Restricciones:

- `agr_defecto_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9]{1,10}$'::text))`
- `agr_defecto_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 60)))`
- `agr_defecto_pkey`: `PRIMARY KEY (empresa_id, codigo)`
- triggers: `auditar_agr_defecto`, `modulo_activo`

## `agr_despacho`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `fecha` | date | no |  |
| `contenedor` | text | no |  |
| `precinto` | text | no |  |
| `termografo` | text | sí |  |
| `certificado_fitosanitario` | text | sí |  |
| `certificado_origen` | text | sí |  |
| `cliente_id` | uuid | sí |  |
| `puerto_destino` | text | no |  |
| `observacion` | text | sí |  |

Restricciones:

- `agr_despacho_certificado_fitosanitario_check`: `CHECK (((length(certificado_fitosanitario) >= 3) AND (length(certificado_fitosanitario) <= 30)))`
- `agr_despacho_certificado_origen_check`: `CHECK (((length(certificado_origen) >= 3) AND (length(certificado_origen) <= 30)))`
- `agr_despacho_contenedor_check`: `CHECK ((contenedor ~ '^[A-Z]{4}[0-9]{7}$'::text))`
- `agr_despacho_observacion_check`: `CHECK (((length(observacion) >= 2) AND (length(observacion) <= 200)))`
- `agr_despacho_precinto_check`: `CHECK ((precinto ~ '^[A-Z0-9-]{3,20}$'::text))`
- `agr_despacho_puerto_destino_check`: `CHECK (((length(puerto_destino) >= 2) AND (length(puerto_destino) <= 60)))`
- `agr_despacho_termografo_check`: `CHECK ((termografo ~ '^[A-Z0-9-]{3,30}$'::text))`
- `agr_despacho_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `agr_despacho_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `agr_despacho_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_agr_despacho`, `modulo_activo`

## `agr_despacho_pallet`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `despacho_id` | uuid | no |  |
| `pallet_id` | uuid | no |  |

Restricciones:

- `agr_despacho_pallet_empresa_id_despacho_id_fkey`: `FOREIGN KEY (empresa_id, despacho_id) REFERENCES agr_despacho(empresa_id, documento_id)`
- `agr_despacho_pallet_empresa_id_pallet_id_fkey`: `FOREIGN KEY (empresa_id, pallet_id) REFERENCES agr_pallet(empresa_id, id)`
- `agr_despacho_pallet_pkey`: `PRIMARY KEY (empresa_id, despacho_id, pallet_id)`
- `agr_despacho_pallet_empresa_id_pallet_id_key`: `UNIQUE (empresa_id, pallet_id)`
- triggers: `auditar_agr_despacho_pallet`, `modulo_activo`

## `agr_fundo`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `tenencia` | text | no |  |
| `tercero_id` | uuid | sí |  |
| `ubicacion` | text | sí |  |
| `hectareas` | numeric(10,2) | sí |  |

Restricciones:

- `agr_fundo_check`: `CHECK (((tenencia = 'propio'::text) = (tercero_id IS NULL)))`
- `agr_fundo_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9-]{1,12}$'::text))`
- `agr_fundo_hectareas_check`: `CHECK ((hectareas > (0)::numeric))`
- `agr_fundo_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 80)))`
- `agr_fundo_tenencia_check`: `CHECK ((tenencia = ANY (ARRAY['propio'::text, 'alquilado'::text, 'productor'::text])))`
- `agr_fundo_ubicacion_check`: `CHECK (((length(ubicacion) >= 2) AND (length(ubicacion) <= 120)))`
- `agr_fundo_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `agr_fundo_pkey`: `PRIMARY KEY (empresa_id, id)`
- `agr_fundo_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- triggers: `auditar_agr_fundo`, `modulo_activo`

## `agr_liquidacion`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `fecha` | date | no |  |
| `tercero_id` | uuid | no |  |
| `comprobante` | character(2) | no |  |
| `serie` | text | no |  |
| `numero` | text | no |  |
| `afectacion` | text | no |  |
| `base` | numeric(14,2) | no |  |
| `igv` | numeric(14,2) | no |  |
| `total` | numeric(14,2) | no |  |
| `igv_retenido` | numeric(14,2) | no | `0` |
| `detraccion_codigo` | text | sí |  |
| `detraccion` | numeric(14,2) | sí |  |
| `almacen` | text | sí |  |

Restricciones:

- `agr_liquidacion_afectacion_check`: `CHECK ((afectacion = ANY (ARRAY['gravado'::text, 'exonerado'::text])))`
- `agr_liquidacion_almacen_check`: `CHECK (((length(almacen) >= 1) AND (length(almacen) <= 20)))`
- `agr_liquidacion_base_check`: `CHECK ((base > (0)::numeric))`
- `agr_liquidacion_check`: `CHECK ((total = (base + igv)))`
- `agr_liquidacion_check1`: `CHECK (((afectacion = 'exonerado'::text) <= (igv = (0)::numeric)))`
- `agr_liquidacion_check2`: `CHECK ((igv_retenido =
CASE
    WHEN (comprobante = '04'::bpchar) THEN igv
    ELSE (0)::numeric
END))`
- `agr_liquidacion_check3`: `CHECK (((detraccion_codigo IS NULL) = (detraccion IS NULL)))`
- `agr_liquidacion_comprobante_check`: `CHECK ((comprobante = ANY (ARRAY['01'::bpchar, '04'::bpchar])))`
- `agr_liquidacion_detraccion_check`: `CHECK ((detraccion > (0)::numeric))`
- `agr_liquidacion_detraccion_codigo_check`: `CHECK ((detraccion_codigo ~ '^[0-9]{3}$'::text))`
- `agr_liquidacion_igv_check`: `CHECK ((igv >= (0)::numeric))`
- `agr_liquidacion_igv_retenido_check`: `CHECK ((igv_retenido >= (0)::numeric))`
- `agr_liquidacion_numero_check`: `CHECK ((numero ~ '^[0-9]{1,8}$'::text))`
- `agr_liquidacion_serie_check`: `CHECK ((serie ~ '^[A-Z0-9]{4}$'::text))`
- `agr_liquidacion_total_check`: `CHECK ((total > (0)::numeric))`
- `agr_liquidacion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `agr_liquidacion_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `agr_liquidacion_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `agr_liquidacion_empresa_id_tercero_id_comprobante_serie_num_key`: `UNIQUE (empresa_id, tercero_id, comprobante, serie, numero)`
- triggers: `auditar_agr_liquidacion`, `modulo_activo`

## `agr_liquidacion_linea`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `recepcion_id` | uuid | no |  |
| `calibre` | text | no |  |
| `categoria` | text | no |  |
| `liquidacion_id` | uuid | no |  |
| `kilos` | numeric(12,3) | no |  |
| `precio` | numeric(12,4) | no |  |
| `descuento` | numeric(5,2) | sí |  |
| `importe` | numeric(14,2) | no |  |

Restricciones:

- `agr_liquidacion_linea_descuento_check`: `CHECK (((descuento > (0)::numeric) AND (descuento < (100)::numeric)))`
- `agr_liquidacion_linea_importe_check`: `CHECK ((importe > (0)::numeric))`
- `agr_liquidacion_linea_kilos_check`: `CHECK ((kilos > (0)::numeric))`
- `agr_liquidacion_linea_precio_check`: `CHECK ((precio > (0)::numeric))`
- `agr_liquidacion_linea_empresa_id_liquidacion_id_fkey`: `FOREIGN KEY (empresa_id, liquidacion_id) REFERENCES agr_liquidacion(empresa_id, documento_id)`
- `agr_liquidacion_linea_empresa_id_recepcion_id_fkey`: `FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_recepcion(empresa_id, documento_id)`
- `agr_liquidacion_linea_pkey`: `PRIMARY KEY (empresa_id, recepcion_id, calibre, categoria)`
- triggers: `auditar_agr_liquidacion_linea`, `modulo_activo`

## `agr_lote_campo`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `fundo_id` | uuid | no |  |
| `codigo` | text | no |  |
| `item_id` | uuid | no |  |
| `variedad` | text | sí |  |
| `hectareas` | numeric(10,2) | no |  |
| `cultivo` | text | no | `'anual'::text` |

Restricciones:

- `agr_lote_campo_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9-]{1,12}$'::text))`
- `agr_lote_campo_cultivo_check`: `CHECK ((cultivo = ANY (ARRAY['anual'::text, 'permanente'::text])))`
- `agr_lote_campo_hectareas_check`: `CHECK ((hectareas > (0)::numeric))`
- `agr_lote_campo_variedad_check`: `CHECK (((length(variedad) >= 1) AND (length(variedad) <= 40)))`
- `agr_lote_campo_empresa_id_fundo_id_fkey`: `FOREIGN KEY (empresa_id, fundo_id) REFERENCES agr_fundo(empresa_id, id)`
- `agr_lote_campo_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `agr_lote_campo_pkey`: `PRIMARY KEY (empresa_id, id)`
- `agr_lote_campo_empresa_id_fundo_id_codigo_key`: `UNIQUE (empresa_id, fundo_id, codigo)`
- triggers: `auditar_agr_lote_campo`, `modulo_activo`

## `agr_pallet`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `codigo` | text | no |  |
| `fecha` | date | no |  |
| `camara` | text | sí |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `agr_pallet_camara_check`: `CHECK (((length(camara) >= 1) AND (length(camara) <= 30)))`
- `agr_pallet_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9-]{1,20}$'::text))`
- `agr_pallet_pkey`: `PRIMARY KEY (empresa_id, id)`
- `agr_pallet_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- triggers: `auditar_agr_pallet`, `modulo_activo`

## `agr_pallet_caja`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `pallet_id` | uuid | no |  |
| `linea` | integer | no |  |
| `proceso_id` | uuid | no |  |
| `presentacion` | text | no |  |
| `calibre` | text | sí |  |
| `categoria` | text | sí |  |
| `cajas` | integer | no |  |

Restricciones:

- `agr_pallet_caja_cajas_check`: `CHECK ((cajas > 0))`
- `agr_pallet_caja_linea_check`: `CHECK (((linea >= 1) AND (linea <= 50)))`
- `agr_pallet_caja_empresa_id_pallet_id_fkey`: `FOREIGN KEY (empresa_id, pallet_id) REFERENCES agr_pallet(empresa_id, id)`
- `agr_pallet_caja_empresa_id_presentacion_fkey`: `FOREIGN KEY (empresa_id, presentacion) REFERENCES agr_presentacion(empresa_id, codigo)`
- `agr_pallet_caja_empresa_id_proceso_id_fkey`: `FOREIGN KEY (empresa_id, proceso_id) REFERENCES agr_proceso(empresa_id, documento_id)`
- `agr_pallet_caja_pkey`: `PRIMARY KEY (empresa_id, pallet_id, linea)`
- triggers: `auditar_agr_pallet_caja`, `modulo_activo`

## `agr_parametro`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `unidad` | text | no |  |
| `minimo` | numeric(12,3) | sí |  |
| `maximo` | numeric(12,3) | sí |  |

Restricciones:

- `agr_parametro_check`: `CHECK (((minimo IS NULL) OR (maximo IS NULL) OR (minimo <= maximo)))`
- `agr_parametro_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9_]{1,12}$'::text))`
- `agr_parametro_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 40)))`
- `agr_parametro_unidad_check`: `CHECK (((length(unidad) >= 1) AND (length(unidad) <= 12)))`
- `agr_parametro_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `agr_parametro_pkey`: `PRIMARY KEY (empresa_id, item_id, codigo)`
- triggers: `auditar_agr_parametro`, `modulo_activo`

## `agr_precio`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `calibre` | text | no |  |
| `categoria` | text | no |  |
| `desde` | date | no |  |
| `precio` | numeric(12,4) | no |  |

Restricciones:

- `agr_precio_precio_check`: `CHECK ((precio > (0)::numeric))`
- `agr_precio_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `agr_precio_pkey`: `PRIMARY KEY (empresa_id, item_id, calibre, categoria, desde)`
- triggers: `auditar_agr_precio`, `modulo_activo`

## `agr_presentacion`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `item_id` | uuid | no |  |
| `kilos_caja` | numeric(10,3) | no |  |

Restricciones:

- `agr_presentacion_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9-]{1,12}$'::text))`
- `agr_presentacion_kilos_caja_check`: `CHECK ((kilos_caja > (0)::numeric))`
- `agr_presentacion_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 80)))`
- `agr_presentacion_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `agr_presentacion_pkey`: `PRIMARY KEY (empresa_id, codigo)`
- triggers: `auditar_agr_presentacion`, `modulo_activo`

## `agr_proceso`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `fecha` | date | no |  |
| `item_id` | uuid | no |  |
| `objeto_costo_id` | uuid | no |  |
| `observacion` | text | sí |  |
| `estado` | text | no | `'abierta'::text` |

Restricciones:

- `agr_proceso_estado_check`: `CHECK ((estado = ANY (ARRAY['abierta'::text, 'cerrada'::text, 'anulada'::text])))`
- `agr_proceso_observacion_check`: `CHECK (((length(observacion) >= 2) AND (length(observacion) <= 200)))`
- `agr_proceso_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `agr_proceso_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `agr_proceso_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `agr_proceso_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_agr_proceso`, `modulo_activo`

## `agr_proceso_caja`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `proceso_id` | uuid | no |  |
| `fecha` | date | no |  |
| `presentacion` | text | no |  |
| `calibre` | text | sí |  |
| `categoria` | text | sí |  |
| `cajas` | integer | no |  |
| `kilos` | numeric(12,3) | no |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `agr_proceso_caja_cajas_check`: `CHECK ((cajas > 0))`
- `agr_proceso_caja_kilos_check`: `CHECK ((kilos > (0)::numeric))`
- `agr_proceso_caja_empresa_id_presentacion_fkey`: `FOREIGN KEY (empresa_id, presentacion) REFERENCES agr_presentacion(empresa_id, codigo)`
- `agr_proceso_caja_empresa_id_proceso_id_fkey`: `FOREIGN KEY (empresa_id, proceso_id) REFERENCES agr_proceso(empresa_id, documento_id)`
- `agr_proceso_caja_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_agr_proceso_caja`, `modulo_activo`

## `agr_proceso_cierre`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `proceso_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `fecha` | date | no |  |
| `kilos_entrada` | numeric(12,3) | no |  |
| `kilos_cajas` | numeric(12,3) | no |  |
| `kilos_nacional` | numeric(12,3) | no |  |
| `kilos_desecho` | numeric(12,3) | no |  |
| `merma` | numeric(12,3) | no |  |
| `material` | numeric(14,2) | no |  |
| `mano_obra` | numeric(14,2) | no |  |
| `servicio` | numeric(14,2) | no |  |
| `cif_variable` | numeric(14,2) | no |  |
| `cif_fijo` | numeric(14,2) | no |  |
| `valor_kilo_nacional` | numeric(12,4) | sí |  |
| `costo_descarte` | numeric(14,2) | no |  |
| `costo_cajas` | numeric(14,2) | no |  |
| `almacen` | text | no |  |
| `descarte_item_id` | uuid | sí |  |

Restricciones:

- `agr_proceso_cierre_check`: `CHECK (((costo_descarte > (0)::numeric) = (descarte_item_id IS NOT NULL)))`
- `agr_proceso_cierre_costo_cajas_check`: `CHECK ((costo_cajas >= (0)::numeric))`
- `agr_proceso_cierre_costo_descarte_check`: `CHECK ((costo_descarte >= (0)::numeric))`
- `agr_proceso_cierre_merma_check`: `CHECK ((merma >= (0)::numeric))`
- `agr_proceso_cierre_empresa_id_descarte_item_id_fkey`: `FOREIGN KEY (empresa_id, descarte_item_id) REFERENCES item(empresa_id, id)`
- `agr_proceso_cierre_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `agr_proceso_cierre_empresa_id_proceso_id_fkey`: `FOREIGN KEY (empresa_id, proceso_id) REFERENCES agr_proceso(empresa_id, documento_id)`
- `agr_proceso_cierre_pkey`: `PRIMARY KEY (empresa_id, proceso_id)`
- triggers: `auditar_agr_proceso_cierre`, `modulo_activo`

## `agr_proceso_descarte`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `proceso_id` | uuid | no |  |
| `fecha` | date | no |  |
| `destino` | text | no |  |
| `kilos` | numeric(12,3) | no |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `agr_proceso_descarte_destino_check`: `CHECK ((destino = ANY (ARRAY['nacional'::text, 'desecho'::text])))`
- `agr_proceso_descarte_kilos_check`: `CHECK ((kilos > (0)::numeric))`
- `agr_proceso_descarte_empresa_id_proceso_id_fkey`: `FOREIGN KEY (empresa_id, proceso_id) REFERENCES agr_proceso(empresa_id, documento_id)`
- `agr_proceso_descarte_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_agr_proceso_descarte`, `modulo_activo`

## `agr_proceso_lote`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `proceso_id` | uuid | no |  |
| `recepcion_id` | uuid | no |  |
| `fecha` | date | no |  |
| `almacen` | text | no |  |
| `kilos` | numeric(12,3) | no |  |
| `costo` | numeric(14,2) | no |  |

Restricciones:

- `agr_proceso_lote_costo_check`: `CHECK ((costo >= (0)::numeric))`
- `agr_proceso_lote_kilos_check`: `CHECK ((kilos > (0)::numeric))`
- `agr_proceso_lote_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `agr_proceso_lote_empresa_id_proceso_id_fkey`: `FOREIGN KEY (empresa_id, proceso_id) REFERENCES agr_proceso(empresa_id, documento_id)`
- `agr_proceso_lote_empresa_id_recepcion_id_fkey`: `FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_recepcion(empresa_id, documento_id)`
- `agr_proceso_lote_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_agr_proceso_lote`, `modulo_activo`

## `agr_producto_propio`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `item_propio_id` | uuid | no |  |

Restricciones:

- `agr_producto_propio_check`: `CHECK ((item_id <> item_propio_id))`
- `agr_producto_propio_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `agr_producto_propio_empresa_id_item_propio_id_fkey`: `FOREIGN KEY (empresa_id, item_propio_id) REFERENCES item(empresa_id, id)`
- `agr_producto_propio_pkey`: `PRIMARY KEY (empresa_id, item_id)`
- `agr_producto_propio_empresa_id_item_propio_id_key`: `UNIQUE (empresa_id, item_propio_id)`
- triggers: `auditar_agr_producto_propio`, `modulo_activo`

## `agr_recepcion`

Capa: modulo · módulo: agro · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `fecha` | date | no |  |
| `origen` | text | no |  |
| `tercero_id` | uuid | sí |  |
| `fundo_id` | uuid | sí |  |
| `campana_id` | uuid | sí |  |
| `item_id` | uuid | no |  |
| `variedad` | text | sí |  |
| `guia` | text | sí |  |
| `placa` | text | sí |  |
| `envase` | text | no |  |
| `envases` | integer | no |  |
| `peso_bruto` | numeric(12,3) | no |  |
| `tara` | numeric(12,3) | no | `0` |

Restricciones:

- `agr_recepcion_check`: `CHECK ((tara < peso_bruto))`
- `agr_recepcion_check1`: `CHECK (((origen = 'acopio'::text) = ((tercero_id IS NOT NULL) AND (guia IS NOT NULL))))`
- `agr_recepcion_check2`: `CHECK (((origen = 'propio'::text) = (campana_id IS NOT NULL)))`
- `agr_recepcion_envase_check`: `CHECK (((length(envase) >= 2) AND (length(envase) <= 20)))`
- `agr_recepcion_envases_check`: `CHECK ((envases > 0))`
- `agr_recepcion_guia_check`: `CHECK ((guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'::text))`
- `agr_recepcion_origen_check`: `CHECK ((origen = ANY (ARRAY['acopio'::text, 'propio'::text])))`
- `agr_recepcion_peso_bruto_check`: `CHECK ((peso_bruto > (0)::numeric))`
- `agr_recepcion_placa_check`: `CHECK ((placa ~ '^[A-Z0-9]{6,7}$'::text))`
- `agr_recepcion_tara_check`: `CHECK ((tara >= (0)::numeric))`
- `agr_recepcion_variedad_check`: `CHECK (((length(variedad) >= 1) AND (length(variedad) <= 40)))`
- `agr_recepcion_empresa_id_campana_id_fkey`: `FOREIGN KEY (empresa_id, campana_id) REFERENCES agr_campana(empresa_id, id)`
- `agr_recepcion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `agr_recepcion_empresa_id_fundo_id_fkey`: `FOREIGN KEY (empresa_id, fundo_id) REFERENCES agr_fundo(empresa_id, id)`
- `agr_recepcion_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `agr_recepcion_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `agr_recepcion_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `agr_recepcion_empresa_id_tercero_id_guia_key`: `UNIQUE (empresa_id, tercero_id, guia)`
- triggers: `auditar_agr_recepcion`, `modulo_activo`

## `alm_inventario`

Capa: modulo · módulo: almacenes · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `ubicacion_id` | uuid | no |  |
| `fecha` | date | no |  |
| `estado` | text | no | `'conteo'::text` |
| `cerrado_en` | timestamp with time zone | sí |  |

Restricciones:

- `alm_inventario_check`: `CHECK (((estado = 'cerrado'::text) = (cerrado_en IS NOT NULL)))`
- `alm_inventario_estado_check`: `CHECK ((estado = ANY (ARRAY['conteo'::text, 'cerrado'::text])))`
- `alm_inventario_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `alm_inventario_empresa_id_ubicacion_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id)`
- `alm_inventario_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- índice `alm_inventario_un_conteo`: `CREATE UNIQUE INDEX alm_inventario_un_conteo ON public.alm_inventario USING btree (empresa_id, ubicacion_id) WHERE (estado = 'conteo'::text)`
- triggers: `auditar_alm_inventario`, `modulo_activo`

## `alm_inventario_linea`

Capa: modulo · módulo: almacenes · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `inventario_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `teorico` | numeric(20,6) | no |  |
| `costo_teorico` | numeric(18,2) | no |  |
| `contado` | numeric(20,6) | sí |  |
| `costo_unitario` | numeric(24,10) | sí |  |

Restricciones:

- `alm_inventario_linea_check`: `CHECK (((teorico > (0)::numeric) OR (costo_unitario IS NOT NULL)))`
- `alm_inventario_linea_contado_check`: `CHECK ((contado >= (0)::numeric))`
- `alm_inventario_linea_costo_teorico_check`: `CHECK ((costo_teorico >= (0)::numeric))`
- `alm_inventario_linea_costo_unitario_check`: `CHECK ((costo_unitario > (0)::numeric))`
- `alm_inventario_linea_teorico_check`: `CHECK ((teorico >= (0)::numeric))`
- `alm_inventario_linea_empresa_id_inventario_id_fkey`: `FOREIGN KEY (empresa_id, inventario_id) REFERENCES alm_inventario(empresa_id, documento_id)`
- `alm_inventario_linea_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `alm_inventario_linea_pkey`: `PRIMARY KEY (empresa_id, inventario_id, item_id)`
- triggers: `auditar_alm_inventario_linea`, `modulo_activo`

## `cjn_cierre`

Capa: modulo · módulo: caja_negocio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `fecha` | date | no |  |
| `efectivo_esperado` | numeric(12,2) | no |  |
| `efectivo_contado` | numeric(12,2) | no |  |
| `cerrado_por` | uuid | no |  |
| `cerrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `cjn_cierre_efectivo_contado_check`: `CHECK ((efectivo_contado >= (0)::numeric))`
- `cjn_cierre_cerrado_por_fkey`: `FOREIGN KEY (cerrado_por) REFERENCES usuario(id)`
- `cjn_cierre_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `cjn_cierre_pkey`: `PRIMARY KEY (empresa_id, fecha)`
- triggers: `auditar_cjn_cierre`, `modulo_activo`

## `cjn_cliente`

Capa: modulo · módulo: caja_negocio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `nombre` | text | no |  |
| `telefono` | text | sí |  |
| `activo` | boolean | no | `true` |

Restricciones:

- `cjn_cliente_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 60)))`
- `cjn_cliente_telefono_check`: `CHECK ((telefono ~ '^[1-9][0-9]{7,14}$'::text))`
- `cjn_cliente_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `cjn_cliente_pkey`: `PRIMARY KEY (empresa_id, id)`
- `cjn_cliente_empresa_id_nombre_key`: `UNIQUE (empresa_id, nombre)`
- triggers: `auditar_cjn_cliente`, `modulo_activo`

## `cjn_colaborador`

Capa: modulo · módulo: caja_negocio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `nombre` | text | no |  |
| `activo` | boolean | no | `true` |

Restricciones:

- `cjn_colaborador_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 60)))`
- `cjn_colaborador_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `cjn_colaborador_pkey`: `PRIMARY KEY (empresa_id, id)`
- `cjn_colaborador_empresa_id_nombre_key`: `UNIQUE (empresa_id, nombre)`
- triggers: `auditar_cjn_colaborador`, `modulo_activo`

## `cjn_concepto`

Capa: modulo · módulo: caja_negocio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `tipo` | text | no |  |
| `nombre` | text | no |  |
| `precio` | numeric(12,2) | sí |  |
| `activo` | boolean | no | `true` |

Restricciones:

- `cjn_concepto_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 60)))`
- `cjn_concepto_precio_check`: `CHECK ((precio > (0)::numeric))`
- `cjn_concepto_tipo_check`: `CHECK ((tipo = ANY (ARRAY['venta'::text, 'gasto'::text])))`
- `cjn_concepto_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `cjn_concepto_pkey`: `PRIMARY KEY (empresa_id, id)`
- `cjn_concepto_empresa_id_tipo_nombre_key`: `UNIQUE (empresa_id, tipo, nombre)`
- triggers: `auditar_cjn_concepto`, `modulo_activo`

## `cjn_config`

Capa: modulo · módulo: caja_negocio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `nombre` | text | no |  |
| `giro` | text | no |  |

Restricciones:

- `cjn_config_giro_check`: `CHECK ((giro = ANY (ARRAY['mercaderia'::text, 'servicio'::text])))`
- `cjn_config_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 80)))`
- `cjn_config_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `cjn_config_pkey`: `PRIMARY KEY (empresa_id)`
- triggers: `auditar_cjn_config`, `modulo_activo`

## `cjn_movimiento`

Capa: modulo · módulo: caja_negocio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `tipo` | text | no |  |
| `fecha` | date | no |  |
| `concepto_id` | uuid | no |  |
| `colaborador_id` | uuid | sí |  |
| `medio` | text | no |  |
| `importe` | numeric(12,2) | no |  |
| `nota` | text | sí |  |
| `anulado` | boolean | no | `false` |
| `motivo_anulacion` | text | sí |  |
| `creado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `cliente_id` | uuid | sí |  |

Restricciones:

- `cjn_movimiento_check`: `CHECK ((anulado = (motivo_anulacion IS NOT NULL)))`
- `cjn_movimiento_check1`: `CHECK (((cliente_id IS NULL) OR (tipo = 'venta'::text)))`
- `cjn_movimiento_importe_check`: `CHECK ((importe > (0)::numeric))`
- `cjn_movimiento_medio_check`: `CHECK ((medio = ANY (ARRAY['efectivo'::text, 'yape'::text, 'plin'::text])))`
- `cjn_movimiento_motivo_anulacion_check`: `CHECK (((length(motivo_anulacion) >= 5) AND (length(motivo_anulacion) <= 200)))`
- `cjn_movimiento_nota_check`: `CHECK (((length(nota) >= 1) AND (length(nota) <= 120)))`
- `cjn_movimiento_tipo_check`: `CHECK ((tipo = ANY (ARRAY['venta'::text, 'gasto'::text])))`
- `cjn_movimiento_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES cjn_cliente(empresa_id, id)`
- `cjn_movimiento_empresa_id_colaborador_id_fkey`: `FOREIGN KEY (empresa_id, colaborador_id) REFERENCES cjn_colaborador(empresa_id, id)`
- `cjn_movimiento_empresa_id_concepto_id_fkey`: `FOREIGN KEY (empresa_id, concepto_id) REFERENCES cjn_concepto(empresa_id, id)`
- `cjn_movimiento_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `cjn_movimiento_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- índice `cjn_movimiento_cliente`: `CREATE INDEX cjn_movimiento_cliente ON public.cjn_movimiento USING btree (empresa_id, cliente_id, fecha) WHERE (cliente_id IS NOT NULL)`
- índice `cjn_movimiento_fecha`: `CREATE INDEX cjn_movimiento_fecha ON public.cjn_movimiento USING btree (empresa_id, fecha)`
- triggers: `auditar_cjn_movimiento`, `modulo_activo`

## `mfg_defecto`

Capa: modulo · módulo: calidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `activo` | boolean | no | `true` |

Restricciones:

- `mfg_defecto_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9-]{1,10}$'::text))`
- `mfg_defecto_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 80)))`
- `mfg_defecto_pkey`: `PRIMARY KEY (empresa_id, codigo)`
- triggers: `auditar_mfg_defecto`, `modulo_activo`

## `mfg_inspeccion`

Capa: modulo · módulo: calidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `op_id` | uuid | no |  |
| `etapa` | text | no |  |
| `fecha` | date | no |  |
| `inspector` | text | no |  |
| `revisadas` | integer | no |  |
| `resultado` | text | no |  |
| `observacion` | text | sí |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `mfg_inspeccion_inspector_check`: `CHECK ((inspector ~ '^[A-Z0-9-]{1,15}$'::text))`
- `mfg_inspeccion_observacion_check`: `CHECK (((length(observacion) >= 2) AND (length(observacion) <= 200)))`
- `mfg_inspeccion_resultado_check`: `CHECK ((resultado = ANY (ARRAY['aprobado'::text, 'observado'::text, 'rechazado'::text])))`
- `mfg_inspeccion_revisadas_check`: `CHECK ((revisadas > 0))`
- `mfg_inspeccion_empresa_id_op_id_etapa_fkey`: `FOREIGN KEY (empresa_id, op_id, etapa) REFERENCES mfg_op_etapa(empresa_id, op_id, etapa)`
- `mfg_inspeccion_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_mfg_inspeccion`, `modulo_activo`

## `mfg_inspeccion_defecto`

Capa: modulo · módulo: calidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `inspeccion_id` | uuid | no |  |
| `defecto` | text | no |  |
| `destino` | text | no |  |
| `cantidad` | integer | no |  |

Restricciones:

- `mfg_inspeccion_defecto_cantidad_check`: `CHECK ((cantidad > 0))`
- `mfg_inspeccion_defecto_destino_check`: `CHECK ((destino = ANY (ARRAY['reproceso'::text, 'segunda'::text, 'merma'::text])))`
- `mfg_inspeccion_defecto_empresa_id_defecto_fkey`: `FOREIGN KEY (empresa_id, defecto) REFERENCES mfg_defecto(empresa_id, codigo)`
- `mfg_inspeccion_defecto_empresa_id_inspeccion_id_fkey`: `FOREIGN KEY (empresa_id, inspeccion_id) REFERENCES mfg_inspeccion(empresa_id, id)`
- `mfg_inspeccion_defecto_pkey`: `PRIMARY KEY (empresa_id, inspeccion_id, defecto, destino)`
- triggers: `auditar_mfg_inspeccion_defecto`, `modulo_activo`

## `cbc_aplicacion`

Capa: modulo · módulo: cobranza_cuotas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `cobro_id` | uuid | no |  |
| `cargo_id` | uuid | no |  |
| `importe` | numeric(12,2) | no |  |

Restricciones:

- `cbc_aplicacion_importe_check`: `CHECK ((importe > (0)::numeric))`
- `cbc_aplicacion_empresa_id_cargo_id_fkey`: `FOREIGN KEY (empresa_id, cargo_id) REFERENCES cbc_cargo(empresa_id, id)`
- `cbc_aplicacion_empresa_id_cobro_id_fkey`: `FOREIGN KEY (empresa_id, cobro_id) REFERENCES cbc_cobro(empresa_id, documento_id)`
- `cbc_aplicacion_pkey`: `PRIMARY KEY (empresa_id, cobro_id, cargo_id)`
- triggers: `auditar_cbc_aplicacion`, `modulo_activo`

## `cbc_asociado`

Capa: modulo · módulo: cobranza_cuotas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `grupo_id` | uuid | sí |  |
| `telefono` | text | sí |  |
| `activo` | boolean | no | `true` |

Restricciones:

- `cbc_asociado_codigo_check`: `CHECK (((length(codigo) >= 1) AND (length(codigo) <= 20)))`
- `cbc_asociado_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 80)))`
- `cbc_asociado_telefono_check`: `CHECK ((telefono ~ '^[1-9][0-9]{7,14}$'::text))`
- `cbc_asociado_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `cbc_asociado_empresa_id_grupo_id_fkey`: `FOREIGN KEY (empresa_id, grupo_id) REFERENCES cbc_grupo(empresa_id, id)`
- `cbc_asociado_pkey`: `PRIMARY KEY (empresa_id, id)`
- `cbc_asociado_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- triggers: `auditar_cbc_asociado`, `modulo_activo`

## `cbc_cargo`

Capa: modulo · módulo: cobranza_cuotas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `asociado_id` | uuid | no |  |
| `cuota_id` | uuid | no |  |
| `fecha` | date | no |  |
| `importe` | numeric(12,2) | no |  |
| `pagado` | numeric(12,2) | no | `0` |

Restricciones:

- `cbc_cargo_check`: `CHECK ((pagado <= importe))`
- `cbc_cargo_importe_check`: `CHECK ((importe > (0)::numeric))`
- `cbc_cargo_pagado_check`: `CHECK ((pagado >= (0)::numeric))`
- `cbc_cargo_empresa_id_asociado_id_fkey`: `FOREIGN KEY (empresa_id, asociado_id) REFERENCES cbc_asociado(empresa_id, id)`
- `cbc_cargo_empresa_id_cuota_id_fkey`: `FOREIGN KEY (empresa_id, cuota_id) REFERENCES cbc_cuota(empresa_id, id)`
- `cbc_cargo_pkey`: `PRIMARY KEY (empresa_id, id)`
- `cbc_cargo_empresa_id_asociado_id_cuota_id_fecha_key`: `UNIQUE (empresa_id, asociado_id, cuota_id, fecha)`
- índice `cbc_cargo_pendiente`: `CREATE INDEX cbc_cargo_pendiente ON public.cbc_cargo USING btree (empresa_id, asociado_id, fecha) WHERE (pagado < importe)`
- triggers: `auditar_cbc_cargo`, `modulo_activo`

## `cbc_cobro`

Capa: modulo · módulo: cobranza_cuotas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `asociado_id` | uuid | no |  |
| `fecha` | date | no |  |
| `medio` | text | no |  |
| `importe` | numeric(12,2) | no |  |
| `anulado` | boolean | no | `false` |
| `motivo_anulacion` | text | sí |  |
| `creado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `cbc_cobro_check`: `CHECK ((anulado = (motivo_anulacion IS NOT NULL)))`
- `cbc_cobro_importe_check`: `CHECK ((importe > (0)::numeric))`
- `cbc_cobro_medio_check`: `CHECK ((medio = ANY (ARRAY['efectivo'::text, 'yape'::text, 'plin'::text])))`
- `cbc_cobro_motivo_anulacion_check`: `CHECK (((length(motivo_anulacion) >= 5) AND (length(motivo_anulacion) <= 200)))`
- `cbc_cobro_empresa_id_asociado_id_fkey`: `FOREIGN KEY (empresa_id, asociado_id) REFERENCES cbc_asociado(empresa_id, id)`
- `cbc_cobro_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `cbc_cobro_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- índice `cbc_cobro_fecha`: `CREATE INDEX cbc_cobro_fecha ON public.cbc_cobro USING btree (empresa_id, fecha)`
- triggers: `auditar_cbc_cobro`, `modulo_activo`

## `cbc_config`

Capa: modulo · módulo: cobranza_cuotas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `nombre` | text | no |  |
| `asociado` | text | no |  |
| `grupo` | text | no |  |

Restricciones:

- `cbc_config_asociado_check`: `CHECK ((asociado = ANY (ARRAY['puesto'::text, 'chofer'::text, 'socio'::text])))`
- `cbc_config_grupo_check`: `CHECK ((grupo = ANY (ARRAY['pabellon'::text, 'paradero'::text, 'sector'::text])))`
- `cbc_config_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 80)))`
- `cbc_config_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `cbc_config_pkey`: `PRIMARY KEY (empresa_id)`
- triggers: `auditar_cbc_config`, `modulo_activo`

## `cbc_cuota`

Capa: modulo · módulo: cobranza_cuotas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `nombre` | text | no |  |
| `importe` | numeric(12,2) | no |  |
| `periodicidad` | text | no |  |
| `dias` | smallint[] | sí |  |
| `activo` | boolean | no | `true` |

Restricciones:

- `cbc_cuota_check`: `CHECK (((periodicidad = 'diaria'::text) = (dias IS NOT NULL)))`
- `cbc_cuota_dias_check`: `CHECK (((dias <@ ARRAY[(1)::smallint, (2)::smallint, (3)::smallint, (4)::smallint, (5)::smallint, (6)::smallint, (7)::smallint]) AND ((cardinality(dias) >= 1) AND (cardinality(dias) <= 7))))`
- `cbc_cuota_importe_check`: `CHECK ((importe > (0)::numeric))`
- `cbc_cuota_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 60)))`
- `cbc_cuota_periodicidad_check`: `CHECK ((periodicidad = ANY (ARRAY['mensual'::text, 'diaria'::text])))`
- `cbc_cuota_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `cbc_cuota_pkey`: `PRIMARY KEY (empresa_id, id)`
- `cbc_cuota_empresa_id_nombre_key`: `UNIQUE (empresa_id, nombre)`
- triggers: `auditar_cbc_cuota`, `modulo_activo`

## `cbc_grupo`

Capa: modulo · módulo: cobranza_cuotas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `nombre` | text | no |  |
| `activo` | boolean | no | `true` |

Restricciones:

- `cbc_grupo_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 60)))`
- `cbc_grupo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `cbc_grupo_pkey`: `PRIMARY KEY (empresa_id, id)`
- `cbc_grupo_empresa_id_nombre_key`: `UNIQUE (empresa_id, nombre)`
- triggers: `auditar_cbc_grupo`, `modulo_activo`

## `cbc_revision`

Capa: modulo · módulo: cobranza_cuotas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `asociado_id` | uuid | no |  |
| `fecha` | date | no |  |
| `chofer` | boolean | sí |  |
| `auto` | boolean | sí |  |
| `observacion` | text | sí |  |

Restricciones:

- `cbc_revision_check`: `CHECK (((chofer IS NOT NULL) OR (auto IS NOT NULL)))`
- `cbc_revision_observacion_check`: `CHECK (((length(observacion) >= 3) AND (length(observacion) <= 200)))`
- `cbc_revision_empresa_id_asociado_id_fkey`: `FOREIGN KEY (empresa_id, asociado_id) REFERENCES cbc_asociado(empresa_id, id)`
- `cbc_revision_pkey`: `PRIMARY KEY (empresa_id, asociado_id, fecha)`
- índice `cbc_revision_fecha`: `CREATE INDEX cbc_revision_fecha ON public.cbc_revision USING btree (empresa_id, fecha)`
- triggers: `auditar_cbc_revision`, `modulo_activo`

## `com_caja`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `embarque_id` | uuid | no |  |
| `desde` | integer | no |  |
| `hasta` | integer | no |  |
| `estilo` | text | no |  |
| `color` | text | no |  |
| `talla` | text | no |  |
| `prendas_caja` | integer | no |  |
| `peso_neto` | numeric(9,3) | no |  |
| `peso_bruto` | numeric(9,3) | no |  |
| `largo` | numeric(6,1) | no |  |
| `ancho` | numeric(6,1) | no |  |
| `alto` | numeric(6,1) | no |  |

Restricciones:

- `com_caja_alto_check`: `CHECK ((alto > (0)::numeric))`
- `com_caja_ancho_check`: `CHECK ((ancho > (0)::numeric))`
- `com_caja_check`: `CHECK (((hasta >= desde) AND (hasta <= 99999)))`
- `com_caja_check1`: `CHECK ((peso_bruto >= peso_neto))`
- `com_caja_desde_check`: `CHECK ((desde >= 1))`
- `com_caja_largo_check`: `CHECK ((largo > (0)::numeric))`
- `com_caja_peso_bruto_check`: `CHECK ((peso_bruto > (0)::numeric))`
- `com_caja_peso_neto_check`: `CHECK ((peso_neto > (0)::numeric))`
- `com_caja_prendas_caja_check`: `CHECK (((prendas_caja >= 1) AND (prendas_caja <= 10000)))`
- `com_caja_empresa_id_embarque_id_fkey`: `FOREIGN KEY (empresa_id, embarque_id) REFERENCES com_embarque(empresa_id, documento_id) ON DELETE CASCADE`
- `com_caja_pkey`: `PRIMARY KEY (empresa_id, embarque_id, desde)`
- triggers: `auditar_com_caja`, `modulo_activo`

## `com_caja_lista`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `pedido_id` | uuid | no |  |
| `estilo` | text | no |  |
| `orden` | text | sí |  |
| `desde` | integer | no |  |
| `hasta` | integer | no |  |
| `color` | text | no |  |
| `talla` | text | no |  |
| `prendas_caja` | integer | no |  |
| `peso_neto` | numeric(9,3) | no |  |
| `peso_bruto` | numeric(9,3) | no |  |
| `largo` | numeric(6,1) | no |  |
| `ancho` | numeric(6,1) | no |  |
| `alto` | numeric(6,1) | no |  |

Restricciones:

- `com_caja_lista_alto_check`: `CHECK ((alto > (0)::numeric))`
- `com_caja_lista_ancho_check`: `CHECK ((ancho > (0)::numeric))`
- `com_caja_lista_check`: `CHECK (((hasta >= desde) AND (hasta <= 99999)))`
- `com_caja_lista_check1`: `CHECK ((peso_bruto >= peso_neto))`
- `com_caja_lista_desde_check`: `CHECK ((desde >= 1))`
- `com_caja_lista_largo_check`: `CHECK ((largo > (0)::numeric))`
- `com_caja_lista_peso_neto_check`: `CHECK ((peso_neto > (0)::numeric))`
- `com_caja_lista_prendas_caja_check`: `CHECK (((prendas_caja >= 1) AND (prendas_caja <= 10000)))`
- `com_caja_lista_empresa_id_pedido_id_fkey`: `FOREIGN KEY (empresa_id, pedido_id) REFERENCES com_pedido(empresa_id, documento_id)`
- `com_caja_lista_pkey`: `PRIMARY KEY (empresa_id, pedido_id, estilo, desde)`
- triggers: `auditar_com_caja_lista`, `modulo_activo`

## `com_dam_rectificacion`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `nota_id` | uuid | no |  |
| `embarque_id` | uuid | no |  |
| `tipo` | text | no |  |
| `comprobante` | text | no |  |
| `factura` | text | no |  |
| `fecha` | date | no |  |
| `motivo` | text | no |  |
| `moneda` | character(3) | no |  |
| `importe` | numeric(18,2) | no |  |
| `limite` | date | no |  |
| `estado` | text | no | `'pendiente'::text` |
| `solicitada` | date | sí |  |
| `expediente` | text | sí |  |
| `rectificada` | date | sí |  |

Restricciones:

- `com_dam_rectificacion_check`: `CHECK ((limite >= fecha))`
- `com_dam_rectificacion_check1`: `CHECK (((estado = 'pendiente'::text) = ((solicitada IS NULL) AND (rectificada IS NULL))))`
- `com_dam_rectificacion_check2`: `CHECK (((estado <> 'solicitada'::text) OR ((solicitada IS NOT NULL) AND (rectificada IS NULL))))`
- `com_dam_rectificacion_check3`: `CHECK (((estado <> 'rectificada'::text) OR (rectificada IS NOT NULL)))`
- `com_dam_rectificacion_check4`: `CHECK (((solicitada IS NULL) OR (solicitada >= fecha)))`
- `com_dam_rectificacion_check5`: `CHECK (((rectificada IS NULL) OR (rectificada >= COALESCE(solicitada, fecha))))`
- `com_dam_rectificacion_comprobante_check`: `CHECK (((length(comprobante) >= 3) AND (length(comprobante) <= 30)))`
- `com_dam_rectificacion_estado_check`: `CHECK ((estado = ANY (ARRAY['pendiente'::text, 'solicitada'::text, 'rectificada'::text])))`
- `com_dam_rectificacion_expediente_check`: `CHECK (((length(expediente) >= 3) AND (length(expediente) <= 40)))`
- `com_dam_rectificacion_factura_check`: `CHECK (((length(factura) >= 3) AND (length(factura) <= 30)))`
- `com_dam_rectificacion_importe_check`: `CHECK ((importe > (0)::numeric))`
- `com_dam_rectificacion_motivo_check`: `CHECK (((length(motivo) >= 1) AND (length(motivo) <= 2)))`
- `com_dam_rectificacion_tipo_check`: `CHECK ((tipo = ANY (ARRAY['07'::text, '08'::text])))`
- `com_dam_rectificacion_empresa_id_embarque_id_fkey`: `FOREIGN KEY (empresa_id, embarque_id) REFERENCES com_embarque(empresa_id, documento_id)`
- `com_dam_rectificacion_empresa_id_nota_id_fkey`: `FOREIGN KEY (empresa_id, nota_id) REFERENCES documento(empresa_id, id)`
- `com_dam_rectificacion_pkey`: `PRIMARY KEY (empresa_id, nota_id)`
- índice `com_dam_rectificacion_embarque`: `CREATE INDEX com_dam_rectificacion_embarque ON public.com_dam_rectificacion USING btree (empresa_id, embarque_id)`
- triggers: `auditar_com_dam_rectificacion`, `modulo_activo`

## `com_drawback`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `solicitud` | text | no |  |
| `fecha` | date | no |  |
| `tasa` | numeric(5,2) | no |  |
| `tipo_cambio` | numeric(8,4) | no |  |
| `estado` | text | no | `'numerada'::text` |
| `resolucion` | text | sí |  |
| `fecha_resolucion` | date | sí |  |
| `aprobado` | numeric(14,2) | sí |  |
| `ajuste_id` | uuid | sí |  |

Restricciones:

- `com_drawback_aprobado_check`: `CHECK ((aprobado >= (0)::numeric))`
- `com_drawback_check`: `CHECK (((estado = 'numerada'::text) = ((fecha_resolucion IS NULL) AND (resolucion IS NULL) AND (aprobado IS NULL))))`
- `com_drawback_check1`: `CHECK (((fecha_resolucion IS NULL) OR (fecha_resolucion >= fecha)))`
- `com_drawback_estado_check`: `CHECK ((estado = ANY (ARRAY['numerada'::text, 'aprobada'::text, 'rechazada'::text])))`
- `com_drawback_resolucion_check`: `CHECK (((length(resolucion) >= 3) AND (length(resolucion) <= 60)))`
- `com_drawback_solicitud_check`: `CHECK ((solicitud ~ '^[0-9A-Z-]{6,30}$'::text))`
- `com_drawback_tipo_cambio_check`: `CHECK ((tipo_cambio > (0)::numeric))`
- `com_drawback_empresa_id_ajuste_id_fkey`: `FOREIGN KEY (empresa_id, ajuste_id) REFERENCES documento(empresa_id, id)`
- `com_drawback_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `com_drawback_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `com_drawback_empresa_id_solicitud_key`: `UNIQUE (empresa_id, solicitud)`
- triggers: `auditar_com_drawback`, `modulo_activo`

## `com_drawback_archivo`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `nombre` | text | no |  |
| `mime` | text | no |  |
| `contenido` | bytea | no |  |
| `sha256` | character(64) | no |  |
| `subido_en` | timestamp with time zone | no | `now()` |

Restricciones:

- `com_drawback_archivo_contenido_check`: `CHECK (((length(contenido) >= 1) AND (length(contenido) <= 10485760)))`
- `com_drawback_archivo_mime_check`: `CHECK ((mime = ANY (ARRAY['application/pdf'::text, 'image/jpeg'::text, 'image/png'::text, 'application/xml'::text, 'message/rfc822'::text, 'application/vnd.ms-outlook'::text])))`
- `com_drawback_archivo_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 120)))`
- `com_drawback_archivo_sha256_check`: `CHECK ((sha256 ~ '^[0-9a-f]{64}$'::text))`
- `com_drawback_archivo_pkey`: `PRIMARY KEY (empresa_id, id)`
- `com_drawback_archivo_empresa_id_sha256_key`: `UNIQUE (empresa_id, sha256)`
- triggers: `modulo_activo`

## `com_drawback_insumo`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `embarque_id` | uuid | no |  |
| `linea` | smallint | no |  |
| `dam` | text | no |  |
| `numeracion` | date | no |  |
| `serie` | smallint | no |  |
| `descripcion` | text | no |  |
| `ad_valorem` | numeric(14,2) | no |  |
| `vale_id` | uuid | no |  |

Restricciones:

- `com_drawback_insumo_ad_valorem_check`: `CHECK ((ad_valorem > (0)::numeric))`
- `com_drawback_insumo_dam_check`: `CHECK ((dam ~ '^[0-9]{3}-[0-9]{4}-10-[0-9]{6}$'::text))`
- `com_drawback_insumo_descripcion_check`: `CHECK (((length(descripcion) >= 3) AND (length(descripcion) <= 120)))`
- `com_drawback_insumo_linea_check`: `CHECK (((linea >= 1) AND (linea <= 50)))`
- `com_drawback_insumo_serie_check`: `CHECK (((serie >= 1) AND (serie <= 9999)))`
- `com_drawback_insumo_empresa_id_documento_id_embarque_id_fkey`: `FOREIGN KEY (empresa_id, documento_id, embarque_id) REFERENCES com_drawback_linea(empresa_id, documento_id, embarque_id)`
- `com_drawback_insumo_empresa_id_vale_id_fkey`: `FOREIGN KEY (empresa_id, vale_id) REFERENCES documento(empresa_id, id)`
- `com_drawback_insumo_pkey`: `PRIMARY KEY (empresa_id, documento_id, embarque_id, linea)`
- `com_drawback_insumo_empresa_id_documento_id_embarque_id_dam_key`: `UNIQUE (empresa_id, documento_id, embarque_id, dam, serie)`
- triggers: `auditar_com_drawback_insumo`, `modulo_activo`

## `com_drawback_linea`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `embarque_id` | uuid | no |  |
| `subpartida` | character(10) | no |  |
| `fob` | numeric(14,2) | no |  |
| `costo_produccion` | numeric(14,2) | no |  |
| `restitucion` | numeric(14,2) | no |  |
| `por_encargo` | boolean | no | `false` |

Restricciones:

- `com_drawback_linea_costo_produccion_check`: `CHECK ((costo_produccion > (0)::numeric))`
- `com_drawback_linea_fob_check`: `CHECK ((fob > (0)::numeric))`
- `com_drawback_linea_restitucion_check`: `CHECK ((restitucion >= (0)::numeric))`
- `com_drawback_linea_subpartida_check`: `CHECK ((subpartida ~ '^[0-9]{10}$'::text))`
- `com_drawback_linea_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES com_drawback(empresa_id, documento_id)`
- `com_drawback_linea_empresa_id_embarque_id_fkey`: `FOREIGN KEY (empresa_id, embarque_id) REFERENCES com_embarque(empresa_id, documento_id)`
- `com_drawback_linea_pkey`: `PRIMARY KEY (empresa_id, documento_id, embarque_id)`
- `com_drawback_linea_empresa_id_embarque_id_key`: `UNIQUE (empresa_id, embarque_id)`
- triggers: `auditar_com_drawback_linea`, `modulo_activo`

## `com_drawback_sustento`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `documento_id` | uuid | no |  |
| `clase` | text | no |  |
| `embarque_id` | uuid | sí |  |
| `referencia` | text | sí |  |
| `archivo_id` | uuid | no |  |

Restricciones:

- `com_drawback_sustento_check`: `CHECK (((clase = 'solicitud'::text) = (embarque_id IS NULL)))`
- `com_drawback_sustento_check1`: `CHECK (((clase = ANY (ARRAY['dam_importacion'::text, 'vale_almacen'::text])) = (referencia IS NOT NULL)))`
- `com_drawback_sustento_clase_check`: `CHECK ((clase = ANY (ARRAY['solicitud'::text, 'dam_exportacion'::text, 'factura_exportacion'::text, 'dam_importacion'::text, 'vale_almacen'::text, 'factura_taller'::text])))`
- `com_drawback_sustento_referencia_check`: `CHECK (((length(referencia) >= 1) AND (length(referencia) <= 40)))`
- `com_drawback_sustento_empresa_id_archivo_id_fkey`: `FOREIGN KEY (empresa_id, archivo_id) REFERENCES com_drawback_archivo(empresa_id, id)`
- `com_drawback_sustento_empresa_id_documento_id_embarque_id_fkey`: `FOREIGN KEY (empresa_id, documento_id, embarque_id) REFERENCES com_drawback_linea(empresa_id, documento_id, embarque_id)`
- `com_drawback_sustento_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES com_drawback(empresa_id, documento_id)`
- `com_drawback_sustento_pkey`: `PRIMARY KEY (empresa_id, id)`
- `com_drawback_sustento_empresa_id_documento_id_archivo_id_key`: `UNIQUE (empresa_id, documento_id, archivo_id)`
- triggers: `auditar_com_drawback_sustento`, `modulo_activo`

## `com_drawback_tasa`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `desde` | date | no |  |
| `tasa` | numeric(5,2) | no |  |
| `norma` | text | no |  |

Restricciones:

- `com_drawback_tasa_norma_check`: `CHECK (((length(norma) >= 3) AND (length(norma) <= 120)))`
- `com_drawback_tasa_tasa_check`: `CHECK (((tasa >= (0)::numeric) AND (tasa <= (100)::numeric)))`
- `com_drawback_tasa_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `com_drawback_tasa_pkey`: `PRIMARY KEY (empresa_id, desde)`
- triggers: `auditar_com_drawback_tasa`, `config_sensible`

## `com_embarque`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `pedido_id` | uuid | no |  |
| `fecha` | date | no |  |
| `puerto` | text | no |  |
| `destino` | text | no |  |
| `nave` | text | sí |  |
| `contenedor` | text | sí |  |
| `flete` | numeric(14,2) | no | `0` |
| `seguro` | numeric(14,2) | no | `0` |
| `dam` | text | sí |  |
| `dam_numeracion` | date | sí |  |
| `dam_embarque` | date | sí |  |
| `estado` | text | no | `'preparado'::text` |
| `motivo_anulacion` | text | sí |  |

Restricciones:

- `com_embarque_check`: `CHECK (((estado = 'embarcado'::text) = ((dam IS NOT NULL) AND (dam_numeracion IS NOT NULL) AND (dam_embarque IS NOT NULL))))`
- `com_embarque_check1`: `CHECK (((dam_embarque IS NULL) OR (dam_embarque >= dam_numeracion)))`
- `com_embarque_check2`: `CHECK (((estado = 'anulado'::text) = (motivo_anulacion IS NOT NULL)))`
- `com_embarque_contenedor_check`: `CHECK ((contenedor ~ '^[A-Z]{4}[0-9]{7}$'::text))`
- `com_embarque_dam_check`: `CHECK ((dam ~ '^[0-9]{3}-[0-9]{4}-40-[0-9]{6}$'::text))`
- `com_embarque_destino_check`: `CHECK (((length(destino) >= 2) AND (length(destino) <= 60)))`
- `com_embarque_estado_check`: `CHECK ((estado = ANY (ARRAY['preparado'::text, 'embarcado'::text, 'anulado'::text])))`
- `com_embarque_flete_check`: `CHECK ((flete >= (0)::numeric))`
- `com_embarque_motivo_anulacion_check`: `CHECK (((length(motivo_anulacion) >= 3) AND (length(motivo_anulacion) <= 300)))`
- `com_embarque_nave_check`: `CHECK (((length(nave) >= 2) AND (length(nave) <= 60)))`
- `com_embarque_puerto_check`: `CHECK (((length(puerto) >= 2) AND (length(puerto) <= 60)))`
- `com_embarque_seguro_check`: `CHECK ((seguro >= (0)::numeric))`
- `com_embarque_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `com_embarque_empresa_id_pedido_id_fkey`: `FOREIGN KEY (empresa_id, pedido_id) REFERENCES com_pedido(empresa_id, documento_id)`
- `com_embarque_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `com_embarque_empresa_id_dam_key`: `UNIQUE (empresa_id, dam)`
- triggers: `auditar_com_embarque`, `modulo_activo`

## `com_pedido`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `cliente_id` | uuid | no |  |
| `po_numero` | text | no |  |
| `po_fecha` | date | no |  |
| `incoterm` | text | no |  |
| `puerto` | text | sí |  |
| `moneda` | text | no |  |
| `embarque` | date | no |  |
| `condiciones` | text | sí |  |
| `estado` | text | no | `'negociacion'::text` |
| `revision` | integer | no | `0` |
| `aceptado` | date | sí |  |
| `motivo_anulacion` | text | sí |  |

Restricciones:

- `com_pedido_check`: `CHECK ((embarque >= po_fecha))`
- `com_pedido_check1`: `CHECK ((((estado = 'negociacion'::text) = (aceptado IS NULL)) OR (estado = 'anulado'::text)))`
- `com_pedido_check2`: `CHECK (((estado = 'anulado'::text) = (motivo_anulacion IS NOT NULL)))`
- `com_pedido_condiciones_check`: `CHECK ((length(condiciones) <= 2000))`
- `com_pedido_estado_check`: `CHECK ((estado = ANY (ARRAY['negociacion'::text, 'aceptado'::text, 'en_produccion'::text, 'embarcado_parcial'::text, 'embarcado'::text, 'cerrado'::text, 'anulado'::text])))`
- `com_pedido_incoterm_check`: `CHECK ((incoterm = ANY (ARRAY['EXW'::text, 'FCA'::text, 'FAS'::text, 'FOB'::text, 'CFR'::text, 'CIF'::text, 'CPT'::text, 'CIP'::text, 'DAP'::text, 'DPU'::text, 'DDP'::text])))`
- `com_pedido_moneda_check`: `CHECK ((moneda = ANY (ARRAY['USD'::text, 'PEN'::text, 'EUR'::text])))`
- `com_pedido_motivo_anulacion_check`: `CHECK (((length(motivo_anulacion) >= 3) AND (length(motivo_anulacion) <= 300)))`
- `com_pedido_po_numero_check`: `CHECK (((length(po_numero) >= 1) AND (length(po_numero) <= 40)))`
- `com_pedido_puerto_check`: `CHECK (((length(puerto) >= 2) AND (length(puerto) <= 60)))`
- `com_pedido_revision_check`: `CHECK ((revision >= 0))`
- `com_pedido_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `com_pedido_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `com_pedido_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `com_pedido_empresa_id_cliente_id_po_numero_key`: `UNIQUE (empresa_id, cliente_id, po_numero)`
- triggers: `auditar_com_pedido`, `modulo_activo`

## `com_pedido_linea`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `pedido_id` | uuid | no |  |
| `linea` | integer | no |  |
| `estilo` | text | no |  |
| `descripcion` | text | no |  |
| `color` | text | no |  |
| `talla` | text | no |  |
| `cantidad` | integer | no |  |
| `precio` | numeric(12,4) | no |  |

Restricciones:

- `com_pedido_linea_cantidad_check`: `CHECK ((cantidad > 0))`
- `com_pedido_linea_color_check`: `CHECK (((length(color) >= 1) AND (length(color) <= 40)))`
- `com_pedido_linea_descripcion_check`: `CHECK (((length(descripcion) >= 2) AND (length(descripcion) <= 120)))`
- `com_pedido_linea_estilo_check`: `CHECK (((length(estilo) >= 1) AND (length(estilo) <= 40)))`
- `com_pedido_linea_linea_check`: `CHECK (((linea >= 1) AND (linea <= 500)))`
- `com_pedido_linea_precio_check`: `CHECK ((precio > (0)::numeric))`
- `com_pedido_linea_talla_check`: `CHECK (((length(talla) >= 1) AND (length(talla) <= 10)))`
- `com_pedido_linea_empresa_id_pedido_id_fkey`: `FOREIGN KEY (empresa_id, pedido_id) REFERENCES com_pedido(empresa_id, documento_id) ON DELETE CASCADE`
- `com_pedido_linea_pkey`: `PRIMARY KEY (empresa_id, pedido_id, linea)`
- `com_pedido_linea_empresa_id_pedido_id_estilo_color_talla_key`: `UNIQUE (empresa_id, pedido_id, estilo, color, talla)`
- triggers: `auditar_com_pedido_linea`, `modulo_activo`

## `com_pedido_produccion`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `pedido_id` | uuid | no |  |
| `estilo` | text | no |  |
| `destino` | text | no |  |
| `tercero_id` | uuid | sí |  |
| `servicio` | text | sí |  |
| `precio` | numeric(12,4) | sí |  |
| `entrega` | date | no |  |
| `solicitado` | date | no |  |
| `prendas` | integer | no |  |
| `orden` | text | sí |  |
| `despachadas` | integer | no | `0` |
| `estado` | text | no | `'solicitada'::text` |

Restricciones:

- `com_pedido_produccion_check`: `CHECK (((destino = 'tercero'::text) = ((tercero_id IS NOT NULL) AND (servicio IS NOT NULL) AND (precio IS NOT NULL))))`
- `com_pedido_produccion_check1`: `CHECK (((destino = 'tercero'::text) OR ((servicio IS NULL) AND (precio IS NULL))))`
- `com_pedido_produccion_despachadas_check`: `CHECK ((despachadas >= 0))`
- `com_pedido_produccion_destino_check`: `CHECK ((destino = ANY (ARRAY['planta'::text, 'tercero'::text])))`
- `com_pedido_produccion_estado_check`: `CHECK ((estado = ANY (ARRAY['solicitada'::text, 'en_proceso'::text, 'despachada'::text])))`
- `com_pedido_produccion_estilo_check`: `CHECK (((length(estilo) >= 1) AND (length(estilo) <= 40)))`
- `com_pedido_produccion_orden_check`: `CHECK (((length(orden) >= 3) AND (length(orden) <= 30)))`
- `com_pedido_produccion_precio_check`: `CHECK ((precio > (0)::numeric))`
- `com_pedido_produccion_prendas_check`: `CHECK ((prendas > 0))`
- `com_pedido_produccion_servicio_check`: `CHECK (((length(servicio) >= 3) AND (length(servicio) <= 80)))`
- `com_pedido_produccion_empresa_id_pedido_id_fkey`: `FOREIGN KEY (empresa_id, pedido_id) REFERENCES com_pedido(empresa_id, documento_id)`
- `com_pedido_produccion_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `com_pedido_produccion_pkey`: `PRIMARY KEY (empresa_id, pedido_id, estilo)`
- triggers: `auditar_com_pedido_produccion`, `modulo_activo`

## `com_pedido_revision`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `pedido_id` | uuid | no |  |
| `revision` | integer | no |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |
| `usuario_id` | uuid | no |  |
| `motivo` | text | no |  |
| `anterior` | jsonb | no |  |

Restricciones:

- `com_pedido_revision_motivo_check`: `CHECK (((length(motivo) >= 3) AND (length(motivo) <= 300)))`
- `com_pedido_revision_revision_check`: `CHECK ((revision >= 1))`
- `com_pedido_revision_empresa_id_pedido_id_fkey`: `FOREIGN KEY (empresa_id, pedido_id) REFERENCES com_pedido(empresa_id, documento_id)`
- `com_pedido_revision_pkey`: `PRIMARY KEY (empresa_id, pedido_id, revision)`
- triggers: `auditar_com_pedido_revision`, `modulo_activo`

## `com_tolerancia_cliente`

Capa: modulo · módulo: comercial · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `cliente_id` | uuid | no |  |
| `porcentaje` | numeric(4,2) | no |  |

Restricciones:

- `com_tolerancia_cliente_porcentaje_check`: `CHECK (((porcentaje > (0)::numeric) AND (porcentaje <= (5)::numeric)))`
- `com_tolerancia_cliente_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `com_tolerancia_cliente_pkey`: `PRIMARY KEY (empresa_id, cliente_id)`
- triggers: `auditar_com_tolerancia_cliente`, `modulo_activo`

## `compra`

Capa: modulo · módulo: compras · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `proveedor_id` | uuid | no |  |
| `tipo_comprobante` | text | no |  |
| `serie` | text | no |  |
| `numero` | text | no |  |
| `fecha_emision` | date | no |  |
| `fecha_vencimiento` | date | sí |  |
| `base_gravada` | numeric(18,2) | no | `0` |
| `base_no_gravada` | numeric(18,2) | no | `0` |
| `igv` | numeric(18,2) | no | `0` |
| `isc` | numeric(18,2) | no | `0` |
| `otros` | numeric(18,2) | no | `0` |
| `total` | numeric(18,2) | no |  |
| `detraccion_codigo` | text | sí |  |
| `detraccion_importe` | numeric(18,2) | sí |  |
| `percepcion_importe` | numeric(18,2) | sí |  |
| `retencion_cuarta` | numeric(18,2) | sí |  |
| `referencia_documento_id` | uuid | sí |  |
| `motivo` | text | sí |  |
| `origen` | text | no | `'registro'::text` |
| `tasa_igv` | numeric(7,4) | no | `0.18` |

Restricciones:

- `compra_base_gravada_check`: `CHECK ((base_gravada >= (0)::numeric))`
- `compra_base_no_gravada_check`: `CHECK ((base_no_gravada >= (0)::numeric))`
- `compra_check`: `CHECK ((fecha_vencimiento >= fecha_emision))`
- `compra_check1`: `CHECK ((total = ((((base_gravada + base_no_gravada) + igv) + isc) + otros)))`
- `compra_check2`: `CHECK (((detraccion_codigo IS NULL) = (detraccion_importe IS NULL)))`
- `compra_check3`: `CHECK (((tipo_comprobante = ANY (ARRAY['07'::text, '08'::text])) = ((referencia_documento_id IS NOT NULL) AND (motivo IS NOT NULL))))`
- `compra_check4`: `CHECK (((tipo_comprobante <> '02'::text) OR ((igv = (0)::numeric) AND (base_gravada = (0)::numeric))))`
- `compra_check5`: `CHECK (((retencion_cuarta IS NULL) OR (tipo_comprobante = '02'::text)))`
- `compra_check6`: `CHECK (((tipo_comprobante <> '03'::text) OR (igv = (0)::numeric) OR (base_gravada > (0)::numeric)))`
- `compra_detraccion_importe_check`: `CHECK ((detraccion_importe > (0)::numeric))`
- `compra_igv_check`: `CHECK ((igv >= (0)::numeric))`
- `compra_isc_check`: `CHECK ((isc >= (0)::numeric))`
- `compra_numero_check`: `CHECK ((numero ~ '^[0-9]{1,10}$'::text))`
- `compra_origen_check`: `CHECK ((origen = ANY (ARRAY['registro'::text, 'operacion'::text, 'sire'::text])))`
- `compra_otros_check`: `CHECK ((otros >= (0)::numeric))`
- `compra_percepcion_importe_check`: `CHECK ((percepcion_importe > (0)::numeric))`
- `compra_retencion_cuarta_check`: `CHECK ((retencion_cuarta > (0)::numeric))`
- `compra_serie_check`: `CHECK ((serie ~ '^[A-Z0-9]{1,4}$'::text))`
- `compra_tasa_igv_check`: `CHECK (((tasa_igv > (0)::numeric) AND (tasa_igv <= 0.18)))`
- `compra_tipo_comprobante_check`: `CHECK ((tipo_comprobante = ANY (ARRAY['01'::text, '02'::text, '03'::text, '07'::text, '08'::text, '50'::text])))`
- `compra_total_check`: `CHECK ((total > (0)::numeric))`
- `compra_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `compra_empresa_id_proveedor_id_fkey`: `FOREIGN KEY (empresa_id, proveedor_id) REFERENCES tercero(empresa_id, id)`
- `compra_empresa_id_referencia_documento_id_fkey`: `FOREIGN KEY (empresa_id, referencia_documento_id) REFERENCES compra(empresa_id, documento_id)`
- `compra_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `compra_empresa_id_proveedor_id_tipo_comprobante_serie_numer_key`: `UNIQUE (empresa_id, proveedor_id, tipo_comprobante, serie, numero)`
- triggers: `auditar_compra`, `compra_coherente`, `compra_origen`, `modulo_activo`

## `compra_linea`

Capa: modulo · módulo: compras · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `linea` | integer | no |  |
| `item_id` | uuid | no |  |
| `descripcion` | text | no |  |
| `cantidad` | numeric(20,6) | no |  |
| `afectacion` | text | no |  |
| `base` | numeric(18,2) | no |  |
| `igv` | numeric(18,2) | no | `0` |
| `centro_costo_id` | uuid | sí |  |
| `ubicacion_id` | uuid | sí |  |
| `objeto_costo_id` | uuid | sí |  |
| `orden_id` | uuid | sí |  |
| `orden_linea` | integer | sí |  |
| `recibido` | numeric(18,2) | sí |  |

Restricciones:

- `compra_linea_afectacion_check`: `CHECK ((afectacion = ANY (ARRAY['10'::text, '20'::text, '30'::text])))`
- `compra_linea_base_check`: `CHECK ((base >= (0)::numeric))`
- `compra_linea_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
- `compra_linea_check`: `CHECK (((afectacion = '10'::text) OR (igv = (0)::numeric)))`
- `compra_linea_check1`: `CHECK (((orden_id IS NULL) = (orden_linea IS NULL)))`
- `compra_linea_check2`: `CHECK (((recibido IS NULL) OR (orden_id IS NOT NULL)))`
- `compra_linea_descripcion_check`: `CHECK (((length(descripcion) >= 1) AND (length(descripcion) <= 250)))`
- `compra_linea_igv_check`: `CHECK ((igv >= (0)::numeric))`
- `compra_linea_linea_check`: `CHECK (((linea >= 1) AND (linea <= 9999)))`
- `compra_linea_recibido_check`: `CHECK ((recibido >= (0)::numeric))`
- `compra_linea_empresa_id_centro_costo_id_fkey`: `FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id)`
- `compra_linea_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES compra(empresa_id, documento_id)`
- `compra_linea_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `compra_linea_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `compra_linea_empresa_id_orden_id_orden_linea_fkey`: `FOREIGN KEY (empresa_id, orden_id, orden_linea) REFERENCES orden_compra_linea(empresa_id, documento_id, linea)`
- `compra_linea_empresa_id_ubicacion_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id)`
- `compra_linea_pkey`: `PRIMARY KEY (empresa_id, documento_id, linea)`
- índice `compra_linea_orden`: `CREATE INDEX compra_linea_orden ON public.compra_linea USING btree (empresa_id, orden_id, orden_linea) WHERE (orden_id IS NOT NULL)`
- triggers: `modulo_activo`

## `orden_compra`

Capa: modulo · módulo: compras · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `proveedor_id` | uuid | no |  |
| `entrega` | date | sí |  |
| `condicion_pago` | text | sí |  |
| `ubicacion_id` | uuid | sí |  |
| `observacion` | text | sí |  |
| `cierre` | date | sí |  |
| `motivo_cierre` | text | sí |  |

Restricciones:

- `orden_compra_check`: `CHECK (((cierre IS NULL) = (motivo_cierre IS NULL)))`
- `orden_compra_condicion_pago_check`: `CHECK (((length(condicion_pago) >= 1) AND (length(condicion_pago) <= 120)))`
- `orden_compra_motivo_cierre_check`: `CHECK (((length(motivo_cierre) >= 1) AND (length(motivo_cierre) <= 250)))`
- `orden_compra_observacion_check`: `CHECK (((length(observacion) >= 1) AND (length(observacion) <= 500)))`
- `orden_compra_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `orden_compra_empresa_id_proveedor_id_fkey`: `FOREIGN KEY (empresa_id, proveedor_id) REFERENCES tercero(empresa_id, id)`
- `orden_compra_empresa_id_ubicacion_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id)`
- `orden_compra_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_orden_compra`, `modulo_activo`

## `orden_compra_linea`

Capa: modulo · módulo: compras · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `linea` | integer | no |  |
| `item_id` | uuid | no |  |
| `descripcion` | text | no |  |
| `cantidad` | numeric(20,6) | no |  |
| `precio` | numeric(20,6) | no |  |
| `afectacion` | text | no |  |
| `centro_costo_id` | uuid | sí |  |
| `objeto_costo_id` | uuid | sí |  |

Restricciones:

- `orden_compra_linea_afectacion_check`: `CHECK ((afectacion = ANY (ARRAY['10'::text, '20'::text, '30'::text])))`
- `orden_compra_linea_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
- `orden_compra_linea_descripcion_check`: `CHECK (((length(descripcion) >= 1) AND (length(descripcion) <= 250)))`
- `orden_compra_linea_linea_check`: `CHECK (((linea >= 1) AND (linea <= 9999)))`
- `orden_compra_linea_precio_check`: `CHECK ((precio >= (0)::numeric))`
- `orden_compra_linea_empresa_id_centro_costo_id_fkey`: `FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id)`
- `orden_compra_linea_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES orden_compra(empresa_id, documento_id)`
- `orden_compra_linea_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `orden_compra_linea_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `orden_compra_linea_pkey`: `PRIMARY KEY (empresa_id, documento_id, linea)`
- triggers: `auditar_orden_compra_linea`, `modulo_activo`

## `recepcion_compra`

Capa: modulo · módulo: compras · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `guia` | text | no |  |
| `ubicacion_id` | uuid | no |  |

Restricciones:

- `recepcion_compra_guia_check`: `CHECK ((guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'::text))`
- `recepcion_compra_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `recepcion_compra_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES orden_compra(empresa_id, documento_id)`
- `recepcion_compra_empresa_id_ubicacion_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id)`
- `recepcion_compra_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `recepcion_compra_empresa_id_orden_id_guia_key`: `UNIQUE (empresa_id, orden_id, guia)`
- triggers: `auditar_recepcion_compra`, `modulo_activo`

## `recepcion_compra_linea`

Capa: modulo · módulo: compras · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `linea` | integer | no |  |
| `orden_id` | uuid | no |  |
| `orden_linea` | integer | no |  |
| `cantidad` | numeric(20,6) | no |  |
| `valor` | numeric(18,2) | no |  |

Restricciones:

- `recepcion_compra_linea_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
- `recepcion_compra_linea_linea_check`: `CHECK (((linea >= 1) AND (linea <= 9999)))`
- `recepcion_compra_linea_valor_check`: `CHECK ((valor >= (0)::numeric))`
- `recepcion_compra_linea_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES recepcion_compra(empresa_id, documento_id)`
- `recepcion_compra_linea_empresa_id_orden_id_orden_linea_fkey`: `FOREIGN KEY (empresa_id, orden_id, orden_linea) REFERENCES orden_compra_linea(empresa_id, documento_id, linea)`
- `recepcion_compra_linea_pkey`: `PRIMARY KEY (empresa_id, documento_id, linea)`
- índice `recepcion_compra_linea_orden`: `CREATE INDEX recepcion_compra_linea_orden ON public.recepcion_compra_linea USING btree (empresa_id, orden_id, orden_linea)`
- triggers: `auditar_recepcion_compra_linea`, `modulo_activo`

## `conf_ajuste`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `operario_id` | uuid | no |  |
| `tipo` | text | no |  |
| `motivo` | text | no |  |
| `fecha` | date | no |  |
| `importe` | numeric(12,2) | no |  |
| `detalle` | text | sí |  |
| `planilla_id` | uuid | sí |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `documento_id` | uuid | sí |  |

Restricciones:

- `conf_ajuste_check`: `CHECK (((tipo = 'adelanto'::text) = (motivo = 'adelanto'::text)))`
- `conf_ajuste_detalle_check`: `CHECK (((length(detalle) >= 1) AND (length(detalle) <= 200)))`
- `conf_ajuste_importe_check`: `CHECK ((importe > (0)::numeric))`
- `conf_ajuste_motivo_check`: `CHECK ((motivo = ANY (ARRAY['adelanto'::text, 'cliente'::text, 'saldo'::text, 'otro'::text, 'planilla'::text])))`
- `conf_ajuste_tipo_check`: `CHECK ((tipo = ANY (ARRAY['adelanto'::text, 'descuento'::text])))`
- `conf_ajuste_documento_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conf_ajuste_empresa_id_operario_id_fkey`: `FOREIGN KEY (empresa_id, operario_id) REFERENCES conf_operario(empresa_id, id)`
- `conf_ajuste_empresa_id_planilla_id_fkey`: `FOREIGN KEY (empresa_id, planilla_id) REFERENCES conf_planilla(empresa_id, documento_id)`
- `conf_ajuste_pkey`: `PRIMARY KEY (id)`
- `conf_ajuste_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_conf_ajuste`, `modulo_activo`

## `conf_asistencia`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `operario_id` | uuid | no |  |
| `fecha` | date | no |  |
| `horas` | numeric(4,2) | no |  |

Restricciones:

- `conf_asistencia_horas_check`: `CHECK (((horas > (0)::numeric) AND (horas <= (24)::numeric)))`
- `conf_asistencia_empresa_id_operario_id_fkey`: `FOREIGN KEY (empresa_id, operario_id) REFERENCES conf_operario(empresa_id, id)`
- `conf_asistencia_pkey`: `PRIMARY KEY (empresa_id, operario_id, fecha)`
- triggers: `auditar_conf_asistencia`, `modulo_activo`

## `conf_auditoria`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `numero` | smallint | no |  |
| `fecha` | date | no |  |
| `auditor` | text | no |  |
| `muestra` | integer | no |  |
| `resultado` | text | no |  |
| `observacion` | text | sí |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `conf_auditoria_auditor_check`: `CHECK (((length(auditor) >= 1) AND (length(auditor) <= 80)))`
- `conf_auditoria_muestra_check`: `CHECK ((muestra > 0))`
- `conf_auditoria_numero_check`: `CHECK ((numero >= 1))`
- `conf_auditoria_observacion_check`: `CHECK (((length(observacion) >= 1) AND (length(observacion) <= 300)))`
- `conf_auditoria_resultado_check`: `CHECK ((resultado = ANY (ARRAY['aprobada'::text, 'observada'::text])))`
- `conf_auditoria_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_auditoria_pkey`: `PRIMARY KEY (id)`
- `conf_auditoria_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `conf_auditoria_empresa_id_orden_id_numero_key`: `UNIQUE (empresa_id, orden_id, numero)`
- triggers: `auditar_conf_auditoria`, `modulo_activo`

## `conf_avance`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `paquete_id` | uuid | no |  |
| `tramo` | smallint | no |  |
| `operario_id` | uuid | sí |  |
| `linea_id` | uuid | sí |  |
| `cantidad` | integer | no |  |
| `fecha` | date | no |  |
| `origen` | text | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `imputacion_id` | uuid | sí |  |
| `planilla_id` | uuid | sí |  |

Restricciones:

- `conf_avance_cantidad_check`: `CHECK ((cantidad > 0))`
- `conf_avance_check`: `CHECK (((operario_id IS NULL) <> (linea_id IS NULL)))`
- `conf_avance_origen_check`: `CHECK ((origen = ANY (ARRAY['cupon'::text, 'parte'::text])))`
- `conf_avance_empresa_id_linea_id_fkey`: `FOREIGN KEY (empresa_id, linea_id) REFERENCES conf_linea(empresa_id, id)`
- `conf_avance_empresa_id_operario_id_fkey`: `FOREIGN KEY (empresa_id, operario_id) REFERENCES conf_operario(empresa_id, id)`
- `conf_avance_empresa_id_orden_id_tramo_fkey`: `FOREIGN KEY (empresa_id, orden_id, tramo) REFERENCES conf_tramo(empresa_id, orden_id, numero)`
- `conf_avance_empresa_id_paquete_id_fkey`: `FOREIGN KEY (empresa_id, paquete_id) REFERENCES conf_paquete(empresa_id, id)`
- `conf_avance_imputacion_fk`: `FOREIGN KEY (empresa_id, imputacion_id) REFERENCES documento(empresa_id, id)`
- `conf_avance_planilla_fk`: `FOREIGN KEY (empresa_id, planilla_id) REFERENCES conf_planilla(empresa_id, documento_id)`
- `conf_avance_pkey`: `PRIMARY KEY (id)`
- `conf_avance_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- índice `conf_avance_fecha`: `CREATE INDEX conf_avance_fecha ON public.conf_avance USING btree (empresa_id, fecha)`
- triggers: `auditar_conf_avance`, `modulo_activo`

## `conf_defecto`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `paquete_id` | uuid | no |  |
| `tramo` | smallint | no |  |
| `operario_id` | uuid | sí |  |
| `linea_id` | uuid | sí |  |
| `cantidad` | integer | no |  |
| `defecto` | text | no |  |
| `accion` | text | no |  |
| `fecha` | date | no |  |
| `observacion` | text | sí |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `planilla_id` | uuid | sí |  |
| `origen` | text | no | `'interno'::text` |
| `importe_cliente` | numeric(12,2) | sí |  |
| `auditoria_id` | uuid | sí |  |

Restricciones:

- `conf_defecto_accion_check`: `CHECK ((accion = ANY (ARRAY['reproceso'::text, 'segunda'::text])))`
- `conf_defecto_cantidad_check`: `CHECK ((cantidad > 0))`
- `conf_defecto_check`: `CHECK (((operario_id IS NULL) <> (linea_id IS NULL)))`
- `conf_defecto_defecto_check`: `CHECK ((defecto = ANY (ARRAY['costura_salida'::text, 'puntada_saltada'::text, 'fruncido'::text, 'medida'::text, 'mancha'::text, 'rotura'::text, 'pieza_cambiada'::text, 'otro'::text])))`
- `conf_defecto_importe_cliente_check`: `CHECK ((importe_cliente > (0)::numeric))`
- `conf_defecto_observacion_check`: `CHECK (((length(observacion) >= 1) AND (length(observacion) <= 200)))`
- `conf_defecto_origen_check`: `CHECK ((origen = ANY (ARRAY['interno'::text, 'cliente'::text])))`
- `conf_defecto_origen_coherente`: `CHECK ((((origen = 'cliente'::text) = (auditoria_id IS NOT NULL)) AND ((importe_cliente IS NULL) OR (origen = 'cliente'::text))))`
- `conf_defecto_auditoria_fk`: `FOREIGN KEY (empresa_id, auditoria_id) REFERENCES conf_auditoria(empresa_id, id)`
- `conf_defecto_empresa_id_linea_id_fkey`: `FOREIGN KEY (empresa_id, linea_id) REFERENCES conf_linea(empresa_id, id)`
- `conf_defecto_empresa_id_operario_id_fkey`: `FOREIGN KEY (empresa_id, operario_id) REFERENCES conf_operario(empresa_id, id)`
- `conf_defecto_empresa_id_orden_id_tramo_fkey`: `FOREIGN KEY (empresa_id, orden_id, tramo) REFERENCES conf_tramo(empresa_id, orden_id, numero)`
- `conf_defecto_empresa_id_paquete_id_fkey`: `FOREIGN KEY (empresa_id, paquete_id) REFERENCES conf_paquete(empresa_id, id)`
- `conf_defecto_planilla_fk`: `FOREIGN KEY (empresa_id, planilla_id) REFERENCES conf_planilla(empresa_id, documento_id)`
- `conf_defecto_pkey`: `PRIMARY KEY (id)`
- índice `conf_defecto_fecha`: `CREATE INDEX conf_defecto_fecha ON public.conf_defecto USING btree (empresa_id, fecha)`
- triggers: `auditar_conf_defecto`, `modulo_activo`

## `conf_devolucion`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `guia` | text | no |  |
| `fecha` | date | no |  |
| `observacion` | text | sí |  |

Restricciones:

- `conf_devolucion_guia_check`: `CHECK ((guia ~ '^[A-Z0-9]{4}-[0-9]{1,8}$'::text))`
- `conf_devolucion_observacion_check`: `CHECK (((length(observacion) >= 1) AND (length(observacion) <= 300)))`
- `conf_devolucion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conf_devolucion_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_devolucion_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `conf_devolucion_empresa_id_orden_id_guia_key`: `UNIQUE (empresa_id, orden_id, guia)`
- triggers: `auditar_conf_devolucion`, `modulo_activo`

## `conf_devolucion_avio`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `devolucion_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `cantidad` | numeric(14,4) | no |  |

Restricciones:

- `conf_devolucion_avio_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
- `conf_devolucion_avio_empresa_id_devolucion_id_fkey`: `FOREIGN KEY (empresa_id, devolucion_id) REFERENCES conf_devolucion(empresa_id, documento_id)`
- `conf_devolucion_avio_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `conf_devolucion_avio_pkey`: `PRIMARY KEY (empresa_id, devolucion_id, item_id)`
- triggers: `modulo_activo`

## `conf_especificacion`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `oc_numero` | text | sí |  |
| `oc_fecha` | date | sí |  |
| `costura` | text | sí |  |
| `empaque` | text | sí |  |

Restricciones:

- `conf_especificacion_costura_check`: `CHECK ((length(costura) <= 2000))`
- `conf_especificacion_empaque_check`: `CHECK ((length(empaque) <= 2000))`
- `conf_especificacion_oc_numero_check`: `CHECK (((length(oc_numero) >= 1) AND (length(oc_numero) <= 40)))`
- `conf_especificacion_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_especificacion_pkey`: `PRIMARY KEY (empresa_id, orden_id)`
- triggers: `auditar_conf_especificacion`, `modulo_activo`

## `conf_especificacion_medida`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `posicion` | integer | no |  |
| `punto` | text | no |  |
| `talla` | text | no |  |
| `medida` | numeric(8,2) | no |  |
| `tolerancia` | numeric(6,2) | no |  |

Restricciones:

- `conf_especificacion_medida_medida_check`: `CHECK ((medida > (0)::numeric))`
- `conf_especificacion_medida_posicion_check`: `CHECK (((posicion >= 1) AND (posicion <= 60)))`
- `conf_especificacion_medida_punto_check`: `CHECK (((length(punto) >= 1) AND (length(punto) <= 60)))`
- `conf_especificacion_medida_tolerancia_check`: `CHECK ((tolerancia >= (0)::numeric))`
- `conf_especificacion_medida_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_especificacion(empresa_id, orden_id) ON DELETE CASCADE`
- `conf_especificacion_medida_pkey`: `PRIMARY KEY (empresa_id, orden_id, posicion, talla)`
- triggers: `auditar_conf_especificacion_medida`, `modulo_activo`

## `conf_linea`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `ficha` | smallint | no |  |
| `sistema` | text | no | `'linea'::text` |

Restricciones:

- `conf_linea_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9_-]{1,20}$'::text))`
- `conf_linea_ficha_check`: `CHECK (((ficha >= 9001) AND (ficha <= 9999)))`
- `conf_linea_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 80)))`
- `conf_linea_sistema_check`: `CHECK ((sistema = ANY (ARRAY['linea'::text, 'prenda_completa'::text, 'modular'::text])))`
- `conf_linea_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `conf_linea_pkey`: `PRIMARY KEY (id)`
- `conf_linea_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `conf_linea_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `conf_linea_ficha_uq`: `UNIQUE (empresa_id, ficha)`
- triggers: `config_sensible`, `modulo_activo`

## `conf_modelo`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `cliente_id` | uuid | sí |  |
| `tallas` | text[] | no |  |
| `activo` | boolean | no | `true` |

Restricciones:

- `conf_modelo_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9_-]{1,30}$'::text))`
- `conf_modelo_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 150)))`
- `conf_modelo_tallas_check`: `CHECK (((cardinality(tallas) >= 1) AND (cardinality(tallas) <= 20)))`
- `conf_modelo_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `conf_modelo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `conf_modelo_pkey`: `PRIMARY KEY (id)`
- `conf_modelo_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `conf_modelo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `config_sensible`, `modulo_activo`

## `conf_modelo_avio`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `modelo_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `consumo` | numeric(12,4) | no |  |
| `merma` | numeric(5,2) | no | `0` |

Restricciones:

- `conf_modelo_avio_consumo_check`: `CHECK ((consumo > (0)::numeric))`
- `conf_modelo_avio_merma_check`: `CHECK (((merma >= (0)::numeric) AND (merma < (100)::numeric)))`
- `conf_modelo_avio_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `conf_modelo_avio_empresa_id_modelo_id_fkey`: `FOREIGN KEY (empresa_id, modelo_id) REFERENCES conf_modelo(empresa_id, id)`
- `conf_modelo_avio_pkey`: `PRIMARY KEY (empresa_id, modelo_id, item_id)`
- triggers: `auditar_conf_modelo_avio`, `config_sensible`, `modulo_activo`

## `conf_modelo_operacion`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `modelo_id` | uuid | no |  |
| `secuencia` | smallint | no |  |
| `operacion_id` | uuid | no |  |
| `minutos` | numeric(8,3) | no |  |
| `tarifa` | numeric(10,4) | no |  |

Restricciones:

- `conf_modelo_operacion_minutos_check`: `CHECK ((minutos > (0)::numeric))`
- `conf_modelo_operacion_secuencia_check`: `CHECK (((secuencia >= 1) AND (secuencia <= 200)))`
- `conf_modelo_operacion_tarifa_check`: `CHECK ((tarifa >= (0)::numeric))`
- `conf_modelo_operacion_empresa_id_modelo_id_fkey`: `FOREIGN KEY (empresa_id, modelo_id) REFERENCES conf_modelo(empresa_id, id) ON DELETE CASCADE`
- `conf_modelo_operacion_empresa_id_operacion_id_fkey`: `FOREIGN KEY (empresa_id, operacion_id) REFERENCES conf_operacion(empresa_id, id)`
- `conf_modelo_operacion_pkey`: `PRIMARY KEY (empresa_id, modelo_id, secuencia)`
- `conf_modelo_operacion_empresa_id_modelo_id_operacion_id_key`: `UNIQUE (empresa_id, modelo_id, operacion_id)`
- triggers: `auditar_conf_modelo_operacion`, `config_sensible`, `modulo_activo`

## `conf_operacion`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `maquina` | text | no |  |
| `minutos` | numeric(8,3) | no |  |
| `tarifa` | numeric(10,4) | no |  |
| `activa` | boolean | no | `true` |

Restricciones:

- `conf_operacion_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9_-]{1,20}$'::text))`
- `conf_operacion_maquina_check`: `CHECK ((maquina = ANY (ARRAY['recta'::text, 'remalladora'::text, 'recubridora'::text, 'atracadora'::text, 'ojaladora'::text, 'botonera'::text, 'collaretera'::text, 'manual'::text, 'plancha'::text, 'otra'::text])))`
- `conf_operacion_minutos_check`: `CHECK ((minutos > (0)::numeric))`
- `conf_operacion_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 120)))`
- `conf_operacion_tarifa_check`: `CHECK ((tarifa >= (0)::numeric))`
- `conf_operacion_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `conf_operacion_pkey`: `PRIMARY KEY (id)`
- `conf_operacion_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `conf_operacion_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_conf_operacion`, `config_sensible`, `modulo_activo`

## `conf_operario`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `dni` | text | sí |  |
| `pago` | text | no |  |
| `jornal` | numeric(10,2) | sí |  |
| `linea_id` | uuid | sí |  |
| `activo` | boolean | no | `true` |
| `ficha` | smallint | no |  |
| `modalidad` | text | no | `'planilla'::text` |
| `ruc` | text | sí |  |
| `tercero_id` | uuid | sí |  |

Restricciones:

- `conf_operario_check`: `CHECK (((pago = 'jornal'::text) = (jornal IS NOT NULL)))`
- `conf_operario_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9_-]{1,20}$'::text))`
- `conf_operario_dni_check`: `CHECK ((dni ~ '^[0-9]{8}$'::text))`
- `conf_operario_ficha_check`: `CHECK (((ficha >= 1) AND (ficha <= 8999)))`
- `conf_operario_jornal_check`: `CHECK ((jornal > (0)::numeric))`
- `conf_operario_modalidad_check`: `CHECK ((modalidad = ANY (ARRAY['planilla'::text, 'domicilio'::text, 'honorarios'::text, 'recibo_simple'::text])))`
- `conf_operario_modalidad_coherente`: `CHECK ((((pago = 'destajo'::text) OR (modalidad = 'planilla'::text)) AND ((modalidad <> 'honorarios'::text) OR (ruc IS NOT NULL))))`
- `conf_operario_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 150)))`
- `conf_operario_pago_check`: `CHECK ((pago = ANY (ARRAY['destajo'::text, 'jornal'::text])))`
- `conf_operario_ruc_check`: `CHECK ((ruc ~ '^10[0-9]{9}$'::text))`
- `conf_operario_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `conf_operario_empresa_id_linea_id_fkey`: `FOREIGN KEY (empresa_id, linea_id) REFERENCES conf_linea(empresa_id, id)`
- `conf_operario_tercero_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `conf_operario_pkey`: `PRIMARY KEY (id)`
- `conf_operario_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `conf_operario_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `conf_operario_ficha_uq`: `UNIQUE (empresa_id, ficha)`
- índice `conf_operario_dni_uq`: `CREATE UNIQUE INDEX conf_operario_dni_uq ON public.conf_operario USING btree (empresa_id, dni) WHERE (dni IS NOT NULL)`
- triggers: `auditar_conf_operario`, `config_sensible`, `modulo_activo`

## `conf_orden`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `cliente_id` | uuid | no |  |
| `modelo_id` | uuid | no |  |
| `referencia` | text | sí |  |
| `precio` | numeric(12,4) | no |  |
| `fecha_recepcion` | date | no |  |
| `fecha_entrega` | date | no |  |
| `estado` | text | no | `'registrada'::text` |
| `objeto_costo_id` | uuid | no |  |
| `minutos_prenda` | numeric(10,3) | no |  |
| `destajo_prenda` | numeric(12,4) | no |  |
| `costo_minuto` | numeric(10,4) | no |  |
| `eficiencia` | numeric(5,2) | no |  |
| `costo_prenda` | numeric(12,4) | no |  |
| `sistema` | text | no | `'linea'::text` |

Restricciones:

- `conf_orden_check`: `CHECK ((fecha_entrega >= fecha_recepcion))`
- `conf_orden_costo_minuto_check`: `CHECK ((costo_minuto > (0)::numeric))`
- `conf_orden_destajo_prenda_check`: `CHECK ((destajo_prenda >= (0)::numeric))`
- `conf_orden_estado_check`: `CHECK ((estado = ANY (ARRAY['registrada'::text, 'recibida'::text, 'en_proceso'::text, 'en_auditoria'::text, 'observada'::text, 'aprobada'::text, 'despachada'::text, 'facturada'::text, 'cerrada'::text, 'anulada'::text])))`
- `conf_orden_minutos_prenda_check`: `CHECK ((minutos_prenda > (0)::numeric))`
- `conf_orden_precio_check`: `CHECK ((precio > (0)::numeric))`
- `conf_orden_referencia_check`: `CHECK (((length(referencia) >= 1) AND (length(referencia) <= 60)))`
- `conf_orden_sistema_check`: `CHECK ((sistema = ANY (ARRAY['linea'::text, 'prenda_completa'::text, 'modular'::text])))`
- `conf_orden_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `conf_orden_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conf_orden_empresa_id_modelo_id_fkey`: `FOREIGN KEY (empresa_id, modelo_id) REFERENCES conf_modelo(empresa_id, id)`
- `conf_orden_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `conf_orden_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_conf_orden`, `modulo_activo`

## `conf_orden_archivo`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `orden_id` | uuid | no |  |
| `nombre` | text | no |  |
| `mime` | text | no |  |
| `contenido` | bytea | no |  |
| `sha256` | character(64) | no |  |
| `subido_en` | timestamp with time zone | no | `now()` |

Restricciones:

- `conf_orden_archivo_contenido_check`: `CHECK (((length(contenido) >= 1) AND (length(contenido) <= 5242880)))`
- `conf_orden_archivo_mime_check`: `CHECK ((mime = ANY (ARRAY['application/pdf'::text, 'image/jpeg'::text, 'image/png'::text])))`
- `conf_orden_archivo_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 120)))`
- `conf_orden_archivo_sha256_check`: `CHECK ((sha256 ~ '^[0-9a-f]{64}$'::text))`
- `conf_orden_archivo_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_orden_archivo_pkey`: `PRIMARY KEY (empresa_id, id)`
- `conf_orden_archivo_empresa_id_orden_id_sha256_key`: `UNIQUE (empresa_id, orden_id, sha256)`
- triggers: `modulo_activo`

## `conf_orden_cierre`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `fecha` | date | no |  |
| `prendas_pedidas` | integer | no |  |
| `prendas_utiles` | integer | no |  |
| `prendas_despachadas` | integer | no |  |
| `prendas_facturadas` | integer | no |  |
| `precio` | numeric(12,4) | no |  |
| `ingreso` | numeric(14,2) | no |  |
| `costo_presupuesto` | numeric(14,2) | no |  |
| `material` | numeric(14,2) | no |  |
| `mano_obra` | numeric(14,2) | no |  |
| `servicio` | numeric(14,2) | no |  |
| `cif_variable` | numeric(14,2) | no |  |
| `cif_fijo` | numeric(14,2) | no |  |
| `observacion` | text | sí |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `conf_orden_cierre_cif_fijo_check`: `CHECK ((cif_fijo >= (0)::numeric))`
- `conf_orden_cierre_cif_variable_check`: `CHECK ((cif_variable >= (0)::numeric))`
- `conf_orden_cierre_costo_presupuesto_check`: `CHECK ((costo_presupuesto >= (0)::numeric))`
- `conf_orden_cierre_ingreso_check`: `CHECK ((ingreso >= (0)::numeric))`
- `conf_orden_cierre_mano_obra_check`: `CHECK ((mano_obra >= (0)::numeric))`
- `conf_orden_cierre_material_check`: `CHECK ((material >= (0)::numeric))`
- `conf_orden_cierre_observacion_check`: `CHECK (((length(observacion) >= 1) AND (length(observacion) <= 300)))`
- `conf_orden_cierre_precio_check`: `CHECK ((precio > (0)::numeric))`
- `conf_orden_cierre_prendas_despachadas_check`: `CHECK ((prendas_despachadas >= 0))`
- `conf_orden_cierre_prendas_facturadas_check`: `CHECK ((prendas_facturadas >= 0))`
- `conf_orden_cierre_prendas_pedidas_check`: `CHECK ((prendas_pedidas > 0))`
- `conf_orden_cierre_prendas_utiles_check`: `CHECK ((prendas_utiles >= 0))`
- `conf_orden_cierre_servicio_check`: `CHECK ((servicio >= (0)::numeric))`
- `conf_orden_cierre_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conf_orden_cierre_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_orden_cierre_pkey`: `PRIMARY KEY (empresa_id, orden_id)`
- `conf_orden_cierre_empresa_id_documento_id_key`: `UNIQUE (empresa_id, documento_id)`
- triggers: `auditar_conf_orden_cierre`, `modulo_activo`

## `conf_orden_factura`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `prendas` | integer | no |  |

Restricciones:

- `conf_orden_factura_prendas_check`: `CHECK ((prendas > 0))`
- `conf_orden_factura_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conf_orden_factura_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_orden_factura_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_conf_orden_factura`, `modulo_activo`

## `conf_orden_linea`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `color` | text | no |  |
| `talla` | text | no |  |
| `cantidad` | integer | no |  |

Restricciones:

- `conf_orden_linea_cantidad_check`: `CHECK ((cantidad > 0))`
- `conf_orden_linea_color_check`: `CHECK (((length(color) >= 1) AND (length(color) <= 40)))`
- `conf_orden_linea_talla_check`: `CHECK (((length(talla) >= 1) AND (length(talla) <= 8)))`
- `conf_orden_linea_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_orden_linea_pkey`: `PRIMARY KEY (empresa_id, documento_id, color, talla)`
- triggers: `modulo_activo`

## `conf_orden_operacion`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `secuencia` | smallint | no |  |
| `operacion_id` | uuid | no |  |
| `minutos` | numeric(8,3) | no |  |
| `tarifa` | numeric(10,4) | no |  |

Restricciones:

- `conf_orden_operacion_minutos_check`: `CHECK ((minutos > (0)::numeric))`
- `conf_orden_operacion_secuencia_check`: `CHECK (((secuencia >= 1) AND (secuencia <= 200)))`
- `conf_orden_operacion_tarifa_check`: `CHECK ((tarifa >= (0)::numeric))`
- `conf_orden_operacion_empresa_id_operacion_id_fkey`: `FOREIGN KEY (empresa_id, operacion_id) REFERENCES conf_operacion(empresa_id, id)`
- `conf_orden_operacion_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_orden_operacion_pkey`: `PRIMARY KEY (empresa_id, orden_id, secuencia)`
- triggers: `modulo_activo`

## `conf_paquete`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `recepcion_id` | uuid | no |  |
| `numero` | integer | no |  |
| `color` | text | no |  |
| `talla` | text | no |  |
| `cantidad_guia` | integer | no |  |
| `recibidas` | integer | no |  |
| `falladas` | integer | no | `0` |
| `faltantes` | integer | no | `0` |
| `repuestas` | integer | no | `0` |

Restricciones:

- `conf_paquete_cantidad_guia_check`: `CHECK ((cantidad_guia > 0))`
- `conf_paquete_check`: `CHECK ((((falladas + faltantes) <= recibidas) AND (repuestas <= (falladas + faltantes))))`
- `conf_paquete_falladas_check`: `CHECK ((falladas >= 0))`
- `conf_paquete_faltantes_check`: `CHECK ((faltantes >= 0))`
- `conf_paquete_numero_check`: `CHECK ((numero > 0))`
- `conf_paquete_numero_max`: `CHECK ((numero <= 999))`
- `conf_paquete_recibidas_check`: `CHECK ((recibidas >= 0))`
- `conf_paquete_repuestas_check`: `CHECK ((repuestas >= 0))`
- `conf_paquete_empresa_id_orden_id_color_talla_fkey`: `FOREIGN KEY (empresa_id, orden_id, color, talla) REFERENCES conf_orden_linea(empresa_id, documento_id, color, talla)`
- `conf_paquete_empresa_id_recepcion_id_fkey`: `FOREIGN KEY (empresa_id, recepcion_id) REFERENCES conf_recepcion(empresa_id, documento_id)`
- `conf_paquete_pkey`: `PRIMARY KEY (id)`
- `conf_paquete_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `conf_paquete_empresa_id_orden_id_numero_key`: `UNIQUE (empresa_id, orden_id, numero)`
- triggers: `auditar_conf_paquete`, `modulo_activo`

## `conf_parametro`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `costo_minuto` | numeric(10,4) | no |  |
| `eficiencia` | numeric(5,2) | no |  |
| `margen` | numeric(5,2) | no |  |
| `actualizado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `cargas` | numeric(5,2) | no | `0` |
| `centro_costo` | text | sí |  |

Restricciones:

- `conf_parametro_cargas_check`: `CHECK (((cargas >= (0)::numeric) AND (cargas <= (100)::numeric)))`
- `conf_parametro_centro_costo_check`: `CHECK ((centro_costo ~ '^[A-Z0-9_.-]{1,20}$'::text))`
- `conf_parametro_costo_minuto_check`: `CHECK ((costo_minuto > (0)::numeric))`
- `conf_parametro_eficiencia_check`: `CHECK (((eficiencia > (0)::numeric) AND (eficiencia <= (100)::numeric)))`
- `conf_parametro_margen_check`: `CHECK (((margen >= (0)::numeric) AND (margen < (100)::numeric)))`
- `conf_parametro_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `conf_parametro_pkey`: `PRIMARY KEY (empresa_id)`
- triggers: `auditar_conf_parametro`, `config_sensible`, `modulo_activo`

## `conf_planilla`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `desde` | date | no |  |
| `hasta` | date | no |  |
| `total` | numeric(14,2) | no |  |

Restricciones:

- `conf_planilla_check`: `CHECK ((hasta >= desde))`
- `conf_planilla_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conf_planilla_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_conf_planilla`, `modulo_activo`

## `conf_planilla_linea`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `planilla_id` | uuid | no |  |
| `operario_id` | uuid | no |  |
| `horas` | numeric(8,2) | no |  |
| `cupones` | integer | no |  |
| `prendas` | integer | no |  |
| `minutos` | numeric(14,3) | no |  |
| `destajo` | numeric(14,2) | no |  |
| `parte_modulo` | numeric(14,2) | no |  |
| `descuento_defectos` | numeric(14,2) | no |  |
| `descuentos` | numeric(14,2) | no |  |
| `adelantos` | numeric(14,2) | no |  |
| `neto` | numeric(14,2) | no |  |
| `eficiencia` | numeric(6,1) | sí |  |
| `modalidad` | text | no | `'planilla'::text` |
| `recuperos` | numeric(14,2) | no | `0` |
| `servicio` | numeric(14,2) | no | `0` |

Restricciones:

- `conf_planilla_linea_empresa_id_operario_id_fkey`: `FOREIGN KEY (empresa_id, operario_id) REFERENCES conf_operario(empresa_id, id)`
- `conf_planilla_linea_empresa_id_planilla_id_fkey`: `FOREIGN KEY (empresa_id, planilla_id) REFERENCES conf_planilla(empresa_id, documento_id)`
- `conf_planilla_linea_pkey`: `PRIMARY KEY (empresa_id, planilla_id, operario_id)`
- triggers: `auditar_conf_planilla_linea`, `modulo_activo`

## `conf_recepcion`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `guia` | text | no |  |
| `fecha` | date | no |  |
| `observacion` | text | sí |  |

Restricciones:

- `conf_recepcion_guia_check`: `CHECK ((guia ~ '^[A-Z0-9]{4}-[0-9]{1,8}$'::text))`
- `conf_recepcion_observacion_check`: `CHECK (((length(observacion) >= 1) AND (length(observacion) <= 300)))`
- `conf_recepcion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conf_recepcion_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_recepcion_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `conf_recepcion_empresa_id_orden_id_guia_key`: `UNIQUE (empresa_id, orden_id, guia)`
- triggers: `auditar_conf_recepcion`, `modulo_activo`

## `conf_recepcion_avio`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `recepcion_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `cantidad_guia` | numeric(14,4) | no |  |
| `recibida` | numeric(14,4) | no |  |

Restricciones:

- `conf_recepcion_avio_cantidad_guia_check`: `CHECK ((cantidad_guia >= (0)::numeric))`
- `conf_recepcion_avio_recibida_check`: `CHECK ((recibida >= (0)::numeric))`
- `conf_recepcion_avio_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `conf_recepcion_avio_empresa_id_recepcion_id_fkey`: `FOREIGN KEY (empresa_id, recepcion_id) REFERENCES conf_recepcion(empresa_id, documento_id)`
- `conf_recepcion_avio_pkey`: `PRIMARY KEY (empresa_id, recepcion_id, item_id)`
- triggers: `modulo_activo`

## `conf_recibo`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `planilla_id` | uuid | no |  |
| `operario_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `serie` | text | no |  |
| `numero` | integer | no |  |
| `fecha` | date | no |  |
| `importe` | numeric(14,2) | no |  |
| `retencion` | numeric(14,2) | no |  |

Restricciones:

- `conf_recibo_importe_check`: `CHECK ((importe > (0)::numeric))`
- `conf_recibo_numero_check`: `CHECK ((numero > 0))`
- `conf_recibo_retencion_check`: `CHECK ((retencion >= (0)::numeric))`
- `conf_recibo_serie_check`: `CHECK ((serie ~ '^E[0-9]{3}$'::text))`
- `conf_recibo_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conf_recibo_empresa_id_planilla_id_operario_id_fkey`: `FOREIGN KEY (empresa_id, planilla_id, operario_id) REFERENCES conf_planilla_linea(empresa_id, planilla_id, operario_id)`
- `conf_recibo_pkey`: `PRIMARY KEY (empresa_id, planilla_id, operario_id)`
- `conf_recibo_empresa_id_operario_id_serie_numero_key`: `UNIQUE (empresa_id, operario_id, serie, numero)`
- triggers: `auditar_conf_recibo`, `modulo_activo`

## `conf_reposicion`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `fecha` | date | no |  |
| `observacion` | text | sí |  |

Restricciones:

- `conf_reposicion_observacion_check`: `CHECK (((length(observacion) >= 1) AND (length(observacion) <= 300)))`
- `conf_reposicion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conf_reposicion_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_reposicion_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_conf_reposicion`, `modulo_activo`

## `conf_reposicion_entrega`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `reposicion_id` | uuid | no |  |
| `guia` | text | no |  |
| `fecha` | date | no |  |

Restricciones:

- `conf_reposicion_entrega_guia_check`: `CHECK ((guia ~ '^[A-Z0-9]{4}-[0-9]{1,8}$'::text))`
- `conf_reposicion_entrega_empresa_id_reposicion_id_fkey`: `FOREIGN KEY (empresa_id, reposicion_id) REFERENCES conf_reposicion(empresa_id, documento_id)`
- `conf_reposicion_entrega_pkey`: `PRIMARY KEY (id)`
- `conf_reposicion_entrega_empresa_id_reposicion_id_guia_key`: `UNIQUE (empresa_id, reposicion_id, guia)`
- triggers: `auditar_conf_reposicion_entrega`, `modulo_activo`

## `conf_reposicion_linea`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `reposicion_id` | uuid | no |  |
| `linea` | smallint | no |  |
| `paquete_id` | uuid | no |  |
| `pieza` | text | no |  |
| `motivo` | text | no |  |
| `solicitada` | integer | no |  |
| `recibida` | integer | no | `0` |

Restricciones:

- `conf_reposicion_linea_check`: `CHECK (((recibida >= 0) AND (recibida <= solicitada)))`
- `conf_reposicion_linea_linea_check`: `CHECK ((linea >= 1))`
- `conf_reposicion_linea_motivo_check`: `CHECK ((motivo = ANY (ARRAY['fallada'::text, 'faltante'::text])))`
- `conf_reposicion_linea_pieza_check`: `CHECK (((length(pieza) >= 1) AND (length(pieza) <= 30)))`
- `conf_reposicion_linea_solicitada_check`: `CHECK ((solicitada > 0))`
- `conf_reposicion_linea_empresa_id_paquete_id_fkey`: `FOREIGN KEY (empresa_id, paquete_id) REFERENCES conf_paquete(empresa_id, id)`
- `conf_reposicion_linea_empresa_id_reposicion_id_fkey`: `FOREIGN KEY (empresa_id, reposicion_id) REFERENCES conf_reposicion(empresa_id, documento_id)`
- `conf_reposicion_linea_pkey`: `PRIMARY KEY (empresa_id, reposicion_id, linea)`
- triggers: `auditar_conf_reposicion_linea`, `modulo_activo`

## `conf_requerimiento`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `evento_id` | uuid | no |  |
| `pedido_id` | uuid | no |  |
| `pedido` | text | no |  |
| `po` | text | no |  |
| `cliente_id` | uuid | no |  |
| `estilo` | text | no |  |
| `descripcion` | text | no |  |
| `destino` | text | no |  |
| `tercero_id` | uuid | sí |  |
| `servicio` | text | sí |  |
| `precio_servicio` | numeric(12,4) | sí |  |
| `entrega` | date | no |  |
| `lineas` | jsonb | no |  |
| `estado` | text | no | `'pendiente'::text` |
| `orden_id` | uuid | sí |  |
| `recibido` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `conf_requerimiento_check`: `CHECK (((estado = 'atendido'::text) = (orden_id IS NOT NULL)))`
- `conf_requerimiento_destino_check`: `CHECK ((destino = ANY (ARRAY['planta'::text, 'tercero'::text])))`
- `conf_requerimiento_estado_check`: `CHECK ((estado = ANY (ARRAY['pendiente'::text, 'atendido'::text])))`
- `conf_requerimiento_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `conf_requerimiento_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_requerimiento_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `conf_requerimiento_pkey`: `PRIMARY KEY (empresa_id, id)`
- `conf_requerimiento_empresa_id_evento_id_key`: `UNIQUE (empresa_id, evento_id)`
- `conf_requerimiento_empresa_id_pedido_id_estilo_key`: `UNIQUE (empresa_id, pedido_id, estilo)`
- triggers: `auditar_conf_requerimiento`, `modulo_activo`

## `conf_salida`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `guia` | text | no |  |
| `emisor` | text | no |  |
| `fecha` | date | no |  |
| `recibe` | text | sí |  |

Restricciones:

- `conf_salida_emisor_check`: `CHECK ((emisor = ANY (ARRAY['taller'::text, 'cliente'::text])))`
- `conf_salida_guia_check`: `CHECK ((guia ~ '^[A-Z0-9]{4}-[0-9]{1,8}$'::text))`
- `conf_salida_recibe_check`: `CHECK (((length(recibe) >= 1) AND (length(recibe) <= 80)))`
- `conf_salida_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conf_salida_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_salida_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `conf_salida_empresa_id_orden_id_guia_key`: `UNIQUE (empresa_id, orden_id, guia)`
- triggers: `auditar_conf_salida`, `modulo_activo`

## `conf_salida_linea`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `salida_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `color` | text | no |  |
| `talla` | text | no |  |
| `cantidad` | integer | no |  |

Restricciones:

- `conf_salida_linea_cantidad_check`: `CHECK ((cantidad > 0))`
- `conf_salida_linea_empresa_id_orden_id_color_talla_fkey`: `FOREIGN KEY (empresa_id, orden_id, color, talla) REFERENCES conf_orden_linea(empresa_id, documento_id, color, talla)`
- `conf_salida_linea_empresa_id_salida_id_fkey`: `FOREIGN KEY (empresa_id, salida_id) REFERENCES conf_salida(empresa_id, documento_id)`
- `conf_salida_linea_pkey`: `PRIMARY KEY (empresa_id, salida_id, color, talla)`
- triggers: `auditar_conf_salida_linea`, `modulo_activo`

## `conf_servicio_factura`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `linea` | integer | no |  |
| `orden_id` | uuid | no |  |
| `tercero_id` | uuid | no |  |
| `comprobante` | text | no |  |
| `fecha` | date | no |  |
| `cantidad` | numeric(20,6) | no |  |
| `importe` | numeric(14,2) | no |  |

Restricciones:

- `conf_servicio_factura_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conf_servicio_factura_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_servicio_factura_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `conf_servicio_factura_pkey`: `PRIMARY KEY (empresa_id, documento_id, linea)`
- triggers: `auditar_conf_servicio_factura`, `modulo_activo`

## `conf_subcontrato`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `tercero_id` | uuid | no |  |
| `servicio` | text | no |  |
| `precio` | numeric(12,4) | no |  |
| `creado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `conf_subcontrato_precio_check`: `CHECK ((precio > (0)::numeric))`
- `conf_subcontrato_servicio_check`: `CHECK (((length(servicio) >= 3) AND (length(servicio) <= 80)))`
- `conf_subcontrato_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_subcontrato_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `conf_subcontrato_pkey`: `PRIMARY KEY (empresa_id, id)`
- `conf_subcontrato_empresa_id_orden_id_tercero_id_servicio_key`: `UNIQUE (empresa_id, orden_id, tercero_id, servicio)`
- triggers: `auditar_conf_subcontrato`, `modulo_activo`

## `conf_subcontrato_movimiento`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `subcontrato_id` | uuid | no |  |
| `tipo` | text | no |  |
| `fecha` | date | no |  |
| `buenas` | integer | no |  |
| `defectuosas` | integer | no | `0` |
| `guia` | text | sí |  |
| `creado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `conf_subcontrato_movimiento_buenas_check`: `CHECK ((buenas >= 0))`
- `conf_subcontrato_movimiento_check`: `CHECK ((((buenas + defectuosas) > 0) AND ((tipo = 'recepcion'::text) OR (defectuosas = 0))))`
- `conf_subcontrato_movimiento_defectuosas_check`: `CHECK ((defectuosas >= 0))`
- `conf_subcontrato_movimiento_guia_check`: `CHECK ((guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'::text))`
- `conf_subcontrato_movimiento_tipo_check`: `CHECK ((tipo = ANY (ARRAY['envio'::text, 'recepcion'::text])))`
- `conf_subcontrato_movimiento_empresa_id_subcontrato_id_fkey`: `FOREIGN KEY (empresa_id, subcontrato_id) REFERENCES conf_subcontrato(empresa_id, id)`
- `conf_subcontrato_movimiento_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_conf_subcontrato_movimiento`, `modulo_activo`

## `conf_suspension_cuarta`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `operario_id` | uuid | no |  |
| `anio` | integer | no |  |
| `constancia` | text | no |  |

Restricciones:

- `conf_suspension_cuarta_anio_check`: `CHECK (((anio >= 2000) AND (anio <= 2100)))`
- `conf_suspension_cuarta_constancia_check`: `CHECK ((constancia ~ '^[0-9]{1,20}$'::text))`
- `conf_suspension_cuarta_empresa_id_operario_id_fkey`: `FOREIGN KEY (empresa_id, operario_id) REFERENCES conf_operario(empresa_id, id)`
- `conf_suspension_cuarta_pkey`: `PRIMARY KEY (empresa_id, operario_id, anio)`
- triggers: `auditar_conf_suspension_cuarta`, `modulo_activo`

## `conf_tramo`

Capa: modulo · módulo: confeccion · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `numero` | smallint | no |  |
| `nombre` | text | no |  |
| `secuencias` | smallint[] | no |  |
| `minutos` | numeric(10,3) | no |  |
| `tarifa` | numeric(12,4) | no |  |

Restricciones:

- `conf_tramo_minutos_check`: `CHECK ((minutos > (0)::numeric))`
- `conf_tramo_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 60)))`
- `conf_tramo_numero_check`: `CHECK (((numero >= 1) AND (numero <= 99)))`
- `conf_tramo_secuencias_check`: `CHECK ((cardinality(secuencias) >= 1))`
- `conf_tramo_tarifa_check`: `CHECK ((tarifa >= (0)::numeric))`
- `conf_tramo_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)`
- `conf_tramo_pkey`: `PRIMARY KEY (empresa_id, orden_id, numero)`
- triggers: `auditar_conf_tramo`, `modulo_activo`

## `asiento`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `clave_idempotente` | text | no |  |
| `huella` | bytea | no |  |
| `documento_id` | uuid | no |  |
| `evento_id` | uuid | sí |  |
| `plantilla_version_id` | uuid | sí |  |
| `periodo` | character(7) | no |  |
| `fecha` | date | no |  |
| `origen` | text | no |  |
| `estado` | text | no | `'borrador'::text` |
| `extorna_asiento_id` | uuid | sí |  |
| `glosa` | text | no |  |

Restricciones:

- `asiento_check`: `CHECK (((origen <> 'automatico'::text) OR ((evento_id IS NOT NULL) AND (plantilla_version_id IS NOT NULL))))`
- `asiento_check1`: `CHECK (((origen = 'extorno'::text) = (extorna_asiento_id IS NOT NULL)))`
- `asiento_check2`: `CHECK (((extorna_asiento_id IS NULL) OR (extorna_asiento_id <> id)))`
- `asiento_check3`: `CHECK (((to_char((fecha)::timestamp with time zone, 'YYYY-MM'::text) = (periodo)::text) OR (origen = ANY (ARRAY['cierre'::text, 'extorno'::text]))))`
- `asiento_estado_check`: `CHECK ((estado = ANY (ARRAY['borrador'::text, 'contabilizado'::text, 'extornado'::text])))`
- `asiento_glosa_check`: `CHECK (((length(glosa) >= 3) AND (length(glosa) <= 300)))`
- `asiento_huella_check`: `CHECK ((length(huella) = 32))`
- `asiento_origen_check`: `CHECK ((origen = ANY (ARRAY['automatico'::text, 'manual'::text, 'importado'::text, 'saldo_inicial'::text, 'extorno'::text, 'cierre'::text])))`
- `asiento_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `asiento_empresa_id_evento_id_fkey`: `FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id)`
- `asiento_empresa_id_extorna_asiento_id_fkey`: `FOREIGN KEY (empresa_id, extorna_asiento_id) REFERENCES asiento(empresa_id, id)`
- `asiento_empresa_id_periodo_fkey`: `FOREIGN KEY (empresa_id, periodo) REFERENCES periodo_contable(empresa_id, periodo)`
- `asiento_empresa_id_plantilla_version_id_fkey`: `FOREIGN KEY (empresa_id, plantilla_version_id) REFERENCES plantilla_version(empresa_id, id)`
- `asiento_pkey`: `PRIMARY KEY (id)`
- `asiento_empresa_id_clave_idempotente_key`: `UNIQUE (empresa_id, clave_idempotente)`
- `asiento_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- índice `asiento_evento_plantilla_uq`: `CREATE UNIQUE INDEX asiento_evento_plantilla_uq ON public.asiento USING btree (empresa_id, evento_id, plantilla_version_id) WHERE ((evento_id IS NOT NULL) AND (origen = 'automatico'::text))`
- índice `asiento_un_solo_extorno_uq`: `CREATE UNIQUE INDEX asiento_un_solo_extorno_uq ON public.asiento USING btree (empresa_id, extorna_asiento_id) WHERE (extorna_asiento_id IS NOT NULL)`
- triggers: `asiento_guard`, `auditar_asiento_estado`, `contabilidad_activa`

## `asiento_linea`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `asiento_id` | uuid | no |  |
| `orden` | smallint | no |  |
| `cuenta_id` | uuid | no |  |
| `cargo` | numeric(18,2) | no | `0` |
| `abono` | numeric(18,2) | no | `0` |
| `moneda` | character(3) | no |  |
| `importe_me` | numeric(18,2) | sí |  |
| `tipo_cambio` | numeric(12,6) | sí |  |
| `anexo_tipo` | text | sí |  |
| `anexo_subtipo` | text | sí |  |
| `anexo_id` | uuid | sí |  |
| `centro_costo_id` | uuid | sí |  |
| `documento_referencia_id` | uuid | sí |  |

Restricciones:

- `asiento_linea_abono_check`: `CHECK ((abono >= (0)::numeric))`
- `asiento_linea_anexo_tipo_check`: `CHECK ((anexo_tipo = ANY (ARRAY['tercero'::text, 'objeto_costo'::text, 'trabajador'::text, 'documento'::text])))`
- `asiento_linea_cargo_check`: `CHECK ((cargo >= (0)::numeric))`
- `asiento_linea_check`: `CHECK (((cargo > (0)::numeric) <> (abono > (0)::numeric)))`
- `asiento_linea_check1`: `CHECK (((anexo_tipo IS NULL) = (anexo_id IS NULL)))`
- `asiento_linea_check2`: `CHECK (((importe_me IS NULL) = (tipo_cambio IS NULL)))`
- `asiento_linea_importe_me_check`: `CHECK ((importe_me > (0)::numeric))`
- `asiento_linea_moneda_check`: `CHECK ((moneda ~ '^[A-Z]{3}$'::text))`
- `asiento_linea_orden_check`: `CHECK ((orden >= 1))`
- `asiento_linea_tipo_cambio_check`: `CHECK ((tipo_cambio > (0)::numeric))`
- `asiento_linea_empresa_id_asiento_id_fkey`: `FOREIGN KEY (empresa_id, asiento_id) REFERENCES asiento(empresa_id, id)`
- `asiento_linea_empresa_id_centro_costo_id_fkey`: `FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id)`
- `asiento_linea_empresa_id_cuenta_id_fkey`: `FOREIGN KEY (empresa_id, cuenta_id) REFERENCES cuenta(empresa_id, id)`
- `asiento_linea_empresa_id_documento_referencia_id_fkey`: `FOREIGN KEY (empresa_id, documento_referencia_id) REFERENCES documento(empresa_id, id)`
- `asiento_linea_pkey`: `PRIMARY KEY (empresa_id, asiento_id, orden)`
- triggers: `asiento_linea_guard`, `contabilidad_activa`

## `ctb_accionista`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `tercero_id` | uuid | no |  |
| `tipo` | character(2) | no |  |
| `acciones` | numeric(12,0) | no |  |

Restricciones:

- `ctb_accionista_acciones_check`: `CHECK ((acciones > (0)::numeric))`
- `ctb_accionista_tipo_check`: `CHECK ((tipo = ANY (ARRAY['01'::bpchar, '02'::bpchar, '03'::bpchar, '04'::bpchar])))`
- `ctb_accionista_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `ctb_accionista_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `ctb_accionista_pkey`: `PRIMARY KEY (empresa_id, tercero_id, tipo)`
- triggers: `auditar_ctb_accionista`, `modulo_activo`

## `ctb_archivo`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `nombre` | text | no |  |
| `mime` | text | no |  |
| `contenido` | bytea | no |  |
| `sha256` | character(64) | no |  |
| `subido_en` | timestamp with time zone | no | `now()` |

Restricciones:

- `ctb_archivo_contenido_check`: `CHECK (((length(contenido) >= 1) AND (length(contenido) <= 10485760)))`
- `ctb_archivo_mime_check`: `CHECK ((mime = ANY (ARRAY['application/pdf'::text, 'image/jpeg'::text, 'image/png'::text, 'application/xml'::text, 'message/rfc822'::text, 'application/vnd.ms-outlook'::text])))`
- `ctb_archivo_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 120)))`
- `ctb_archivo_sha256_check`: `CHECK ((sha256 ~ '^[0-9a-f]{64}$'::text))`
- `ctb_archivo_pkey`: `PRIMARY KEY (empresa_id, id)`
- `ctb_archivo_empresa_id_sha256_key`: `UNIQUE (empresa_id, sha256)`
- triggers: `modulo_activo`

## `ctb_capital`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `valor_nominal` | numeric(14,2) | no |  |
| `suscritas` | numeric(12,0) | no |  |
| `pagadas` | numeric(12,0) | no |  |

Restricciones:

- `ctb_capital_check`: `CHECK ((pagadas <= suscritas))`
- `ctb_capital_pagadas_check`: `CHECK ((pagadas >= (0)::numeric))`
- `ctb_capital_suscritas_check`: `CHECK ((suscritas > (0)::numeric))`
- `ctb_capital_valor_nominal_check`: `CHECK ((valor_nominal > (0)::numeric))`
- `ctb_capital_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `ctb_capital_pkey`: `PRIMARY KEY (empresa_id)`
- triggers: `auditar_ctb_capital`, `modulo_activo`

## `ctb_comprobante`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `lado` | text | no |  |
| `tipo` | character(2) | no |  |
| `comprobante` | text | no |  |
| `tercero_id` | uuid | no |  |
| `fecha` | date | no |  |
| `periodo` | character(7) | no |  |
| `moneda` | character(3) | no |  |
| `total` | numeric(14,2) | no |  |
| `rubros` | uuid[] | sí |  |

Restricciones:

- `ctb_comprobante_comprobante_check`: `CHECK (((length(comprobante) >= 3) AND (length(comprobante) <= 30)))`
- `ctb_comprobante_lado_check`: `CHECK ((lado = ANY (ARRAY['compra'::text, 'venta'::text])))`
- `ctb_comprobante_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `ctb_comprobante_tipo_check`: `CHECK ((tipo = ANY (ARRAY['01'::bpchar, '02'::bpchar, '03'::bpchar, '04'::bpchar, '07'::bpchar, '08'::bpchar])))`
- `ctb_comprobante_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `ctb_comprobante_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `ctb_comprobante_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- índice `ctb_comprobante_numero`: `CREATE INDEX ctb_comprobante_numero ON public.ctb_comprobante USING btree (empresa_id, comprobante)`
- índice `ctb_comprobante_periodo`: `CREATE INDEX ctb_comprobante_periodo ON public.ctb_comprobante USING btree (empresa_id, periodo, lado)`
- triggers: `auditar_ctb_comprobante`, `modulo_activo`

## `ctb_cuenta_efectivo`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `cuenta` | text | no |  |
| `entidad` | character(2) | no |  |
| `numero` | text | no |  |
| `moneda` | character(3) | no |  |

Restricciones:

- `ctb_cuenta_efectivo_check`: `CHECK (((entidad = '99'::bpchar) = (numero = '-'::text)))`
- `ctb_cuenta_efectivo_cuenta_check`: `CHECK ((cuenta ~ '^10[0-9]{1,22}$'::text))`
- `ctb_cuenta_efectivo_entidad_check`: `CHECK ((entidad ~ '^[0-9]{2}$'::text))`
- `ctb_cuenta_efectivo_moneda_check`: `CHECK ((moneda = ANY (ARRAY['PEN'::bpchar, 'USD'::bpchar, 'EUR'::bpchar])))`
- `ctb_cuenta_efectivo_numero_check`: `CHECK ((numero ~ '^[0-9A-Za-z-]{1,30}$'::text))`
- `ctb_cuenta_efectivo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `ctb_cuenta_efectivo_pkey`: `PRIMARY KEY (empresa_id, cuenta)`
- triggers: `auditar_ctb_cuenta_efectivo`, `modulo_activo`

## `ctb_fehaciencia`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `contribuyente` | character(11) | no |  |
| `ruc` | character(11) | no |  |
| `documento` | text | no |  |
| `archivado` | boolean | no |  |
| `proveedor` | text | sí |  |

Restricciones:

- `ctb_fehaciencia_contribuyente_check`: `CHECK ((contribuyente ~ '^[0-9]{11}$'::text))`
- `ctb_fehaciencia_documento_check`: `CHECK ((documento = ANY (ARRAY['comprobante'::text, 'orden'::text, 'contrato'::text, 'guia'::text, 'almacen'::text, 'pago'::text, 'coordinacion'::text, 'prestacion'::text])))`
- `ctb_fehaciencia_proveedor_check`: `CHECK (((length(proveedor) >= 1) AND (length(proveedor) <= 200)))`
- `ctb_fehaciencia_ruc_check`: `CHECK ((ruc ~ '^[0-9]{11}$'::text))`
- `ctb_fehaciencia_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `ctb_fehaciencia_pkey`: `PRIMARY KEY (empresa_id, contribuyente, ruc, documento)`
- triggers: `auditar_ctb_fehaciencia`, `modulo_activo`

## `ctb_guia`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `guia` | text | no |  |
| `fecha` | date | no |  |
| `motivo` | character(2) | no |  |
| `destinatario` | text | sí |  |
| `nombre` | text | sí |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |
| `usuario_id` | uuid | no | `app_usuario_id()` |

Restricciones:

- `ctb_guia_destinatario_check`: `CHECK ((destinatario ~ '^[0-9A-Z]{8,15}$'::text))`
- `ctb_guia_guia_check`: `CHECK ((guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'::text))`
- `ctb_guia_motivo_check`: `CHECK ((motivo = ANY (ARRAY['01'::bpchar, '02'::bpchar, '03'::bpchar, '04'::bpchar, '05'::bpchar, '06'::bpchar, '07'::bpchar, '08'::bpchar, '09'::bpchar, '13'::bpchar, '14'::bpchar, '17'::bpchar, '18'::bpchar, '19'::bpchar])))`
- `ctb_guia_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 120)))`
- `ctb_guia_pkey`: `PRIMARY KEY (empresa_id, id)`
- `ctb_guia_empresa_id_guia_key`: `UNIQUE (empresa_id, guia)`
- índice `ctb_guia_fecha`: `CREATE INDEX ctb_guia_fecha ON public.ctb_guia USING btree (empresa_id, fecha)`
- triggers: `auditar_ctb_guia`, `modulo_activo`

## `ctb_requerimiento`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `tipo` | text | no |  |
| `numero` | text | no |  |
| `notificacion` | date | no |  |
| `plazo_habiles` | integer | sí |  |
| `vencimiento` | date | no |  |
| `materia` | text | no |  |
| `responsable` | text | sí |  |
| `prorroga` | date | sí |  |
| `motivo_prorroga` | text | sí |  |
| `presentado` | date | sí |  |
| `escrito` | text | sí |  |

Restricciones:

- `ctb_requerimiento_check`: `CHECK ((vencimiento >= notificacion))`
- `ctb_requerimiento_check1`: `CHECK (((prorroga IS NULL) = (motivo_prorroga IS NULL)))`
- `ctb_requerimiento_check2`: `CHECK (((prorroga IS NULL) OR (prorroga > vencimiento)))`
- `ctb_requerimiento_check3`: `CHECK (((presentado IS NULL) = (escrito IS NULL)))`
- `ctb_requerimiento_check4`: `CHECK (((presentado IS NULL) OR (presentado >= notificacion)))`
- `ctb_requerimiento_escrito_check`: `CHECK (((length(escrito) >= 3) AND (length(escrito) <= 60)))`
- `ctb_requerimiento_materia_check`: `CHECK (((length(materia) >= 3) AND (length(materia) <= 200)))`
- `ctb_requerimiento_motivo_prorroga_check`: `CHECK (((length(motivo_prorroga) >= 3) AND (length(motivo_prorroga) <= 300)))`
- `ctb_requerimiento_numero_check`: `CHECK ((numero ~ '^[0-9A-Z/-]{4,40}$'::text))`
- `ctb_requerimiento_plazo_habiles_check`: `CHECK (((plazo_habiles >= 1) AND (plazo_habiles <= 90)))`
- `ctb_requerimiento_responsable_check`: `CHECK (((length(responsable) >= 3) AND (length(responsable) <= 120)))`
- `ctb_requerimiento_tipo_check`: `CHECK ((tipo = ANY (ARRAY['requerimiento'::text, 'carta_inductiva'::text, 'esquela'::text, 'resolucion'::text, 'otro'::text])))`
- `ctb_requerimiento_pkey`: `PRIMARY KEY (empresa_id, id)`
- `ctb_requerimiento_empresa_id_numero_key`: `UNIQUE (empresa_id, numero)`
- triggers: `auditar_ctb_requerimiento`, `modulo_activo`

## `ctb_requerimiento_comprobante`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `requerimiento_id` | uuid | no |  |
| `orden` | integer | no |  |
| `ruc` | character(11) | no |  |
| `comprobante` | text | no |  |

Restricciones:

- `ctb_requerimiento_comprobante_comprobante_check`: `CHECK ((comprobante ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'::text))`
- `ctb_requerimiento_comprobante_orden_check`: `CHECK ((orden >= 1))`
- `ctb_requerimiento_comprobante_ruc_check`: `CHECK ((ruc ~ '^[0-9]{11}$'::text))`
- `ctb_requerimiento_comprobante_empresa_id_requerimiento_id_fkey`: `FOREIGN KEY (empresa_id, requerimiento_id) REFERENCES ctb_requerimiento(empresa_id, id)`
- `ctb_requerimiento_comprobante_pkey`: `PRIMARY KEY (empresa_id, requerimiento_id, orden)`
- `ctb_requerimiento_comprobante_empresa_id_requerimiento_id_r_key`: `UNIQUE (empresa_id, requerimiento_id, ruc, comprobante)`
- triggers: `auditar_ctb_requerimiento_comprobante`, `modulo_activo`

## `ctb_rubro_eeff`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `prefijo` | text | no |  |
| `codigo` | text | no |  |
| `codigo_contrario` | text | sí |  |

Restricciones:

- `ctb_rubro_eeff_check`: `CHECK (((("left"(prefijo, 1) >= '1'::text) AND ("left"(prefijo, 1) <= '5'::text)) = ("left"(codigo, 2) = '1D'::text)))`
- `ctb_rubro_eeff_check1`: `CHECK (((codigo_contrario IS NULL) OR ("left"(codigo, 2) = '1D'::text)))`
- `ctb_rubro_eeff_codigo_check`: `CHECK ((codigo ~ '^[12]D0[1-7][0-9]{2}$|^2D01ST$'::text))`
- `ctb_rubro_eeff_codigo_contrario_check`: `CHECK ((codigo_contrario ~ '^1D0[1-7][0-9]{2}$'::text))`
- `ctb_rubro_eeff_prefijo_check`: `CHECK ((prefijo ~ '^[1-9][0-9]{0,5}$'::text))`
- `ctb_rubro_eeff_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `ctb_rubro_eeff_pkey`: `PRIMARY KEY (empresa_id, prefijo)`
- triggers: `auditar_ctb_rubro_eeff`, `modulo_activo`

## `ctb_rubro_flujo`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `prefijo` | text | no |  |
| `cobro` | text | no |  |
| `pago` | text | no |  |

Restricciones:

- `ctb_rubro_flujo_cobro_check`: `CHECK ((cobro ~ '^3D0[1-4][0-9]{2}$'::text))`
- `ctb_rubro_flujo_pago_check`: `CHECK ((pago ~ '^3D0[1-4][0-9]{2}$'::text))`
- `ctb_rubro_flujo_prefijo_check`: `CHECK (((prefijo ~ '^[1-9][0-9]{0,5}$'::text) AND (prefijo !~ '^10'::text)))`
- `ctb_rubro_flujo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `ctb_rubro_flujo_pkey`: `PRIMARY KEY (empresa_id, prefijo)`
- triggers: `auditar_ctb_rubro_flujo`, `modulo_activo`

## `ctb_rubro_sin_guia`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `rubro_id` | uuid | no |  |

Restricciones:

- `ctb_rubro_sin_guia_empresa_id_rubro_id_fkey`: `FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id)`
- `ctb_rubro_sin_guia_pkey`: `PRIMARY KEY (empresa_id, rubro_id)`
- triggers: `auditar_ctb_rubro_sin_guia`, `modulo_activo`

## `ctb_sustento`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `documento_id` | uuid | no |  |
| `clase` | text | no |  |
| `numero` | text | sí |  |
| `fecha` | date | sí |  |
| `descripcion` | text | sí |  |
| `archivo_id` | uuid | no |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |
| `usuario_id` | uuid | no | `app_usuario_id()` |

Restricciones:

- `ctb_sustento_clase_check`: `CHECK ((clase = ANY (ARRAY['orden_compra'::text, 'guia_remitente'::text, 'guia_transportista'::text, 'contrato'::text, 'cotizacion'::text, 'conformidad'::text, 'correo'::text, 'comprobante_xml'::text, 'constancia_pago'::text, 'detraccion'::text, 'otro'::text])))`
- `ctb_sustento_descripcion_check`: `CHECK (((length(descripcion) >= 1) AND (length(descripcion) <= 300)))`
- `ctb_sustento_numero_check`: `CHECK (((length(numero) >= 1) AND (length(numero) <= 40)))`
- `ctb_sustento_empresa_id_archivo_id_fkey`: `FOREIGN KEY (empresa_id, archivo_id) REFERENCES ctb_archivo(empresa_id, id)`
- `ctb_sustento_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES ctb_comprobante(empresa_id, documento_id)`
- `ctb_sustento_pkey`: `PRIMARY KEY (empresa_id, id)`
- `ctb_sustento_empresa_id_documento_id_archivo_id_key`: `UNIQUE (empresa_id, documento_id, archivo_id)`
- índice `ctb_sustento_numero`: `CREATE INDEX ctb_sustento_numero ON public.ctb_sustento USING btree (empresa_id, numero)`
- triggers: `auditar_ctb_sustento`, `modulo_activo`

## `ctb_sustento_exigido`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `lado` | text | no |  |
| `tipo` | character(2) | no |  |
| `clase` | text | no |  |

Restricciones:

- `ctb_sustento_exigido_clase_check`: `CHECK ((clase = ANY (ARRAY['orden_compra'::text, 'guia_remitente'::text, 'guia_transportista'::text, 'contrato'::text, 'cotizacion'::text, 'conformidad'::text, 'correo'::text, 'comprobante_xml'::text, 'constancia_pago'::text, 'detraccion'::text, 'otro'::text])))`
- `ctb_sustento_exigido_lado_check`: `CHECK ((lado = ANY (ARRAY['compra'::text, 'venta'::text])))`
- `ctb_sustento_exigido_tipo_check`: `CHECK ((tipo = ANY (ARRAY['01'::bpchar, '02'::bpchar, '03'::bpchar, '07'::bpchar, '08'::bpchar])))`
- `ctb_sustento_exigido_pkey`: `PRIMARY KEY (empresa_id, lado, tipo, clase)`
- triggers: `auditar_ctb_sustento_exigido`, `modulo_activo`

## `ctb_titulo`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `cuenta` | text | no |  |
| `emisor_id` | uuid | no |  |
| `tipo` | character(2) | no |  |
| `valor_nominal` | numeric(14,2) | no |  |
| `cantidad` | numeric(12,0) | no |  |
| `cuenta_desvalorizacion` | text | sí |  |

Restricciones:

- `ctb_titulo_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
- `ctb_titulo_cuenta_check`: `CHECK ((cuenta ~ '^30[0-9]{4}$'::text))`
- `ctb_titulo_cuenta_desvalorizacion_check`: `CHECK ((cuenta_desvalorizacion ~ '^[0-9]{6}$'::text))`
- `ctb_titulo_tipo_check`: `CHECK ((tipo = ANY (ARRAY['01'::bpchar, '02'::bpchar, '03'::bpchar, '04'::bpchar, '05'::bpchar, '06'::bpchar, '07'::bpchar, '08'::bpchar, '09'::bpchar, '10'::bpchar, '99'::bpchar])))`
- `ctb_titulo_valor_nominal_check`: `CHECK ((valor_nominal > (0)::numeric))`
- `ctb_titulo_empresa_id_emisor_id_fkey`: `FOREIGN KEY (empresa_id, emisor_id) REFERENCES tercero(empresa_id, id)`
- `ctb_titulo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `ctb_titulo_pkey`: `PRIMARY KEY (empresa_id, cuenta, emisor_id)`
- triggers: `auditar_ctb_titulo`, `modulo_activo`

## `cuenta`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | character varying(6) | no |  |
| `nombre` | text | no |  |
| `naturaleza` | text | no |  |
| `nivel` | smallint | sí | generado: `length((codigo)::text)` |
| `padre_codigo` | character varying(6) | sí |  |
| `activa` | boolean | no | `true` |
| `imputable` | boolean | sí | generado: `(length((codigo)::text) = 6)` |
| `pide_anexo` | text | sí |  |
| `pide_centro_costo` | boolean | no | `false` |
| `cuenta_variacion` | character varying(6) | sí |  |
| `monetaria` | boolean | no | `false` |
| `cif_fijo` | boolean | no | `false` |

Restricciones:

- `cuenta_check`: `CHECK (((length((codigo)::text) = 2) = (padre_codigo IS NULL)))`
- `cuenta_check1`: `CHECK (((padre_codigo IS NULL) OR (("left"((codigo)::text, length((padre_codigo)::text)) = (padre_codigo)::text) AND (length((padre_codigo)::text) < length((codigo)::text)))))`
- `cuenta_check2`: `CHECK (((cuenta_variacion IS NULL) OR ((cuenta_variacion)::text <> (codigo)::text)))`
- `cuenta_codigo_check`: `CHECK (((codigo)::text ~ '^[0-9]{2,6}$'::text))`
- `cuenta_monetaria_balance`: `CHECK (((NOT monetaria) OR ("left"((codigo)::text, 1) = ANY (ARRAY['1'::text, '2'::text, '3'::text, '4'::text]))))`
- `cuenta_naturaleza_check`: `CHECK ((naturaleza = ANY (ARRAY['deudora'::text, 'acreedora'::text])))`
- `cuenta_pide_anexo_check`: `CHECK ((pide_anexo = ANY (ARRAY['tercero'::text, 'objeto_costo'::text, 'trabajador'::text, 'documento'::text])))`
- `cuenta_empresa_id_cuenta_variacion_fkey`: `FOREIGN KEY (empresa_id, cuenta_variacion) REFERENCES cuenta(empresa_id, codigo)`
- `cuenta_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `cuenta_empresa_id_padre_codigo_fkey`: `FOREIGN KEY (empresa_id, padre_codigo) REFERENCES cuenta(empresa_id, codigo)`
- `cuenta_pkey`: `PRIMARY KEY (id)`
- `cuenta_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `cuenta_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_cuenta`, `config_sensible`, `contabilidad_activa`

## `periodo_contable`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `periodo` | character(7) | no |  |
| `estado` | text | no |  |

Restricciones:

- `periodo_contable_estado_check`: `CHECK ((estado = ANY (ARRAY['abierto'::text, 'en_cierre'::text, 'cerrado'::text])))`
- `periodo_contable_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `periodo_contable_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `periodo_contable_pkey`: `PRIMARY KEY (empresa_id, periodo)`
- triggers: `auditar_periodo_contable`, `contabilidad_activa`

## `plantilla_asiento`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `tipo_evento` | text | no |  |
| `condicion_clave` | text | no | `'general'::text` |

Restricciones:

- `plantilla_asiento_tipo_evento_check`: `CHECK ((tipo_evento ~ '^[a-z_]+\.[a-z_]+$'::text))`
- `plantilla_asiento_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `plantilla_asiento_pkey`: `PRIMARY KEY (id)`
- `plantilla_asiento_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `plantilla_asiento_empresa_id_tipo_evento_condicion_clave_key`: `UNIQUE (empresa_id, tipo_evento, condicion_clave)`
- triggers: `config_sensible`, `contabilidad_activa`

## `plantilla_linea`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `plantilla_version_id` | uuid | no |  |
| `orden` | smallint | no |  |
| `lado` | text | no |  |
| `regla_cuenta` | text | no |  |
| `cuenta_fija` | character varying(6) | sí |  |
| `regla_importe` | text | no |  |
| `regla_anexo` | text | sí |  |
| `regla_centro_costo` | text | sí |  |
| `hecho` | text | no | `'dato'::text` |
| `dato` | text | sí |  |
| `filtro_tipo` | text[] | sí |  |
| `filtro_naturaleza` | text[] | sí |  |
| `filtro_fuente` | text[] | sí |  |
| `filtro_signo` | text | sí |  |
| `filtro_entre_clases` | boolean | sí |  |
| `centro_costo_codigo` | text | sí |  |

Restricciones:

- `plantilla_linea_cc_linea_check`: `CHECK (((regla_centro_costo <> 'linea'::text) OR (hecho = 'linea'::text)))`
- `plantilla_linea_check`: `CHECK (((regla_cuenta = 'fija'::text) = (cuenta_fija IS NOT NULL)))`
- `plantilla_linea_check2`: `CHECK (((hecho = 'calculo'::text) = (regla_importe = ANY (ARRAY['gastos'::text, 'diferencia'::text]))))`
- `plantilla_linea_check3`: `CHECK (((regla_importe <> 'tc_diferencia'::text) OR (hecho = 'reexpresion'::text)))`
- `plantilla_linea_check5`: `CHECK (((regla_cuenta <> ALL (ARRAY['proceso_objeto'::text, 'objeto_variacion'::text])) OR (hecho = ANY (ARRAY['kardex'::text, 'costo'::text, 'reclasificacion'::text]))))`
- `plantilla_linea_check6`: `CHECK (((regla_cuenta <> 'cuenta_anterior'::text) OR (hecho = 'reclasificacion'::text)))`
- `plantilla_linea_check8`: `CHECK (((regla_importe <> 'valor_libros'::text) OR (regla_cuenta = 'fija'::text)))`
- `plantilla_linea_check9`: `CHECK (((regla_centro_costo = 'fijo'::text) = (centro_costo_codigo IS NOT NULL)))`
- `plantilla_linea_cuenta_dato_check`: `CHECK (((regla_cuenta <> 'cuenta_dato'::text) OR ((hecho = 'dato'::text) AND (dato IS NOT NULL))))`
- `plantilla_linea_cuenta_hecho_check`: `CHECK (((regla_cuenta <> 'cuenta_hecho'::text) OR (hecho = ANY (ARRAY['reexpresion'::text, 'linea'::text]))))`
- `plantilla_linea_dato_check`: `CHECK ((dato ~ '^[a-z_]{1,40}$'::text))`
- `plantilla_linea_dato_hecho_check`: `CHECK (((regla_importe <> 'dato'::text) OR ((hecho = ANY (ARRAY['dato'::text, 'linea'::text])) AND (dato IS NOT NULL))))`
- `plantilla_linea_filtro_signo_check`: `CHECK ((filtro_signo = ANY (ARRAY['positivo'::text, 'negativo'::text])))`
- `plantilla_linea_hecho_check`: `CHECK ((hecho = ANY (ARRAY['dato'::text, 'kardex'::text, 'costo'::text, 'reclasificacion'::text, 'reexpresion'::text, 'calculo'::text, 'linea'::text])))`
- `plantilla_linea_lado_check`: `CHECK ((lado = ANY (ARRAY['cargo'::text, 'abono'::text])))`
- `plantilla_linea_linea_check`: `CHECK (((hecho <> 'linea'::text) OR (regla_importe = 'dato'::text)))`
- `plantilla_linea_orden_check`: `CHECK ((orden >= 1))`
- `plantilla_linea_regla_anexo_check`: `CHECK ((regla_anexo = ANY (ARRAY['tercero'::text, 'objeto_costo'::text, 'objeto_costo_destino'::text, 'trabajador'::text, 'documento'::text, 'hecho'::text])))`
- `plantilla_linea_regla_centro_costo_check`: `CHECK ((regla_centro_costo = ANY (ARRAY['documento'::text, 'objeto_costo'::text, 'fijo'::text, 'linea'::text])))`
- `plantilla_linea_regla_cuenta_check`: `CHECK ((regla_cuenta = ANY (ARRAY['fija'::text, 'rubro_existencia'::text, 'rubro_consumo'::text, 'rubro_compra'::text, 'rubro_variacion'::text, 'rubro_venta'::text, 'rubro_costo_venta'::text, 'centro_costo_destino'::text, 'proceso_objeto'::text, 'objeto_variacion'::text, 'cuenta_anterior'::text, 'cuenta_hecho'::text, 'cuenta_dato'::text])))`
- `plantilla_linea_regla_importe_check`: `CHECK ((regla_importe = ANY (ARRAY['base'::text, 'igv'::text, 'total'::text, 'costo'::text, 'diferencia'::text, 'costo_unidades'::text, 'tc_diferencia'::text, 'dato'::text, 'gastos'::text, 'valor_libros'::text])))`
- `plantilla_linea_rubro_check`: `CHECK (((regla_cuenta <> ALL (ARRAY['rubro_existencia'::text, 'rubro_consumo'::text, 'rubro_compra'::text, 'rubro_variacion'::text, 'rubro_venta'::text, 'rubro_costo_venta'::text])) OR (hecho = ANY (ARRAY['kardex'::text, 'linea'::text]))))`
- `plantilla_linea_valor_libros_check`: `CHECK (((regla_importe <> 'valor_libros'::text) OR ((hecho = 'dato'::text) AND (dato IS NOT NULL))))`
- `plantilla_linea_empresa_id_cuenta_fija_fkey`: `FOREIGN KEY (empresa_id, cuenta_fija) REFERENCES cuenta(empresa_id, codigo)`
- `plantilla_linea_empresa_id_plantilla_version_id_fkey`: `FOREIGN KEY (empresa_id, plantilla_version_id) REFERENCES plantilla_version(empresa_id, id)`
- `plantilla_linea_pkey`: `PRIMARY KEY (empresa_id, plantilla_version_id, orden)`
- triggers: `config_sensible`, `contabilidad_activa`, `plantilla_linea_inmutable`

## `plantilla_version`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `plantilla_id` | uuid | no |  |
| `version` | integer | no |  |
| `vigencia` | daterange | no |  |
| `prioridad` | smallint | no | `100` |
| `publicada` | boolean | no | `false` |

Restricciones:

- `plantilla_version_prioridad_check`: `CHECK ((prioridad > 0))`
- `plantilla_version_version_check`: `CHECK ((version >= 1))`
- `plantilla_version_vigencia_check`: `CHECK (((NOT isempty(vigencia)) AND (lower(vigencia) IS NOT NULL)))`
- `plantilla_version_empresa_id_plantilla_id_fkey`: `FOREIGN KEY (empresa_id, plantilla_id) REFERENCES plantilla_asiento(empresa_id, id)`
- `plantilla_version_pkey`: `PRIMARY KEY (id)`
- `plantilla_version_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `plantilla_version_empresa_id_plantilla_id_version_key`: `UNIQUE (empresa_id, plantilla_id, version)`
- `plantilla_version_empresa_id_plantilla_id_vigencia_excl`: `EXCLUDE USING gist (empresa_id WITH =, plantilla_id WITH =, vigencia WITH &&)`
- triggers: `auditar_plantilla_version`, `config_sensible`, `contabilidad_activa`, `plantilla_version_inmutable`

## `rubro_cuenta`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `rubro_id` | uuid | no |  |
| `cuenta_existencia` | character varying(6) | sí |  |
| `cuenta_consumo` | character varying(6) | sí |  |
| `cuenta_compra` | character varying(6) | sí |  |
| `cuenta_variacion` | character varying(6) | sí |  |
| `cuenta_venta` | character varying(6) | sí |  |
| `cuenta_costo_venta` | character varying(6) | sí |  |

Restricciones:

- `rubro_cuenta_empresa_id_cuenta_compra_fkey`: `FOREIGN KEY (empresa_id, cuenta_compra) REFERENCES cuenta(empresa_id, codigo)`
- `rubro_cuenta_empresa_id_cuenta_consumo_fkey`: `FOREIGN KEY (empresa_id, cuenta_consumo) REFERENCES cuenta(empresa_id, codigo)`
- `rubro_cuenta_empresa_id_cuenta_costo_venta_fkey`: `FOREIGN KEY (empresa_id, cuenta_costo_venta) REFERENCES cuenta(empresa_id, codigo)`
- `rubro_cuenta_empresa_id_cuenta_existencia_fkey`: `FOREIGN KEY (empresa_id, cuenta_existencia) REFERENCES cuenta(empresa_id, codigo)`
- `rubro_cuenta_empresa_id_cuenta_variacion_fkey`: `FOREIGN KEY (empresa_id, cuenta_variacion) REFERENCES cuenta(empresa_id, codigo)`
- `rubro_cuenta_empresa_id_cuenta_venta_fkey`: `FOREIGN KEY (empresa_id, cuenta_venta) REFERENCES cuenta(empresa_id, codigo)`
- `rubro_cuenta_empresa_id_rubro_id_fkey`: `FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id)`
- `rubro_cuenta_pkey`: `PRIMARY KEY (empresa_id, rubro_id)`
- triggers: `config_sensible`, `contabilidad_activa`

## `mfg_corte`

Capa: modulo · módulo: corte · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `op_id` | uuid | no |  |
| `tizado` | text | no |  |
| `fecha` | date | no |  |
| `prendas` | integer | sí |  |
| `estado` | text | no | `'abierta'::text` |
| `cierre` | date | sí |  |
| `observacion` | text | sí |  |

Restricciones:

- `mfg_corte_check`: `CHECK (((estado = 'cerrada'::text) = (cierre IS NOT NULL)))`
- `mfg_corte_check1`: `CHECK (((cierre IS NULL) OR (cierre >= fecha)))`
- `mfg_corte_estado_check`: `CHECK ((estado = ANY (ARRAY['abierta'::text, 'cerrada'::text])))`
- `mfg_corte_observacion_check`: `CHECK (((length(observacion) >= 2) AND (length(observacion) <= 200)))`
- `mfg_corte_prendas_check`: `CHECK ((prendas > 0))`
- `mfg_corte_tizado_check`: `CHECK ((tizado ~ '^[0-9]{3}$'::text))`
- `mfg_corte_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `mfg_corte_empresa_id_op_id_fkey`: `FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)`
- `mfg_corte_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `mfg_corte_empresa_id_op_id_tizado_key`: `UNIQUE (empresa_id, op_id, tizado)`
- triggers: `auditar_mfg_corte`, `modulo_activo`

## `mfg_corte_atencion`

Capa: modulo · módulo: corte · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `corte_id` | uuid | no |  |
| `linea` | integer | no |  |
| `fecha` | date | no |  |
| `almacen` | text | no |  |
| `kilos` | numeric(12,3) | no |  |
| `bultos` | integer | sí |  |
| `costo` | numeric(14,2) | no |  |

Restricciones:

- `mfg_corte_atencion_bultos_check`: `CHECK ((bultos > 0))`
- `mfg_corte_atencion_costo_check`: `CHECK ((costo >= (0)::numeric))`
- `mfg_corte_atencion_kilos_check`: `CHECK ((kilos > (0)::numeric))`
- `mfg_corte_atencion_empresa_id_corte_id_linea_fkey`: `FOREIGN KEY (empresa_id, corte_id, linea) REFERENCES mfg_corte_tela(empresa_id, corte_id, linea)`
- `mfg_corte_atencion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `mfg_corte_atencion_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_mfg_corte_atencion`, `modulo_activo`

## `mfg_corte_merma`

Capa: modulo · módulo: corte · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `corte_id` | uuid | no |  |
| `linea` | integer | no |  |
| `fecha` | date | no |  |
| `tipo` | text | no |  |
| `kilos` | numeric(12,3) | no |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |
| `documento_id` | uuid | sí |  |
| `almacen` | text | sí |  |
| `item_id` | uuid | sí |  |
| `importe` | numeric(14,2) | sí |  |

Restricciones:

- `mfg_corte_merma_check`: `CHECK ((((documento_id IS NULL) = (importe IS NULL)) AND ((documento_id IS NULL) = (almacen IS NULL)) AND ((documento_id IS NULL) = (item_id IS NULL))))`
- `mfg_corte_merma_check1`: `CHECK (((tipo = ANY (ARRAY['devolucion_primera'::text, 'retazo'::text, 'punta'::text])) OR (documento_id IS NULL)))`
- `mfg_corte_merma_importe_check`: `CHECK ((importe > (0)::numeric))`
- `mfg_corte_merma_kilos_check`: `CHECK ((kilos > (0)::numeric))`
- `mfg_corte_merma_tipo_check`: `CHECK ((tipo = ANY (ARRAY['retazo'::text, 'punta'::text, 'entrecorte'::text, 'fallada'::text, 'devolucion_primera'::text, 'devolucion_segunda'::text])))`
- `mfg_corte_merma_empresa_id_corte_id_linea_fkey`: `FOREIGN KEY (empresa_id, corte_id, linea) REFERENCES mfg_corte_tela(empresa_id, corte_id, linea)`
- `mfg_corte_merma_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `mfg_corte_merma_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `mfg_corte_merma_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_mfg_corte_merma`, `modulo_activo`

## `mfg_corte_tela`

Capa: modulo · módulo: corte · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `corte_id` | uuid | no |  |
| `linea` | integer | no |  |
| `componente` | text | no |  |
| `item_id` | uuid | no |  |
| `partida` | text | sí |  |
| `programado` | numeric(12,3) | no |  |

Restricciones:

- `mfg_corte_tela_componente_check`: `CHECK ((componente ~ '^[A-Z0-9 ]{2,20}$'::text))`
- `mfg_corte_tela_linea_check`: `CHECK (((linea >= 1) AND (linea <= 20)))`
- `mfg_corte_tela_partida_check`: `CHECK ((partida ~ '^[A-Z0-9-]{1,20}$'::text))`
- `mfg_corte_tela_programado_check`: `CHECK ((programado > (0)::numeric))`
- `mfg_corte_tela_empresa_id_corte_id_fkey`: `FOREIGN KEY (empresa_id, corte_id) REFERENCES mfg_corte(empresa_id, documento_id)`
- `mfg_corte_tela_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `mfg_corte_tela_pkey`: `PRIMARY KEY (empresa_id, corte_id, linea)`
- `mfg_corte_tela_empresa_id_corte_id_componente_key`: `UNIQUE (empresa_id, corte_id, componente)`
- triggers: `auditar_mfg_corte_tela`, `modulo_activo`

## `mfg_tendido`

Capa: modulo · módulo: corte · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `corte_id` | uuid | no |  |
| `linea` | integer | no |  |
| `fecha` | date | no |  |
| `kilos` | numeric(12,3) | no |  |
| `panos` | integer | no |  |
| `largo` | numeric(6,2) | no |  |
| `ancho` | numeric(4,2) | no |  |
| `piezas_pano` | integer | no |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `mfg_tendido_ancho_check`: `CHECK ((ancho > (0)::numeric))`
- `mfg_tendido_kilos_check`: `CHECK ((kilos > (0)::numeric))`
- `mfg_tendido_largo_check`: `CHECK ((largo > (0)::numeric))`
- `mfg_tendido_panos_check`: `CHECK (((panos >= 1) AND (panos <= 2000)))`
- `mfg_tendido_piezas_pano_check`: `CHECK (((piezas_pano >= 1) AND (piezas_pano <= 500)))`
- `mfg_tendido_empresa_id_corte_id_linea_fkey`: `FOREIGN KEY (empresa_id, corte_id, linea) REFERENCES mfg_corte_tela(empresa_id, corte_id, linea)`
- `mfg_tendido_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_mfg_tendido`, `modulo_activo`

## `est_aviso_config`

Capa: modulo · módulo: estudio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `por_correo` | boolean | no | `true` |
| `por_whatsapp` | boolean | no | `false` |
| `correos_generales` | text[] | no | `'{}'::text[]` |

Restricciones:

- `est_aviso_config_correos_generales_check`: `CHECK ((cardinality(correos_generales) <= 10))`
- `est_aviso_config_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `est_aviso_config_pkey`: `PRIMARY KEY (empresa_id)`
- triggers: `auditar_est_aviso_config`, `modulo_activo`

## `est_aviso_enviado`

Capa: modulo · módulo: estudio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `tercero_id` | uuid | no |  |
| `obligacion` | text | no |  |
| `periodo` | character(7) | no |  |
| `tipo` | text | no |  |
| `canal` | text | no |  |
| `destinatario` | text | no |  |
| `enviado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `est_aviso_enviado_canal_check`: `CHECK ((canal = ANY (ARRAY['correo'::text, 'whatsapp'::text])))`
- `est_aviso_enviado_destinatario_check`: `CHECK (((length(destinatario) >= 5) AND (length(destinatario) <= 120)))`
- `est_aviso_enviado_obligacion_check`: `CHECK ((obligacion = ANY (ARRAY['igv_renta'::text, 'plame'::text])))`
- `est_aviso_enviado_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `est_aviso_enviado_tipo_check`: `CHECK ((tipo = ANY (ARRAY['por_vencer'::text, 'vence_hoy'::text, 'vencida'::text])))`
- `est_aviso_enviado_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES est_cliente(empresa_id, tercero_id)`
- `est_aviso_enviado_pkey`: `PRIMARY KEY (empresa_id, tercero_id, obligacion, periodo, tipo, canal, destinatario)`
- triggers: `modulo_activo`

## `est_aviso_telefono`

Capa: modulo · módulo: estudio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `usuario_id` | uuid | no |  |
| `telefono` | text | no |  |

Restricciones:

- `est_aviso_telefono_telefono_check`: `CHECK ((telefono ~ '^[1-9][0-9]{7,14}$'::text))`
- `est_aviso_telefono_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `est_aviso_telefono_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES usuario(id)`
- `est_aviso_telefono_pkey`: `PRIMARY KEY (empresa_id, usuario_id)`
- triggers: `auditar_est_aviso_telefono`, `modulo_activo`

## `est_clave_sol`

Capa: modulo · módulo: estudio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `tercero_id` | uuid | no |  |
| `usuario_sol` | text | no |  |
| `clave_sol` | bytea | no |  |
| `actualizado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `actualizado_por` | uuid | no |  |

Restricciones:

- `est_clave_sol_usuario_sol_check`: `CHECK ((usuario_sol ~ '^[A-Z0-9]{3,20}$'::text))`
- `est_clave_sol_actualizado_por_fkey`: `FOREIGN KEY (actualizado_por) REFERENCES usuario(id)`
- `est_clave_sol_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES est_cliente(empresa_id, tercero_id)`
- `est_clave_sol_pkey`: `PRIMARY KEY (empresa_id, tercero_id)`
- triggers: `modulo_activo`

## `est_cliente`

Capa: modulo · módulo: estudio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `tercero_id` | uuid | no |  |
| `regimen` | text | no |  |
| `buen_contribuyente` | boolean | no | `false` |
| `obligaciones` | text[] | no |  |
| `responsable_id` | uuid | sí |  |
| `honorario` | numeric(12,2) | sí |  |
| `activo` | boolean | no | `true` |

Restricciones:

- `est_cliente_check`: `CHECK (((regimen <> 'nrus'::text) OR (NOT ('igv_renta'::text = ANY (obligaciones)))))`
- `est_cliente_honorario_check`: `CHECK ((honorario > (0)::numeric))`
- `est_cliente_nrus_registros`: `CHECK (((regimen <> 'nrus'::text) OR (NOT ('registros'::text = ANY (obligaciones)))))`
- `est_cliente_obligaciones_check`: `CHECK ((((cardinality(obligaciones) >= 1) AND (cardinality(obligaciones) <= 3)) AND (obligaciones <@ ARRAY['igv_renta'::text, 'plame'::text, 'registros'::text])))`
- `est_cliente_regimen_check`: `CHECK ((regimen = ANY (ARRAY['general'::text, 'mype'::text, 'especial'::text, 'nrus'::text])))`
- `est_cliente_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `est_cliente_responsable_id_fkey`: `FOREIGN KEY (responsable_id) REFERENCES usuario(id)`
- `est_cliente_pkey`: `PRIMARY KEY (empresa_id, tercero_id)`
- triggers: `auditar_est_cliente`, `modulo_activo`

## `est_declaracion`

Capa: modulo · módulo: estudio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `tercero_id` | uuid | no |  |
| `obligacion` | text | no |  |
| `periodo` | character(7) | no |  |
| `presentada` | date | no |  |
| `numero_orden` | text | no |  |
| `pagado` | numeric(14,2) | no |  |
| `registrado_por` | uuid | no |  |

Restricciones:

- `est_declaracion_numero_orden_check`: `CHECK ((numero_orden ~ '^[0-9]{6,12}$'::text))`
- `est_declaracion_obligacion_check`: `CHECK ((obligacion = ANY (ARRAY['igv_renta'::text, 'plame'::text, 'registros'::text])))`
- `est_declaracion_pagado_check`: `CHECK ((pagado >= (0)::numeric))`
- `est_declaracion_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `est_declaracion_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES est_cliente(empresa_id, tercero_id)`
- `est_declaracion_registrado_por_fkey`: `FOREIGN KEY (registrado_por) REFERENCES usuario(id)`
- `est_declaracion_pkey`: `PRIMARY KEY (empresa_id, tercero_id, obligacion, periodo)`
- triggers: `auditar_est_declaracion`, `modulo_activo`

## `est_honorario`

Capa: modulo · módulo: estudio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `tercero_id` | uuid | no |  |
| `comprobante` | text | no |  |
| `fecha` | date | no |  |
| `vencimiento` | date | sí |  |
| `moneda` | character(3) | no |  |
| `importe` | numeric(14,2) | no |  |
| `referencia_id` | uuid | sí |  |
| `detraccion` | numeric(14,2) | no | `0` |
| `cobrado` | numeric(14,2) | no | `0` |
| `detraccion_cobrada` | numeric(14,2) | no | `0` |

Restricciones:

- `est_honorario_cobrado_check`: `CHECK ((cobrado >= (0)::numeric))`
- `est_honorario_comprobante_check`: `CHECK (((length(comprobante) >= 3) AND (length(comprobante) <= 20)))`
- `est_honorario_detraccion_check`: `CHECK ((detraccion >= (0)::numeric))`
- `est_honorario_detraccion_cobrada_check`: `CHECK ((detraccion_cobrada >= (0)::numeric))`
- `est_honorario_importe_check`: `CHECK ((importe <> (0)::numeric))`
- `est_honorario_moneda_check`: `CHECK ((moneda = ANY (ARRAY['PEN'::bpchar, 'USD'::bpchar])))`
- `est_honorario_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `est_honorario_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES est_cliente(empresa_id, tercero_id)`
- `est_honorario_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_est_honorario`, `modulo_activo`

## `est_prorroga`

Capa: modulo · módulo: estudio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `tercero_id` | uuid | no |  |
| `obligacion` | text | no |  |
| `periodo` | character(7) | no |  |
| `vence` | date | no |  |
| `base_legal` | text | no |  |
| `registrado_por` | uuid | no |  |

Restricciones:

- `est_prorroga_base_legal_check`: `CHECK (((length(base_legal) >= 5) AND (length(base_legal) <= 200)))`
- `est_prorroga_obligacion_check`: `CHECK ((obligacion = ANY (ARRAY['igv_renta'::text, 'plame'::text, 'registros'::text])))`
- `est_prorroga_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `est_prorroga_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES est_cliente(empresa_id, tercero_id)`
- `est_prorroga_registrado_por_fkey`: `FOREIGN KEY (registrado_por) REFERENCES usuario(id)`
- `est_prorroga_pkey`: `PRIMARY KEY (empresa_id, tercero_id, obligacion, periodo)`
- triggers: `auditar_est_prorroga`, `modulo_activo`

## `est_tarea`

Capa: modulo · módulo: estudio · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `tercero_id` | uuid | sí |  |
| `titulo` | text | no |  |
| `detalle` | text | sí |  |
| `responsable_id` | uuid | no |  |
| `vence` | date | no |  |
| `estado` | text | no | `'pendiente'::text` |
| `hecha_en` | date | sí |  |
| `creada_por` | uuid | no |  |

Restricciones:

- `est_tarea_check`: `CHECK (((estado = 'hecha'::text) = (hecha_en IS NOT NULL)))`
- `est_tarea_detalle_check`: `CHECK (((length(detalle) >= 1) AND (length(detalle) <= 1000)))`
- `est_tarea_estado_check`: `CHECK ((estado = ANY (ARRAY['pendiente'::text, 'hecha'::text])))`
- `est_tarea_titulo_check`: `CHECK (((length(titulo) >= 3) AND (length(titulo) <= 120)))`
- `est_tarea_creada_por_fkey`: `FOREIGN KEY (creada_por) REFERENCES usuario(id)`
- `est_tarea_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES est_cliente(empresa_id, tercero_id)`
- `est_tarea_responsable_id_fkey`: `FOREIGN KEY (responsable_id) REFERENCES usuario(id)`
- `est_tarea_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_est_tarea`, `modulo_activo`

## `mfg_avance`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `op_id` | uuid | no |  |
| `etapa` | text | no |  |
| `fecha` | date | no |  |
| `entra` | numeric(14,3) | no | `0` |
| `sale` | numeric(14,3) | no | `0` |
| `merma` | numeric(14,3) | no | `0` |
| `segunda` | numeric(14,3) | no | `0` |
| `guia` | text | sí |  |
| `observacion` | text | sí |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |
| `inspeccion_id` | uuid | sí |  |

Restricciones:

- `mfg_avance_check`: `CHECK (((((entra + sale) + merma) + segunda) > (0)::numeric))`
- `mfg_avance_entra_check`: `CHECK ((entra >= (0)::numeric))`
- `mfg_avance_guia_check`: `CHECK ((guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'::text))`
- `mfg_avance_merma_check`: `CHECK ((merma >= (0)::numeric))`
- `mfg_avance_observacion_check`: `CHECK (((length(observacion) >= 2) AND (length(observacion) <= 200)))`
- `mfg_avance_sale_check`: `CHECK ((sale >= (0)::numeric))`
- `mfg_avance_segunda_check`: `CHECK ((segunda >= (0)::numeric))`
- `mfg_avance_empresa_id_inspeccion_id_fkey`: `FOREIGN KEY (empresa_id, inspeccion_id) REFERENCES mfg_inspeccion(empresa_id, id)`
- `mfg_avance_empresa_id_op_id_etapa_fkey`: `FOREIGN KEY (empresa_id, op_id, etapa) REFERENCES mfg_op_etapa(empresa_id, op_id, etapa)`
- `mfg_avance_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_mfg_avance`, `modulo_activo`

## `mfg_clausula_taller`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `orden` | integer | no |  |
| `texto` | text | no |  |

Restricciones:

- `mfg_clausula_taller_orden_check`: `CHECK (((orden >= 1) AND (orden <= 30)))`
- `mfg_clausula_taller_texto_check`: `CHECK (((length(texto) >= 5) AND (length(texto) <= 300)))`
- `mfg_clausula_taller_pkey`: `PRIMARY KEY (empresa_id, orden)`
- triggers: `auditar_mfg_clausula_taller`, `modulo_activo`

## `mfg_descuento_taller`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `base` | text | no |  |
| `valor` | numeric(12,4) | sí |  |
| `moneda` | character(3) | sí |  |
| `con_tolerancia` | boolean | no | `false` |

Restricciones:

- `mfg_descuento_taller_base_check`: `CHECK ((base = ANY (ARRAY['prenda'::text, 'fob'::text])))`
- `mfg_descuento_taller_check`: `CHECK (((base = 'prenda'::text) = ((valor IS NOT NULL) AND (moneda IS NOT NULL))))`
- `mfg_descuento_taller_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9_]{2,15}$'::text))`
- `mfg_descuento_taller_moneda_check`: `CHECK ((moneda = ANY (ARRAY['PEN'::bpchar, 'USD'::bpchar])))`
- `mfg_descuento_taller_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 80)))`
- `mfg_descuento_taller_valor_check`: `CHECK ((valor > (0)::numeric))`
- `mfg_descuento_taller_pkey`: `PRIMARY KEY (empresa_id, codigo)`
- triggers: `auditar_mfg_descuento_taller`, `modulo_activo`

## `mfg_etapa`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `orden` | integer | no |  |

Restricciones:

- `mfg_etapa_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9_]{2,15}$'::text))`
- `mfg_etapa_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 40)))`
- `mfg_etapa_orden_check`: `CHECK (((orden >= 1) AND (orden <= 200)))`
- `mfg_etapa_pkey`: `PRIMARY KEY (empresa_id, codigo)`
- `mfg_etapa_empresa_id_orden_key`: `UNIQUE (empresa_id, orden)`
- triggers: `auditar_mfg_etapa`, `modulo_activo`

## `mfg_ingreso_parcial`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `op_id` | uuid | no |  |
| `fecha` | date | no |  |
| `almacen` | text | no |  |
| `cantidad` | numeric(14,3) | no |  |
| `costo` | numeric(14,2) | no |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `mfg_ingreso_parcial_almacen_check`: `CHECK ((almacen ~ '^[A-Z0-9_-]{1,20}$'::text))`
- `mfg_ingreso_parcial_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
- `mfg_ingreso_parcial_costo_check`: `CHECK ((costo > (0)::numeric))`
- `mfg_ingreso_parcial_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `mfg_ingreso_parcial_empresa_id_op_id_fkey`: `FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)`
- `mfg_ingreso_parcial_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_mfg_ingreso_parcial`, `modulo_activo`

## `mfg_liquidacion`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `op_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `fecha` | date | no |  |
| `buenas` | numeric(14,3) | no |  |
| `segundas` | numeric(14,3) | no |  |
| `merma` | numeric(14,3) | no |  |
| `minutos` | numeric(12,1) | no |  |
| `almacen` | text | sí |  |
| `material` | numeric(14,2) | no |  |
| `mano_obra` | numeric(14,2) | no |  |
| `servicio` | numeric(14,2) | no |  |
| `cif_variable` | numeric(14,2) | no |  |
| `cif_fijo` | numeric(14,2) | no |  |
| `observacion` | text | sí |  |
| `parcial_cantidad` | numeric(14,3) | no | `0` |
| `parcial_costo` | numeric(14,2) | no | `0` |
| `segundas_item_id` | uuid | sí |  |
| `segundas_almacen` | text | sí |  |

Restricciones:

- `mfg_liquidacion_buenas_check`: `CHECK ((buenas > (0)::numeric))`
- `mfg_liquidacion_merma_check`: `CHECK ((merma >= (0)::numeric))`
- `mfg_liquidacion_minutos_check`: `CHECK ((minutos >= (0)::numeric))`
- `mfg_liquidacion_observacion_check`: `CHECK (((length(observacion) >= 2) AND (length(observacion) <= 300)))`
- `mfg_liquidacion_parcial_cantidad_check`: `CHECK ((parcial_cantidad >= (0)::numeric))`
- `mfg_liquidacion_parcial_costo_check`: `CHECK ((parcial_costo >= (0)::numeric))`
- `mfg_liquidacion_segundas_almacen_check`: `CHECK ((segundas_almacen ~ '^[A-Z0-9_-]{1,20}$'::text))`
- `mfg_liquidacion_segundas_check`: `CHECK ((segundas >= (0)::numeric))`
- `mfg_liquidacion_segundas_ingreso_check`: `CHECK (((segundas_item_id IS NULL) = (segundas_almacen IS NULL)))`
- `mfg_liquidacion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `mfg_liquidacion_empresa_id_op_id_fkey`: `FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)`
- `mfg_liquidacion_segundas_item_fkey`: `FOREIGN KEY (empresa_id, segundas_item_id) REFERENCES item(empresa_id, id)`
- `mfg_liquidacion_pkey`: `PRIMARY KEY (empresa_id, op_id)`
- `mfg_liquidacion_empresa_id_documento_id_key`: `UNIQUE (empresa_id, documento_id)`
- triggers: `auditar_mfg_liquidacion`, `modulo_activo`

## `mfg_mano_obra`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `periodo` | character(7) | no |  |
| `importe` | numeric(14,2) | no |  |
| `minutos` | numeric(12,1) | no |  |
| `costo_minuto` | numeric(14,6) | no |  |
| `minutos_sin_op` | numeric(12,1) | no |  |
| `sin_op` | numeric(14,2) | no |  |
| `observacion` | text | sí |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `mfg_mano_obra_costo_minuto_check`: `CHECK ((costo_minuto > (0)::numeric))`
- `mfg_mano_obra_importe_check`: `CHECK ((importe > (0)::numeric))`
- `mfg_mano_obra_minutos_check`: `CHECK ((minutos > (0)::numeric))`
- `mfg_mano_obra_minutos_sin_op_check`: `CHECK ((minutos_sin_op >= (0)::numeric))`
- `mfg_mano_obra_observacion_check`: `CHECK (((length(observacion) >= 2) AND (length(observacion) <= 300)))`
- `mfg_mano_obra_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `mfg_mano_obra_sin_op_check`: `CHECK ((sin_op >= (0)::numeric))`
- `mfg_mano_obra_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `mfg_mano_obra_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `mfg_mano_obra_empresa_id_periodo_key`: `UNIQUE (empresa_id, periodo)`
- triggers: `auditar_mfg_mano_obra`, `modulo_activo`

## `mfg_mano_obra_op`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `op_id` | uuid | no |  |
| `minutos` | numeric(12,1) | no |  |
| `importe` | numeric(14,2) | no |  |

Restricciones:

- `mfg_mano_obra_op_importe_check`: `CHECK ((importe >= (0)::numeric))`
- `mfg_mano_obra_op_minutos_check`: `CHECK ((minutos > (0)::numeric))`
- `mfg_mano_obra_op_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES mfg_mano_obra(empresa_id, documento_id)`
- `mfg_mano_obra_op_empresa_id_op_id_fkey`: `FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)`
- `mfg_mano_obra_op_pkey`: `PRIMARY KEY (empresa_id, documento_id, op_id)`
- triggers: `auditar_mfg_mano_obra_op`, `modulo_activo`

## `mfg_minutos`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `fecha` | date | no |  |
| `etapa` | text | no |  |
| `linea` | text | sí |  |
| `trabajador` | text | no |  |
| `tipo` | text | sí |  |
| `op_id` | uuid | sí |  |
| `minutos` | numeric(6,1) | no |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `mfg_minutos_linea_check`: `CHECK ((linea ~ '^[A-Z0-9 -]{1,15}$'::text))`
- `mfg_minutos_minutos_check`: `CHECK (((minutos > (0)::numeric) AND (minutos <= (1440)::numeric)))`
- `mfg_minutos_tipo_check`: `CHECK (((length(tipo) >= 2) AND (length(tipo) <= 20)))`
- `mfg_minutos_trabajador_check`: `CHECK ((trabajador ~ '^[A-Z0-9-]{1,15}$'::text))`
- `mfg_minutos_empresa_id_etapa_fkey`: `FOREIGN KEY (empresa_id, etapa) REFERENCES mfg_etapa(empresa_id, codigo)`
- `mfg_minutos_empresa_id_op_id_fkey`: `FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)`
- `mfg_minutos_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_mfg_minutos`, `modulo_activo`

## `mfg_op`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `cantidad` | numeric(14,3) | no |  |
| `fecha` | date | no |  |
| `entrega` | date | no |  |
| `pedido` | text | sí |  |
| `estado` | text | no | `'abierta'::text` |
| `objeto_costo_id` | uuid | no |  |
| `motivo_anulacion` | text | sí |  |

Restricciones:

- `mfg_op_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
- `mfg_op_check`: `CHECK ((entrega >= fecha))`
- `mfg_op_check1`: `CHECK (((estado = 'anulada'::text) = (motivo_anulacion IS NOT NULL)))`
- `mfg_op_estado_check`: `CHECK ((estado = ANY (ARRAY['abierta'::text, 'en_proceso'::text, 'terminada'::text, 'liquidada'::text, 'anulada'::text])))`
- `mfg_op_motivo_anulacion_check`: `CHECK (((length(motivo_anulacion) >= 3) AND (length(motivo_anulacion) <= 300)))`
- `mfg_op_pedido_check`: `CHECK (((length(pedido) >= 1) AND (length(pedido) <= 40)))`
- `mfg_op_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `mfg_op_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `mfg_op_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `mfg_op_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_mfg_op`, `modulo_activo`

## `mfg_op_etapa`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `op_id` | uuid | no |  |
| `orden` | integer | no |  |
| `etapa` | text | no |  |
| `destino` | text | no |  |
| `tercero_id` | uuid | sí |  |

Restricciones:

- `mfg_op_etapa_check`: `CHECK (((destino = 'tercero'::text) = (tercero_id IS NOT NULL)))`
- `mfg_op_etapa_destino_check`: `CHECK ((destino = ANY (ARRAY['planta'::text, 'tercero'::text])))`
- `mfg_op_etapa_orden_check`: `CHECK (((orden >= 1) AND (orden <= 20)))`
- `mfg_op_etapa_empresa_id_etapa_fkey`: `FOREIGN KEY (empresa_id, etapa) REFERENCES mfg_etapa(empresa_id, codigo)`
- `mfg_op_etapa_empresa_id_op_id_fkey`: `FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)`
- `mfg_op_etapa_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `mfg_op_etapa_pkey`: `PRIMARY KEY (empresa_id, op_id, orden)`
- `mfg_op_etapa_empresa_id_op_id_etapa_key`: `UNIQUE (empresa_id, op_id, etapa)`
- triggers: `auditar_mfg_op_etapa`, `modulo_activo`

## `mfg_op_material`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `op_id` | uuid | no |  |
| `linea` | integer | no |  |
| `item_id` | uuid | no |  |
| `cantidad` | numeric(14,4) | no |  |

Restricciones:

- `mfg_op_material_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
- `mfg_op_material_linea_check`: `CHECK (((linea >= 1) AND (linea <= 100)))`
- `mfg_op_material_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `mfg_op_material_empresa_id_op_id_fkey`: `FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)`
- `mfg_op_material_pkey`: `PRIMARY KEY (empresa_id, op_id, linea)`
- `mfg_op_material_empresa_id_op_id_item_id_key`: `UNIQUE (empresa_id, op_id, item_id)`
- triggers: `auditar_mfg_op_material`, `modulo_activo`

## `mfg_op_talla`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `op_id` | uuid | no |  |
| `color` | text | no |  |
| `talla` | text | no |  |
| `cantidad` | integer | no |  |

Restricciones:

- `mfg_op_talla_cantidad_check`: `CHECK ((cantidad > 0))`
- `mfg_op_talla_color_check`: `CHECK (((length(color) >= 1) AND (length(color) <= 40)))`
- `mfg_op_talla_talla_check`: `CHECK (((length(talla) >= 1) AND (length(talla) <= 10)))`
- `mfg_op_talla_empresa_id_op_id_fkey`: `FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)`
- `mfg_op_talla_pkey`: `PRIMARY KEY (empresa_id, op_id, color, talla)`
- triggers: `auditar_mfg_op_talla`, `modulo_activo`

## `mfg_orden_servicio`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `op_id` | uuid | no |  |
| `etapa` | text | no |  |
| `tercero_id` | uuid | no |  |
| `fecha` | date | no |  |
| `servicio` | text | no |  |
| `moneda` | character(3) | no |  |
| `precio` | numeric(12,4) | no |  |
| `precio_fob` | numeric(12,4) | sí |  |
| `tolerancia` | numeric(5,2) | no | `1` |
| `condicion_pago` | text | no |  |
| `lugar_entrega` | text | no |  |
| `entrega_desde` | date | no |  |
| `entrega_hasta` | date | no |  |
| `observacion` | text | sí |  |
| `estado` | text | no | `'emitida'::text` |
| `motivo_anulacion` | text | sí |  |

Restricciones:

- `mfg_orden_servicio_check`: `CHECK (((entrega_hasta >= entrega_desde) AND (entrega_desde >= fecha)))`
- `mfg_orden_servicio_check1`: `CHECK (((estado = 'anulada'::text) = (motivo_anulacion IS NOT NULL)))`
- `mfg_orden_servicio_condicion_pago_check`: `CHECK (((length(condicion_pago) >= 3) AND (length(condicion_pago) <= 60)))`
- `mfg_orden_servicio_estado_check`: `CHECK ((estado = ANY (ARRAY['emitida'::text, 'liquidada'::text, 'anulada'::text])))`
- `mfg_orden_servicio_lugar_entrega_check`: `CHECK (((length(lugar_entrega) >= 3) AND (length(lugar_entrega) <= 120)))`
- `mfg_orden_servicio_moneda_check`: `CHECK ((moneda = ANY (ARRAY['PEN'::bpchar, 'USD'::bpchar])))`
- `mfg_orden_servicio_motivo_anulacion_check`: `CHECK (((length(motivo_anulacion) >= 3) AND (length(motivo_anulacion) <= 300)))`
- `mfg_orden_servicio_observacion_check`: `CHECK (((length(observacion) >= 2) AND (length(observacion) <= 200)))`
- `mfg_orden_servicio_precio_check`: `CHECK ((precio > (0)::numeric))`
- `mfg_orden_servicio_precio_fob_check`: `CHECK ((precio_fob > (0)::numeric))`
- `mfg_orden_servicio_servicio_check`: `CHECK (((length(servicio) >= 3) AND (length(servicio) <= 80)))`
- `mfg_orden_servicio_tolerancia_check`: `CHECK (((tolerancia >= (0)::numeric) AND (tolerancia < (100)::numeric)))`
- `mfg_orden_servicio_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `mfg_orden_servicio_empresa_id_op_id_etapa_fkey`: `FOREIGN KEY (empresa_id, op_id, etapa) REFERENCES mfg_op_etapa(empresa_id, op_id, etapa)`
- `mfg_orden_servicio_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `mfg_orden_servicio_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- índice `mfg_orden_servicio_vigente`: `CREATE UNIQUE INDEX mfg_orden_servicio_vigente ON public.mfg_orden_servicio USING btree (empresa_id, op_id, etapa) WHERE (estado <> 'anulada'::text)`
- triggers: `auditar_mfg_orden_servicio`, `modulo_activo`

## `mfg_orden_servicio_descuento`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `cantidad` | integer | no |  |
| `cobradas` | integer | no |  |
| `valor` | numeric(12,4) | no |  |
| `importe` | numeric(14,2) | no |  |

Restricciones:

- `mfg_orden_servicio_descuento_cantidad_check`: `CHECK ((cantidad > 0))`
- `mfg_orden_servicio_descuento_check`: `CHECK (((cobradas >= 0) AND (cobradas <= cantidad)))`
- `mfg_orden_servicio_descuento_importe_check`: `CHECK ((importe >= (0)::numeric))`
- `mfg_orden_servicio_descuento_valor_check`: `CHECK ((valor > (0)::numeric))`
- `mfg_orden_servicio_descuento_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES mfg_orden_servicio_liquidacion(empresa_id, orden_id)`
- `mfg_orden_servicio_descuento_pkey`: `PRIMARY KEY (empresa_id, orden_id, codigo)`
- triggers: `auditar_mfg_orden_servicio_descuento`, `modulo_activo`

## `mfg_orden_servicio_factura`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `linea` | integer | no |  |
| `orden_id` | uuid | no |  |
| `comprobante` | text | no |  |
| `fecha` | date | no |  |
| `moneda` | character(3) | no |  |
| `importe` | numeric(14,2) | no |  |

Restricciones:

- `mfg_orden_servicio_factura_moneda_check`: `CHECK ((moneda = ANY (ARRAY['PEN'::bpchar, 'USD'::bpchar])))`
- `mfg_orden_servicio_factura_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `mfg_orden_servicio_factura_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES mfg_orden_servicio(empresa_id, documento_id)`
- `mfg_orden_servicio_factura_pkey`: `PRIMARY KEY (empresa_id, documento_id, linea)`
- triggers: `auditar_mfg_orden_servicio_factura`, `modulo_activo`

## `mfg_orden_servicio_liquidacion`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `fecha` | date | no |  |
| `enviadas` | numeric(14,3) | no |  |
| `recibidas` | numeric(14,3) | no |  |
| `bruto` | numeric(14,2) | no |  |
| `descuentos` | numeric(14,2) | no |  |
| `neto` | numeric(14,2) | no |  |

Restricciones:

- `mfg_orden_servicio_liquidacion_bruto_check`: `CHECK ((bruto >= (0)::numeric))`
- `mfg_orden_servicio_liquidacion_check`: `CHECK ((neto = (bruto - descuentos)))`
- `mfg_orden_servicio_liquidacion_descuentos_check`: `CHECK ((descuentos >= (0)::numeric))`
- `mfg_orden_servicio_liquidacion_enviadas_check`: `CHECK ((enviadas > (0)::numeric))`
- `mfg_orden_servicio_liquidacion_neto_check`: `CHECK ((neto >= (0)::numeric))`
- `mfg_orden_servicio_liquidacion_recibidas_check`: `CHECK ((recibidas >= (0)::numeric))`
- `mfg_orden_servicio_liquidacion_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES mfg_orden_servicio(empresa_id, documento_id)`
- `mfg_orden_servicio_liquidacion_pkey`: `PRIMARY KEY (empresa_id, orden_id)`
- triggers: `auditar_mfg_orden_servicio_liquidacion`, `modulo_activo`

## `mfg_paquete`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `op_id` | uuid | no |  |
| `numero` | integer | no |  |
| `color` | text | no |  |
| `talla` | text | no |  |
| `desde` | integer | no |  |
| `hasta` | integer | no |  |
| `cantidad` | integer | no |  |
| `partida` | text | sí |  |
| `fecha` | date | no |  |

Restricciones:

- `mfg_paquete_check`: `CHECK (((hasta >= desde) AND (cantidad = ((hasta - desde) + 1))))`
- `mfg_paquete_desde_check`: `CHECK ((desde >= 1))`
- `mfg_paquete_numero_check`: `CHECK (((numero >= 1) AND (numero <= 9999)))`
- `mfg_paquete_partida_check`: `CHECK ((partida ~ '^[A-Z0-9-]{1,20}$'::text))`
- `mfg_paquete_empresa_id_op_id_color_talla_fkey`: `FOREIGN KEY (empresa_id, op_id, color, talla) REFERENCES mfg_op_talla(empresa_id, op_id, color, talla)`
- `mfg_paquete_pkey`: `PRIMARY KEY (empresa_id, op_id, numero)`
- `mfg_paquete_empresa_id_op_id_desde_key`: `UNIQUE (empresa_id, op_id, desde)`
- triggers: `auditar_mfg_paquete`, `modulo_activo`

## `mfg_paquete_taller`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `orden_id` | uuid | no |  |
| `op_id` | uuid | no |  |
| `numero` | integer | no |  |
| `envio_id` | uuid | no |  |
| `devolucion_id` | uuid | sí |  |
| `buenas` | integer | sí |  |
| `segunda` | integer | sí |  |
| `merma` | integer | sí |  |

Restricciones:

- `mfg_paquete_taller_buenas_check`: `CHECK ((buenas >= 0))`
- `mfg_paquete_taller_check`: `CHECK ((((devolucion_id IS NULL) = (buenas IS NULL)) AND ((buenas IS NULL) = (segunda IS NULL)) AND ((segunda IS NULL) = (merma IS NULL))))`
- `mfg_paquete_taller_merma_check`: `CHECK ((merma >= 0))`
- `mfg_paquete_taller_segunda_check`: `CHECK ((segunda >= 0))`
- `mfg_paquete_taller_empresa_id_devolucion_id_fkey`: `FOREIGN KEY (empresa_id, devolucion_id) REFERENCES mfg_avance(empresa_id, id)`
- `mfg_paquete_taller_empresa_id_envio_id_fkey`: `FOREIGN KEY (empresa_id, envio_id) REFERENCES mfg_avance(empresa_id, id)`
- `mfg_paquete_taller_empresa_id_op_id_numero_fkey`: `FOREIGN KEY (empresa_id, op_id, numero) REFERENCES mfg_paquete(empresa_id, op_id, numero)`
- `mfg_paquete_taller_empresa_id_orden_id_fkey`: `FOREIGN KEY (empresa_id, orden_id) REFERENCES mfg_orden_servicio(empresa_id, documento_id)`
- `mfg_paquete_taller_pkey`: `PRIMARY KEY (empresa_id, orden_id, numero)`
- triggers: `auditar_mfg_paquete_taller`, `modulo_activo`

## `mfg_proceso`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `documento_id` | uuid | no |  |
| `fecha` | date | no |  |
| `op_id` | uuid | no |  |
| `etapa` | text | no |  |
| `importe` | numeric(14,2) | no |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `mfg_proceso_etapa_check`: `CHECK ((etapa = ANY (ARRAY['corte'::text, 'proceso'::text])))`
- `mfg_proceso_importe_check`: `CHECK ((importe <> (0)::numeric))`
- `mfg_proceso_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `mfg_proceso_empresa_id_op_id_fkey`: `FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)`
- `mfg_proceso_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_mfg_proceso`, `modulo_activo`

## `mfg_requerimiento`

Capa: modulo · módulo: manufactura · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `evento_id` | uuid | no |  |
| `pedido_id` | uuid | no |  |
| `pedido` | text | no |  |
| `po` | text | sí |  |
| `cliente_id` | uuid | sí |  |
| `estilo` | text | no |  |
| `descripcion` | text | no |  |
| `destino` | text | no |  |
| `entrega` | date | no |  |
| `lineas` | jsonb | no |  |
| `op_id` | uuid | sí |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `mfg_requerimiento_destino_check`: `CHECK ((destino = ANY (ARRAY['planta'::text, 'tercero'::text])))`
- `mfg_requerimiento_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `mfg_requerimiento_empresa_id_op_id_fkey`: `FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)`
- `mfg_requerimiento_pkey`: `PRIMARY KEY (empresa_id, id)`
- `mfg_requerimiento_empresa_id_evento_id_key`: `UNIQUE (empresa_id, evento_id)`
- `mfg_requerimiento_empresa_id_op_id_key`: `UNIQUE (empresa_id, op_id)`
- triggers: `auditar_mfg_requerimiento`, `modulo_activo`

## `mpt_cierre`

Capa: modulo · módulo: mi_puesto · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `fecha` | date | no |  |
| `efectivo` | numeric(12,2) | no |  |
| `billetera` | numeric(12,2) | no |  |
| `compras` | numeric(12,2) | no |  |
| `kg_comprados` | numeric(10,2) | sí |  |
| `precio_kg` | numeric(10,2) | sí |  |
| `kg_merma` | numeric(10,2) | sí |  |
| `subproductos` | numeric(12,2) | sí |  |
| `merma_soles` | numeric(12,2) | sí |  |
| `platos` | integer | sí |  |
| `anulado` | boolean | no | `false` |
| `motivo_anulacion` | text | sí |  |
| `creado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `mpt_cierre_billetera_check`: `CHECK ((billetera >= (0)::numeric))`
- `mpt_cierre_check`: `CHECK (((kg_merma IS NULL) OR (kg_merma < kg_comprados)))`
- `mpt_cierre_check1`: `CHECK ((anulado = (motivo_anulacion IS NOT NULL)))`
- `mpt_cierre_compras_check`: `CHECK ((compras >= (0)::numeric))`
- `mpt_cierre_efectivo_check`: `CHECK ((efectivo >= (0)::numeric))`
- `mpt_cierre_kg_comprados_check`: `CHECK ((kg_comprados > (0)::numeric))`
- `mpt_cierre_kg_merma_check`: `CHECK ((kg_merma >= (0)::numeric))`
- `mpt_cierre_merma_soles_check`: `CHECK ((merma_soles >= (0)::numeric))`
- `mpt_cierre_motivo_anulacion_check`: `CHECK (((length(motivo_anulacion) >= 5) AND (length(motivo_anulacion) <= 200)))`
- `mpt_cierre_platos_check`: `CHECK ((platos > 0))`
- `mpt_cierre_precio_kg_check`: `CHECK ((precio_kg > (0)::numeric))`
- `mpt_cierre_subproductos_check`: `CHECK ((subproductos >= (0)::numeric))`
- `mpt_cierre_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `mpt_cierre_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- índice `mpt_cierre_vigente`: `CREATE UNIQUE INDEX mpt_cierre_vigente ON public.mpt_cierre USING btree (empresa_id, fecha) WHERE (NOT anulado)`
- triggers: `auditar_mpt_cierre`, `modulo_activo`

## `mpt_config`

Capa: modulo · módulo: mi_puesto · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `nombre` | text | no |  |
| `rubro` | text | no |  |

Restricciones:

- `mpt_config_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 80)))`
- `mpt_config_rubro_check`: `CHECK ((rubro = ANY (ARRAY['polleria'::text, 'carnes'::text, 'verduras'::text, 'frutas'::text, 'abarrotes'::text, 'especeria'::text, 'menu'::text, 'bazar'::text])))`
- `mpt_config_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `mpt_config_pkey`: `PRIMARY KEY (empresa_id)`
- triggers: `auditar_mpt_config`, `modulo_activo`

## `mpt_deuda`

Capa: modulo · módulo: mi_puesto · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `persona_id` | uuid | no |  |
| `fecha` | date | no |  |
| `tipo` | text | no |  |
| `importe` | numeric(12,2) | no |  |
| `nota` | text | sí |  |
| `anulado` | boolean | no | `false` |
| `motivo_anulacion` | text | sí |  |
| `creado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `mpt_deuda_check`: `CHECK ((anulado = (motivo_anulacion IS NOT NULL)))`
- `mpt_deuda_importe_check`: `CHECK ((importe > (0)::numeric))`
- `mpt_deuda_motivo_anulacion_check`: `CHECK (((length(motivo_anulacion) >= 5) AND (length(motivo_anulacion) <= 200)))`
- `mpt_deuda_nota_check`: `CHECK (((length(nota) >= 1) AND (length(nota) <= 120)))`
- `mpt_deuda_tipo_check`: `CHECK ((tipo = ANY (ARRAY['deuda'::text, 'pago'::text])))`
- `mpt_deuda_empresa_id_persona_id_fkey`: `FOREIGN KEY (empresa_id, persona_id) REFERENCES mpt_persona(empresa_id, id)`
- `mpt_deuda_pkey`: `PRIMARY KEY (empresa_id, id)`
- índice `mpt_deuda_persona`: `CREATE INDEX mpt_deuda_persona ON public.mpt_deuda USING btree (empresa_id, persona_id)`
- triggers: `auditar_mpt_deuda`, `modulo_activo`

## `mpt_persona`

Capa: modulo · módulo: mi_puesto · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `tipo` | text | no |  |
| `nombre` | text | no |  |
| `telefono` | text | sí |  |
| `activo` | boolean | no | `true` |

Restricciones:

- `mpt_persona_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 60)))`
- `mpt_persona_telefono_check`: `CHECK ((telefono ~ '^[1-9][0-9]{7,14}$'::text))`
- `mpt_persona_tipo_check`: `CHECK ((tipo = ANY (ARRAY['cliente'::text, 'proveedor'::text])))`
- `mpt_persona_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `mpt_persona_pkey`: `PRIMARY KEY (empresa_id, id)`
- `mpt_persona_empresa_id_tipo_nombre_key`: `UNIQUE (empresa_id, tipo, nombre)`
- triggers: `auditar_mpt_persona`, `modulo_activo`

## `mpt_producto`

Capa: modulo · módulo: mi_puesto · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `nombre` | text | no |  |
| `estado` | text | no | `'hay'::text` |
| `activo` | boolean | no | `true` |

Restricciones:

- `mpt_producto_estado_check`: `CHECK ((estado = ANY (ARRAY['hay'::text, 'poco'::text, 'acabo'::text])))`
- `mpt_producto_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 60)))`
- `mpt_producto_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `mpt_producto_pkey`: `PRIMARY KEY (empresa_id, id)`
- `mpt_producto_empresa_id_nombre_key`: `UNIQUE (empresa_id, nombre)`
- triggers: `auditar_mpt_producto`, `modulo_activo`

## `pla_afp`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `afp` | text | no |  |
| `desde` | text | no |  |
| `comision_flujo` | numeric(6,4) | no |  |
| `prima` | numeric(6,4) | no |  |
| `tope_prima` | numeric(12,2) | no |  |

Restricciones:

- `pla_afp_afp_check`: `CHECK ((afp = ANY (ARRAY['HABITAT'::text, 'INTEGRA'::text, 'PRIMA'::text, 'PROFUTURO'::text])))`
- `pla_afp_comision_flujo_check`: `CHECK (((comision_flujo >= (0)::numeric) AND (comision_flujo < (1)::numeric)))`
- `pla_afp_desde_check`: `CHECK ((desde ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `pla_afp_prima_check`: `CHECK (((prima >= (0)::numeric) AND (prima < (1)::numeric)))`
- `pla_afp_tope_prima_check`: `CHECK ((tope_prima > (0)::numeric))`
- `pla_afp_pkey`: `PRIMARY KEY (empresa_id, afp, desde)`
- triggers: `auditar_pla_afp`, `modulo_activo`

## `pla_aviso_enviado`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `contrato_id` | uuid | no |  |
| `tipo` | text | no |  |
| `fecha` | date | no |  |
| `enviado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `destinatarios` | text[] | no |  |

Restricciones:

- `pla_aviso_enviado_tipo_check`: `CHECK ((tipo = ANY (ARRAY['vencido'::text, 'por_vencer'::text, 'vence_hoy'::text, 'sin_registro'::text, 'fin_prueba'::text, 'tope_cinco_anios'::text])))`
- `pla_aviso_enviado_empresa_id_contrato_id_fkey`: `FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)`
- `pla_aviso_enviado_pkey`: `PRIMARY KEY (empresa_id, contrato_id, tipo, fecha)`
- triggers: `modulo_activo`

## `pla_beneficio`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `tipo` | text | no |  |
| `periodo` | text | no |  |

Restricciones:

- `pla_beneficio_check`: `CHECK (((tipo = 'gratificacion'::text) = ("right"(periodo, 2) = ANY (ARRAY['07'::text, '12'::text]))))`
- `pla_beneficio_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(05|07|11|12)$'::text))`
- `pla_beneficio_tipo_check`: `CHECK ((tipo = ANY (ARRAY['gratificacion'::text, 'cts'::text])))`
- `pla_beneficio_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `pla_beneficio_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `pla_beneficio_empresa_id_tipo_periodo_key`: `UNIQUE (empresa_id, tipo, periodo)`
- triggers: `auditar_pla_beneficio`, `modulo_activo`

## `pla_beneficio_linea`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `contrato_id` | uuid | no |  |
| `meses` | integer | no |  |
| `dias` | integer | no |  |
| `computable` | numeric(12,2) | no |  |
| `importe` | numeric(12,2) | no |  |
| `bonificacion` | numeric(12,2) | no | `0` |
| `provisionado` | numeric(12,2) | no |  |
| `variables` | numeric(12,2) | no | `0` |

Restricciones:

- `pla_beneficio_linea_dias_check`: `CHECK (((dias >= 0) AND (dias <= 30)))`
- `pla_beneficio_linea_meses_check`: `CHECK (((meses >= 0) AND (meses <= 6)))`
- `pla_beneficio_linea_empresa_id_contrato_id_fkey`: `FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)`
- `pla_beneficio_linea_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES pla_beneficio(empresa_id, documento_id)`
- `pla_beneficio_linea_pkey`: `PRIMARY KEY (empresa_id, documento_id, contrato_id)`
- triggers: `auditar_pla_beneficio_linea`, `modulo_activo`

## `pla_cc_jornal`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `desde` | date | no |  |
| `categoria` | text | no |  |
| `jornal` | numeric(10,2) | no |  |
| `buc` | numeric(6,4) | no |  |
| `movilidad` | numeric(10,2) | no |  |

Restricciones:

- `pla_cc_jornal_buc_check`: `CHECK (((buc >= (0)::numeric) AND (buc < (1)::numeric)))`
- `pla_cc_jornal_categoria_check`: `CHECK ((categoria = ANY (ARRAY['operario'::text, 'oficial'::text, 'peon'::text])))`
- `pla_cc_jornal_jornal_check`: `CHECK ((jornal > (0)::numeric))`
- `pla_cc_jornal_movilidad_check`: `CHECK ((movilidad >= (0)::numeric))`
- `pla_cc_jornal_pkey`: `PRIMARY KEY (empresa_id, desde, categoria)`
- triggers: `auditar_pla_cc_jornal`, `modulo_activo`

## `pla_cc_linea`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `semana_id` | uuid | no |  |
| `contrato_id` | uuid | no |  |
| `categoria` | text | no |  |
| `dias` | numeric(3,1) | no |  |
| `jornal` | numeric(10,2) | no |  |
| `basico` | numeric(12,2) | no |  |
| `dominical` | numeric(12,2) | no |  |
| `buc` | numeric(12,2) | no |  |
| `horas_extra` | numeric(12,2) | no |  |
| `movilidad` | numeric(12,2) | no |  |
| `afecta` | numeric(12,2) | no |  |
| `onp` | numeric(12,2) | no |  |
| `afp` | numeric(12,2) | no |  |
| `conafovicer` | numeric(12,2) | no |  |
| `neto` | numeric(12,2) | no |  |
| `essalud` | numeric(12,2) | no |  |
| `capacitacion` | numeric(12,2) | no |  |
| `cts` | numeric(12,2) | no |  |
| `vacaciones` | numeric(12,2) | no |  |
| `gratificacion` | numeric(12,2) | no |  |
| `bonificacion` | numeric(12,2) | no | `0` |
| `renta5` | numeric(12,2) | no | `0` |
| `altura` | numeric(12,2) | no | `0` |
| `bae` | numeric(12,2) | no | `0` |
| `feriados` | numeric(12,2) | no | `0` |
| `asfalto` | numeric(12,2) | no | `0` |
| `nocturno` | numeric(12,2) | no | `0` |
| `agua` | numeric(12,2) | no | `0` |
| `escolaridad` | numeric(12,2) | no | `0` |
| `feriado_laborado` | numeric(12,2) | no | `0` |

Restricciones:

- `pla_cc_linea_empresa_id_contrato_id_fkey`: `FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)`
- `pla_cc_linea_empresa_id_semana_id_fkey`: `FOREIGN KEY (empresa_id, semana_id) REFERENCES pla_cc_semana(empresa_id, documento_id)`
- `pla_cc_linea_pkey`: `PRIMARY KEY (empresa_id, semana_id, contrato_id)`
- triggers: `auditar_pla_cc_linea`, `modulo_activo`

## `pla_cc_semana`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `obra_id` | uuid | no |  |
| `semana` | date | no |  |

Restricciones:

- `pla_cc_semana_semana_check`: `CHECK ((EXTRACT(isodow FROM semana) = (1)::numeric))`
- `pla_cc_semana_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `pla_cc_semana_empresa_id_obra_id_fkey`: `FOREIGN KEY (empresa_id, obra_id) REFERENCES pla_obra(empresa_id, id)`
- `pla_cc_semana_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `pla_cc_semana_empresa_id_obra_id_semana_key`: `UNIQUE (empresa_id, obra_id, semana)`
- triggers: `auditar_pla_cc_semana`, `modulo_activo`

## `pla_cc_tareo`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `obra_id` | uuid | no |  |
| `semana` | date | no |  |
| `contrato_id` | uuid | no |  |
| `dias` | numeric(3,1) | no |  |
| `horas_1` | numeric(5,2) | no | `0` |
| `horas_2` | numeric(5,2) | no | `0` |
| `dias_altura` | numeric(3,1) | no | `0` |
| `dias_asfalto` | numeric(3,1) | no | `0` |
| `feriados` | numeric(3,1) | no | `0` |
| `dias_nocturno` | numeric(3,1) | no | `0` |
| `dias_agua` | numeric(3,1) | no | `0` |
| `feriados_laborados` | numeric(3,1) | no | `0` |

Restricciones:

- `pla_cc_tareo_dias_agua_check`: `CHECK ((dias_agua >= (0)::numeric))`
- `pla_cc_tareo_dias_altura_check`: `CHECK ((dias_altura >= (0)::numeric))`
- `pla_cc_tareo_dias_asfalto_check`: `CHECK ((dias_asfalto >= (0)::numeric))`
- `pla_cc_tareo_dias_bonificados`: `CHECK (((dias_altura <= dias) AND (dias_asfalto <= dias)))`
- `pla_cc_tareo_dias_check`: `CHECK (((dias >= (0)::numeric) AND (dias <= (6)::numeric)))`
- `pla_cc_tareo_dias_nocturno_check`: `CHECK ((dias_nocturno >= (0)::numeric))`
- `pla_cc_tareo_feriados_check`: `CHECK (((feriados >= (0)::numeric) AND (feriados <= (2)::numeric)))`
- `pla_cc_tareo_feriados_laborados`: `CHECK ((feriados_laborados <= dias))`
- `pla_cc_tareo_feriados_laborados_check`: `CHECK ((feriados_laborados >= (0)::numeric))`
- `pla_cc_tareo_horas_1_check`: `CHECK (((horas_1 >= (0)::numeric) AND (horas_1 <= (12)::numeric)))`
- `pla_cc_tareo_horas_2_check`: `CHECK (((horas_2 >= (0)::numeric) AND (horas_2 <= (40)::numeric)))`
- `pla_cc_tareo_nocturno_agua`: `CHECK (((dias_nocturno <= dias) AND (dias_agua <= dias)))`
- `pla_cc_tareo_semana_check`: `CHECK ((EXTRACT(isodow FROM semana) = (1)::numeric))`
- `pla_cc_tareo_empresa_id_contrato_id_fkey`: `FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)`
- `pla_cc_tareo_empresa_id_obra_id_fkey`: `FOREIGN KEY (empresa_id, obra_id) REFERENCES pla_obra(empresa_id, id)`
- `pla_cc_tareo_pkey`: `PRIMARY KEY (empresa_id, obra_id, semana, contrato_id)`
- triggers: `auditar_pla_cc_tareo`, `modulo_activo`

## `pla_cc_tasa`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `desde` | date | no |  |
| `cts` | numeric(6,4) | no |  |
| `vacaciones` | numeric(6,4) | no |  |
| `gratificacion` | numeric(6,4) | no |  |
| `conafovicer` | numeric(6,4) | no |  |
| `capacitacion` | numeric(6,4) | no |  |
| `extra_1` | numeric(6,4) | no |  |
| `extra_2` | numeric(6,4) | no |  |
| `altura` | numeric(6,4) | no | `0.08` |
| `asfalto` | numeric(8,2) | no | `4.50` |
| `bae_equipo_mediano` | numeric(6,4) | no | `0.08` |
| `bae_equipo_pesado` | numeric(6,4) | no | `0.10` |
| `bae_electromecanico` | numeric(6,4) | no | `0.22` |
| `bae_soldador_6g` | numeric(6,4) | no | `0.25` |
| `bae_topografo` | numeric(6,4) | no | `0.09` |
| `nocturno` | numeric(6,4) | no | `0.20` |
| `agua` | numeric(6,4) | no | `0.20` |
| `escolaridad_jornales` | numeric(5,2) | no | `30` |
| `escolaridad_pago` | text | no | `'mensual'::text` |
| `escolaridad_mes` | smallint | no | `3` |
| `feriado_sobretasa` | numeric(6,4) | no | `1.00` |
| `feriado_buc` | numeric(6,4) | no | `0.10` |
| `feriado_bae` | numeric(6,4) | no | `0.25` |

Restricciones:

- `pla_cc_tasa_agua_check`: `CHECK (((agua >= (0)::numeric) AND (agua < (1)::numeric)))`
- `pla_cc_tasa_altura_check`: `CHECK (((altura >= (0)::numeric) AND (altura < (1)::numeric)))`
- `pla_cc_tasa_asfalto_check`: `CHECK ((asfalto >= (0)::numeric))`
- `pla_cc_tasa_bae_electromecanico_check`: `CHECK (((bae_electromecanico >= (0)::numeric) AND (bae_electromecanico < (1)::numeric)))`
- `pla_cc_tasa_bae_equipo_mediano_check`: `CHECK (((bae_equipo_mediano >= (0)::numeric) AND (bae_equipo_mediano < (1)::numeric)))`
- `pla_cc_tasa_bae_equipo_pesado_check`: `CHECK (((bae_equipo_pesado >= (0)::numeric) AND (bae_equipo_pesado < (1)::numeric)))`
- `pla_cc_tasa_bae_soldador_6g_check`: `CHECK (((bae_soldador_6g >= (0)::numeric) AND (bae_soldador_6g < (1)::numeric)))`
- `pla_cc_tasa_bae_topografo_check`: `CHECK (((bae_topografo >= (0)::numeric) AND (bae_topografo < (1)::numeric)))`
- `pla_cc_tasa_capacitacion_check`: `CHECK (((capacitacion >= (0)::numeric) AND (capacitacion < (1)::numeric)))`
- `pla_cc_tasa_conafovicer_check`: `CHECK (((conafovicer >= (0)::numeric) AND (conafovicer < (1)::numeric)))`
- `pla_cc_tasa_cts_check`: `CHECK (((cts >= (0)::numeric) AND (cts < (1)::numeric)))`
- `pla_cc_tasa_escolaridad_jornales_check`: `CHECK ((escolaridad_jornales >= (0)::numeric))`
- `pla_cc_tasa_escolaridad_mes_check`: `CHECK (((escolaridad_mes >= 1) AND (escolaridad_mes <= 12)))`
- `pla_cc_tasa_escolaridad_pago_check`: `CHECK ((escolaridad_pago = ANY (ARRAY['mensual'::text, 'anual'::text])))`
- `pla_cc_tasa_extra_1_check`: `CHECK ((extra_1 >= 0.25))`
- `pla_cc_tasa_extra_2_check`: `CHECK ((extra_2 >= 0.35))`
- `pla_cc_tasa_feriado_bae_check`: `CHECK (((feriado_bae >= (0)::numeric) AND (feriado_bae < (1)::numeric)))`
- `pla_cc_tasa_feriado_buc_check`: `CHECK (((feriado_buc >= (0)::numeric) AND (feriado_buc < (1)::numeric)))`
- `pla_cc_tasa_feriado_sobretasa_check`: `CHECK (((feriado_sobretasa >= (0)::numeric) AND (feriado_sobretasa <= (3)::numeric)))`
- `pla_cc_tasa_gratificacion_check`: `CHECK (((gratificacion >= (0)::numeric) AND (gratificacion < (1)::numeric)))`
- `pla_cc_tasa_nocturno_check`: `CHECK (((nocturno >= (0)::numeric) AND (nocturno < (1)::numeric)))`
- `pla_cc_tasa_vacaciones_check`: `CHECK (((vacaciones >= (0)::numeric) AND (vacaciones < (1)::numeric)))`
- `pla_cc_tasa_pkey`: `PRIMARY KEY (empresa_id, desde)`
- triggers: `auditar_pla_cc_tasa`, `modulo_activo`

## `pla_contrato`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `trabajador_id` | uuid | no |  |
| `regimen` | text | no |  |
| `cargo` | text | no |  |
| `centro_costo_id` | uuid | no |  |
| `remuneracion` | numeric(12,2) | no |  |
| `asignacion_familiar` | boolean | no | `false` |
| `pension` | text | no |  |
| `afp` | text | sí |  |
| `comision` | text | sí |  |
| `cuspp` | text | sí |  |
| `ingreso` | date | no |  |
| `cese` | date | sí |  |
| `salud` | text | no | `'essalud'::text` |
| `pago` | text | no | `'mensual'::text` |
| `modalidad` | text | no | `'indeterminado'::text` |
| `fin` | date | sí |  |
| `causa` | text | sí |  |
| `funciones` | text | sí |  |
| `jornada` | text | no | `'completa'::text` |
| `horas_semana` | numeric(4,1) | no | `48` |
| `prueba_meses` | integer | no | `3` |
| `domicilio` | text | sí |  |
| `registro_aat` | date | sí |  |
| `categoria` | text | sí |  |
| `obra_id` | uuid | sí |  |
| `area` | text | no | `'operativa'::text` |
| `prorratea` | boolean | no | `true` |
| `cts_entidad` | text | sí |  |
| `cts_cuenta` | text | sí |  |
| `especialidad` | text | sí |  |
| `motivo_cese` | character(2) | sí |  |
| `hijos_escolares` | smallint | no | `0` |

Restricciones:

- `pla_contrato_afp_check`: `CHECK ((afp = ANY (ARRAY['HABITAT'::text, 'INTEGRA'::text, 'PRIMA'::text, 'PROFUTURO'::text])))`
- `pla_contrato_agrario_coherente`: `CHECK (((regimen <> 'agrario'::text) OR ((area = 'operativa'::text) AND (pago = 'mensual'::text))))`
- `pla_contrato_area_check`: `CHECK ((area = ANY (ARRAY['operativa'::text, 'administrativa'::text, 'soporte'::text])))`
- `pla_contrato_cargo_check`: `CHECK (((length(cargo) >= 1) AND (length(cargo) <= 80)))`
- `pla_contrato_categoria_check`: `CHECK ((categoria = ANY (ARRAY['operario'::text, 'oficial'::text, 'peon'::text])))`
- `pla_contrato_causa_check`: `CHECK (((length(causa) >= 20) AND (length(causa) <= 2000)))`
- `pla_contrato_check`: `CHECK (((pension = 'AFP'::text) = ((afp IS NOT NULL) AND (comision IS NOT NULL))))`
- `pla_contrato_check1`: `CHECK (((cese IS NULL) OR (cese >= ingreso)))`
- `pla_contrato_comision_check`: `CHECK ((comision = ANY (ARRAY['flujo'::text, 'mixta'::text])))`
- `pla_contrato_construccion_coherente`: `CHECK ((((regimen = 'construccion'::text) = (categoria IS NOT NULL)) AND ((regimen = 'construccion'::text) = (obra_id IS NOT NULL)) AND ((regimen = 'construccion'::text) = (pago = 'jornal'::text))))`
- `pla_contrato_cts_cuenta_check`: `CHECK ((cts_cuenta ~ '^[0-9-]{6,30}$'::text))`
- `pla_contrato_cts_entidad_check`: `CHECK (((length(cts_entidad) >= 2) AND (length(cts_entidad) <= 60)))`
- `pla_contrato_cuspp_check`: `CHECK ((cuspp ~ '^[0-9A-Z]{12}$'::text))`
- `pla_contrato_domicilio_check`: `CHECK (((length(domicilio) >= 5) AND (length(domicilio) <= 200)))`
- `pla_contrato_escolaridad_construccion`: `CHECK (((hijos_escolares = 0) OR (regimen = 'construccion'::text)))`
- `pla_contrato_especialidad_check`: `CHECK ((especialidad = ANY (ARRAY['equipo_mediano'::text, 'equipo_pesado'::text, 'electromecanico'::text, 'soldador_6g'::text, 'topografo'::text])))`
- `pla_contrato_especialidad_operario`: `CHECK (((especialidad IS NULL) OR (categoria = 'operario'::text)))`
- `pla_contrato_funciones_check`: `CHECK (((length(funciones) >= 5) AND (length(funciones) <= 2000)))`
- `pla_contrato_hijos_escolares_check`: `CHECK (((hijos_escolares >= 0) AND (hijos_escolares <= 20)))`
- `pla_contrato_horas_semana_check`: `CHECK (((horas_semana > (0)::numeric) AND (horas_semana <= (48)::numeric)))`
- `pla_contrato_jornada_check`: `CHECK ((jornada = ANY (ARRAY['completa'::text, 'parcial'::text])))`
- `pla_contrato_jornada_coherente`: `CHECK (((jornada = 'parcial'::text) = (horas_semana < (24)::numeric)))`
- `pla_contrato_modalidad_check`: `CHECK ((modalidad = ANY (ARRAY['indeterminado'::text, 'inicio_actividad'::text, 'necesidad_mercado'::text, 'reconversion'::text, 'ocasional'::text, 'suplencia'::text, 'emergencia'::text, 'especifico'::text, 'intermitente'::text, 'temporada'::text, 'exportacion'::text])))`
- `pla_contrato_modalidad_coherente`: `CHECK ((((modalidad = 'indeterminado'::text) AND (fin IS NULL) AND (causa IS NULL)) OR ((modalidad = 'intermitente'::text) AND (fin IS NULL) AND (causa IS NOT NULL)) OR ((modalidad <> ALL (ARRAY['indeterminado'::text, 'intermitente'::text])) AND (fin IS NOT NULL) AND (fin >= ingreso) AND (causa IS NOT NULL))))`
- `pla_contrato_motivo_cese_check`: `CHECK ((motivo_cese ~ '^(0[1-9]|1[0-9]|20|99)$'::text))`
- `pla_contrato_pago_check`: `CHECK ((pago = ANY (ARRAY['mensual'::text, 'destajo'::text, 'domicilio'::text, 'jornal'::text])))`
- `pla_contrato_pension_check`: `CHECK ((pension = ANY (ARRAY['ONP'::text, 'AFP'::text])))`
- `pla_contrato_prueba_meses_check`: `CHECK ((prueba_meses = ANY (ARRAY[3, 6, 12])))`
- `pla_contrato_regimen_check`: `CHECK ((regimen = ANY (ARRAY['general'::text, 'pequena'::text, 'micro'::text, 'construccion'::text, 'agrario'::text])))`
- `pla_contrato_remuneracion_check`: `CHECK (((remuneracion > (0)::numeric) OR ((pago <> 'mensual'::text) AND (remuneracion = (0)::numeric))))`
- `pla_contrato_salud_check`: `CHECK ((salud = ANY (ARRAY['essalud'::text, 'sis'::text, 'eps'::text])))`
- `pla_contrato_sis_micro`: `CHECK (((salud <> 'sis'::text) OR (regimen = 'micro'::text)))`
- `pla_contrato_empresa_id_centro_costo_id_fkey`: `FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id)`
- `pla_contrato_empresa_id_trabajador_id_fkey`: `FOREIGN KEY (empresa_id, trabajador_id) REFERENCES tercero(empresa_id, id)`
- `pla_contrato_obra_fkey`: `FOREIGN KEY (empresa_id, obra_id) REFERENCES pla_obra(empresa_id, id)`
- `pla_contrato_pkey`: `PRIMARY KEY (id)`
- `pla_contrato_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- índice `pla_contrato_vigente`: `CREATE UNIQUE INDEX pla_contrato_vigente ON public.pla_contrato USING btree (empresa_id, trabajador_id) WHERE (cese IS NULL)`
- triggers: `auditar_pla_contrato`, `modulo_activo`

## `pla_descanso`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `contrato_id` | uuid | no |  |
| `tipo` | text | no |  |
| `citt` | text | no |  |
| `desde` | date | no |  |
| `hasta` | date | no |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `pla_descanso_check`: `CHECK (((hasta >= desde) AND ((hasta - desde) < 366)))`
- `pla_descanso_citt_check`: `CHECK ((citt ~ '^[A-Z0-9-]{3,30}$'::text))`
- `pla_descanso_tipo_check`: `CHECK ((tipo = ANY (ARRAY['enfermedad'::text, 'maternidad'::text])))`
- `pla_descanso_empresa_id_contrato_id_fkey`: `FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)`
- `pla_descanso_pkey`: `PRIMARY KEY (empresa_id, id)`
- `pla_descanso_empresa_id_citt_key`: `UNIQUE (empresa_id, citt)`
- `pla_descanso_empresa_id_contrato_id_daterange_excl`: `EXCLUDE USING gist (empresa_id WITH =, contrato_id WITH =, daterange(desde, hasta, '[]'::text) WITH &&)`
- triggers: `auditar_pla_descanso`, `modulo_activo`

## `pla_destajo`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `contrato_id` | uuid | no |  |
| `periodo` | text | no |  |
| `remuneracion` | numeric(12,2) | no |  |
| `defectos` | numeric(12,2) | no |  |

Restricciones:

- `pla_destajo_defectos_check`: `CHECK ((defectos >= (0)::numeric))`
- `pla_destajo_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `pla_destajo_remuneracion_check`: `CHECK ((remuneracion >= (0)::numeric))`
- `pla_destajo_empresa_id_contrato_id_fkey`: `FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)`
- `pla_destajo_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `pla_destajo_pkey`: `PRIMARY KEY (empresa_id, documento_id, contrato_id)`
- triggers: `auditar_pla_destajo`, `modulo_activo`

## `pla_ficha`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `trabajador_id` | uuid | no |  |
| `apellido_paterno` | text | no |  |
| `apellido_materno` | text | sí |  |
| `nombres` | text | no |  |
| `nacimiento` | date | no |  |
| `sexo` | character(1) | no |  |
| `nacionalidad` | character varying(4) | sí |  |
| `pais_emisor` | character varying(3) | sí |  |
| `celular` | character varying(9) | no |  |
| `correo` | text | no |  |
| `via_tipo` | character varying(2) | no |  |
| `via_nombre` | text | no |  |
| `via_numero` | character varying(4) | sí |  |
| `departamento` | character varying(4) | sí |  |
| `interior` | character varying(4) | sí |  |
| `manzana` | character varying(4) | sí |  |
| `lote` | character varying(4) | sí |  |
| `kilometro` | character varying(4) | sí |  |
| `block` | character varying(4) | sí |  |
| `etapa` | character varying(4) | sí |  |
| `zona_tipo` | character varying(2) | sí |  |
| `zona_nombre` | text | sí |  |
| `referencia` | text | sí |  |
| `ubigeo` | character(6) | no |  |
| `situacion_educativa` | character(2) | no |  |
| `ocupacion` | character(6) | no |  |
| `discapacidad` | boolean | no | `false` |
| `sindicalizado` | boolean | no | `false` |
| `jornada_atipica` | boolean | no | `false` |
| `jornada_maxima` | boolean | no | `true` |
| `nocturno` | boolean | no | `false` |
| `categoria_ocupacional` | character(2) | no |  |
| `situacion_especial` | character(1) | no | `'0'::bpchar` |
| `tipo_pago` | character(1) | no |  |
| `sctr_salud` | character(1) | sí |  |
| `sctr_pension` | character(1) | no | `'0'::bpchar` |
| `eps` | character(1) | sí |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `pla_ficha_apellido_materno_check`: `CHECK (((length(apellido_materno) >= 1) AND (length(apellido_materno) <= 40)))`
- `pla_ficha_apellido_paterno_check`: `CHECK (((length(apellido_paterno) >= 1) AND (length(apellido_paterno) <= 40)))`
- `pla_ficha_block_check`: `CHECK ((length((block)::text) >= 1))`
- `pla_ficha_categoria_ocupacional_check`: `CHECK ((categoria_ocupacional = ANY (ARRAY['01'::bpchar, '02'::bpchar, '03'::bpchar])))`
- `pla_ficha_celular_check`: `CHECK (((celular)::text ~ '^9[0-9]{8}$'::text))`
- `pla_ficha_correo_check`: `CHECK (((length(correo) <= 50) AND (correo ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]{2,}$'::text)))`
- `pla_ficha_departamento_check`: `CHECK ((length((departamento)::text) >= 1))`
- `pla_ficha_eps_check`: `CHECK ((eps ~ '^[1-7]$'::text))`
- `pla_ficha_etapa_check`: `CHECK ((length((etapa)::text) >= 1))`
- `pla_ficha_interior_check`: `CHECK ((length((interior)::text) >= 1))`
- `pla_ficha_kilometro_check`: `CHECK ((length((kilometro)::text) >= 1))`
- `pla_ficha_lote_check`: `CHECK ((length((lote)::text) >= 1))`
- `pla_ficha_manzana_check`: `CHECK ((length((manzana)::text) >= 1))`
- `pla_ficha_nacionalidad_check`: `CHECK (((nacionalidad)::text ~ '^[0-9]{4}$'::text))`
- `pla_ficha_nombres_check`: `CHECK (((length(nombres) >= 1) AND (length(nombres) <= 40)))`
- `pla_ficha_ocupacion_check`: `CHECK ((ocupacion ~ '^[0-9]{6}$'::text))`
- `pla_ficha_pais_emisor_check`: `CHECK (((pais_emisor)::text ~ '^[A-Z]{3}$'::text))`
- `pla_ficha_referencia_check`: `CHECK (((length(referencia) >= 1) AND (length(referencia) <= 40)))`
- `pla_ficha_sctr_pension_check`: `CHECK ((sctr_pension = ANY (ARRAY['0'::bpchar, '1'::bpchar, '2'::bpchar])))`
- `pla_ficha_sctr_salud_check`: `CHECK ((sctr_salud = ANY (ARRAY['1'::bpchar, '2'::bpchar])))`
- `pla_ficha_sexo_check`: `CHECK ((sexo = ANY (ARRAY['1'::bpchar, '2'::bpchar])))`
- `pla_ficha_situacion_educativa_check`: `CHECK ((situacion_educativa ~ '^[0-9]{2}$'::text))`
- `pla_ficha_situacion_especial_check`: `CHECK ((situacion_especial ~ '^[0-8]$'::text))`
- `pla_ficha_tipo_pago_check`: `CHECK ((tipo_pago = ANY (ARRAY['1'::bpchar, '2'::bpchar, '3'::bpchar])))`
- `pla_ficha_ubigeo_check`: `CHECK ((ubigeo ~ '^[0-9]{6}$'::text))`
- `pla_ficha_via_nombre_check`: `CHECK (((length(via_nombre) >= 1) AND (length(via_nombre) <= 20)))`
- `pla_ficha_via_numero_check`: `CHECK ((length((via_numero)::text) >= 1))`
- `pla_ficha_via_tipo_check`: `CHECK (((via_tipo)::text ~ '^[0-9]{1,2}$'::text))`
- `pla_ficha_zona_nombre_check`: `CHECK (((length(zona_nombre) >= 1) AND (length(zona_nombre) <= 20)))`
- `pla_ficha_zona_tipo_check`: `CHECK (((zona_tipo)::text ~ '^[0-9]{1,2}$'::text))`
- `pla_ficha_empresa_id_trabajador_id_fkey`: `FOREIGN KEY (empresa_id, trabajador_id) REFERENCES tercero(empresa_id, id)`
- `pla_ficha_pkey`: `PRIMARY KEY (empresa_id, trabajador_id)`
- triggers: `auditar_pla_ficha`, `modulo_activo`

## `pla_liquidacion`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `contrato_id` | uuid | no |  |
| `cese` | date | no |  |
| `computable` | numeric(12,2) | no |  |
| `cts_meses` | integer | no |  |
| `cts_dias` | integer | no |  |
| `cts` | numeric(12,2) | no |  |
| `grati_meses` | integer | no |  |
| `gratificacion` | numeric(12,2) | no |  |
| `bonificacion` | numeric(12,2) | no |  |
| `vac_meses` | integer | no |  |
| `vac_dias` | integer | no |  |
| `vacaciones_truncas` | numeric(12,2) | no |  |
| `vac_pendientes_dias` | integer | no |  |
| `vacaciones_pendientes` | numeric(12,2) | no |  |
| `grati_provisionado` | numeric(12,2) | no |  |
| `cts_provisionado` | numeric(12,2) | no |  |
| `vac_provisionado` | numeric(12,2) | no |  |
| `total` | numeric(12,2) | no |  |
| `vac_vencidas_dias` | integer | no | `0` |
| `indemnizacion_vacacional` | numeric(12,2) | no | `0` |
| `despido` | boolean | no | `false` |
| `indemnizacion_despido` | numeric(12,2) | no | `0` |
| `onp` | numeric(12,2) | no | `0` |
| `afp` | numeric(12,2) | no | `0` |
| `renta5` | numeric(12,2) | no | `0` |
| `essalud` | numeric(12,2) | no | `0` |
| `neto` | numeric(12,2) | no | `0` |

Restricciones:

- `pla_liquidacion_cts_dias_check`: `CHECK (((cts_dias >= 0) AND (cts_dias <= 30)))`
- `pla_liquidacion_cts_meses_check`: `CHECK (((cts_meses >= 0) AND (cts_meses <= 6)))`
- `pla_liquidacion_grati_meses_check`: `CHECK (((grati_meses >= 0) AND (grati_meses <= 6)))`
- `pla_liquidacion_vac_dias_check`: `CHECK (((vac_dias >= 0) AND (vac_dias <= 30)))`
- `pla_liquidacion_vac_meses_check`: `CHECK (((vac_meses >= 0) AND (vac_meses <= 12)))`
- `pla_liquidacion_vac_pendientes_dias_check`: `CHECK (((vac_pendientes_dias >= 0) AND (vac_pendientes_dias <= 90)))`
- `pla_liquidacion_vac_vencidas_dias_check`: `CHECK (((vac_vencidas_dias >= 0) AND (vac_vencidas_dias <= 90)))`
- `pla_liquidacion_vencidas_check`: `CHECK ((vac_vencidas_dias <= vac_pendientes_dias))`
- `pla_liquidacion_empresa_id_contrato_id_fkey`: `FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)`
- `pla_liquidacion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `pla_liquidacion_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `pla_liquidacion_empresa_id_contrato_id_key`: `UNIQUE (empresa_id, contrato_id)`
- triggers: `auditar_pla_liquidacion`, `modulo_activo`

## `pla_novedad`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `periodo` | text | no |  |
| `contrato_id` | uuid | no |  |
| `faltas` | numeric(5,2) | no | `0` |
| `tardanza` | integer | no | `0` |
| `horas_25` | numeric(6,2) | no | `0` |
| `horas_35` | numeric(6,2) | no | `0` |
| `otros_ingresos` | numeric(12,2) | no | `0` |
| `adelantos` | numeric(12,2) | no | `0` |
| `vacaciones` | integer | no | `0` |

Restricciones:

- `pla_novedad_adelantos_check`: `CHECK ((adelantos >= (0)::numeric))`
- `pla_novedad_faltas_check`: `CHECK (((faltas >= (0)::numeric) AND (faltas <= (30)::numeric)))`
- `pla_novedad_horas_25_check`: `CHECK ((horas_25 >= (0)::numeric))`
- `pla_novedad_horas_35_check`: `CHECK ((horas_35 >= (0)::numeric))`
- `pla_novedad_otros_ingresos_check`: `CHECK ((otros_ingresos >= (0)::numeric))`
- `pla_novedad_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `pla_novedad_tardanza_check`: `CHECK ((tardanza >= 0))`
- `pla_novedad_vacaciones_check`: `CHECK (((vacaciones >= 0) AND (vacaciones <= 30)))`
- `pla_novedad_empresa_id_contrato_id_fkey`: `FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)`
- `pla_novedad_pkey`: `PRIMARY KEY (empresa_id, periodo, contrato_id)`
- triggers: `auditar_pla_novedad`, `modulo_activo`

## `pla_obra`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `ubicacion` | text | no |  |
| `valor` | numeric(16,2) | no |  |
| `renocc` | text | sí |  |
| `centro_costo_id` | uuid | no |  |
| `inicio` | date | no |  |
| `fin` | date | sí |  |

Restricciones:

- `pla_obra_check`: `CHECK (((fin IS NULL) OR (fin >= inicio)))`
- `pla_obra_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9_-]{1,20}$'::text))`
- `pla_obra_nombre_check`: `CHECK (((length(nombre) >= 3) AND (length(nombre) <= 150)))`
- `pla_obra_renocc_check`: `CHECK (((length(renocc) >= 1) AND (length(renocc) <= 40)))`
- `pla_obra_ubicacion_check`: `CHECK (((length(ubicacion) >= 3) AND (length(ubicacion) <= 200)))`
- `pla_obra_valor_check`: `CHECK ((valor > (0)::numeric))`
- `pla_obra_empresa_id_centro_costo_id_fkey`: `FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id)`
- `pla_obra_pkey`: `PRIMARY KEY (empresa_id, id)`
- `pla_obra_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- triggers: `auditar_pla_obra`, `modulo_activo`

## `pla_parametro`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `desde` | date | no |  |
| `uit` | numeric(10,2) | no |  |
| `rmv` | numeric(10,2) | no |  |
| `essalud` | numeric(6,4) | no |  |
| `onp` | numeric(6,4) | no |  |
| `afp_aporte` | numeric(6,4) | no |  |
| `sis` | numeric(10,2) | no | `15.00` |
| `essalud_agrario` | numeric(6,4) | no | `0.0700` |

Restricciones:

- `pla_parametro_afp_aporte_check`: `CHECK (((afp_aporte > (0)::numeric) AND (afp_aporte < (1)::numeric)))`
- `pla_parametro_essalud_agrario_check`: `CHECK (((essalud_agrario > (0)::numeric) AND (essalud_agrario < (1)::numeric)))`
- `pla_parametro_essalud_check`: `CHECK (((essalud > (0)::numeric) AND (essalud < (1)::numeric)))`
- `pla_parametro_onp_check`: `CHECK (((onp > (0)::numeric) AND (onp < (1)::numeric)))`
- `pla_parametro_rmv_check`: `CHECK ((rmv > (0)::numeric))`
- `pla_parametro_sis_check`: `CHECK ((sis > (0)::numeric))`
- `pla_parametro_uit_check`: `CHECK ((uit > (0)::numeric))`
- `pla_parametro_pkey`: `PRIMARY KEY (empresa_id, desde)`
- triggers: `auditar_pla_parametro`, `modulo_activo`

## `pla_perfil`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `sectores` | text[] | no |  |
| `remype` | text | sí |  |
| `remype_desde` | date | sí |  |
| `dias_alerta` | integer | no | `30` |
| `actualizado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `correos_avisos` | text[] | no | `'{}'::text[]` |
| `agraria_grande` | boolean | no | `false` |

Restricciones:

- `pla_perfil_check`: `CHECK (((remype IS NULL) = (remype_desde IS NULL)))`
- `pla_perfil_correos_avisos_check`: `CHECK ((cardinality(correos_avisos) <= 5))`
- `pla_perfil_dias_alerta_check`: `CHECK (((dias_alerta >= 1) AND (dias_alerta <= 120)))`
- `pla_perfil_remype_check`: `CHECK ((remype = ANY (ARRAY['micro'::text, 'pequena'::text])))`
- `pla_perfil_sectores_check`: `CHECK ((((cardinality(sectores) >= 1) AND (cardinality(sectores) <= 5)) AND (sectores <@ ARRAY['comercio'::text, 'servicios'::text, 'industria'::text, 'textil'::text, 'agrario'::text, 'construccion'::text, 'pesca'::text, 'mineria'::text, 'transporte'::text, 'otros'::text])))`
- `pla_perfil_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `pla_perfil_pkey`: `PRIMARY KEY (empresa_id)`
- triggers: `auditar_pla_perfil`, `modulo_activo`

## `pla_planilla`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `periodo` | text | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `pla_planilla_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `pla_planilla_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `pla_planilla_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `pla_planilla_empresa_id_periodo_key`: `UNIQUE (empresa_id, periodo)`
- triggers: `auditar_pla_planilla`, `modulo_activo`

## `pla_planilla_linea`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `planilla_id` | uuid | no |  |
| `contrato_id` | uuid | no |  |
| `dias` | numeric(5,2) | no |  |
| `basica` | numeric(12,2) | no |  |
| `asignacion` | numeric(12,2) | no |  |
| `horas_extra` | numeric(12,2) | no |  |
| `otros_ingresos` | numeric(12,2) | no |  |
| `faltas` | numeric(12,2) | no |  |
| `afecta` | numeric(12,2) | no |  |
| `onp` | numeric(12,2) | no |  |
| `afp_aporte` | numeric(12,2) | no |  |
| `afp_prima` | numeric(12,2) | no |  |
| `afp_comision` | numeric(12,2) | no |  |
| `renta5` | numeric(12,2) | no |  |
| `adelantos` | numeric(12,2) | no |  |
| `neto` | numeric(12,2) | no |  |
| `essalud` | numeric(12,2) | no |  |
| `gratificacion` | numeric(12,2) | no |  |
| `bonificacion` | numeric(12,2) | no |  |
| `cts` | numeric(12,2) | no |  |
| `vacaciones` | numeric(12,2) | no |  |
| `sis` | numeric(12,2) | no | `0` |
| `destajo` | numeric(12,2) | no | `0` |
| `defectos` | numeric(12,2) | no | `0` |
| `a_cuenta` | numeric(12,2) | no | `0` |
| `por_retener` | numeric(12,2) | no | `0` |
| `beta` | numeric(12,2) | no | `0` |
| `grati_pagada` | numeric(12,2) | no | `0` |
| `cts_pagada` | numeric(12,2) | no | `0` |
| `vacaciones_gozadas` | numeric(12,2) | no | `0` |
| `credito_eps` | numeric(12,2) | no | `0` |
| `dias_subsidio` | numeric(5,2) | no | `0` |
| `subsidio` | numeric(12,2) | no | `0` |

Restricciones:

- `pla_planilla_linea_empresa_id_contrato_id_fkey`: `FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)`
- `pla_planilla_linea_empresa_id_planilla_id_fkey`: `FOREIGN KEY (empresa_id, planilla_id) REFERENCES pla_planilla(empresa_id, documento_id)`
- `pla_planilla_linea_pkey`: `PRIMARY KEY (empresa_id, planilla_id, contrato_id)`
- triggers: `auditar_pla_planilla_linea`, `modulo_activo`

## `pla_prorroga`

Capa: modulo · módulo: planillas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `contrato_id` | uuid | no |  |
| `numero` | integer | no |  |
| `desde` | date | no |  |
| `hasta` | date | no |  |
| `causa` | text | no |  |
| `registro_aat` | date | sí |  |
| `creado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `pla_prorroga_causa_check`: `CHECK (((length(causa) >= 20) AND (length(causa) <= 2000)))`
- `pla_prorroga_check`: `CHECK ((hasta >= desde))`
- `pla_prorroga_numero_check`: `CHECK ((numero > 0))`
- `pla_prorroga_empresa_id_contrato_id_fkey`: `FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)`
- `pla_prorroga_pkey`: `PRIMARY KEY (empresa_id, contrato_id, numero)`
- triggers: `auditar_pla_prorroga`, `modulo_activo`

## `tes_cuenta`

Capa: modulo · módulo: tesoreria · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `tipo` | text | no |  |
| `moneda` | character(3) | no |  |
| `cuenta_contable` | character varying(6) | sí |  |
| `numero` | text | sí |  |
| `saldo_inicial` | numeric(14,2) | no | `0` |
| `fecha_inicial` | date | no |  |
| `activa` | boolean | no | `true` |
| `sobregiro` | boolean | no | `false` |

Restricciones:

- `tes_cuenta_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9_]{1,12}$'::text))`
- `tes_cuenta_cuenta_contable_check`: `CHECK (((cuenta_contable)::text ~ '^1[0-9]{5}$'::text))`
- `tes_cuenta_moneda_check`: `CHECK ((moneda = ANY (ARRAY['PEN'::bpchar, 'USD'::bpchar])))`
- `tes_cuenta_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 80)))`
- `tes_cuenta_numero_check`: `CHECK (((length(numero) >= 1) AND (length(numero) <= 40)))`
- `tes_cuenta_sobregiro_check`: `CHECK (((NOT sobregiro) OR (tipo = 'banco'::text)))`
- `tes_cuenta_tipo_check`: `CHECK ((tipo = ANY (ARRAY['caja'::text, 'banco'::text, 'detracciones'::text])))`
- `tes_cuenta_pkey`: `PRIMARY KEY (id)`
- `tes_cuenta_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `tes_cuenta_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_tes_cuenta`, `modulo_activo`

## `tes_documento`

Capa: modulo · módulo: tesoreria · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `lado` | text | no |  |
| `tipo_evento` | text | no |  |
| `tercero_id` | uuid | no |  |
| `comprobante` | text | no |  |
| `fecha` | date | no |  |
| `vencimiento` | date | sí |  |
| `moneda` | character(3) | no |  |
| `total` | numeric(14,2) | no |  |
| `signo` | smallint | no |  |
| `detraccion` | numeric(14,2) | sí |  |
| `honorarios` | boolean | no | `false` |
| `referencia_id` | uuid | sí |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `clase` | text | no | `'comprobante'::text` |

Restricciones:

- `tes_documento_clase_check`: `CHECK ((clase = ANY (ARRAY['comprobante'::text, 'remuneracion'::text, 'destajo'::text, 'recibo_simple'::text, 'gratificacion'::text, 'cts'::text, 'drawback'::text])))`
- `tes_documento_clase_coherente`: `CHECK (((clase = ANY (ARRAY['comprobante'::text, 'drawback'::text])) OR ((signo = 1) AND (referencia_id IS NULL) AND (NOT honorarios))))`
- `tes_documento_comprobante_check`: `CHECK (((length(comprobante) >= 1) AND (length(comprobante) <= 40)))`
- `tes_documento_detraccion_check`: `CHECK ((detraccion > (0)::numeric))`
- `tes_documento_lado_check`: `CHECK ((lado = ANY (ARRAY['cobrar'::text, 'pagar'::text])))`
- `tes_documento_signo_check`: `CHECK ((signo = ANY (ARRAY[1, '-1'::integer])))`
- `tes_documento_total_check`: `CHECK ((total > (0)::numeric))`
- `tes_documento_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `tes_documento_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `tes_documento_referencia_fkey`: `FOREIGN KEY (empresa_id, referencia_id) REFERENCES tes_documento(empresa_id, id)`
- `tes_documento_pkey`: `PRIMARY KEY (empresa_id, id)`
- `tes_documento_unico`: `UNIQUE (empresa_id, documento_id, tercero_id)`
- triggers: `auditar_tes_documento`, `modulo_activo`

## `tes_extracto`

Capa: modulo · módulo: tesoreria · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `cuenta_id` | uuid | no |  |
| `desde` | date | no |  |
| `hasta` | date | no |  |
| `saldo_inicial` | numeric(14,2) | no |  |
| `saldo_final` | numeric(14,2) | no |  |
| `archivo` | text | no |  |
| `cargado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `cargado_por` | uuid | no |  |

Restricciones:

- `tes_extracto_archivo_check`: `CHECK (((length(archivo) >= 1) AND (length(archivo) <= 200)))`
- `tes_extracto_check`: `CHECK (((hasta >= desde) AND ((hasta - desde) <= 92)))`
- `tes_extracto_cargado_por_fkey`: `FOREIGN KEY (cargado_por) REFERENCES usuario(id)`
- `tes_extracto_empresa_id_cuenta_id_fkey`: `FOREIGN KEY (empresa_id, cuenta_id) REFERENCES tes_cuenta(empresa_id, id)`
- `tes_extracto_pkey`: `PRIMARY KEY (empresa_id, id)`
- `tes_extracto_empresa_id_cuenta_id_daterange_excl`: `EXCLUDE USING gist (empresa_id WITH =, cuenta_id WITH =, daterange(desde, hasta, '[]'::text) WITH &&)`
- triggers: `auditar_tes_extracto`, `modulo_activo`

## `tes_extracto_linea`

Capa: modulo · módulo: tesoreria · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `extracto_id` | uuid | no |  |
| `linea` | integer | no |  |
| `fecha` | date | no |  |
| `descripcion` | text | no |  |
| `operacion` | text | sí |  |
| `importe` | numeric(14,2) | no |  |
| `movimiento_id` | uuid | sí |  |
| `forma` | text | sí |  |
| `conciliado_en` | timestamp with time zone | sí |  |

Restricciones:

- `tes_extracto_linea_check`: `CHECK ((((movimiento_id IS NULL) = (forma IS NULL)) AND ((movimiento_id IS NULL) = (conciliado_en IS NULL))))`
- `tes_extracto_linea_descripcion_check`: `CHECK (((length(descripcion) >= 1) AND (length(descripcion) <= 200)))`
- `tes_extracto_linea_forma_check`: `CHECK ((forma = ANY (ARRAY['automatica'::text, 'manual'::text, 'registrada'::text])))`
- `tes_extracto_linea_importe_check`: `CHECK ((importe <> (0)::numeric))`
- `tes_extracto_linea_linea_check`: `CHECK (((linea >= 1) AND (linea <= 5000)))`
- `tes_extracto_linea_operacion_check`: `CHECK (((length(operacion) >= 1) AND (length(operacion) <= 40)))`
- `tes_extracto_linea_empresa_id_extracto_id_fkey`: `FOREIGN KEY (empresa_id, extracto_id) REFERENCES tes_extracto(empresa_id, id) ON DELETE CASCADE`
- `tes_extracto_linea_empresa_id_movimiento_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_id) REFERENCES tes_movimiento(empresa_id, documento_id)`
- `tes_extracto_linea_pkey`: `PRIMARY KEY (empresa_id, extracto_id, linea)`
- `tes_extracto_linea_empresa_id_movimiento_id_key`: `UNIQUE (empresa_id, movimiento_id)`
- triggers: `modulo_activo`

## `tes_movimiento`

Capa: modulo · módulo: tesoreria · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `tipo` | text | no |  |
| `concepto` | text | no |  |
| `cuenta_id` | uuid | no |  |
| `cancelado_id` | uuid | sí |  |
| `fecha` | date | no |  |
| `importe` | numeric(14,2) | no |  |
| `detraccion` | numeric(14,2) | sí |  |
| `retencion` | numeric(14,2) | sí |  |
| `tipo_cambio` | numeric(12,6) | sí |  |
| `operacion` | text | sí |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `percepcion` | numeric(14,2) | sí |  |

Restricciones:

- `tes_movimiento_cancela_comprobante`: `CHECK (((concepto = ANY (ARRAY['cancelacion'::text, 'detraccion'::text])) = (cancelado_id IS NOT NULL)))`
- `tes_movimiento_cargo_banco`: `CHECK (((concepto <> ALL (ARRAY['comision'::text, 'itf'::text])) OR (tipo = 'pago'::text)))`
- `tes_movimiento_check`: `CHECK ((((importe + COALESCE(detraccion, (0)::numeric)) + COALESCE(retencion, (0)::numeric)) > (0)::numeric))`
- `tes_movimiento_check1`: `CHECK (((tipo = 'cobro'::text) OR (detraccion IS NULL)))`
- `tes_movimiento_concepto_check`: `CHECK ((concepto = ANY (ARRAY['cancelacion'::text, 'detraccion'::text, 'comision'::text, 'itf'::text, 'interes'::text, 'tributo'::text])))`
- `tes_movimiento_detraccion_check`: `CHECK ((detraccion > (0)::numeric))`
- `tes_movimiento_importe_check`: `CHECK ((importe >= (0)::numeric))`
- `tes_movimiento_operacion_check`: `CHECK (((length(operacion) >= 1) AND (length(operacion) <= 40)))`
- `tes_movimiento_percepcion_check`: `CHECK ((percepcion > (0)::numeric))`
- `tes_movimiento_percepcion_cobro`: `CHECK (((tipo = 'cobro'::text) OR (percepcion IS NULL)))`
- `tes_movimiento_percepcion_importe`: `CHECK (((percepcion IS NULL) OR (percepcion < importe)))`
- `tes_movimiento_retencion_check`: `CHECK ((retencion > (0)::numeric))`
- `tes_movimiento_tipo_cambio_check`: `CHECK ((tipo_cambio > (0)::numeric))`
- `tes_movimiento_tipo_check`: `CHECK ((tipo = ANY (ARRAY['cobro'::text, 'pago'::text])))`
- `tes_movimiento_tributo`: `CHECK (((concepto <> 'tributo'::text) OR (tipo = 'pago'::text)))`
- `tes_movimiento_cancelado_fkey`: `FOREIGN KEY (empresa_id, cancelado_id) REFERENCES tes_documento(empresa_id, id)`
- `tes_movimiento_empresa_id_cuenta_id_fkey`: `FOREIGN KEY (empresa_id, cuenta_id) REFERENCES tes_cuenta(empresa_id, id)`
- `tes_movimiento_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `tes_movimiento_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- índice `tes_movimiento_cancelado`: `CREATE INDEX tes_movimiento_cancelado ON public.tes_movimiento USING btree (empresa_id, cancelado_id)`
- triggers: `auditar_tes_movimiento`, `modulo_activo`

## `tes_tributo`

Capa: modulo · módulo: tesoreria · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `formulario` | text | no |  |
| `periodo` | text | no |  |
| `numero_orden` | text | sí |  |
| `conceptos` | jsonb | no |  |

Restricciones:

- `tes_tributo_conceptos_check`: `CHECK (((jsonb_typeof(conceptos) = 'object'::text) AND (conceptos <> '{}'::jsonb)))`
- `tes_tributo_formulario_check`: `CHECK ((formulario = ANY (ARRAY['621'::text, '601'::text, '1662'::text])))`
- `tes_tributo_numero_orden_check`: `CHECK ((numero_orden ~ '^[0-9]{6,15}$'::text))`
- `tes_tributo_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `tes_tributo_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES tes_movimiento(empresa_id, documento_id)`
- `tes_tributo_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- índice `tes_tributo_periodo`: `CREATE INDEX tes_tributo_periodo ON public.tes_tributo USING btree (empresa_id, periodo)`
- triggers: `auditar_tes_tributo`, `modulo_activo`

## `tex_configuracion`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `visto_bueno_despacho` | boolean | no | `false` |

Restricciones:

- `tex_configuracion_pkey`: `PRIMARY KEY (empresa_id)`
- triggers: `auditar_tex_configuracion`, `modulo_activo`

## `tex_defecto`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |

Restricciones:

- `tex_defecto_codigo_check`: `CHECK ((codigo ~ '^[A-Z0-9]{1,10}$'::text))`
- `tex_defecto_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 60)))`
- `tex_defecto_pkey`: `PRIMARY KEY (empresa_id, codigo)`
- triggers: `auditar_tex_defecto`, `modulo_activo`

## `tex_liquidacion`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `partida_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `fecha` | date | no |  |
| `hilo` | numeric(12,3) | no |  |
| `crudo` | numeric(12,3) | no |  |
| `rechazado` | numeric(12,3) | no |  |
| `tenido_enviado` | numeric(12,3) | no |  |
| `tenido` | numeric(12,3) | no |  |
| `lavado_enviado` | numeric(12,3) | no |  |
| `lavado` | numeric(12,3) | no |  |
| `acabado` | numeric(12,3) | no |  |
| `metros` | numeric(12,2) | sí |  |
| `item_id` | uuid | sí |  |
| `almacen` | text | sí |  |
| `material` | numeric(14,2) | no | `0` |
| `mano_obra` | numeric(14,2) | no | `0` |
| `servicio` | numeric(14,2) | no | `0` |
| `cif_variable` | numeric(14,2) | no | `0` |
| `cif_fijo` | numeric(14,2) | no | `0` |
| `observacion` | text | sí |  |
| `segunda` | numeric(12,3) | no | `0` |
| `segunda_item_id` | uuid | sí |  |
| `valor_kilo_segunda` | numeric(12,4) | sí |  |
| `costo_segunda` | numeric(14,2) | no | `0` |

Restricciones:

- `tex_liquidacion_acabado_check`: `CHECK ((acabado > (0)::numeric))`
- `tex_liquidacion_almacen_check`: `CHECK ((almacen ~ '^[A-Z0-9_-]{2,20}$'::text))`
- `tex_liquidacion_check`: `CHECK (((item_id IS NULL) = (almacen IS NULL)))`
- `tex_liquidacion_costo_segunda_check`: `CHECK ((costo_segunda >= (0)::numeric))`
- `tex_liquidacion_crudo_check`: `CHECK ((crudo >= (0)::numeric))`
- `tex_liquidacion_hilo_check`: `CHECK ((hilo > (0)::numeric))`
- `tex_liquidacion_lavado_check`: `CHECK ((lavado >= (0)::numeric))`
- `tex_liquidacion_lavado_enviado_check`: `CHECK ((lavado_enviado >= (0)::numeric))`
- `tex_liquidacion_metros_check`: `CHECK ((metros > (0)::numeric))`
- `tex_liquidacion_observacion_check`: `CHECK (((length(observacion) >= 2) AND (length(observacion) <= 300)))`
- `tex_liquidacion_rechazado_check`: `CHECK ((rechazado >= (0)::numeric))`
- `tex_liquidacion_segunda`: `CHECK ((((segunda_item_id IS NULL) = (valor_kilo_segunda IS NULL)) AND ((segunda_item_id IS NULL) OR (segunda > (0)::numeric))))`
- `tex_liquidacion_segunda_check`: `CHECK ((segunda >= (0)::numeric))`
- `tex_liquidacion_tenido_check`: `CHECK ((tenido >= (0)::numeric))`
- `tex_liquidacion_tenido_enviado_check`: `CHECK ((tenido_enviado >= (0)::numeric))`
- `tex_liquidacion_valor_kilo_segunda_check`: `CHECK ((valor_kilo_segunda > (0)::numeric))`
- `tex_liquidacion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `tex_liquidacion_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `tex_liquidacion_empresa_id_partida_id_fkey`: `FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id)`
- `tex_liquidacion_segunda_item`: `FOREIGN KEY (empresa_id, segunda_item_id) REFERENCES item(empresa_id, id)`
- `tex_liquidacion_pkey`: `PRIMARY KEY (empresa_id, partida_id)`
- `tex_liquidacion_empresa_id_documento_id_key`: `UNIQUE (empresa_id, documento_id)`
- triggers: `auditar_tex_liquidacion`, `modulo_activo`

## `tex_lote_hilo`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `dueno` | text | no |  |
| `tercero_id` | uuid | no |  |
| `lote` | text | no |  |
| `guia` | text | no |  |
| `fecha` | date | no |  |
| `bultos` | integer | no |  |
| `conos` | integer | sí |  |
| `peso_bruto` | numeric(12,3) | no |  |
| `tara` | numeric(12,3) | no | `0` |

Restricciones:

- `tex_lote_hilo_bultos_check`: `CHECK ((bultos > 0))`
- `tex_lote_hilo_check`: `CHECK ((tara < peso_bruto))`
- `tex_lote_hilo_conos_check`: `CHECK ((conos > 0))`
- `tex_lote_hilo_dueno_check`: `CHECK ((dueno = ANY (ARRAY['propio'::text, 'cliente'::text])))`
- `tex_lote_hilo_guia_check`: `CHECK ((guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'::text))`
- `tex_lote_hilo_lote_check`: `CHECK (((length(lote) >= 1) AND (length(lote) <= 40)))`
- `tex_lote_hilo_peso_bruto_check`: `CHECK ((peso_bruto > (0)::numeric))`
- `tex_lote_hilo_tara_check`: `CHECK ((tara >= (0)::numeric))`
- `tex_lote_hilo_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `tex_lote_hilo_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `tex_lote_hilo_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `tex_lote_hilo_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `tex_lote_hilo_empresa_id_tercero_id_guia_lote_key`: `UNIQUE (empresa_id, tercero_id, guia, lote)`
- triggers: `auditar_tex_lote_hilo`, `modulo_activo`

## `tex_movimiento`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `partida_id` | uuid | no |  |
| `etapa` | text | no |  |
| `tipo` | text | no |  |
| `fecha` | date | no |  |
| `guia` | text | no |  |
| `destino` | text | no |  |
| `tercero_id` | uuid | sí |  |
| `kilos` | numeric(12,3) | no |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |
| `cierra` | boolean | no | `false` |
| `clase` | text | no | `'general'::text` |
| `color` | text | sí |  |
| `origen_id` | uuid | sí |  |
| `precio_kilo` | numeric(12,4) | sí |  |

Restricciones:

- `tex_movimiento_check`: `CHECK (((destino = 'tercero'::text) = (tercero_id IS NOT NULL)))`
- `tex_movimiento_clase_check`: `CHECK (((length(clase) >= 2) AND (length(clase) <= 30)))`
- `tex_movimiento_color_check`: `CHECK (((length(color) >= 2) AND (length(color) <= 60)))`
- `tex_movimiento_color_tenido`: `CHECK (((color IS NULL) OR ((etapa = 'tenido'::text) AND (tipo = 'envio'::text))))`
- `tex_movimiento_destino_check`: `CHECK ((destino = ANY (ARRAY['planta'::text, 'tercero'::text])))`
- `tex_movimiento_etapa_check`: `CHECK ((etapa = ANY (ARRAY['tejido'::text, 'tenido'::text, 'lavado'::text])))`
- `tex_movimiento_guia_check`: `CHECK ((guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'::text))`
- `tex_movimiento_kilos_check`: `CHECK ((kilos > (0)::numeric))`
- `tex_movimiento_origen_envio`: `CHECK (((origen_id IS NULL) OR ((tipo = 'envio'::text) AND (etapa <> 'tejido'::text))))`
- `tex_movimiento_precio_envio`: `CHECK (((precio_kilo IS NULL) OR ((tipo = 'envio'::text) AND (destino = 'tercero'::text))))`
- `tex_movimiento_precio_kilo_check`: `CHECK ((precio_kilo > (0)::numeric))`
- `tex_movimiento_tipo_check`: `CHECK ((tipo = ANY (ARRAY['envio'::text, 'recepcion'::text])))`
- `tex_movimiento_empresa_id_partida_id_fkey`: `FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id)`
- `tex_movimiento_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `tex_movimiento_origen_fkey`: `FOREIGN KEY (empresa_id, origen_id) REFERENCES tercero(empresa_id, id)`
- `tex_movimiento_pkey`: `PRIMARY KEY (empresa_id, id)`
- `tex_movimiento_empresa_id_partida_id_tipo_guia_key`: `UNIQUE (empresa_id, partida_id, tipo, guia)`
- triggers: `auditar_tex_movimiento`, `modulo_activo`

## `tex_partida`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `dueno` | text | no |  |
| `cliente_id` | uuid | sí |  |
| `descripcion` | text | no |  |
| `tipo_tejido` | text | no |  |
| `galga` | integer | sí |  |
| `diametro` | integer | sí |  |
| `densidad` | numeric(7,2) | sí |  |
| `ancho` | numeric(7,2) | sí |  |
| `prenda` | text | sí |  |
| `color` | text | sí |  |
| `fecha` | date | no |  |
| `estado` | text | no | `'abierta'::text` |
| `objeto_costo_id` | uuid | no |  |

Restricciones:

- `tex_partida_ancho_check`: `CHECK ((ancho > (0)::numeric))`
- `tex_partida_check`: `CHECK (((dueno = 'cliente'::text) = (cliente_id IS NOT NULL)))`
- `tex_partida_color_check`: `CHECK (((length(color) >= 2) AND (length(color) <= 60)))`
- `tex_partida_densidad_check`: `CHECK ((densidad > (0)::numeric))`
- `tex_partida_descripcion_check`: `CHECK (((length(descripcion) >= 2) AND (length(descripcion) <= 120)))`
- `tex_partida_diametro_check`: `CHECK (((diametro >= 5) AND (diametro <= 60)))`
- `tex_partida_dueno_check`: `CHECK ((dueno = ANY (ARRAY['propio'::text, 'cliente'::text])))`
- `tex_partida_estado_check`: `CHECK ((estado = ANY (ARRAY['abierta'::text, 'en_proceso'::text, 'liquidada'::text, 'anulada'::text])))`
- `tex_partida_galga_check`: `CHECK (((galga >= 5) AND (galga <= 60)))`
- `tex_partida_prenda_check`: `CHECK (((length(prenda) >= 2) AND (length(prenda) <= 80)))`
- `tex_partida_tipo_tejido_check`: `CHECK (((length(tipo_tejido) >= 2) AND (length(tipo_tejido) <= 40)))`
- `tex_partida_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `tex_partida_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `tex_partida_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_tex_partida`, `modulo_activo`

## `tex_partida_hilo`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `partida_id` | uuid | no |  |
| `lote_id` | uuid | no |  |
| `kilos` | numeric(12,3) | no |  |

Restricciones:

- `tex_partida_hilo_kilos_check`: `CHECK ((kilos > (0)::numeric))`
- `tex_partida_hilo_empresa_id_lote_id_fkey`: `FOREIGN KEY (empresa_id, lote_id) REFERENCES tex_lote_hilo(empresa_id, documento_id)`
- `tex_partida_hilo_empresa_id_partida_id_fkey`: `FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id)`
- `tex_partida_hilo_pkey`: `PRIMARY KEY (empresa_id, partida_id, lote_id)`
- triggers: `auditar_tex_partida_hilo`, `modulo_activo`

## `tex_recepcion_segunda`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `movimiento_id` | uuid | no |  |
| `kilos` | numeric(12,3) | no |  |

Restricciones:

- `tex_recepcion_segunda_kilos_check`: `CHECK ((kilos > (0)::numeric))`
- `tex_recepcion_segunda_empresa_id_movimiento_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_id) REFERENCES tex_movimiento(empresa_id, id)`
- `tex_recepcion_segunda_pkey`: `PRIMARY KEY (empresa_id, movimiento_id)`
- triggers: `auditar_tex_recepcion_segunda`, `modulo_activo`

## `tex_reclamo_merma`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `partida_id` | uuid | no |  |
| `etapa` | text | no |  |
| `tercero_id` | uuid | no |  |
| `kilos` | numeric(12,3) | no |  |
| `fecha` | date | no |  |
| `nota_credito` | text | sí |  |
| `descuento` | numeric(12,2) | sí |  |

Restricciones:

- `tex_reclamo_merma_check`: `CHECK (((nota_credito IS NULL) = (descuento IS NULL)))`
- `tex_reclamo_merma_descuento_check`: `CHECK ((descuento >= (0)::numeric))`
- `tex_reclamo_merma_etapa_check`: `CHECK ((etapa = ANY (ARRAY['tejido'::text, 'tenido'::text, 'lavado'::text])))`
- `tex_reclamo_merma_kilos_check`: `CHECK ((kilos > (0)::numeric))`
- `tex_reclamo_merma_nota_credito_check`: `CHECK ((nota_credito ~ '^[A-Z0-9]{4}-[0-9]{1,8}$'::text))`
- `tex_reclamo_merma_empresa_id_partida_id_fkey`: `FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id)`
- `tex_reclamo_merma_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `tex_reclamo_merma_pkey`: `PRIMARY KEY (empresa_id, id)`
- `tex_reclamo_merma_empresa_id_partida_id_etapa_tercero_id_key`: `UNIQUE (empresa_id, partida_id, etapa, tercero_id)`
- triggers: `auditar_tex_reclamo_merma`, `modulo_activo`

## `tex_rollo`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `partida_id` | uuid | no |  |
| `movimiento_id` | uuid | no |  |
| `numero` | text | no |  |
| `kilos` | numeric(12,3) | no |  |
| `dictamen` | text | sí |  |
| `observacion` | text | sí |  |
| `auditor_id` | uuid | sí |  |
| `auditado` | timestamp with time zone | sí |  |
| `reclamo` | text | sí |  |
| `nota_credito` | text | sí |  |
| `descuento` | numeric(12,2) | sí |  |

Restricciones:

- `tex_rollo_check`: `CHECK ((((dictamen IS NULL) = (auditor_id IS NULL)) AND ((dictamen IS NULL) = (auditado IS NULL))))`
- `tex_rollo_check1`: `CHECK (((reclamo IS NULL) OR (dictamen = 'rechazado'::text)))`
- `tex_rollo_check2`: `CHECK ((((reclamo = 'atendido'::text) = (nota_credito IS NOT NULL)) AND ((nota_credito IS NULL) = (descuento IS NULL))))`
- `tex_rollo_descuento_check`: `CHECK ((descuento >= (0)::numeric))`
- `tex_rollo_dictamen_check`: `CHECK ((dictamen = ANY (ARRAY['conforme'::text, 'observado'::text, 'rechazado'::text])))`
- `tex_rollo_kilos_check`: `CHECK (((kilos > (0)::numeric) AND (kilos < (1000)::numeric)))`
- `tex_rollo_nota_credito_check`: `CHECK ((nota_credito ~ '^[A-Z0-9]{4}-[0-9]{1,8}$'::text))`
- `tex_rollo_numero_check`: `CHECK ((numero ~ '^[A-Z0-9-]{1,20}$'::text))`
- `tex_rollo_observacion_check`: `CHECK (((length(observacion) >= 2) AND (length(observacion) <= 200)))`
- `tex_rollo_reclamo_check`: `CHECK ((reclamo = ANY (ARRAY['pendiente'::text, 'atendido'::text])))`
- `tex_rollo_empresa_id_movimiento_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_id) REFERENCES tex_movimiento(empresa_id, id)`
- `tex_rollo_empresa_id_partida_id_fkey`: `FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id)`
- `tex_rollo_pkey`: `PRIMARY KEY (empresa_id, id)`
- `tex_rollo_empresa_id_partida_id_numero_key`: `UNIQUE (empresa_id, partida_id, numero)`
- triggers: `auditar_tex_rollo`, `modulo_activo`

## `tex_rollo_defecto`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `rollo_id` | uuid | no |  |
| `defecto` | text | no |  |
| `cantidad` | integer | no |  |

Restricciones:

- `tex_rollo_defecto_cantidad_check`: `CHECK (((cantidad >= 1) AND (cantidad <= 999)))`
- `tex_rollo_defecto_empresa_id_defecto_fkey`: `FOREIGN KEY (empresa_id, defecto) REFERENCES tex_defecto(empresa_id, codigo)`
- `tex_rollo_defecto_empresa_id_rollo_id_fkey`: `FOREIGN KEY (empresa_id, rollo_id) REFERENCES tex_rollo(empresa_id, id)`
- `tex_rollo_defecto_pkey`: `PRIMARY KEY (empresa_id, rollo_id, defecto)`
- triggers: `auditar_tex_rollo_defecto`, `modulo_activo`

## `tex_servicio_factura`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `linea` | integer | no |  |
| `partida_id` | uuid | no |  |
| `tercero_id` | uuid | no |  |
| `comprobante` | text | no |  |
| `fecha` | date | no |  |
| `cantidad` | numeric(14,3) | no |  |
| `importe` | numeric(14,2) | no |  |

Restricciones:

- `tex_servicio_factura_empresa_id_partida_id_fkey`: `FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id)`
- `tex_servicio_factura_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `tex_servicio_factura_pkey`: `PRIMARY KEY (empresa_id, documento_id, linea)`
- triggers: `auditar_tex_servicio_factura`, `modulo_activo`

## `tex_tolerancia`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `etapa` | text | no |  |
| `clase` | text | no | `'general'::text` |
| `minima` | numeric(5,2) | no |  |
| `maxima` | numeric(5,2) | no |  |

Restricciones:

- `tex_tolerancia_check`: `CHECK (((maxima >= minima) AND (maxima < (50)::numeric)))`
- `tex_tolerancia_clase_check`: `CHECK (((length(clase) >= 2) AND (length(clase) <= 30)))`
- `tex_tolerancia_etapa_check`: `CHECK ((etapa = ANY (ARRAY['tejido'::text, 'tenido'::text, 'lavado'::text])))`
- `tex_tolerancia_minima_check`: `CHECK ((minima >= (0)::numeric))`
- `tex_tolerancia_pkey`: `PRIMARY KEY (empresa_id, etapa, clase)`
- triggers: `auditar_tex_tolerancia`, `modulo_activo`

## `tex_visto_bueno`

Capa: modulo · módulo: textil · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `partida_id` | uuid | no |  |
| `etapa` | text | no |  |
| `destino` | text | no |  |
| `tercero_id` | uuid | sí |  |
| `fecha` | date | no |  |
| `auditor_id` | uuid | no |  |
| `observacion` | text | sí |  |
| `registrado` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `tex_visto_bueno_check`: `CHECK (((destino = 'tercero'::text) = (tercero_id IS NOT NULL)))`
- `tex_visto_bueno_destino_check`: `CHECK ((destino = ANY (ARRAY['planta'::text, 'tercero'::text])))`
- `tex_visto_bueno_etapa_check`: `CHECK ((etapa = ANY (ARRAY['tejido'::text, 'tenido'::text])))`
- `tex_visto_bueno_observacion_check`: `CHECK (((length(observacion) >= 2) AND (length(observacion) <= 200)))`
- `tex_visto_bueno_empresa_id_partida_id_fkey`: `FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id)`
- `tex_visto_bueno_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `tex_visto_bueno_pkey`: `PRIMARY KEY (empresa_id, id)`
- triggers: `auditar_tex_visto_bueno`, `modulo_activo`

## `trp_liquidacion`

Capa: modulo · módulo: transporte · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `periodo` | character(7) | no |  |

Restricciones:

- `trp_liquidacion_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `trp_liquidacion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `trp_liquidacion_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `trp_liquidacion_empresa_id_periodo_key`: `UNIQUE (empresa_id, periodo)`
- triggers: `auditar_trp_liquidacion`, `modulo_activo`

## `trp_liquidacion_unidad`

Capa: modulo · módulo: transporte · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `unidad_id` | uuid | no |  |
| `km` | numeric(12,1) | no |  |
| `viajes` | integer | no |  |
| `costo_centro` | numeric(18,2) | no |  |
| `costo_directo` | numeric(18,2) | no |  |
| `no_absorbido` | numeric(18,2) | no |  |

Restricciones:

- `trp_liquidacion_unidad_check`: `CHECK (((km = (0)::numeric) = (viajes = 0)))`
- `trp_liquidacion_unidad_check1`: `CHECK (((no_absorbido = (0)::numeric) OR (km = (0)::numeric)))`
- `trp_liquidacion_unidad_costo_centro_check`: `CHECK ((costo_centro >= (0)::numeric))`
- `trp_liquidacion_unidad_costo_directo_check`: `CHECK ((costo_directo >= (0)::numeric))`
- `trp_liquidacion_unidad_km_check`: `CHECK ((km >= (0)::numeric))`
- `trp_liquidacion_unidad_no_absorbido_check`: `CHECK ((no_absorbido >= (0)::numeric))`
- `trp_liquidacion_unidad_viajes_check`: `CHECK ((viajes >= 0))`
- `trp_liquidacion_unidad_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES trp_liquidacion(empresa_id, documento_id)`
- `trp_liquidacion_unidad_empresa_id_unidad_id_fkey`: `FOREIGN KEY (empresa_id, unidad_id) REFERENCES trp_unidad(empresa_id, id)`
- `trp_liquidacion_unidad_pkey`: `PRIMARY KEY (empresa_id, documento_id, unidad_id)`
- triggers: `auditar_trp_liquidacion_unidad`, `modulo_activo`

## `trp_mantenimiento`

Capa: modulo · módulo: transporte · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `unidad_id` | uuid | no |  |
| `tarea` | text | no |  |
| `cada_km` | numeric(10,1) | sí |  |
| `cada_dias` | integer | sí |  |
| `ultimo_km` | numeric(12,1) | no |  |
| `ultima_fecha` | date | no |  |

Restricciones:

- `trp_mantenimiento_cada_dias_check`: `CHECK ((cada_dias > 0))`
- `trp_mantenimiento_cada_km_check`: `CHECK ((cada_km > (0)::numeric))`
- `trp_mantenimiento_check`: `CHECK (((cada_km IS NOT NULL) OR (cada_dias IS NOT NULL)))`
- `trp_mantenimiento_tarea_check`: `CHECK (((length(tarea) >= 3) AND (length(tarea) <= 80)))`
- `trp_mantenimiento_ultimo_km_check`: `CHECK ((ultimo_km >= (0)::numeric))`
- `trp_mantenimiento_empresa_id_unidad_id_fkey`: `FOREIGN KEY (empresa_id, unidad_id) REFERENCES trp_unidad(empresa_id, id)`
- `trp_mantenimiento_pkey`: `PRIMARY KEY (empresa_id, id)`
- `trp_mantenimiento_empresa_id_unidad_id_tarea_key`: `UNIQUE (empresa_id, unidad_id, tarea)`
- triggers: `auditar_trp_mantenimiento`, `modulo_activo`

## `trp_tarifa`

Capa: modulo · módulo: transporte · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `origen` | text | no |  |
| `destino` | text | no |  |
| `cliente_id` | uuid | sí |  |
| `modalidad` | text | no |  |
| `precio` | numeric(14,2) | no |  |
| `desde` | date | no |  |

Restricciones:

- `trp_tarifa_destino_check`: `CHECK (((length(destino) >= 2) AND (length(destino) <= 80)))`
- `trp_tarifa_modalidad_check`: `CHECK ((modalidad = ANY (ARRAY['viaje'::text, 'tonelada'::text])))`
- `trp_tarifa_origen_check`: `CHECK (((length(origen) >= 2) AND (length(origen) <= 80)))`
- `trp_tarifa_precio_check`: `CHECK ((precio > (0)::numeric))`
- `trp_tarifa_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `trp_tarifa_pkey`: `PRIMARY KEY (empresa_id, id)`
- índice `trp_tarifa_vigencia`: `CREATE UNIQUE INDEX trp_tarifa_vigencia ON public.trp_tarifa USING btree (empresa_id, lower(origen), lower(destino), COALESCE(cliente_id, '00000000-0000-0000-0000-000000000000'::uuid), desde)`
- triggers: `auditar_trp_tarifa`, `modulo_activo`

## `trp_unidad`

Capa: modulo · módulo: transporte · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `placa` | text | no |  |
| `tipo` | text | no |  |
| `descripcion` | text | no |  |
| `capacidad_t` | numeric(8,2) | sí |  |
| `centro_costo_id` | uuid | no |  |
| `odometro` | numeric(12,1) | no |  |
| `activa` | boolean | no | `true` |

Restricciones:

- `trp_unidad_capacidad_t_check`: `CHECK ((capacidad_t > (0)::numeric))`
- `trp_unidad_descripcion_check`: `CHECK (((length(descripcion) >= 2) AND (length(descripcion) <= 120)))`
- `trp_unidad_odometro_check`: `CHECK ((odometro >= (0)::numeric))`
- `trp_unidad_placa_check`: `CHECK ((placa ~ '^[A-Z0-9-]{3,10}$'::text))`
- `trp_unidad_tipo_check`: `CHECK ((tipo = ANY (ARRAY['tracto'::text, 'camion'::text, 'furgon'::text, 'semirremolque'::text, 'camioneta'::text, 'otro'::text])))`
- `trp_unidad_empresa_id_centro_costo_id_fkey`: `FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id)`
- `trp_unidad_pkey`: `PRIMARY KEY (empresa_id, id)`
- `trp_unidad_empresa_id_centro_costo_id_key`: `UNIQUE (empresa_id, centro_costo_id)`
- `trp_unidad_empresa_id_placa_key`: `UNIQUE (empresa_id, placa)`
- triggers: `auditar_trp_unidad`, `modulo_activo`

## `trp_viaje`

Capa: modulo · módulo: transporte · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `unidad_id` | uuid | no |  |
| `cliente_id` | uuid | sí |  |
| `conductor` | text | no |  |
| `origen` | text | no |  |
| `destino` | text | no |  |
| `carga` | text | sí |  |
| `toneladas` | numeric(8,2) | sí |  |
| `flete` | numeric(14,2) | no |  |
| `salida` | date | no |  |
| `odometro_salida` | numeric(12,1) | no |  |
| `llegada` | date | sí |  |
| `odometro_llegada` | numeric(12,1) | sí |  |
| `estado` | text | no | `'en_ruta'::text` |
| `objeto_costo_id` | uuid | no |  |

Restricciones:

- `trp_viaje_carga_check`: `CHECK (((length(carga) >= 2) AND (length(carga) <= 120)))`
- `trp_viaje_check`: `CHECK (((estado = 'cerrado'::text) = ((llegada IS NOT NULL) AND (odometro_llegada IS NOT NULL))))`
- `trp_viaje_check1`: `CHECK (((llegada IS NULL) OR (llegada >= salida)))`
- `trp_viaje_check2`: `CHECK (((odometro_llegada IS NULL) OR (odometro_llegada > odometro_salida)))`
- `trp_viaje_check3`: `CHECK (((toneladas IS NULL) OR (carga IS NOT NULL)))`
- `trp_viaje_conductor_check`: `CHECK (((length(conductor) >= 3) AND (length(conductor) <= 120)))`
- `trp_viaje_destino_check`: `CHECK (((length(destino) >= 2) AND (length(destino) <= 80)))`
- `trp_viaje_estado_check`: `CHECK ((estado = ANY (ARRAY['en_ruta'::text, 'cerrado'::text, 'anulado'::text])))`
- `trp_viaje_flete_check`: `CHECK ((flete >= (0)::numeric))`
- `trp_viaje_odometro_salida_check`: `CHECK ((odometro_salida >= (0)::numeric))`
- `trp_viaje_origen_check`: `CHECK (((length(origen) >= 2) AND (length(origen) <= 80)))`
- `trp_viaje_toneladas_check`: `CHECK ((toneladas > (0)::numeric))`
- `trp_viaje_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `trp_viaje_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `trp_viaje_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `trp_viaje_empresa_id_unidad_id_fkey`: `FOREIGN KEY (empresa_id, unidad_id) REFERENCES trp_unidad(empresa_id, id)`
- `trp_viaje_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- índice `trp_viaje_en_ruta`: `CREATE UNIQUE INDEX trp_viaje_en_ruta ON public.trp_viaje USING btree (empresa_id, unidad_id) WHERE (estado = 'en_ruta'::text)`
- índice `trp_viaje_unidad`: `CREATE INDEX trp_viaje_unidad ON public.trp_viaje USING btree (empresa_id, unidad_id, llegada)`
- triggers: `auditar_trp_viaje`, `modulo_activo`

## `trp_viaje_factura`

Capa: modulo · módulo: transporte · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `viaje_id` | uuid | no |  |
| `comprobante_id` | uuid | no |  |
| `comprobante` | text | no |  |
| `fecha` | date | no |  |
| `importe` | numeric(14,2) | no |  |

Restricciones:

- `trp_viaje_factura_comprobante_check`: `CHECK (((length(comprobante) >= 3) AND (length(comprobante) <= 20)))`
- `trp_viaje_factura_importe_check`: `CHECK ((importe <> (0)::numeric))`
- `trp_viaje_factura_empresa_id_comprobante_id_fkey`: `FOREIGN KEY (empresa_id, comprobante_id) REFERENCES documento(empresa_id, id)`
- `trp_viaje_factura_empresa_id_viaje_id_fkey`: `FOREIGN KEY (empresa_id, viaje_id) REFERENCES trp_viaje(empresa_id, documento_id)`
- `trp_viaje_factura_pkey`: `PRIMARY KEY (empresa_id, viaje_id, comprobante_id)`
- triggers: `auditar_trp_viaje_factura`, `modulo_activo`

## `venta`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `cliente_id` | uuid | no |  |
| `tipo_comprobante` | text | no |  |
| `serie` | text | no |  |
| `numero` | text | no |  |
| `fecha_emision` | date | no |  |
| `fecha_vencimiento` | date | sí |  |
| `base_gravada` | numeric(18,2) | no | `0` |
| `base_exonerada` | numeric(18,2) | no | `0` |
| `base_inafecta` | numeric(18,2) | no | `0` |
| `base_exportacion` | numeric(18,2) | no | `0` |
| `igv` | numeric(18,2) | no | `0` |
| `total` | numeric(18,2) | no |  |
| `detraccion_codigo` | text | sí |  |
| `detraccion_importe` | numeric(18,2) | sí |  |
| `referencia_documento_id` | uuid | sí |  |
| `motivo` | text | sí |  |
| `origen` | text | no | `'registro'::text` |
| `embarque_id` | uuid | sí |  |
| `detraccion_valor_referencial` | numeric(18,2) | sí |  |
| `tasa_igv` | numeric(7,4) | no | `0.18` |

Restricciones:

- `venta_base_exonerada_check`: `CHECK ((base_exonerada >= (0)::numeric))`
- `venta_base_exportacion_check`: `CHECK ((base_exportacion >= (0)::numeric))`
- `venta_base_gravada_check`: `CHECK ((base_gravada >= (0)::numeric))`
- `venta_base_inafecta_check`: `CHECK ((base_inafecta >= (0)::numeric))`
- `venta_check`: `CHECK ((fecha_vencimiento >= fecha_emision))`
- `venta_check1`: `CHECK ((total = ((((base_gravada + base_exonerada) + base_inafecta) + base_exportacion) + igv)))`
- `venta_check2`: `CHECK (((detraccion_codigo IS NULL) = (detraccion_importe IS NULL)))`
- `venta_check3`: `CHECK (((tipo_comprobante = ANY (ARRAY['07'::text, '08'::text])) = ((referencia_documento_id IS NOT NULL) AND (motivo IS NOT NULL))))`
- `venta_check4`: `CHECK (((base_exportacion = (0)::numeric) OR (tipo_comprobante = ANY (ARRAY['01'::text, '07'::text, '08'::text]))))`
- `venta_detraccion_importe_check`: `CHECK ((detraccion_importe > (0)::numeric))`
- `venta_detraccion_valor_referencial_check`: `CHECK ((detraccion_valor_referencial > (0)::numeric))`
- `venta_embarque_exportacion`: `CHECK (((embarque_id IS NULL) OR ((tipo_comprobante = '01'::text) AND (base_exportacion = total))))`
- `venta_igv_check`: `CHECK ((igv >= (0)::numeric))`
- `venta_numero_check`: `CHECK ((numero ~ '^[1-9][0-9]{0,7}$'::text))`
- `venta_origen_check`: `CHECK ((origen = ANY (ARRAY['registro'::text, 'operacion'::text, 'sire'::text])))`
- `venta_serie_check`: `CHECK ((serie ~ '^[A-Z0-9]{4}$'::text))`
- `venta_tasa_igv_check`: `CHECK (((tasa_igv > (0)::numeric) AND (tasa_igv <= 0.18)))`
- `venta_tipo_comprobante_check`: `CHECK ((tipo_comprobante = ANY (ARRAY['01'::text, '03'::text, '07'::text, '08'::text])))`
- `venta_total_check`: `CHECK ((total > (0)::numeric))`
- `venta_valor_referencial_027`: `CHECK (((detraccion_valor_referencial IS NULL) OR (detraccion_codigo = '027'::text)))`
- `venta_embarque_fk`: `FOREIGN KEY (empresa_id, embarque_id) REFERENCES documento(empresa_id, id)`
- `venta_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `venta_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `venta_empresa_id_referencia_documento_id_fkey`: `FOREIGN KEY (empresa_id, referencia_documento_id) REFERENCES venta(empresa_id, documento_id)`
- `venta_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- `venta_empresa_id_tipo_comprobante_serie_numero_key`: `UNIQUE (empresa_id, tipo_comprobante, serie, numero)`
- índice `venta_embarque_unico`: `CREATE UNIQUE INDEX venta_embarque_unico ON public.venta USING btree (empresa_id, embarque_id) WHERE (embarque_id IS NOT NULL)`
- triggers: `auditar_venta`, `modulo_activo`, `venta_coherente`, `venta_origen`

## `venta_baja`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `fecha_generacion` | date | no |  |
| `correlativo` | integer | no |  |
| `fecha_referencia` | date | no |  |
| `nombre` | text | no |  |
| `xml` | bytea | no |  |
| `resumen` | text | no |  |
| `estado` | text | no |  |
| `ticket` | text | sí |  |
| `codigo` | text | sí |  |
| `descripcion` | text | sí |  |
| `observaciones` | text[] | no | `'{}'::text[]` |
| `cdr` | bytea | sí |  |
| `aplicada` | boolean | no | `false` |
| `intentos` | integer | no | `0` |
| `generado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `generado_por` | uuid | no |  |
| `enviado_en` | timestamp with time zone | sí |  |
| `consultado_en` | timestamp with time zone | sí |  |

Restricciones:

- `venta_baja_check`: `CHECK ((fecha_referencia <= fecha_generacion))`
- `venta_baja_check1`: `CHECK (((estado <> 'enviado'::text) OR (ticket IS NOT NULL)))`
- `venta_baja_check2`: `CHECK (((estado <> ALL (ARRAY['aceptado'::text, 'observado'::text])) OR (cdr IS NOT NULL)))`
- `venta_baja_check3`: `CHECK (((NOT aplicada) OR (estado = ANY (ARRAY['aceptado'::text, 'observado'::text]))))`
- `venta_baja_codigo_check`: `CHECK ((codigo ~ '^[0-9]{1,4}$'::text))`
- `venta_baja_correlativo_check`: `CHECK (((correlativo >= 1) AND (correlativo <= 99999)))`
- `venta_baja_descripcion_check`: `CHECK ((length(descripcion) <= 500))`
- `venta_baja_estado_check`: `CHECK ((estado = ANY (ARRAY['firmado'::text, 'enviado'::text, 'aceptado'::text, 'observado'::text, 'rechazado'::text, 'excepcion'::text, 'error'::text])))`
- `venta_baja_intentos_check`: `CHECK ((intentos >= 0))`
- `venta_baja_nombre_check`: `CHECK ((nombre ~ '^[0-9]{11}-RA-[0-9]{8}-[0-9]{1,5}$'::text))`
- `venta_baja_resumen_check`: `CHECK (((length(resumen) >= 20) AND (length(resumen) <= 100)))`
- `venta_baja_ticket_check`: `CHECK ((ticket ~ '^[0-9A-Za-z-]{1,40}$'::text))`
- `venta_baja_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `venta_baja_generado_por_fkey`: `FOREIGN KEY (generado_por) REFERENCES usuario(id)`
- `venta_baja_pkey`: `PRIMARY KEY (empresa_id, id)`
- `venta_baja_empresa_id_fecha_generacion_correlativo_key`: `UNIQUE (empresa_id, fecha_generacion, correlativo)`
- triggers: `auditar_venta_baja`, `modulo_activo`

## `venta_baja_linea`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `baja_id` | uuid | no |  |
| `linea` | smallint | no |  |
| `venta_id` | uuid | no |  |
| `motivo` | text | no |  |
| `documento_id` | uuid | sí |  |

Restricciones:

- `venta_baja_linea_linea_check`: `CHECK (((linea >= 1) AND (linea <= 500)))`
- `venta_baja_linea_motivo_check`: `CHECK (((length(btrim(motivo)) >= 1) AND (length(btrim(motivo)) <= 100)))`
- `venta_baja_linea_empresa_id_baja_id_fkey`: `FOREIGN KEY (empresa_id, baja_id) REFERENCES venta_baja(empresa_id, id)`
- `venta_baja_linea_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `venta_baja_linea_empresa_id_venta_id_fkey`: `FOREIGN KEY (empresa_id, venta_id) REFERENCES venta(empresa_id, documento_id)`
- `venta_baja_linea_pkey`: `PRIMARY KEY (empresa_id, baja_id, linea)`
- `venta_baja_linea_empresa_id_baja_id_venta_id_key`: `UNIQUE (empresa_id, baja_id, venta_id)`
- `venta_baja_linea_empresa_id_documento_id_key`: `UNIQUE (empresa_id, documento_id)`
- índice `venta_baja_linea_venta`: `CREATE INDEX venta_baja_linea_venta ON public.venta_baja_linea USING btree (empresa_id, venta_id)`
- triggers: `auditar_venta_baja_linea`, `modulo_activo`

## `venta_cpe`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `nombre` | text | no |  |
| `xml` | bytea | no |  |
| `resumen` | text | no |  |
| `estado` | text | no |  |
| `codigo` | text | sí |  |
| `descripcion` | text | sí |  |
| `observaciones` | text[] | no | `'{}'::text[]` |
| `cdr` | bytea | sí |  |
| `intentos` | integer | no | `0` |
| `generado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `generado_por` | uuid | no |  |
| `enviado_en` | timestamp with time zone | sí |  |

Restricciones:

- `venta_cpe_check`: `CHECK (((estado <> ALL (ARRAY['aceptado'::text, 'observado'::text])) OR (cdr IS NOT NULL)))`
- `venta_cpe_codigo_check`: `CHECK ((codigo ~ '^[0-9]{1,4}$'::text))`
- `venta_cpe_descripcion_check`: `CHECK ((length(descripcion) <= 500))`
- `venta_cpe_estado_check`: `CHECK ((estado = ANY (ARRAY['firmado'::text, 'aceptado'::text, 'observado'::text, 'rechazado'::text, 'excepcion'::text, 'error'::text])))`
- `venta_cpe_intentos_check`: `CHECK ((intentos >= 0))`
- `venta_cpe_nombre_check`: `CHECK ((nombre ~ '^[0-9]{11}-(01|03|07|08)-[A-Z0-9]{4}-[0-9]{1,8}$'::text))`
- `venta_cpe_resumen_check`: `CHECK (((length(resumen) >= 20) AND (length(resumen) <= 100)))`
- `venta_cpe_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES venta(empresa_id, documento_id)`
- `venta_cpe_generado_por_fkey`: `FOREIGN KEY (generado_por) REFERENCES usuario(id)`
- `venta_cpe_pkey`: `PRIMARY KEY (empresa_id, documento_id)`
- triggers: `auditar_venta_cpe`, `modulo_activo`

## `venta_cpe_emisor`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `establecimiento` | character(4) | no | `'0000'::bpchar` |
| `nombre_comercial` | text | sí |  |
| `cuenta_detracciones` | text | sí |  |
| `url` | text | sí |  |
| `usuario` | text | sí |  |
| `clave` | bytea | sí |  |
| `certificado` | bytea | sí |  |
| `certificado_titular` | text | sí |  |
| `certificado_vence` | date | sí |  |
| `actualizado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `actualizado_por` | uuid | no |  |

Restricciones:

- `venta_cpe_emisor_certificado_titular_check`: `CHECK (((length(certificado_titular) >= 1) AND (length(certificado_titular) <= 200)))`
- `venta_cpe_emisor_check`: `CHECK ((((certificado IS NULL) = (certificado_vence IS NULL)) AND ((certificado IS NULL) = (certificado_titular IS NULL))))`
- `venta_cpe_emisor_cuenta_detracciones_check`: `CHECK ((cuenta_detracciones ~ '^[0-9-]{6,20}$'::text))`
- `venta_cpe_emisor_establecimiento_check`: `CHECK ((establecimiento ~ '^[0-9]{4}$'::text))`
- `venta_cpe_emisor_nombre_comercial_check`: `CHECK (((length(nombre_comercial) >= 1) AND (length(nombre_comercial) <= 150)))`
- `venta_cpe_emisor_url_check`: `CHECK (((url ~ '^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/?=&%-]*)?$'::text) AND (length(url) <= 300)))`
- `venta_cpe_emisor_usuario_check`: `CHECK ((usuario ~ '^[A-Z0-9]{3,30}$'::text))`
- `venta_cpe_emisor_actualizado_por_fkey`: `FOREIGN KEY (actualizado_por) REFERENCES usuario(id)`
- `venta_cpe_emisor_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `venta_cpe_emisor_pkey`: `PRIMARY KEY (empresa_id)`
- triggers: `modulo_activo`

## `venta_gre_credencial`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `client_id` | text | no |  |
| `client_secret` | bytea | no |  |
| `url_token` | text | no |  |
| `url_api` | text | no |  |
| `actualizado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `actualizado_por` | uuid | no |  |

Restricciones:

- `venta_gre_credencial_client_id_check`: `CHECK ((client_id ~ '^[0-9A-Za-z-]{8,64}$'::text))`
- `venta_gre_credencial_url_api_check`: `CHECK (((url_api ~ '^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$'::text) AND (length(url_api) <= 300)))`
- `venta_gre_credencial_url_token_check`: `CHECK (((url_token ~ '^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$'::text) AND (length(url_token) <= 300)))`
- `venta_gre_credencial_actualizado_por_fkey`: `FOREIGN KEY (actualizado_por) REFERENCES usuario(id)`
- `venta_gre_credencial_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `venta_gre_credencial_pkey`: `PRIMARY KEY (empresa_id)`
- triggers: `auditar_venta_gre_credencial`, `modulo_activo`

## `venta_guia`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `serie` | text | no |  |
| `numero` | integer | no |  |
| `fecha_emision` | date | no |  |
| `hora_emision` | time without time zone | no |  |
| `motivo` | character(2) | sí |  |
| `descripcion_motivo` | text | sí |  |
| `destinatario_id` | uuid | sí |  |
| `venta_id` | uuid | sí |  |
| `peso_bruto` | numeric(14,3) | no |  |
| `unidad_peso` | text | no |  |
| `modalidad` | character(2) | sí |  |
| `fecha_traslado` | date | no |  |
| `transportista_ruc` | text | sí |  |
| `transportista_nombre` | text | sí |  |
| `transportista_mtc` | text | sí |  |
| `placa` | text | sí |  |
| `conductor_tipo` | character(1) | sí |  |
| `conductor_numero` | text | sí |  |
| `conductor_nombres` | text | sí |  |
| `conductor_apellidos` | text | sí |  |
| `conductor_licencia` | text | sí |  |
| `partida_ubigeo` | character(6) | no |  |
| `partida_direccion` | text | no |  |
| `partida_establecimiento` | character(4) | sí |  |
| `llegada_ubigeo` | character(6) | no |  |
| `llegada_direccion` | text | no |  |
| `llegada_establecimiento` | character(4) | sí |  |
| `observacion` | text | sí |  |
| `nombre` | text | no |  |
| `xml` | bytea | no |  |
| `resumen` | text | no |  |
| `estado` | text | no |  |
| `ticket` | text | sí |  |
| `codigo` | text | sí |  |
| `descripcion` | text | sí |  |
| `observaciones` | text[] | no | `'{}'::text[]` |
| `cdr` | bytea | sí |  |
| `intentos` | integer | no | `0` |
| `documento_id` | uuid | sí |  |
| `generado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `generado_por` | uuid | no |  |
| `enviado_en` | timestamp with time zone | sí |  |
| `consultado_en` | timestamp with time zone | sí |  |
| `tipo` | character(2) | no | `'09'::bpchar` |
| `remitente_id` | uuid | sí |  |
| `tuce` | text | sí |  |
| `pagador` | text | sí |  |
| `pagador_id` | uuid | sí |  |
| `indicadores` | text[] | no | `'{}'::text[]` |
| `subcontratador_id` | uuid | sí |  |

Restricciones:

- `venta_guia_check`: `CHECK ((fecha_traslado >= fecha_emision))`
- `venta_guia_check1`: `CHECK (((motivo <> '13'::bpchar) OR (descripcion_motivo IS NOT NULL)))`
- `venta_guia_check3`: `CHECK (((modalidad <> '01'::bpchar) OR ((transportista_ruc IS NOT NULL) AND (transportista_nombre IS NOT NULL))))`
- `venta_guia_check4`: `CHECK (((modalidad <> '02'::bpchar) OR ((placa IS NOT NULL) AND (conductor_tipo IS NOT NULL) AND (conductor_numero IS NOT NULL) AND (conductor_nombres IS NOT NULL) AND (conductor_apellidos IS NOT NULL) AND (conductor_licencia IS NOT NULL))))`
- `venta_guia_check5`: `CHECK (((estado <> 'enviado'::text) OR (ticket IS NOT NULL)))`
- `venta_guia_check6`: `CHECK (((estado <> ALL (ARRAY['aceptado'::text, 'observado'::text])) OR (cdr IS NOT NULL)))`
- `venta_guia_codigo_check`: `CHECK ((codigo ~ '^[0-9]{1,4}$'::text))`
- `venta_guia_conductor_apellidos_check`: `CHECK (((length(conductor_apellidos) >= 2) AND (length(conductor_apellidos) <= 250)))`
- `venta_guia_conductor_licencia_check`: `CHECK ((conductor_licencia ~ '^[0-9A-Z]{9,10}$'::text))`
- `venta_guia_conductor_nombres_check`: `CHECK (((length(conductor_nombres) >= 2) AND (length(conductor_nombres) <= 250)))`
- `venta_guia_conductor_numero_check`: `CHECK ((conductor_numero ~ '^[0-9A-Z]{8,15}$'::text))`
- `venta_guia_conductor_tipo_check`: `CHECK ((conductor_tipo = ANY (ARRAY['1'::bpchar, '4'::bpchar, '7'::bpchar, 'A'::bpchar])))`
- `venta_guia_descripcion_check`: `CHECK ((length(descripcion) <= 500))`
- `venta_guia_descripcion_motivo_check`: `CHECK (((length(btrim(descripcion_motivo)) >= 1) AND (length(btrim(descripcion_motivo)) <= 100)))`
- `venta_guia_estado_check`: `CHECK ((estado = ANY (ARRAY['firmado'::text, 'enviado'::text, 'aceptado'::text, 'observado'::text, 'rechazado'::text, 'excepcion'::text, 'error'::text])))`
- `venta_guia_indicadores`: `CHECK ((indicadores <@ ARRAY['TrasladoTotal'::text, 'RetornoVehiculoEnvaseVacio'::text, 'RetornoVehiculoVacio'::text, 'TransbordoProgramado'::text, 'TrasporteSubcontratado'::text]))`
- `venta_guia_intentos_check`: `CHECK ((intentos >= 0))`
- `venta_guia_llegada_direccion_check`: `CHECK (((length(btrim(llegada_direccion)) >= 3) AND (length(btrim(llegada_direccion)) <= 500)))`
- `venta_guia_llegada_establecimiento_check`: `CHECK ((llegada_establecimiento ~ '^[0-9]{4}$'::text))`
- `venta_guia_llegada_ubigeo_check`: `CHECK ((llegada_ubigeo ~ '^[0-9]{6}$'::text))`
- `venta_guia_modalidad_check`: `CHECK ((modalidad = ANY (ARRAY['01'::bpchar, '02'::bpchar])))`
- `venta_guia_motivo_check`: `CHECK ((motivo = ANY (ARRAY['01'::bpchar, '02'::bpchar, '03'::bpchar, '04'::bpchar, '05'::bpchar, '06'::bpchar, '07'::bpchar, '08'::bpchar, '09'::bpchar, '13'::bpchar, '14'::bpchar, '17'::bpchar, '18'::bpchar, '19'::bpchar])))`
- `venta_guia_nombre_tipo`: `CHECK (((nombre ~ '^[0-9]{11}-(09-T|31-V)[A-Z0-9]{3}-[0-9]{1,8}$'::text) AND (substr(nombre, 13, 2) = (tipo)::text)))`
- `venta_guia_numero_check`: `CHECK (((numero >= 1) AND (numero <= 99999999)))`
- `venta_guia_observacion_check`: `CHECK ((length(observacion) <= 250))`
- `venta_guia_pagador`: `CHECK (((pagador_id IS NULL) = (pagador IS DISTINCT FROM 'tercero'::text)))`
- `venta_guia_pagador_valor`: `CHECK ((pagador = ANY (ARRAY['remitente'::text, 'tercero'::text, 'subcontratador'::text])))`
- `venta_guia_partida_direccion_check`: `CHECK (((length(btrim(partida_direccion)) >= 3) AND (length(btrim(partida_direccion)) <= 500)))`
- `venta_guia_partida_establecimiento_check`: `CHECK ((partida_establecimiento ~ '^[0-9]{4}$'::text))`
- `venta_guia_partida_ubigeo_check`: `CHECK ((partida_ubigeo ~ '^[0-9]{6}$'::text))`
- `venta_guia_peso_bruto_check`: `CHECK ((peso_bruto > (0)::numeric))`
- `venta_guia_placa_check`: `CHECK ((placa ~ '^[A-Z0-9]{6,8}$'::text))`
- `venta_guia_remitente`: `CHECK (((tipo = '31'::bpchar) OR ((motivo IS NOT NULL) AND (modalidad IS NOT NULL) AND ((motivo = '04'::bpchar) OR (destinatario_id IS NOT NULL)) AND (remitente_id IS NULL) AND (pagador IS NULL) AND (tuce IS NULL) AND (indicadores = '{}'::text[]))))`
- `venta_guia_resumen_check`: `CHECK (((length(resumen) >= 20) AND (length(resumen) <= 100)))`
- `venta_guia_serie_tipo`: `CHECK ((((tipo = '09'::bpchar) AND (serie ~ '^T[A-Z0-9]{3}$'::text)) OR ((tipo = '31'::bpchar) AND (serie ~ '^V[A-Z0-9]{3}$'::text))))`
- `venta_guia_subcontratador`: `CHECK ((((subcontratador_id IS NOT NULL) = ('TrasporteSubcontratado'::text = ANY (indicadores))) AND ((pagador IS DISTINCT FROM 'subcontratador'::text) OR (subcontratador_id IS NOT NULL))))`
- `venta_guia_ticket_check`: `CHECK ((ticket ~ '^[0-9A-Za-z-]{1,60}$'::text))`
- `venta_guia_tipo_check`: `CHECK ((tipo = ANY (ARRAY['09'::bpchar, '31'::bpchar])))`
- `venta_guia_transportista`: `CHECK (((tipo = '09'::bpchar) OR ((motivo IS NULL) AND (modalidad IS NULL) AND (descripcion_motivo IS NULL) AND (venta_id IS NULL) AND (remitente_id IS NOT NULL) AND (destinatario_id IS NOT NULL) AND (pagador IS NOT NULL) AND (transportista_ruc IS NULL) AND (transportista_nombre IS NULL) AND (placa IS NOT NULL) AND (conductor_tipo IS NOT NULL) AND (conductor_numero IS NOT NULL) AND (conductor_nombres IS NOT NULL) AND (conductor_apellidos IS NOT NULL) AND (conductor_licencia IS NOT NULL))))`
- `venta_guia_transportista_mtc_check`: `CHECK ((transportista_mtc ~ '^[0-9A-Z-]{1,20}$'::text))`
- `venta_guia_transportista_nombre_check`: `CHECK (((length(transportista_nombre) >= 2) AND (length(transportista_nombre) <= 250)))`
- `venta_guia_transportista_ruc_check`: `CHECK ((transportista_ruc ~ '^(10|15|17|20)[0-9]{9}$'::text))`
- `venta_guia_tuce_check`: `CHECK ((tuce ~ '^[0-9A-Z-]{1,15}$'::text))`
- `venta_guia_unidad_peso_check`: `CHECK ((unidad_peso = ANY (ARRAY['KGM'::text, 'TNE'::text])))`
- `venta_guia_empresa_id_destinatario_id_fkey`: `FOREIGN KEY (empresa_id, destinatario_id) REFERENCES tercero(empresa_id, id)`
- `venta_guia_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `venta_guia_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `venta_guia_empresa_id_pagador_id_fkey`: `FOREIGN KEY (empresa_id, pagador_id) REFERENCES tercero(empresa_id, id)`
- `venta_guia_empresa_id_remitente_id_fkey`: `FOREIGN KEY (empresa_id, remitente_id) REFERENCES tercero(empresa_id, id)`
- `venta_guia_empresa_id_subcontratador_id_fkey`: `FOREIGN KEY (empresa_id, subcontratador_id) REFERENCES tercero(empresa_id, id)`
- `venta_guia_empresa_id_venta_id_fkey`: `FOREIGN KEY (empresa_id, venta_id) REFERENCES venta(empresa_id, documento_id)`
- `venta_guia_generado_por_fkey`: `FOREIGN KEY (generado_por) REFERENCES usuario(id)`
- `venta_guia_pkey`: `PRIMARY KEY (empresa_id, id)`
- `venta_guia_empresa_id_documento_id_key`: `UNIQUE (empresa_id, documento_id)`
- `venta_guia_empresa_id_serie_numero_key`: `UNIQUE (empresa_id, serie, numero)`
- triggers: `auditar_venta_guia`, `modulo_activo`

## `venta_guia_conductor`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `guia_id` | uuid | no |  |
| `orden` | smallint | no |  |
| `tipo` | text | no |  |
| `numero` | text | no |  |
| `nombres` | text | no |  |
| `apellidos` | text | no |  |
| `licencia` | text | no |  |

Restricciones:

- `venta_guia_conductor_apellidos_check1`: `CHECK (((length(apellidos) >= 2) AND (length(apellidos) <= 250)))`
- `venta_guia_conductor_licencia_check1`: `CHECK ((licencia ~ '^[0-9A-Z]{9,10}$'::text))`
- `venta_guia_conductor_nombres_check1`: `CHECK (((length(nombres) >= 2) AND (length(nombres) <= 250)))`
- `venta_guia_conductor_numero_check1`: `CHECK ((numero ~ '^[0-9A-Z]{8,15}$'::text))`
- `venta_guia_conductor_orden_check`: `CHECK (((orden >= 1) AND (orden <= 2)))`
- `venta_guia_conductor_tipo_check1`: `CHECK ((tipo = ANY (ARRAY['1'::text, '4'::text, '7'::text, 'A'::text])))`
- `venta_guia_conductor_empresa_id_guia_id_fkey`: `FOREIGN KEY (empresa_id, guia_id) REFERENCES venta_guia(empresa_id, id)`
- `venta_guia_conductor_pkey`: `PRIMARY KEY (empresa_id, guia_id, orden)`
- `venta_guia_conductor_empresa_id_guia_id_tipo_numero_key`: `UNIQUE (empresa_id, guia_id, tipo, numero)`
- triggers: `auditar_venta_guia_conductor`, `modulo_activo`

## `venta_guia_documento`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `guia_id` | uuid | no |  |
| `linea` | smallint | no |  |
| `tipo` | character(2) | no |  |
| `numero` | text | no |  |
| `emisor_ruc` | text | sí |  |

Restricciones:

- `venta_guia_documento_emisor_ruc_check`: `CHECK ((emisor_ruc ~ '^(10|15|17|20)[0-9]{9}$'::text))`
- `venta_guia_documento_linea_check`: `CHECK (((linea >= 1) AND (linea <= 20)))`
- `venta_guia_documento_numero_check`: `CHECK ((numero ~ '^[0-9A-Z-]{1,30}$'::text))`
- `venta_guia_documento_tipo_check`: `CHECK ((tipo = ANY (ARRAY['01'::bpchar, '03'::bpchar, '04'::bpchar, '09'::bpchar, '12'::bpchar, '31'::bpchar, '48'::bpchar, '49'::bpchar, '50'::bpchar, '52'::bpchar, '80'::bpchar, '81'::bpchar])))`
- `venta_guia_documento_empresa_id_guia_id_fkey`: `FOREIGN KEY (empresa_id, guia_id) REFERENCES venta_guia(empresa_id, id)`
- `venta_guia_documento_pkey`: `PRIMARY KEY (empresa_id, guia_id, linea)`
- `venta_guia_documento_empresa_id_guia_id_tipo_numero_key`: `UNIQUE (empresa_id, guia_id, tipo, numero)`
- triggers: `auditar_venta_guia_documento`, `modulo_activo`

## `venta_guia_linea`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `guia_id` | uuid | no |  |
| `linea` | smallint | no |  |
| `item_id` | uuid | sí |  |
| `descripcion` | text | no |  |
| `cantidad` | numeric(18,6) | no |  |
| `unidad` | text | no |  |

Restricciones:

- `venta_guia_linea_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
- `venta_guia_linea_descripcion_check`: `CHECK (((length(btrim(descripcion)) >= 1) AND (length(btrim(descripcion)) <= 500)))`
- `venta_guia_linea_linea_check`: `CHECK (((linea >= 1) AND (linea <= 999)))`
- `venta_guia_linea_unidad_check`: `CHECK ((unidad ~ '^[A-Z0-9]{1,3}$'::text))`
- `venta_guia_linea_empresa_id_guia_id_fkey`: `FOREIGN KEY (empresa_id, guia_id) REFERENCES venta_guia(empresa_id, id)`
- `venta_guia_linea_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `venta_guia_linea_pkey`: `PRIMARY KEY (empresa_id, guia_id, linea)`
- triggers: `auditar_venta_guia_linea`, `modulo_activo`

## `venta_guia_vehiculo`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `guia_id` | uuid | no |  |
| `orden` | smallint | no |  |
| `placa` | text | no |  |
| `tuce` | text | sí |  |

Restricciones:

- `venta_guia_vehiculo_orden_check`: `CHECK (((orden >= 1) AND (orden <= 2)))`
- `venta_guia_vehiculo_placa_check`: `CHECK ((placa ~ '^[A-Z0-9]{6,8}$'::text))`
- `venta_guia_vehiculo_tuce_check`: `CHECK ((tuce ~ '^[0-9A-Z-]{1,15}$'::text))`
- `venta_guia_vehiculo_empresa_id_guia_id_fkey`: `FOREIGN KEY (empresa_id, guia_id) REFERENCES venta_guia(empresa_id, id)`
- `venta_guia_vehiculo_pkey`: `PRIMARY KEY (empresa_id, guia_id, orden)`
- `venta_guia_vehiculo_empresa_id_guia_id_placa_key`: `UNIQUE (empresa_id, guia_id, placa)`
- triggers: `auditar_venta_guia_vehiculo`, `modulo_activo`

## `venta_linea`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `linea` | integer | no |  |
| `item_id` | uuid | no |  |
| `descripcion` | text | no |  |
| `cantidad` | numeric(20,6) | no |  |
| `afectacion` | text | no |  |
| `base` | numeric(18,2) | no |  |
| `igv` | numeric(18,2) | no | `0` |
| `centro_costo_id` | uuid | sí |  |
| `ubicacion_id` | uuid | sí |  |
| `objeto_costo_id` | uuid | sí |  |

Restricciones:

- `venta_linea_afectacion_check`: `CHECK ((afectacion = ANY (ARRAY['10'::text, '20'::text, '30'::text, '40'::text])))`
- `venta_linea_base_check`: `CHECK ((base >= (0)::numeric))`
- `venta_linea_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
- `venta_linea_check`: `CHECK (((afectacion = '10'::text) OR (igv = (0)::numeric)))`
- `venta_linea_descripcion_check`: `CHECK (((length(descripcion) >= 1) AND (length(descripcion) <= 250)))`
- `venta_linea_igv_check`: `CHECK ((igv >= (0)::numeric))`
- `venta_linea_linea_check`: `CHECK (((linea >= 1) AND (linea <= 9999)))`
- `venta_linea_empresa_id_centro_costo_id_fkey`: `FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id)`
- `venta_linea_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES venta(empresa_id, documento_id)`
- `venta_linea_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `venta_linea_empresa_id_ubicacion_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id)`
- `venta_linea_objeto_fk`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `venta_linea_pkey`: `PRIMARY KEY (empresa_id, documento_id, linea)`
- triggers: `modulo_activo`

## `venta_percepcion`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `serie` | text | no |  |
| `numero` | integer | no |  |
| `fecha` | date | no |  |
| `cliente_id` | uuid | no |  |
| `regimen` | character(2) | no |  |
| `tasa` | numeric(6,4) | no |  |
| `total_percibido` | numeric(14,2) | no |  |
| `total_cobrado` | numeric(14,2) | no |  |
| `observacion` | text | sí |  |
| `nombre` | text | no |  |
| `xml` | bytea | no |  |
| `resumen` | text | no |  |
| `estado` | text | no |  |
| `codigo` | text | sí |  |
| `descripcion` | text | sí |  |
| `observaciones` | text[] | no | `'{}'::text[]` |
| `cdr` | bytea | sí |  |
| `intentos` | integer | no | `0` |
| `generado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `generado_por` | uuid | no |  |
| `enviado_en` | timestamp with time zone | sí |  |

Restricciones:

- `venta_percepcion_check`: `CHECK (((estado <> ALL (ARRAY['aceptado'::text, 'observado'::text])) OR (cdr IS NOT NULL)))`
- `venta_percepcion_codigo_check`: `CHECK ((codigo ~ '^[0-9]{1,4}$'::text))`
- `venta_percepcion_descripcion_check`: `CHECK ((length(descripcion) <= 500))`
- `venta_percepcion_estado_check`: `CHECK ((estado = ANY (ARRAY['firmado'::text, 'aceptado'::text, 'observado'::text, 'rechazado'::text, 'excepcion'::text, 'error'::text, 'revertido'::text])))`
- `venta_percepcion_intentos_check`: `CHECK ((intentos >= 0))`
- `venta_percepcion_nombre_check`: `CHECK ((nombre ~ '^[0-9]{11}-40-P[A-Z0-9]{3}-[0-9]{1,8}$'::text))`
- `venta_percepcion_numero_check`: `CHECK (((numero >= 1) AND (numero <= 99999999)))`
- `venta_percepcion_observacion_check`: `CHECK ((length(observacion) <= 250))`
- `venta_percepcion_regimen_check`: `CHECK ((regimen = ANY (ARRAY['01'::bpchar, '02'::bpchar, '03'::bpchar])))`
- `venta_percepcion_resumen_check`: `CHECK (((length(resumen) >= 20) AND (length(resumen) <= 100)))`
- `venta_percepcion_serie_check`: `CHECK ((serie ~ '^P[A-Z0-9]{3}$'::text))`
- `venta_percepcion_tasa_check`: `CHECK (((tasa > (0)::numeric) AND (tasa < (1)::numeric)))`
- `venta_percepcion_total_cobrado_check`: `CHECK ((total_cobrado > (0)::numeric))`
- `venta_percepcion_total_percibido_check`: `CHECK ((total_percibido > (0)::numeric))`
- `venta_percepcion_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `venta_percepcion_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `venta_percepcion_generado_por_fkey`: `FOREIGN KEY (generado_por) REFERENCES usuario(id)`
- `venta_percepcion_pkey`: `PRIMARY KEY (empresa_id, id)`
- `venta_percepcion_empresa_id_serie_numero_key`: `UNIQUE (empresa_id, serie, numero)`
- triggers: `auditar_venta_percepcion`, `modulo_activo`

## `venta_percepcion_cobro`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `movimiento_id` | uuid | no |  |
| `evento_id` | uuid | no |  |
| `cliente_id` | uuid | no |  |
| `tipo` | character(2) | no |  |
| `comprobante` | text | no |  |
| `fecha_emision` | date | no |  |
| `total` | numeric(14,2) | no |  |
| `numero_cobro` | smallint | no |  |
| `cobrado` | numeric(14,2) | no |  |
| `fecha_cobro` | date | no |  |
| `percibido` | numeric(14,2) | no |  |
| `percepcion_id` | uuid | sí |  |

Restricciones:

- `venta_percepcion_cobro_cobrado_check`: `CHECK ((cobrado > (0)::numeric))`
- `venta_percepcion_cobro_comprobante_check`: `CHECK (((length(comprobante) >= 1) AND (length(comprobante) <= 40)))`
- `venta_percepcion_cobro_numero_cobro_check`: `CHECK (((numero_cobro >= 1) AND (numero_cobro <= 999)))`
- `venta_percepcion_cobro_percibido_check`: `CHECK ((percibido > (0)::numeric))`
- `venta_percepcion_cobro_tipo_check`: `CHECK ((tipo = ANY (ARRAY['01'::bpchar, '03'::bpchar, '08'::bpchar])))`
- `venta_percepcion_cobro_total_check`: `CHECK ((total > (0)::numeric))`
- `venta_percepcion_cobro_empresa_id_cliente_id_fkey`: `FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)`
- `venta_percepcion_cobro_empresa_id_movimiento_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_id) REFERENCES documento(empresa_id, id)`
- `venta_percepcion_cobro_empresa_id_percepcion_id_fkey`: `FOREIGN KEY (empresa_id, percepcion_id) REFERENCES venta_percepcion(empresa_id, id)`
- `venta_percepcion_cobro_pkey`: `PRIMARY KEY (empresa_id, movimiento_id)`
- triggers: `auditar_venta_percepcion_cobro`, `modulo_activo`

## `venta_retencion`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `serie` | text | no |  |
| `numero` | integer | no |  |
| `fecha` | date | no |  |
| `proveedor_id` | uuid | no |  |
| `tasa` | numeric(6,4) | no |  |
| `total_retenido` | numeric(14,2) | no |  |
| `total_pagado` | numeric(14,2) | no |  |
| `observacion` | text | sí |  |
| `nombre` | text | no |  |
| `xml` | bytea | no |  |
| `resumen` | text | no |  |
| `estado` | text | no |  |
| `codigo` | text | sí |  |
| `descripcion` | text | sí |  |
| `observaciones` | text[] | no | `'{}'::text[]` |
| `cdr` | bytea | sí |  |
| `intentos` | integer | no | `0` |
| `generado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `generado_por` | uuid | no |  |
| `enviado_en` | timestamp with time zone | sí |  |

Restricciones:

- `venta_retencion_check`: `CHECK (((estado <> ALL (ARRAY['aceptado'::text, 'observado'::text])) OR (cdr IS NOT NULL)))`
- `venta_retencion_codigo_check`: `CHECK ((codigo ~ '^[0-9]{1,4}$'::text))`
- `venta_retencion_descripcion_check`: `CHECK ((length(descripcion) <= 500))`
- `venta_retencion_estado_check`: `CHECK ((estado = ANY (ARRAY['firmado'::text, 'aceptado'::text, 'observado'::text, 'rechazado'::text, 'excepcion'::text, 'error'::text, 'revertido'::text])))`
- `venta_retencion_intentos_check`: `CHECK ((intentos >= 0))`
- `venta_retencion_nombre_check`: `CHECK ((nombre ~ '^[0-9]{11}-20-R[A-Z0-9]{3}-[0-9]{1,8}$'::text))`
- `venta_retencion_numero_check`: `CHECK (((numero >= 1) AND (numero <= 99999999)))`
- `venta_retencion_observacion_check`: `CHECK ((length(observacion) <= 250))`
- `venta_retencion_resumen_check`: `CHECK (((length(resumen) >= 20) AND (length(resumen) <= 100)))`
- `venta_retencion_serie_check`: `CHECK ((serie ~ '^R[A-Z0-9]{3}$'::text))`
- `venta_retencion_tasa_check`: `CHECK (((tasa > (0)::numeric) AND (tasa < (1)::numeric)))`
- `venta_retencion_total_pagado_check`: `CHECK ((total_pagado > (0)::numeric))`
- `venta_retencion_total_retenido_check`: `CHECK ((total_retenido > (0)::numeric))`
- `venta_retencion_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `venta_retencion_empresa_id_proveedor_id_fkey`: `FOREIGN KEY (empresa_id, proveedor_id) REFERENCES tercero(empresa_id, id)`
- `venta_retencion_generado_por_fkey`: `FOREIGN KEY (generado_por) REFERENCES usuario(id)`
- `venta_retencion_pkey`: `PRIMARY KEY (empresa_id, id)`
- `venta_retencion_empresa_id_serie_numero_key`: `UNIQUE (empresa_id, serie, numero)`
- triggers: `auditar_venta_retencion`, `modulo_activo`

## `venta_retencion_pago`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `movimiento_id` | uuid | no |  |
| `evento_id` | uuid | no |  |
| `proveedor_id` | uuid | no |  |
| `tipo` | character(2) | no |  |
| `comprobante` | text | no |  |
| `fecha_emision` | date | no |  |
| `total` | numeric(14,2) | no |  |
| `moneda` | character(3) | no |  |
| `numero_pago` | smallint | no |  |
| `pagado` | numeric(14,2) | no |  |
| `fecha_pago` | date | no |  |
| `retenido` | numeric(14,2) | no |  |
| `tipo_cambio` | numeric(12,6) | sí |  |
| `retencion_id` | uuid | sí |  |

Restricciones:

- `venta_retencion_pago_check`: `CHECK (((moneda = 'PEN'::bpchar) = (tipo_cambio IS NULL)))`
- `venta_retencion_pago_comprobante_check`: `CHECK (((length(comprobante) >= 1) AND (length(comprobante) <= 40)))`
- `venta_retencion_pago_moneda_check`: `CHECK ((moneda ~ '^[A-Z]{3}$'::text))`
- `venta_retencion_pago_numero_pago_check`: `CHECK (((numero_pago >= 1) AND (numero_pago <= 999)))`
- `venta_retencion_pago_pagado_check`: `CHECK ((pagado > (0)::numeric))`
- `venta_retencion_pago_retenido_check`: `CHECK ((retenido > (0)::numeric))`
- `venta_retencion_pago_tipo_cambio_check`: `CHECK ((tipo_cambio > (0)::numeric))`
- `venta_retencion_pago_tipo_check`: `CHECK ((tipo = ANY (ARRAY['01'::bpchar, '08'::bpchar])))`
- `venta_retencion_pago_total_check`: `CHECK ((total > (0)::numeric))`
- `venta_retencion_pago_empresa_id_movimiento_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_id) REFERENCES documento(empresa_id, id)`
- `venta_retencion_pago_empresa_id_proveedor_id_fkey`: `FOREIGN KEY (empresa_id, proveedor_id) REFERENCES tercero(empresa_id, id)`
- `venta_retencion_pago_empresa_id_retencion_id_fkey`: `FOREIGN KEY (empresa_id, retencion_id) REFERENCES venta_retencion(empresa_id, id)`
- `venta_retencion_pago_pkey`: `PRIMARY KEY (empresa_id, movimiento_id)`
- triggers: `auditar_venta_retencion_pago`, `modulo_activo`

## `venta_reversion`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `fecha_generacion` | date | no |  |
| `correlativo` | integer | no |  |
| `fecha_referencia` | date | no |  |
| `nombre` | text | no |  |
| `xml` | bytea | no |  |
| `resumen` | text | no |  |
| `estado` | text | no |  |
| `ticket` | text | sí |  |
| `codigo` | text | sí |  |
| `descripcion` | text | sí |  |
| `observaciones` | text[] | no | `'{}'::text[]` |
| `cdr` | bytea | sí |  |
| `aplicada` | boolean | no | `false` |
| `intentos` | integer | no | `0` |
| `generado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `generado_por` | uuid | no |  |
| `enviado_en` | timestamp with time zone | sí |  |
| `consultado_en` | timestamp with time zone | sí |  |

Restricciones:

- `venta_reversion_check`: `CHECK ((fecha_referencia <= fecha_generacion))`
- `venta_reversion_check1`: `CHECK (((estado <> 'enviado'::text) OR (ticket IS NOT NULL)))`
- `venta_reversion_check2`: `CHECK (((estado <> ALL (ARRAY['aceptado'::text, 'observado'::text])) OR (cdr IS NOT NULL)))`
- `venta_reversion_check3`: `CHECK (((NOT aplicada) OR (estado = ANY (ARRAY['aceptado'::text, 'observado'::text]))))`
- `venta_reversion_codigo_check`: `CHECK ((codigo ~ '^[0-9]{1,4}$'::text))`
- `venta_reversion_correlativo_check`: `CHECK (((correlativo >= 1) AND (correlativo <= 99999)))`
- `venta_reversion_descripcion_check`: `CHECK ((length(descripcion) <= 500))`
- `venta_reversion_estado_check`: `CHECK ((estado = ANY (ARRAY['firmado'::text, 'enviado'::text, 'aceptado'::text, 'observado'::text, 'rechazado'::text, 'excepcion'::text, 'error'::text])))`
- `venta_reversion_intentos_check`: `CHECK ((intentos >= 0))`
- `venta_reversion_nombre_check`: `CHECK ((nombre ~ '^[0-9]{11}-RR-[0-9]{8}-[0-9]{1,5}$'::text))`
- `venta_reversion_resumen_check`: `CHECK (((length(resumen) >= 20) AND (length(resumen) <= 100)))`
- `venta_reversion_ticket_check`: `CHECK ((ticket ~ '^[0-9A-Za-z-]{1,40}$'::text))`
- `venta_reversion_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `venta_reversion_generado_por_fkey`: `FOREIGN KEY (generado_por) REFERENCES usuario(id)`
- `venta_reversion_pkey`: `PRIMARY KEY (empresa_id, id)`
- `venta_reversion_empresa_id_fecha_generacion_correlativo_key`: `UNIQUE (empresa_id, fecha_generacion, correlativo)`
- triggers: `auditar_venta_reversion`, `modulo_activo`

## `venta_reversion_linea`

Capa: modulo · módulo: ventas · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `reversion_id` | uuid | no |  |
| `linea` | smallint | no |  |
| `retencion_id` | uuid | sí |  |
| `percepcion_id` | uuid | sí |  |
| `motivo` | text | no |  |

Restricciones:

- `venta_reversion_linea_check`: `CHECK (((retencion_id IS NULL) <> (percepcion_id IS NULL)))`
- `venta_reversion_linea_linea_check`: `CHECK (((linea >= 1) AND (linea <= 500)))`
- `venta_reversion_linea_motivo_check`: `CHECK (((length(btrim(motivo)) >= 1) AND (length(btrim(motivo)) <= 100)))`
- `venta_reversion_linea_empresa_id_percepcion_id_fkey`: `FOREIGN KEY (empresa_id, percepcion_id) REFERENCES venta_percepcion(empresa_id, id)`
- `venta_reversion_linea_empresa_id_retencion_id_fkey`: `FOREIGN KEY (empresa_id, retencion_id) REFERENCES venta_retencion(empresa_id, id)`
- `venta_reversion_linea_empresa_id_reversion_id_fkey`: `FOREIGN KEY (empresa_id, reversion_id) REFERENCES venta_reversion(empresa_id, id)`
- `venta_reversion_linea_pkey`: `PRIMARY KEY (empresa_id, reversion_id, linea)`
- `venta_reversion_linea_empresa_id_reversion_id_percepcion_id_key`: `UNIQUE (empresa_id, reversion_id, percepcion_id)`
- `venta_reversion_linea_empresa_id_reversion_id_retencion_id_key`: `UNIQUE (empresa_id, reversion_id, retencion_id)`
- triggers: `auditar_venta_reversion_linea`, `modulo_activo`

## `vsc_jornada`

Capa: modulo · módulo: visitas_campo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `usuario_id` | uuid | no |  |
| `fecha` | date | no |  |
| `inicio` | timestamp with time zone | no | `clock_timestamp()` |
| `fin` | timestamp with time zone | sí |  |

Restricciones:

- `vsc_jornada_check`: `CHECK (((fin IS NULL) OR (fin >= inicio)))`
- `vsc_jornada_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `vsc_jornada_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES usuario(id)`
- `vsc_jornada_pkey`: `PRIMARY KEY (empresa_id, id)`
- índice `vsc_jornada_abierta`: `CREATE UNIQUE INDEX vsc_jornada_abierta ON public.vsc_jornada USING btree (empresa_id, usuario_id) WHERE (fin IS NULL)`
- triggers: `auditar_vsc_jornada`, `modulo_activo`

## `vsc_lugar`

Capa: modulo · módulo: visitas_campo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `nombre` | text | no |  |
| `tercero_id` | uuid | sí |  |
| `direccion` | text | sí |  |
| `latitud` | numeric(9,6) | no |  |
| `longitud` | numeric(9,6) | no |  |
| `radio_m` | smallint | no | `150` |
| `activo` | boolean | no | `true` |

Restricciones:

- `vsc_lugar_direccion_check`: `CHECK (((length(direccion) >= 3) AND (length(direccion) <= 200)))`
- `vsc_lugar_latitud_check`: `CHECK (((latitud >= ('-90'::integer)::numeric) AND (latitud <= (90)::numeric)))`
- `vsc_lugar_longitud_check`: `CHECK (((longitud >= ('-180'::integer)::numeric) AND (longitud <= (180)::numeric)))`
- `vsc_lugar_nombre_check`: `CHECK (((length(nombre) >= 2) AND (length(nombre) <= 80)))`
- `vsc_lugar_radio_m_check`: `CHECK (((radio_m >= 30) AND (radio_m <= 2000)))`
- `vsc_lugar_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `vsc_lugar_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `vsc_lugar_pkey`: `PRIMARY KEY (empresa_id, id)`
- `vsc_lugar_empresa_id_nombre_key`: `UNIQUE (empresa_id, nombre)`
- triggers: `auditar_vsc_lugar`, `modulo_activo`

## `vsc_posicion`

Capa: modulo · módulo: visitas_campo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `jornada_id` | uuid | no |  |
| `momento` | timestamp with time zone | no |  |
| `latitud` | numeric(9,6) | no |  |
| `longitud` | numeric(9,6) | no |  |
| `precision_m` | integer | no |  |
| `recibido` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `vsc_posicion_latitud_check`: `CHECK (((latitud >= ('-90'::integer)::numeric) AND (latitud <= (90)::numeric)))`
- `vsc_posicion_longitud_check`: `CHECK (((longitud >= ('-180'::integer)::numeric) AND (longitud <= (180)::numeric)))`
- `vsc_posicion_precision_m_check`: `CHECK (((precision_m >= 0) AND (precision_m <= 100000)))`
- `vsc_posicion_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `vsc_posicion_empresa_id_jornada_id_fkey`: `FOREIGN KEY (empresa_id, jornada_id) REFERENCES vsc_jornada(empresa_id, id)`
- `vsc_posicion_pkey`: `PRIMARY KEY (empresa_id, jornada_id, momento)`
- triggers: `modulo_activo`

## `vsc_ruta`

Capa: modulo · módulo: visitas_campo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `fecha` | date | no |  |
| `usuario_id` | uuid | no |  |
| `lugar_id` | uuid | no |  |
| `orden` | smallint | no |  |

Restricciones:

- `vsc_ruta_orden_check`: `CHECK (((orden >= 1) AND (orden <= 50)))`
- `vsc_ruta_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `vsc_ruta_empresa_id_lugar_id_fkey`: `FOREIGN KEY (empresa_id, lugar_id) REFERENCES vsc_lugar(empresa_id, id)`
- `vsc_ruta_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES usuario(id)`
- `vsc_ruta_pkey`: `PRIMARY KEY (empresa_id, fecha, usuario_id, lugar_id)`
- `vsc_ruta_empresa_id_fecha_usuario_id_orden_key`: `UNIQUE (empresa_id, fecha, usuario_id, orden)`
- triggers: `auditar_vsc_ruta`, `modulo_activo`

## `vsc_visita`

Capa: modulo · módulo: visitas_campo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `id` | uuid | no | `gen_random_uuid()` |
| `usuario_id` | uuid | no |  |
| `lugar_id` | uuid | no |  |
| `fecha` | date | no |  |
| `llegada` | timestamp with time zone | no | `clock_timestamp()` |
| `llegada_latitud` | numeric(9,6) | no |  |
| `llegada_longitud` | numeric(9,6) | no |  |
| `llegada_precision_m` | integer | no |  |
| `llegada_distancia_m` | integer | no |  |
| `salida` | timestamp with time zone | sí |  |
| `salida_latitud` | numeric(9,6) | sí |  |
| `salida_longitud` | numeric(9,6) | sí |  |
| `salida_precision_m` | integer | sí |  |
| `salida_distancia_m` | integer | sí |  |
| `nota` | text | sí |  |

Restricciones:

- `vsc_visita_check`: `CHECK ((((salida IS NULL) = (salida_latitud IS NULL)) AND ((salida IS NULL) = (salida_longitud IS NULL)) AND ((salida IS NULL) = (salida_precision_m IS NULL)) AND ((salida IS NULL) = (salida_distancia_m IS NULL))))`
- `vsc_visita_check1`: `CHECK (((salida IS NULL) OR (salida >= llegada)))`
- `vsc_visita_llegada_distancia_m_check`: `CHECK ((llegada_distancia_m >= 0))`
- `vsc_visita_llegada_latitud_check`: `CHECK (((llegada_latitud >= ('-90'::integer)::numeric) AND (llegada_latitud <= (90)::numeric)))`
- `vsc_visita_llegada_longitud_check`: `CHECK (((llegada_longitud >= ('-180'::integer)::numeric) AND (llegada_longitud <= (180)::numeric)))`
- `vsc_visita_llegada_precision_m_check`: `CHECK (((llegada_precision_m >= 0) AND (llegada_precision_m <= 100000)))`
- `vsc_visita_nota_check`: `CHECK (((length(nota) >= 1) AND (length(nota) <= 300)))`
- `vsc_visita_salida_distancia_m_check`: `CHECK ((salida_distancia_m >= 0))`
- `vsc_visita_salida_latitud_check`: `CHECK (((salida_latitud >= ('-90'::integer)::numeric) AND (salida_latitud <= (90)::numeric)))`
- `vsc_visita_salida_longitud_check`: `CHECK (((salida_longitud >= ('-180'::integer)::numeric) AND (salida_longitud <= (180)::numeric)))`
- `vsc_visita_salida_precision_m_check`: `CHECK (((salida_precision_m >= 0) AND (salida_precision_m <= 100000)))`
- `vsc_visita_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `vsc_visita_empresa_id_lugar_id_fkey`: `FOREIGN KEY (empresa_id, lugar_id) REFERENCES vsc_lugar(empresa_id, id)`
- `vsc_visita_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES usuario(id)`
- `vsc_visita_pkey`: `PRIMARY KEY (empresa_id, id)`
- índice `vsc_visita_abierta`: `CREATE UNIQUE INDEX vsc_visita_abierta ON public.vsc_visita USING btree (empresa_id, usuario_id) WHERE (salida IS NULL)`
- índice `vsc_visita_fecha`: `CREATE INDEX vsc_visita_fecha ON public.vsc_visita USING btree (empresa_id, fecha)`
- triggers: `auditar_vsc_visita`, `modulo_activo`

## `almacen`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `tipo` | text | no |  |
| `nombre` | text | sí |  |

Restricciones:

- `almacen_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 120)))`
- `almacen_tipo_check`: `CHECK ((tipo = ANY (ARRAY['propio'::text, 'en_tercero'::text, 'saldos'::text, 'segundas'::text, 'tienda'::text, 'transito'::text])))`
- `almacen_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `almacen_pkey`: `PRIMARY KEY (id)`
- `almacen_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `almacen_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `config_sensible`

## `catalogo_sunat`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `catalogo` | text | no |  |
| `codigo` | text | no |  |
| `descripcion` | text | no |  |

Restricciones:

- `catalogo_sunat_catalogo_check`: `CHECK ((catalogo ~ '^[a-z0-9_]{2,20}$'::text))`
- `catalogo_sunat_codigo_check`: `CHECK ((codigo ~ '^[0-9A-Z]{1,4}$'::text))`
- `catalogo_sunat_descripcion_check`: `CHECK (((length(descripcion) >= 1) AND (length(descripcion) <= 200)))`
- `catalogo_sunat_pkey`: `PRIMARY KEY (catalogo, codigo)`

## `centro_costo`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `destino` | text | no |  |
| `cuenta_destino` | character varying(6) | sí |  |
| `cif` | boolean | no | `false` |

Restricciones:

- `centro_costo_cif_produccion`: `CHECK (((NOT cif) OR (destino = 'produccion'::text)))`
- `centro_costo_cif_sin_destino`: `CHECK (((NOT cif) OR (cuenta_destino IS NULL)))`
- `centro_costo_destino_check`: `CHECK ((destino = ANY (ARRAY['produccion'::text, 'administracion'::text, 'ventas'::text, 'financiero'::text])))`
- `centro_costo_empresa_id_cuenta_destino_fkey`: `FOREIGN KEY (empresa_id, cuenta_destino) REFERENCES cuenta(empresa_id, codigo)`
- `centro_costo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `centro_costo_pkey`: `PRIMARY KEY (id)`
- `centro_costo_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `centro_costo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `config_sensible`

## `cronograma_tributario`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `periodo` | character(7) | no |  |
| `grupo` | text | no |  |
| `vence` | date | no |  |
| `anexo` | text | no |  |

Restricciones:

- `cronograma_tributario_anexo_check`: `CHECK ((anexo = ANY (ARRAY['I'::text, 'II'::text])))`
- `cronograma_tributario_grupo_check`: `CHECK ((grupo = ANY (ARRAY['0'::text, '1'::text, '2-3'::text, '4-5'::text, '6-7'::text, '8-9'::text, 'buc'::text])))`
- `cronograma_tributario_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `cronograma_tributario_pkey`: `PRIMARY KEY (anexo, periodo, grupo)`

## `edicion`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `codigo` | text | no |  |
| `nombre` | text | no |  |

Restricciones:

- `edicion_codigo_check`: `CHECK ((codigo = ANY (ARRAY['confeccion'::text, 'textil'::text, 'manufactura'::text, 'comercial'::text, 'contable'::text, 'export'::text, 'agro'::text, 'micro'::text, 'enterprise'::text])))`
- `edicion_pkey`: `PRIMARY KEY (codigo)`

## `edicion_modulo`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `edicion` | text | no |  |
| `modulo` | text | no |  |
| `incluido` | boolean | no |  |

Restricciones:

- `edicion_modulo_edicion_fkey`: `FOREIGN KEY (edicion) REFERENCES edicion(codigo)`
- `edicion_modulo_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `edicion_modulo_pkey`: `PRIMARY KEY (edicion, modulo)`

## `empresa`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `ruc` | character(11) | no |  |
| `razon_social` | text | no |  |
| `moneda_funcional` | character(3) | no | `'PEN'::bpchar` |
| `activa` | boolean | no | `true` |

Restricciones:

- `empresa_moneda_funcional_check`: `CHECK ((moneda_funcional ~ '^[A-Z]{3}$'::text))`
- `empresa_razon_social_check`: `CHECK (((length(razon_social) >= 1) AND (length(razon_social) <= 200)))`
- `empresa_ruc_check`: `CHECK ((ruc ~ '^(10|15|17|20)[0-9]{9}$'::text))`
- `empresa_pkey`: `PRIMARY KEY (id)`
- `empresa_ruc_key`: `UNIQUE (ruc)`

## `empresa_perfil`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `nombre_comercial` | text | sí |  |
| `domicilio` | text | no |  |
| `ubigeo` | character(6) | sí |  |
| `regimen_tributario` | text | sí |  |
| `ciiu` | character(4) | sí |  |
| `representante` | text | no |  |
| `representante_documento` | text | no |  |
| `representante_cargo` | text | no |  |
| `telefono` | text | sí |  |
| `correo` | text | sí |  |
| `actualizado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `actualizado_por` | uuid | sí |  |
| `igv_tasa_especial` | boolean | no | `false` |

Restricciones:

- `empresa_perfil_ciiu_check`: `CHECK ((ciiu ~ '^[0-9]{4}$'::text))`
- `empresa_perfil_correo_check`: `CHECK (((correo ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'::text) AND (length(correo) <= 120)))`
- `empresa_perfil_domicilio_check`: `CHECK (((length(domicilio) >= 5) AND (length(domicilio) <= 200)))`
- `empresa_perfil_nombre_comercial_check`: `CHECK (((length(nombre_comercial) >= 1) AND (length(nombre_comercial) <= 150)))`
- `empresa_perfil_regimen_tributario_check`: `CHECK ((regimen_tributario = ANY (ARRAY['general'::text, 'mype'::text, 'especial'::text])))`
- `empresa_perfil_representante_cargo_check`: `CHECK (((length(representante_cargo) >= 3) AND (length(representante_cargo) <= 80)))`
- `empresa_perfil_representante_check`: `CHECK (((length(representante) >= 3) AND (length(representante) <= 150)))`
- `empresa_perfil_representante_documento_check`: `CHECK ((representante_documento ~ '^[0-9A-Z]{8,12}$'::text))`
- `empresa_perfil_telefono_check`: `CHECK ((telefono ~ '^[0-9+() -]{6,20}$'::text))`
- `empresa_perfil_ubigeo_check`: `CHECK ((ubigeo ~ '^[0-9]{6}$'::text))`
- `empresa_perfil_actualizado_por_fkey`: `FOREIGN KEY (actualizado_por) REFERENCES usuario(id)`
- `empresa_perfil_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `empresa_perfil_pkey`: `PRIMARY KEY (empresa_id)`
- triggers: `auditar_empresa_perfil`, `config_sensible`

## `item`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `descripcion` | text | no |  |
| `tipo` | text | no |  |
| `unidad_base` | text | no |  |
| `rubro_id` | uuid | no |  |

Restricciones:

- `item_codigo_check`: `CHECK (((length(codigo) >= 1) AND (length(codigo) <= 40)))`
- `item_tipo_check`: `CHECK ((tipo = ANY (ARRAY['hilo'::text, 'tela'::text, 'avio'::text, 'prenda'::text, 'servicio'::text, 'suministro'::text, 'agricola'::text, 'otro'::text])))`
- `item_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `item_empresa_id_rubro_id_fkey`: `FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id)`
- `item_unidad_base_fkey`: `FOREIGN KEY (unidad_base) REFERENCES unidad(codigo)`
- `item_pkey`: `PRIMARY KEY (id)`
- `item_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `item_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_item`, `config_sensible`

## `item_unidad`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `unidad` | text | no |  |
| `factor_a_base` | numeric(20,9) | no |  |
| `vigencia` | daterange | no |  |

Restricciones:

- `item_unidad_factor_a_base_check`: `CHECK ((factor_a_base > (0)::numeric))`
- `item_unidad_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `item_unidad_unidad_fkey`: `FOREIGN KEY (unidad) REFERENCES unidad(codigo)`
- `item_unidad_pkey`: `PRIMARY KEY (id)`
- `item_unidad_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `item_unidad_empresa_id_item_id_unidad_vigencia_excl`: `EXCLUDE USING gist (empresa_id WITH =, item_id WITH =, unidad WITH =, vigencia WITH &&)`
- triggers: `config_sensible`

## `modulo`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `capa` | text | no |  |
| `padre` | text | sí |  |

Restricciones:

- `modulo_capa_check`: `CHECK ((capa = ANY (ARRAY['nucleo'::text, 'plataforma'::text, 'modulo'::text])))`
- `modulo_check`: `CHECK ((padre <> codigo))`
- `modulo_codigo_check`: `CHECK ((codigo ~ '^[a-z_]{3,30}$'::text))`
- `modulo_padre_fkey`: `FOREIGN KEY (padre) REFERENCES modulo(codigo)`
- `modulo_pkey`: `PRIMARY KEY (codigo)`

## `modulo_dependencia`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `modulo` | text | no |  |
| `requiere` | text | no |  |
| `obligatoria` | boolean | no |  |

Restricciones:

- `modulo_dependencia_check`: `CHECK ((modulo <> requiere))`
- `modulo_dependencia_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `modulo_dependencia_requiere_fkey`: `FOREIGN KEY (requiere) REFERENCES modulo(codigo)`
- `modulo_dependencia_pkey`: `PRIMARY KEY (modulo, requiere)`
- triggers: `dependencia_sin_ciclo`

## `modulo_empresa`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `modulo` | text | no |  |
| `edicion` | text | sí |  |
| `estado` | text | no |  |
| `fecha_corte` | date | sí |  |
| `activado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `vigencia` | daterange | no |  |
| `alcance` | text | no | `'completo'::text` |

Restricciones:

- `modulo_empresa_alcance_modulo_check`: `CHECK (((alcance = 'completo'::text) OR (modulo = ANY (ARRAY['compras'::text, 'ventas'::text]))))`
- `modulo_empresa_alcance_valor_check`: `CHECK ((alcance = ANY (ARRAY['registro'::text, 'completo'::text])))`
- `modulo_empresa_estado_check`: `CHECK ((estado = ANY (ARRAY['activo'::text, 'en_cierre'::text, 'suspendido'::text])))`
- `modulo_empresa_edicion_fkey`: `FOREIGN KEY (edicion) REFERENCES edicion(codigo)`
- `modulo_empresa_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `modulo_empresa_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `modulo_empresa_pkey`: `PRIMARY KEY (id)`
- `modulo_empresa_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `modulo_empresa_empresa_id_modulo_vigencia_excl`: `EXCLUDE USING gist (empresa_id WITH =, modulo WITH =, vigencia WITH &&)`
- triggers: `auditar_modulo_empresa`

## `padron_sunat`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `ruc` | character(11) | no |  |
| `razon_social` | text | no |  |
| `estado` | text | no |  |
| `condicion` | text | no |  |
| `ubigeo` | character(6) | sí |  |
| `direccion` | text | sí |  |

Restricciones:

- `padron_sunat_condicion_check`: `CHECK (((length(condicion) >= 1) AND (length(condicion) <= 40)))`
- `padron_sunat_estado_check`: `CHECK (((length(estado) >= 1) AND (length(estado) <= 40)))`
- `padron_sunat_razon_social_check`: `CHECK (((length(razon_social) >= 1) AND (length(razon_social) <= 250)))`
- `padron_sunat_ruc_check`: `CHECK ((ruc ~ '^[0-9]{11}$'::text))`
- `padron_sunat_ubigeo_check`: `CHECK ((ubigeo ~ '^[0-9]{6}$'::text))`
- `padron_sunat_pkey`: `PRIMARY KEY (ruc)`

## `padron_sunat_carga`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `cargado_en` | timestamp with time zone | no | `now()` |
| `registros` | integer | no |  |
| `origen` | text | no |  |

Restricciones:

- `padron_sunat_carga_origen_check`: `CHECK (((length(origen) >= 1) AND (length(origen) <= 300)))`
- `padron_sunat_carga_registros_check`: `CHECK ((registros > 0))`
- `padron_sunat_carga_pkey`: `PRIMARY KEY (id)`

## `permiso`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `codigo` | text | no |  |
| `modulo` | text | no |  |
| `descripcion` | text | no |  |
| `sensible` | boolean | no | `false` |

Restricciones:

- `permiso_codigo_check`: `CHECK ((codigo ~ '^[a-z_]+\.[a-z_]+\.[a-z_]+$'::text))`
- `permiso_pkey`: `PRIMARY KEY (codigo)`

## `permiso_incompatible`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `permiso_a` | text | no |  |
| `permiso_b` | text | no |  |

Restricciones:

- `permiso_incompatible_check`: `CHECK ((permiso_a < permiso_b))`
- `permiso_incompatible_permiso_a_fkey`: `FOREIGN KEY (permiso_a) REFERENCES permiso(codigo)`
- `permiso_incompatible_permiso_b_fkey`: `FOREIGN KEY (permiso_b) REFERENCES permiso(codigo)`
- `permiso_incompatible_pkey`: `PRIMARY KEY (permiso_a, permiso_b)`

## `rol`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |

Restricciones:

- `rol_codigo_check`: `CHECK ((codigo ~ '^[a-z_]{2,40}$'::text))`
- `rol_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `rol_pkey`: `PRIMARY KEY (id)`
- `rol_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `rol_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

## `rol_permiso`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `rol_id` | uuid | no |  |
| `permiso` | text | no |  |

Restricciones:

- `rol_permiso_empresa_id_rol_id_fkey`: `FOREIGN KEY (empresa_id, rol_id) REFERENCES rol(empresa_id, id)`
- `rol_permiso_permiso_fkey`: `FOREIGN KEY (permiso) REFERENCES permiso(codigo)`
- `rol_permiso_pkey`: `PRIMARY KEY (empresa_id, rol_id, permiso)`
- `permisos_incompatibles_rp`: `TRIGGER DEFERRABLE INITIALLY DEFERRED`
- triggers: `auditar_rol_permiso`, `permisos_incompatibles_rp`

## `rubro`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `afecta_almacen` | boolean | no |  |
| `metodo_valuacion` | text | no |  |
| `tipo_existencia` | text | sí |  |

Restricciones:

- `rubro_metodo_valuacion_check`: `CHECK ((metodo_valuacion = ANY (ARRAY['promedio'::text, 'identificacion_especifica'::text])))`
- `rubro_tipo_existencia_check`: `CHECK ((tipo_existencia ~ '^(0[1-9]|10|9[1-9])$'::text))`
- `rubro_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `rubro_pkey`: `PRIMARY KEY (id)`
- `rubro_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `rubro_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `config_sensible`

## `sire_comprobante`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `libro` | text | no |  |
| `periodo` | text | no |  |
| `tipo_documento_contraparte` | text | no |  |
| `documento_contraparte` | text | no |  |
| `nombre_contraparte` | text | no |  |
| `tipo_comprobante` | text | no |  |
| `serie` | text | no |  |
| `numero` | text | no |  |
| `fecha_emision` | date | no |  |
| `moneda` | character(3) | no |  |
| `tipo_cambio` | numeric(12,6) | sí |  |
| `base_gravada` | numeric(18,2) | no |  |
| `igv` | numeric(18,2) | no |  |
| `no_gravado` | numeric(18,2) | no |  |
| `otros` | numeric(18,2) | no |  |
| `total` | numeric(18,2) | no |  |
| `cargado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `origen` | text | no |  |
| `exportacion` | numeric(18,2) | no | `0` |

Restricciones:

- `sire_comprobante_documento_contraparte_check`: `CHECK ((documento_contraparte ~ '^[0-9A-Z-]{1,15}$'::text))`
- `sire_comprobante_libro_check`: `CHECK ((libro = ANY (ARRAY['compras'::text, 'ventas'::text])))`
- `sire_comprobante_moneda_check`: `CHECK ((moneda ~ '^[A-Z]{3}$'::text))`
- `sire_comprobante_nombre_contraparte_check`: `CHECK (((length(nombre_contraparte) >= 1) AND (length(nombre_contraparte) <= 250)))`
- `sire_comprobante_numero_check`: `CHECK ((numero ~ '^[0-9]{1,20}$'::text))`
- `sire_comprobante_origen_check`: `CHECK (((length(origen) >= 1) AND (length(origen) <= 300)))`
- `sire_comprobante_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `sire_comprobante_serie_check`: `CHECK ((serie ~ '^[A-Z0-9-]{1,20}$'::text))`
- `sire_comprobante_tipo_cambio_check`: `CHECK ((tipo_cambio > (0)::numeric))`
- `sire_comprobante_tipo_comprobante_check`: `CHECK ((tipo_comprobante ~ '^[0-9]{2}$'::text))`
- `sire_comprobante_tipo_documento_contraparte_check`: `CHECK ((tipo_documento_contraparte ~ '^[0-9A-Z]{1,2}$'::text))`
- `sire_comprobante_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `sire_comprobante_pkey`: `PRIMARY KEY (id)`
- `sire_comprobante_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `sire_comprobante_empresa_id_libro_documento_contraparte_tip_key`: `UNIQUE (empresa_id, libro, documento_contraparte, tipo_comprobante, serie, numero)`
- índice `sire_comprobante_periodo`: `CREATE INDEX sire_comprobante_periodo ON public.sire_comprobante USING btree (empresa_id, libro, periodo)`

## `sire_credencial`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `usuario_sol` | text | no |  |
| `client_id` | text | no |  |
| `clave_sol` | bytea | no |  |
| `client_secret` | bytea | no |  |
| `actualizado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `actualizado_por` | uuid | no |  |

Restricciones:

- `sire_credencial_client_id_check`: `CHECK (((length(client_id) >= 8) AND (length(client_id) <= 100)))`
- `sire_credencial_usuario_sol_check`: `CHECK ((usuario_sol ~ '^[A-Z0-9]{3,20}$'::text))`
- `sire_credencial_actualizado_por_fkey`: `FOREIGN KEY (actualizado_por) REFERENCES usuario(id)`
- `sire_credencial_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `sire_credencial_pkey`: `PRIMARY KEY (empresa_id)`

## `tasa_tributaria`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `concepto` | text | no |  |
| `codigo` | text | no |  |
| `descripcion` | text | no |  |
| `tasa` | numeric(7,4) | no |  |
| `monto_minimo` | numeric(14,2) | sí |  |
| `vigencia` | daterange | no |  |
| `base_legal` | text | no |  |

Restricciones:

- `tasa_tributaria_base_legal_check`: `CHECK (((length(base_legal) >= 1) AND (length(base_legal) <= 300)))`
- `tasa_tributaria_codigo_check`: `CHECK ((codigo ~ '^[a-z0-9_]{1,20}$'::text))`
- `tasa_tributaria_concepto_check`: `CHECK ((concepto = ANY (ARRAY['igv'::text, 'ipm'::text, 'detraccion'::text, 'retencion_igv'::text, 'percepcion'::text, 'retencion_cuarta'::text])))`
- `tasa_tributaria_descripcion_check`: `CHECK (((length(descripcion) >= 1) AND (length(descripcion) <= 200)))`
- `tasa_tributaria_monto_minimo_check`: `CHECK ((monto_minimo >= (0)::numeric))`
- `tasa_tributaria_tasa_check`: `CHECK (((tasa > (0)::numeric) AND (tasa < (1)::numeric)))`
- `tasa_tributaria_vigencia_check`: `CHECK (((NOT isempty(vigencia)) AND (lower(vigencia) IS NOT NULL)))`
- `tasa_tributaria_pkey`: `PRIMARY KEY (id)`
- `tasa_tributaria_concepto_codigo_vigencia_excl`: `EXCLUDE USING gist (concepto WITH =, codigo WITH =, vigencia WITH &&)`

## `tercero`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `tipo_documento` | character(1) | no |  |
| `numero_documento` | text | no |  |
| `nombre` | text | no |  |
| `es_cliente` | boolean | no | `false` |
| `es_proveedor` | boolean | no | `false` |
| `es_trabajador` | boolean | no | `false` |
| `es_taller` | boolean | no | `false` |

Restricciones:

- `tercero_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 250)))`
- `tercero_numero_documento_check`: `CHECK (((length(numero_documento) >= 1) AND (length(numero_documento) <= 15)))`
- `tercero_tipo_documento_check`: `CHECK ((tipo_documento = ANY (ARRAY['0'::bpchar, '1'::bpchar, '4'::bpchar, '6'::bpchar, '7'::bpchar, 'A'::bpchar])))`
- `tercero_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `tercero_pkey`: `PRIMARY KEY (id)`
- `tercero_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `tercero_empresa_id_tipo_documento_numero_documento_key`: `UNIQUE (empresa_id, tipo_documento, numero_documento)`
- triggers: `auditar_tercero`, `config_sensible`

## `ubicacion`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `almacen_id` | uuid | no |  |
| `codigo` | text | no |  |
| `custodio_tercero_id` | uuid | sí |  |

Restricciones:

- `ubicacion_empresa_id_almacen_id_fkey`: `FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id)`
- `ubicacion_empresa_id_custodio_tercero_id_fkey`: `FOREIGN KEY (empresa_id, custodio_tercero_id) REFERENCES tercero(empresa_id, id)`
- `ubicacion_pkey`: `PRIMARY KEY (id)`
- `ubicacion_empresa_id_almacen_id_codigo_key`: `UNIQUE (empresa_id, almacen_id, codigo)`
- `ubicacion_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `config_sensible`

## `unidad`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `magnitud` | text | no |  |

Restricciones:

- `unidad_codigo_check`: `CHECK (((length(codigo) >= 1) AND (length(codigo) <= 3)))`
- `unidad_magnitud_check`: `CHECK ((magnitud = ANY (ARRAY['masa'::text, 'longitud'::text, 'unidad'::text, 'volumen'::text, 'tiempo'::text, 'servicio'::text])))`
- `unidad_pkey`: `PRIMARY KEY (codigo)`

## `usuario`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `correo` | text | no |  |
| `nombre` | text | no |  |
| `clave_hash` | text | no |  |
| `activo` | boolean | no | `true` |

Restricciones:

- `usuario_correo_check`: `CHECK ((((length(correo) >= 3) AND (length(correo) <= 254)) AND (correo ~~ '%@%'::text)))`
- `usuario_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 120)))`
- `usuario_pkey`: `PRIMARY KEY (id)`
- `usuario_correo_key`: `UNIQUE (correo)`

## `usuario_empresa_rol`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `usuario_id` | uuid | no |  |
| `rol_id` | uuid | no |  |

Restricciones:

- `usuario_empresa_rol_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `usuario_empresa_rol_empresa_id_rol_id_fkey`: `FOREIGN KEY (empresa_id, rol_id) REFERENCES rol(empresa_id, id)`
- `usuario_empresa_rol_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES usuario(id)`
- `usuario_empresa_rol_pkey`: `PRIMARY KEY (empresa_id, usuario_id, rol_id)`
- `permisos_incompatibles_uer`: `TRIGGER DEFERRABLE INITIALLY DEFERRED`
- triggers: `auditar_usuario_empresa_rol`, `permisos_incompatibles_uer`

## `contexto_transaccion`

Capa: nucleo · módulo: seguridad · RLS: no (acceso por privilegios) · UNLOGGED

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `pid` | integer | no |  |
| `xact` | xid8 | no |  |
| `empresa_id` | uuid | no |  |
| `usuario_id` | uuid | no |  |
| `sesion_id` | uuid | no |  |
| `origen` | text | no |  |

Restricciones:

- `contexto_transaccion_origen_check`: `CHECK ((origen = ANY (ARRAY['usuario'::text, 'sistema'::text, 'tarea'::text, 'migracion'::text])))`
- `contexto_transaccion_pkey`: `PRIMARY KEY (pid)`

## `intento_ingreso`

Capa: nucleo · módulo: seguridad · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `clave` | bytea | no |  |
| `en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `intento_ingreso_clave_check`: `CHECK ((length(clave) = 32))`
- índice `intento_ingreso_clave_en`: `CREATE INDEX intento_ingreso_clave_en ON public.intento_ingreso USING btree (clave, en)`

## `sesion`

Capa: nucleo · módulo: seguridad · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `usuario_id` | uuid | no |  |
| `empresa_id` | uuid | no |  |
| `tipo` | text | no | `'usuario'::text` |
| `token_hash` | bytea | no |  |
| `abierta_en` | timestamp with time zone | no | `clock_timestamp()` |
| `expira_en` | timestamp with time zone | no |  |
| `revocada` | boolean | no | `false` |

Restricciones:

- `sesion_check`: `CHECK ((expira_en > abierta_en))`
- `sesion_tipo_check`: `CHECK ((tipo = ANY (ARRAY['usuario'::text, 'servicio'::text])))`
- `sesion_token_hash_check`: `CHECK ((length(token_hash) = 32))`
- `sesion_pkey`: `PRIMARY KEY (id)`
- `sesion_token_hash_key`: `UNIQUE (token_hash)`

## `componente_costo`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `naturaleza` | text | no |  |
| `capitalizable` | boolean | no |  |
| `fuentes_permitidas` | text[] | no | `'{}'::text[]` |

Restricciones:

- `componente_costo_codigo_check`: `CHECK ((codigo ~ '^[a-z_]{2,40}$'::text))`
- `componente_costo_naturaleza_check`: `CHECK ((naturaleza = ANY (ARRAY['material'::text, 'mano_obra'::text, 'servicio'::text, 'cif_variable'::text, 'cif_fijo'::text])))`
- `componente_costo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `componente_costo_pkey`: `PRIMARY KEY (id)`
- `componente_costo_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `componente_costo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `config_sensible`

## `movimiento_costo`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `operacion_id` | uuid | no |  |
| `linea` | smallint | no |  |
| `objeto_costo_id` | uuid | no |  |
| `componente_id` | uuid | no |  |
| `importe` | numeric(18,2) | no |  |
| `cantidad` | numeric(20,6) | sí |  |
| `movimiento_inventario_id` | uuid | sí |  |

Restricciones:

- `movimiento_costo_importe_check`: `CHECK ((importe <> (0)::numeric))`
- `movimiento_costo_linea_check`: `CHECK ((linea >= 1))`
- `movimiento_costo_empresa_id_componente_id_fkey`: `FOREIGN KEY (empresa_id, componente_id) REFERENCES componente_costo(empresa_id, id)`
- `movimiento_costo_empresa_id_movimiento_inventario_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id)`
- `movimiento_costo_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `movimiento_costo_empresa_id_operacion_id_fkey`: `FOREIGN KEY (empresa_id, operacion_id) REFERENCES operacion_costo(empresa_id, id)`
- `movimiento_costo_pkey`: `PRIMARY KEY (id)`
- `operacion_cuadre`: `TRIGGER DEFERRABLE INITIALLY DEFERRED`
- `saldo_no_negativo`: `TRIGGER DEFERRABLE INITIALLY DEFERRED`
- `movimiento_costo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `movimiento_costo_empresa_id_operacion_id_linea_key`: `UNIQUE (empresa_id, operacion_id, linea)`
- índice `movimiento_costo_saldo_ix`: `CREATE INDEX movimiento_costo_saldo_ix ON public.movimiento_costo USING btree (empresa_id, objeto_costo_id, componente_id)`
- triggers: `movimiento_costo_inmutable`, `movimiento_costo_insert`, `operacion_cuadre`, `saldo_no_negativo`

## `objeto_costo`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `tipo_id` | uuid | no |  |
| `codigo` | text | no |  |
| `referencia_id` | uuid | sí |  |
| `lote_id` | uuid | sí |  |
| `estado` | text | no | `'abierto'::text` |
| `cerrado_en_periodo` | character(7) | sí |  |
| `centro_costo_id` | uuid | sí |  |
| `nombre` | text | sí |  |

Restricciones:

- `objeto_costo_estado_check`: `CHECK ((estado = ANY (ARRAY['abierto'::text, 'cerrado'::text, 'cancelado'::text])))`
- `objeto_costo_nombre_check`: `CHECK (((length(nombre) >= 1) AND (length(nombre) <= 200)))`
- `objeto_costo_empresa_id_centro_costo_id_fkey`: `FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id)`
- `objeto_costo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `objeto_costo_empresa_id_lote_id_fkey`: `FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id)`
- `objeto_costo_tipo_id_fkey`: `FOREIGN KEY (tipo_id) REFERENCES tipo_objeto_costo(id)`
- `objeto_costo_pkey`: `PRIMARY KEY (id)`
- `objeto_costo_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `objeto_costo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_objeto_costo`, `objeto_costo_validar`

## `objeto_costo_cuenta`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `objeto_costo_id` | uuid | no |  |
| `cuenta` | character varying(6) | no |  |
| `cuenta_anterior` | character varying(6) | sí |  |
| `saldo` | numeric(18,2) | no | `0` |
| `evento_id` | uuid | sí |  |
| `registrado_por` | uuid | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `objeto_costo_cuenta_check`: `CHECK (((cuenta_anterior IS NULL) OR (((cuenta_anterior)::text <> (cuenta)::text) AND (evento_id IS NOT NULL))))`
- `objeto_costo_cuenta_check1`: `CHECK (((cuenta_anterior IS NOT NULL) OR (saldo = (0)::numeric)))`
- `objeto_costo_cuenta_empresa_id_cuenta_anterior_fkey`: `FOREIGN KEY (empresa_id, cuenta_anterior) REFERENCES cuenta(empresa_id, codigo)`
- `objeto_costo_cuenta_empresa_id_cuenta_fkey`: `FOREIGN KEY (empresa_id, cuenta) REFERENCES cuenta(empresa_id, codigo)`
- `objeto_costo_cuenta_empresa_id_evento_id_fkey`: `FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id)`
- `objeto_costo_cuenta_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `objeto_costo_cuenta_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `objeto_costo_cuenta_registrado_por_fkey`: `FOREIGN KEY (registrado_por) REFERENCES usuario(id)`
- `objeto_costo_cuenta_pkey`: `PRIMARY KEY (id)`
- `objeto_costo_cuenta_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- índice `objeto_costo_cuenta_ix`: `CREATE INDEX objeto_costo_cuenta_ix ON public.objeto_costo_cuenta USING btree (empresa_id, objeto_costo_id, registrado_en)`
- triggers: `auditar_objeto_costo_cuenta`, `objeto_costo_cuenta_inmutable`

## `objeto_costo_pertenencia`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `hijo_id` | uuid | no |  |
| `padre_id` | uuid | no |  |
| `vigencia` | daterange | no |  |
| `congelada` | boolean | no | `false` |

Restricciones:

- `objeto_costo_pertenencia_check`: `CHECK ((hijo_id <> padre_id))`
- `objeto_costo_pertenencia_empresa_id_hijo_id_fkey`: `FOREIGN KEY (empresa_id, hijo_id) REFERENCES objeto_costo(empresa_id, id)`
- `objeto_costo_pertenencia_empresa_id_padre_id_fkey`: `FOREIGN KEY (empresa_id, padre_id) REFERENCES objeto_costo(empresa_id, id)`
- `objeto_costo_pertenencia_pkey`: `PRIMARY KEY (id)`
- `objeto_costo_pertenencia_empresa_id_hijo_id_vigencia_excl`: `EXCLUDE USING gist (empresa_id WITH =, hijo_id WITH =, vigencia WITH &&)`
- triggers: `pertenencia_validar`

## `operacion_costo`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `clave_idempotente` | text | no |  |
| `huella` | bytea | no |  |
| `tipo` | text | no |  |
| `evento_id` | uuid | sí |  |
| `documento_id` | uuid | no |  |
| `periodo` | character(7) | no |  |
| `base_reparto` | text | sí |  |
| `fuente_tipo` | text | sí |  |
| `fuente_id` | uuid | sí |  |
| `compensa_operacion_id` | uuid | sí |  |
| `referencia_operacion_id` | uuid | sí |  |
| `autorizado_por` | uuid | sí |  |
| `motivo` | text | sí |  |
| `registrado_por` | uuid | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `operacion_costo_check`: `CHECK (((clave_idempotente ~* '^[a-z0-9_-]+:[0-9a-f-]{36}:[0-9]{1,6}$'::text) AND (split_part(clave_idempotente, ':'::text, 2) = (documento_id)::text)))`
- `operacion_costo_check1`: `CHECK (((tipo <> 'distribucion'::text) OR (base_reparto IS NOT NULL)))`
- `operacion_costo_check2`: `CHECK (((tipo <> 'acumulacion'::text) OR ((fuente_tipo IS NOT NULL) AND (fuente_id IS NOT NULL))))`
- `operacion_costo_check3`: `CHECK (((tipo = 'compensacion'::text) = (compensa_operacion_id IS NOT NULL)))`
- `operacion_costo_check4`: `CHECK (((tipo <> 'compensacion'::text) OR ((autorizado_por IS NOT NULL) AND (motivo IS NOT NULL))))`
- `operacion_costo_check5`: `CHECK (((compensa_operacion_id IS NULL) OR (compensa_operacion_id <> id)))`
- `operacion_costo_huella_check`: `CHECK ((length(huella) = 32))`
- `operacion_costo_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `operacion_costo_tipo_check`: `CHECK ((tipo = ANY (ARRAY['acumulacion'::text, 'transferencia'::text, 'distribucion'::text, 'venta'::text, 'baja'::text, 'compensacion'::text])))`
- `operacion_costo_autorizado_por_fkey`: `FOREIGN KEY (autorizado_por) REFERENCES usuario(id)`
- `operacion_costo_empresa_id_compensa_operacion_id_fkey`: `FOREIGN KEY (empresa_id, compensa_operacion_id) REFERENCES operacion_costo(empresa_id, id)`
- `operacion_costo_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `operacion_costo_empresa_id_evento_id_fkey`: `FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id)`
- `operacion_costo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `operacion_costo_empresa_id_referencia_operacion_id_fkey`: `FOREIGN KEY (empresa_id, referencia_operacion_id) REFERENCES operacion_costo(empresa_id, id)`
- `operacion_costo_registrado_por_fkey`: `FOREIGN KEY (registrado_por) REFERENCES usuario(id)`
- `operacion_costo_pkey`: `PRIMARY KEY (id)`
- `operacion_costo_empresa_id_clave_idempotente_key`: `UNIQUE (empresa_id, clave_idempotente)`
- `operacion_costo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- índice `operacion_costo_compensa_uq`: `CREATE UNIQUE INDEX operacion_costo_compensa_uq ON public.operacion_costo USING btree (empresa_id, compensa_operacion_id) WHERE (compensa_operacion_id IS NOT NULL)`
- índice `operacion_costo_fuente_uq`: `CREATE UNIQUE INDEX operacion_costo_fuente_uq ON public.operacion_costo USING btree (empresa_id, fuente_tipo, fuente_id) WHERE (tipo = 'acumulacion'::text)`
- triggers: `auditar_compensacion`, `operacion_costo_inmutable`

## `tipo_objeto_costo`

Capa: plataforma · módulo: costos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | sí |  |
| `codigo` | text | no |  |
| `modulo` | text | no |  |
| `puede_tener_padre` | boolean | no | `false` |
| `puede_ser_padre` | boolean | no | `false` |
| `recibe_transferencias` | boolean | no | `true` |
| `controla_inventario` | boolean | no | `false` |
| `transitorio` | boolean | no | `false` |

Restricciones:

- `tipo_objeto_costo_codigo_check`: `CHECK ((codigo ~ '^[a-z_]{2,40}$'::text))`
- `tipo_objeto_costo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `tipo_objeto_costo_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `tipo_objeto_costo_pkey`: `PRIMARY KEY (id)`
- `tipo_objeto_costo_empresa_id_codigo_key`: `UNIQUE NULLS NOT DISTINCT (empresa_id, codigo)`
- `tipo_objeto_costo_id_empresa_id_key`: `UNIQUE (id, empresa_id)`
- triggers: `config_sensible`

## `aprobacion`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `permiso` | text | no |  |
| `objeto_id` | uuid | no |  |
| `huella` | bytea | no |  |
| `motivo` | text | no |  |
| `autorizado_por` | uuid | no |  |
| `emitida_en` | timestamp with time zone | no | `clock_timestamp()` |
| `expira_en` | timestamp with time zone | no |  |
| `usada_en` | timestamp with time zone | sí |  |
| `usada_por` | uuid | sí |  |

Restricciones:

- `aprobacion_check`: `CHECK (((usada_por IS NULL) OR (usada_por <> autorizado_por)))`
- `aprobacion_check1`: `CHECK (((usada_en IS NULL) = (usada_por IS NULL)))`
- `aprobacion_huella_check`: `CHECK ((length(huella) = 32))`
- `aprobacion_motivo_check`: `CHECK ((length(motivo) >= 5))`
- `aprobacion_autorizado_por_fkey`: `FOREIGN KEY (autorizado_por) REFERENCES usuario(id)`
- `aprobacion_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `aprobacion_permiso_fkey`: `FOREIGN KEY (permiso) REFERENCES permiso(codigo)`
- `aprobacion_usada_por_fkey`: `FOREIGN KEY (usada_por) REFERENCES usuario(id)`
- `aprobacion_pkey`: `PRIMARY KEY (id)`
- `aprobacion_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_aprobacion`

## `auditoria`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | bigint | no |  |
| `empresa_id` | uuid | sí |  |
| `origen` | text | no |  |
| `usuario_id` | uuid | sí |  |
| `tabla` | text | no |  |
| `registro_id` | text | no |  |
| `operacion` | text | no |  |
| `antes` | jsonb | sí |  |
| `despues` | jsonb | sí |  |
| `transaccion` | xid8 | no | `pg_current_xact_id()` |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `auditoria_check`: `CHECK (((origen <> 'usuario'::text) OR ((usuario_id IS NOT NULL) AND (empresa_id IS NOT NULL))))`
- `auditoria_operacion_check`: `CHECK ((operacion = ANY (ARRAY['INSERT'::text, 'UPDATE'::text, 'DELETE'::text])))`
- `auditoria_origen_check`: `CHECK ((origen = ANY (ARRAY['usuario'::text, 'sistema'::text, 'migracion'::text, 'tarea'::text])))`
- `auditoria_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `auditoria_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES usuario(id)`
- `auditoria_pkey`: `PRIMARY KEY (id)`
- triggers: `auditoria_inmutable`

## `correlativo`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `tipo_documento_id` | uuid | no |  |
| `serie` | text | no |  |
| `ultimo_numero` | bigint | no | `0` |

Restricciones:

- `correlativo_serie_check`: `CHECK ((serie ~ '^[A-Z0-9]{1,4}$'::text))`
- `correlativo_ultimo_numero_check`: `CHECK ((ultimo_numero >= 0))`
- `correlativo_empresa_id_tipo_documento_id_fkey`: `FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id)`
- `correlativo_pkey`: `PRIMARY KEY (empresa_id, tipo_documento_id, serie)`

## `documento`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `tipo_documento_id` | uuid | no |  |
| `maquina_version` | integer | no | `1` |
| `serie` | text | sí |  |
| `numero` | bigint | sí |  |
| `fecha_operativa` | date | no |  |
| `fecha_contable` | date | sí |  |
| `tercero_id` | uuid | sí |  |
| `tercero_snapshot` | jsonb | sí |  |
| `moneda` | character(3) | no |  |
| `tipo_cambio` | numeric(12,6) | sí |  |
| `estado` | text | no | `'borrador'::text` |

Restricciones:

- `documento_check`: `CHECK (((serie IS NULL) = (numero IS NULL)))`
- `documento_moneda_check`: `CHECK ((moneda ~ '^[A-Z]{3}$'::text))`
- `documento_numero_check`: `CHECK ((numero > 0))`
- `documento_tipo_cambio_check`: `CHECK ((tipo_cambio > (0)::numeric))`
- `documento_empresa_id_tercero_id_fkey`: `FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)`
- `documento_empresa_id_tipo_documento_id_fkey`: `FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id)`
- `documento_pkey`: `PRIMARY KEY (id)`
- `documento_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `documento_empresa_id_tipo_documento_id_serie_numero_key`: `UNIQUE (empresa_id, tipo_documento_id, serie, numero)`
- triggers: `documento_validar`

## `documento_linea`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `efecto` | text | no |  |
| `concepto` | text | no |  |
| `linea` | integer | no |  |
| `valorizacion` | text | no |  |
| `cantidad` | numeric(20,6) | sí |  |
| `importe` | numeric(18,2) | sí |  |
| `fuente_tipo` | text | no |  |
| `fuente_id` | uuid | no |  |
| `registrado_por` | uuid | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `documento_linea_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
- `documento_linea_check`: `CHECK (((efecto <> 'kardex'::text) OR (cantidad IS NOT NULL)))`
- `documento_linea_check1`: `CHECK (((valorizacion = 'declarada'::text) = (importe IS NOT NULL)))`
- `documento_linea_check2`: `CHECK (((efecto <> 'costo'::text) OR (valorizacion = ANY (ARRAY['declarada'::text, 'motor'::text]))))`
- `documento_linea_check3`: `CHECK (((efecto <> 'asiento'::text) OR ((valorizacion = 'declarada'::text) AND (importe > (0)::numeric) AND (cantidad IS NULL))))`
- `documento_linea_concepto_check`: `CHECK ((concepto ~* '^[a-z0-9_-]{1,40}$'::text))`
- `documento_linea_efecto_check`: `CHECK ((efecto = ANY (ARRAY['kardex'::text, 'costo'::text, 'asiento'::text])))`
- `documento_linea_fuente_tipo_check`: `CHECK ((fuente_tipo ~ '^[a-z_]+\.[a-z0-9_]+$'::text))`
- `documento_linea_importe_check`: `CHECK ((importe >= (0)::numeric))`
- `documento_linea_linea_check`: `CHECK (((linea >= 1) AND (linea <= 999999)))`
- `documento_linea_valorizacion_check`: `CHECK ((valorizacion = ANY (ARRAY['declarada'::text, 'motor'::text, 'sin_valor'::text])))`
- `documento_linea_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `documento_linea_empresa_id_fuente_id_fkey`: `FOREIGN KEY (empresa_id, fuente_id) REFERENCES operacion_fuente(empresa_id, id)`
- `documento_linea_registrado_por_fkey`: `FOREIGN KEY (registrado_por) REFERENCES usuario(id)`
- `documento_linea_pkey`: `PRIMARY KEY (empresa_id, documento_id, efecto, concepto, linea)`
- `documento_linea_empresa_id_efecto_fuente_tipo_fuente_id_key`: `UNIQUE (empresa_id, efecto, fuente_tipo, fuente_id)`
- triggers: `documento_linea_guard`

## `documento_transicion`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `estado_anterior` | text | no |  |
| `estado_nuevo` | text | no |  |
| `usuario_id` | uuid | no |  |
| `autorizado_por` | uuid | sí |  |
| `motivo` | text | sí |  |
| `ocurrido_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `documento_transicion_check`: `CHECK (((autorizado_por IS NULL) OR (autorizado_por <> usuario_id)))`
- `documento_transicion_autorizado_por_fkey`: `FOREIGN KEY (autorizado_por) REFERENCES usuario(id)`
- `documento_transicion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `documento_transicion_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES usuario(id)`
- `documento_transicion_pkey`: `PRIMARY KEY (id)`
- `documento_efectos`: `TRIGGER DEFERRABLE INITIALLY DEFERRED`
- triggers: `auditar_transicion`, `documento_efectos`

## `evento`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `tipo` | text | no |  |
| `version_esquema` | integer | no |  |
| `agregado_tipo` | text | no |  |
| `agregado_id` | uuid | no |  |
| `secuencia` | bigint | no |  |
| `documento_id` | uuid | sí |  |
| `datos` | jsonb | no |  |
| `compensa_evento_id` | uuid | sí |  |
| `ocurrido_en` | timestamp with time zone | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `usuario_id` | uuid | no |  |

Restricciones:

- `evento_check`: `CHECK (((compensa_evento_id IS NULL) OR (compensa_evento_id <> id)))`
- `evento_secuencia_check`: `CHECK ((secuencia > 0))`
- `evento_tipo_check`: `CHECK ((tipo ~ '^[a-z_]+\.[a-z_]+$'::text))`
- `evento_version_esquema_check`: `CHECK ((version_esquema >= 1))`
- `evento_empresa_id_compensa_evento_id_fkey`: `FOREIGN KEY (empresa_id, compensa_evento_id) REFERENCES evento(empresa_id, id)`
- `evento_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `evento_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `evento_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES usuario(id)`
- `evento_pkey`: `PRIMARY KEY (id)`
- `evento_empresa_id_agregado_tipo_agregado_id_secuencia_key`: `UNIQUE (empresa_id, agregado_tipo, agregado_id, secuencia)`
- `evento_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `evento_inmutable`

## `evento_entrega`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `evento_id` | uuid | no |  |
| `suscriptor` | text | no |  |
| `estado` | text | no |  |
| `intentos` | integer | no | `0` |
| `ultimo_error` | text | sí |  |
| `siguiente_intento` | timestamp with time zone | sí |  |
| `procesado_en` | timestamp with time zone | sí |  |

Restricciones:

- `evento_entrega_check`: `CHECK (((estado = 'procesado'::text) = (procesado_en IS NOT NULL)))`
- `evento_entrega_estado_check`: `CHECK ((estado = ANY (ARRAY['pendiente'::text, 'procesado'::text, 'error'::text, 'descartado'::text])))`
- `evento_entrega_intentos_check`: `CHECK ((intentos >= 0))`
- `evento_entrega_empresa_id_evento_id_fkey`: `FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id)`
- `evento_entrega_pkey`: `PRIMARY KEY (empresa_id, suscriptor, evento_id)`

## `evidencia`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `expediente_ref` | uuid | no |  |
| `tipo` | text | no |  |
| `origen` | text | no |  |
| `documento_id` | uuid | sí |  |
| `registrado_por` | uuid | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `evidencia_origen_check`: `CHECK ((origen = ANY (ARRAY['sistema'::text, 'manual'::text])))`
- `evidencia_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `evidencia_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `evidencia_registrado_por_fkey`: `FOREIGN KEY (registrado_por) REFERENCES usuario(id)`
- `evidencia_pkey`: `PRIMARY KEY (id)`
- `evidencia_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `evidencia_inmutable`

## `evidencia_archivo`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `evidencia_id` | uuid | no |  |
| `version` | integer | no |  |
| `nombre` | text | no |  |
| `mime` | text | no |  |
| `bytes` | bigint | no |  |
| `sha256` | character(64) | no |  |
| `uri` | text | no |  |

Restricciones:

- `evidencia_archivo_bytes_check`: `CHECK ((bytes > 0))`
- `evidencia_archivo_sha256_check`: `CHECK ((sha256 ~ '^[0-9a-f]{64}$'::text))`
- `evidencia_archivo_version_check`: `CHECK ((version >= 1))`
- `evidencia_archivo_empresa_id_evidencia_id_fkey`: `FOREIGN KEY (empresa_id, evidencia_id) REFERENCES evidencia(empresa_id, id)`
- `evidencia_archivo_pkey`: `PRIMARY KEY (id)`
- `evidencia_archivo_empresa_id_evidencia_id_version_key`: `UNIQUE (empresa_id, evidencia_id, version)`
- triggers: `evidencia_archivo_inmutable`

## `operacion_fuente`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `modulo` | text | no |  |
| `tipo` | text | no |  |
| `referencia` | text | no |  |
| `documento_id` | uuid | no |  |
| `registrado_por` | uuid | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |

Restricciones:

- `operacion_fuente_referencia_check`: `CHECK (((length(referencia) >= 1) AND (length(referencia) <= 200)))`
- `operacion_fuente_tipo_check`: `CHECK ((tipo ~ '^[a-z0-9_]{2,40}$'::text))`
- `operacion_fuente_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `operacion_fuente_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `operacion_fuente_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `operacion_fuente_registrado_por_fkey`: `FOREIGN KEY (registrado_por) REFERENCES usuario(id)`
- `operacion_fuente_pkey`: `PRIMARY KEY (id)`
- `operacion_fuente_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `operacion_fuente_empresa_id_modulo_tipo_referencia_key`: `UNIQUE (empresa_id, modulo, tipo, referencia)`
- triggers: `auditar_operacion_fuente`, `operacion_fuente_guard`

## `periodo_operativo`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `modulo` | text | no |  |
| `periodo` | character(7) | no |  |
| `estado` | text | no |  |

Restricciones:

- `periodo_operativo_estado_check`: `CHECK ((estado = ANY (ARRAY['abierto'::text, 'en_cierre'::text, 'cerrado'::text])))`
- `periodo_operativo_periodo_check`: `CHECK ((periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'::text))`
- `periodo_operativo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `periodo_operativo_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `periodo_operativo_pkey`: `PRIMARY KEY (empresa_id, modulo, periodo)`
- triggers: `auditar_periodo_operativo`

## `secuencia_agregado`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `agregado_tipo` | text | no |  |
| `agregado_id` | uuid | no |  |
| `ultima` | bigint | no | `0` |

Restricciones:

- `secuencia_agregado_ultima_check`: `CHECK ((ultima >= 0))`
- `secuencia_agregado_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `secuencia_agregado_pkey`: `PRIMARY KEY (empresa_id, agregado_tipo, agregado_id)`

## `suscriptor_cursor`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `suscriptor` | text | no |  |
| `agregado_tipo` | text | no |  |
| `agregado_id` | uuid | no |  |
| `ultima_secuencia` | bigint | no | `0` |

Restricciones:

- `suscriptor_cursor_ultima_secuencia_check`: `CHECK ((ultima_secuencia >= 0))`
- `suscriptor_cursor_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `suscriptor_cursor_pkey`: `PRIMARY KEY (empresa_id, suscriptor, agregado_tipo, agregado_id)`

## `tipo_documento`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `modulo` | text | no |  |
| `requiere_numero` | boolean | no | `true` |
| `maquina_version` | integer | no | `1` |
| `maquina_publicada` | integer | no | `0` |
| `efectos` | text[] | no | `'{}'::text[]` |
| `eventos_confirmacion` | text[] | no | `'{}'::text[]` |

Restricciones:

- `tipo_documento_check`: `CHECK (((maquina_publicada >= 0) AND (maquina_publicada <= maquina_version)))`
- `tipo_documento_check1`: `CHECK (((NOT ('evento'::text = ANY (efectos))) OR (cardinality(eventos_confirmacion) > 0)))`
- `tipo_documento_efectos_check`: `CHECK ((efectos <@ ARRAY['evento'::text, 'kardex'::text, 'costo'::text, 'asiento'::text]))`
- `tipo_documento_maquina_version_check`: `CHECK ((maquina_version >= 1))`
- `tipo_documento_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `tipo_documento_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `tipo_documento_pkey`: `PRIMARY KEY (id)`
- `tipo_documento_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `tipo_documento_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `config_sensible`

## `tipo_documento_transicion`

Capa: plataforma · módulo: documentos · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `tipo_documento_id` | uuid | no |  |
| `maquina_version` | integer | no |  |
| `estado_origen` | text | no |  |
| `estado_destino` | text | no |  |
| `permiso` | text | no |  |
| `requiere_autorizacion` | boolean | no | `false` |

Restricciones:

- `tipo_documento_transicion_check`: `CHECK ((estado_origen <> estado_destino))`
- `tipo_documento_transicion_maquina_version_check`: `CHECK ((maquina_version >= 1))`
- `tipo_documento_transicion_empresa_id_tipo_documento_id_fkey`: `FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id)`
- `tipo_documento_transicion_permiso_fkey`: `FOREIGN KEY (permiso) REFERENCES permiso(codigo)`
- `tipo_documento_transicion_pkey`: `PRIMARY KEY (empresa_id, tipo_documento_id, maquina_version, estado_origen, estado_destino)`
- triggers: `config_sensible`, `maquina_publicada`

## `conteo`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `almacen_id` | uuid | no |  |
| `estado` | text | no |  |

Restricciones:

- `conteo_estado_check`: `CHECK ((estado = ANY (ARRAY['abierto'::text, 'contado'::text, 'aprobado'::text, 'anulado'::text])))`
- `conteo_empresa_id_almacen_id_fkey`: `FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id)`
- `conteo_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `conteo_pkey`: `PRIMARY KEY (id)`
- `conteo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

## `conteo_linea`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `conteo_id` | uuid | no |  |
| `lote_id` | uuid | no |  |
| `ubicacion_id` | uuid | no |  |
| `cantidad_sistema` | numeric(20,6) | no |  |
| `cantidad_contada` | numeric(20,6) | no |  |
| `cantidad_reconteo` | numeric(20,6) | sí |  |
| `movimiento_ajuste_id` | uuid | sí |  |

Restricciones:

- `conteo_linea_cantidad_contada_check`: `CHECK ((cantidad_contada >= (0)::numeric))`
- `conteo_linea_cantidad_reconteo_check`: `CHECK ((cantidad_reconteo >= (0)::numeric))`
- `conteo_linea_cantidad_sistema_check`: `CHECK ((cantidad_sistema >= (0)::numeric))`
- `conteo_linea_empresa_id_conteo_id_fkey`: `FOREIGN KEY (empresa_id, conteo_id) REFERENCES conteo(empresa_id, id)`
- `conteo_linea_empresa_id_lote_id_fkey`: `FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id)`
- `conteo_linea_empresa_id_movimiento_ajuste_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_ajuste_id) REFERENCES movimiento_inventario(empresa_id, id)`
- `conteo_linea_empresa_id_ubicacion_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id)`
- `conteo_linea_pkey`: `PRIMARY KEY (empresa_id, conteo_id, lote_id, ubicacion_id)`

## `existencia`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `lote_id` | uuid | no |  |
| `ubicacion_id` | uuid | no |  |
| `cantidad_base` | numeric(20,6) | no |  |
| `costo_total` | numeric(18,2) | no |  |

Restricciones:

- `existencia_cantidad_base_check`: `CHECK ((cantidad_base >= (0)::numeric))`
- `existencia_check`: `CHECK (((cantidad_base > (0)::numeric) OR (costo_total = (0)::numeric)))`
- `existencia_costo_total_check`: `CHECK ((costo_total >= (0)::numeric))`
- `existencia_empresa_id_lote_id_fkey`: `FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id)`
- `existencia_empresa_id_ubicacion_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id)`
- `existencia_pkey`: `PRIMARY KEY (empresa_id, lote_id, ubicacion_id)`
- triggers: `existencia_via`

## `item_promedio`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `almacen_id` | uuid | no |  |
| `cantidad_base` | numeric(20,6) | no |  |
| `costo_total` | numeric(18,2) | no |  |

Restricciones:

- `item_promedio_cantidad_base_check`: `CHECK ((cantidad_base >= (0)::numeric))`
- `item_promedio_check`: `CHECK (((cantidad_base > (0)::numeric) OR (costo_total = (0)::numeric)))`
- `item_promedio_costo_total_check`: `CHECK ((costo_total >= (0)::numeric))`
- `item_promedio_empresa_id_almacen_id_fkey`: `FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id)`
- `item_promedio_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `item_promedio_pkey`: `PRIMARY KEY (empresa_id, item_id, almacen_id)`
- triggers: `item_promedio_via`

## `lote`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `item_id` | uuid | no |  |
| `codigo` | text | no |  |
| `origen` | text | no |  |
| `propietario_tercero_id` | uuid | sí |  |
| `valoracion` | text | no | `'kardex'::text` |
| `fecha` | date | no |  |

Restricciones:

- `lote_check`: `CHECK (((origen <> 'cliente'::text) OR (propietario_tercero_id IS NOT NULL)))`
- `lote_origen_check`: `CHECK ((origen = ANY (ARRAY['compra'::text, 'partida'::text, 'transformacion'::text, 'cliente'::text, 'saldo_inicial'::text, 'ajuste'::text])))`
- `lote_valoracion_check`: `CHECK ((valoracion = ANY (ARRAY['kardex'::text, 'libro_costos'::text])))`
- `lote_empresa_id_item_id_fkey`: `FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)`
- `lote_empresa_id_propietario_tercero_id_fkey`: `FOREIGN KEY (empresa_id, propietario_tercero_id) REFERENCES tercero(empresa_id, id)`
- `lote_pkey`: `PRIMARY KEY (id)`
- `lote_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `lote_empresa_id_item_id_codigo_key`: `UNIQUE (empresa_id, item_id, codigo)`

## `movimiento_inventario`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `clave_idempotente` | text | no |  |
| `huella` | bytea | no |  |
| `documento_id` | uuid | no |  |
| `evento_id` | uuid | sí |  |
| `tipo` | text | no |  |
| `lote_id` | uuid | no |  |
| `ubicacion_origen_id` | uuid | sí |  |
| `ubicacion_destino_id` | uuid | sí |  |
| `objeto_costo_id` | uuid | sí |  |
| `cantidad` | numeric(20,6) | no |  |
| `unidad` | text | no |  |
| `factor_aplicado` | numeric(20,9) | no |  |
| `cantidad_base` | numeric(20,6) | no |  |
| `costo_total` | numeric(18,2) | no |  |
| `custodio_entrega` | uuid | sí |  |
| `custodio_recibe` | uuid | sí |  |
| `recepcion_confirmada_en` | timestamp with time zone | sí |  |
| `compensa_movimiento_id` | uuid | sí |  |
| `fecha` | date | no |  |
| `registrado_en` | timestamp with time zone | no | `clock_timestamp()` |
| `costo_unitario` | numeric(24,10) | sí | generado: `
CASE
    WHEN (cantidad_base > (0)::numeric) THEN round((costo_total / cantidad_base), 10)
    ELSE NULL::numeric
END` |

Restricciones:

- `movimiento_inventario_cantidad_base_check`: `CHECK (((cantidad_base > (0)::numeric) OR ((cantidad_base = (0)::numeric) AND (tipo = ANY (ARRAY['precio_mas'::text, 'precio_menos'::text, 'precio_costo'::text, 'precio_costo_menos'::text])))))`
- `movimiento_inventario_cantidad_check`: `CHECK (((cantidad > (0)::numeric) OR ((cantidad = (0)::numeric) AND (tipo = ANY (ARRAY['precio_mas'::text, 'precio_menos'::text, 'precio_costo'::text, 'precio_costo_menos'::text])))))`
- `movimiento_inventario_check`: `CHECK (
CASE tipo
    WHEN 'ingreso'::text THEN ((ubicacion_origen_id IS NULL) AND (ubicacion_destino_id IS NOT NULL))
    WHEN 'ajuste_mas'::text THEN ((ubicacion_origen_id IS NULL) AND (ubicacion_destino_id IS NOT NULL))
    WHEN 'consumo'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL) AND (objeto_costo_id IS NOT NULL))
    WHEN 'perdida'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL))
    WHEN 'venta'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL))
    WHEN 'ajuste_menos'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL))
    WHEN 'devolucion'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL))
    WHEN 'transferencia'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NOT NULL))
    WHEN 'custodia'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NOT NULL))
    WHEN 'compensacion'::text THEN (compensa_movimiento_id IS NOT NULL)
    WHEN 'precio_mas'::text THEN ((ubicacion_origen_id IS NULL) AND (ubicacion_destino_id IS NOT NULL))
    WHEN 'precio_menos'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL))
    WHEN 'precio_costo'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL))
    WHEN 'precio_costo_menos'::text THEN ((ubicacion_origen_id IS NOT NULL) AND (ubicacion_destino_id IS NULL))
    ELSE NULL::boolean
END)`
- `movimiento_inventario_check1`: `CHECK ((ubicacion_origen_id IS DISTINCT FROM ubicacion_destino_id))`
- `movimiento_inventario_check2`: `CHECK (((clave_idempotente ~* '^[a-z0-9_-]+:[0-9a-f-]{36}:[0-9]{1,6}$'::text) AND (split_part(clave_idempotente, ':'::text, 2) = (documento_id)::text)))`
- `movimiento_inventario_check3`: `CHECK (((compensa_movimiento_id IS NULL) OR (compensa_movimiento_id <> id)))`
- `movimiento_inventario_costo_total_check`: `CHECK ((costo_total >= (0)::numeric))`
- `movimiento_inventario_factor_aplicado_check`: `CHECK ((factor_aplicado > (0)::numeric))`
- `movimiento_inventario_huella_check`: `CHECK ((length(huella) = 32))`
- `movimiento_inventario_precio_check`: `CHECK (((tipo <> ALL (ARRAY['precio_mas'::text, 'precio_menos'::text, 'precio_costo'::text, 'precio_costo_menos'::text])) OR ((cantidad = (0)::numeric) AND (costo_total > (0)::numeric))))`
- `movimiento_inventario_tipo_check`: `CHECK ((tipo = ANY (ARRAY['ingreso'::text, 'consumo'::text, 'transferencia'::text, 'devolucion'::text, 'perdida'::text, 'venta'::text, 'ajuste_mas'::text, 'ajuste_menos'::text, 'custodia'::text, 'compensacion'::text, 'precio_mas'::text, 'precio_menos'::text, 'precio_costo'::text, 'precio_costo_menos'::text])))`
- `movimiento_inventario_custodio_entrega_fkey`: `FOREIGN KEY (custodio_entrega) REFERENCES usuario(id)`
- `movimiento_inventario_custodio_recibe_fkey`: `FOREIGN KEY (custodio_recibe) REFERENCES usuario(id)`
- `movimiento_inventario_empresa_id_compensa_movimiento_id_fkey`: `FOREIGN KEY (empresa_id, compensa_movimiento_id) REFERENCES movimiento_inventario(empresa_id, id)`
- `movimiento_inventario_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `movimiento_inventario_empresa_id_evento_id_fkey`: `FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id)`
- `movimiento_inventario_empresa_id_lote_id_fkey`: `FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id)`
- `movimiento_inventario_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `movimiento_inventario_empresa_id_ubicacion_destino_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_destino_id) REFERENCES ubicacion(empresa_id, id)`
- `movimiento_inventario_empresa_id_ubicacion_origen_id_fkey`: `FOREIGN KEY (empresa_id, ubicacion_origen_id) REFERENCES ubicacion(empresa_id, id)`
- `movimiento_inventario_unidad_fkey`: `FOREIGN KEY (unidad) REFERENCES unidad(codigo)`
- `movimiento_inventario_pkey`: `PRIMARY KEY (id)`
- `consumo_con_costo`: `TRIGGER DEFERRABLE INITIALLY DEFERRED`
- `movimiento_inventario_empresa_id_clave_idempotente_key`: `UNIQUE (empresa_id, clave_idempotente)`
- `movimiento_inventario_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `consumo_con_costo`, `movimiento_inventario_inmutable`, `movimiento_inventario_via`

## `transformacion`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `documento_id` | uuid | no |  |
| `proceso` | text | no |  |
| `objeto_costo_id` | uuid | no |  |
| `merma_estandar_pct` | numeric(7,4) | no |  |

Restricciones:

- `transformacion_merma_estandar_pct_check`: `CHECK (((merma_estandar_pct >= (0)::numeric) AND (merma_estandar_pct <= (100)::numeric)))`
- `transformacion_proceso_check`: `CHECK ((proceso = ANY (ARRAY['tejido'::text, 'tenido'::text, 'lavado'::text, 'acabado_textil'::text, 'otro'::text])))`
- `transformacion_empresa_id_documento_id_fkey`: `FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)`
- `transformacion_empresa_id_objeto_costo_id_fkey`: `FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)`
- `transformacion_pkey`: `PRIMARY KEY (id)`
- `transformacion_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

## `transformacion_entrada`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `transformacion_id` | uuid | no |  |
| `movimiento_inventario_id` | uuid | no |  |

Restricciones:

- `transformacion_entrada_empresa_id_movimiento_inventario_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id)`
- `transformacion_entrada_empresa_id_transformacion_id_fkey`: `FOREIGN KEY (empresa_id, transformacion_id) REFERENCES transformacion(empresa_id, id)`
- `transformacion_entrada_pkey`: `PRIMARY KEY (empresa_id, transformacion_id, movimiento_inventario_id)`

## `transformacion_salida`

Capa: plataforma · módulo: inventario · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `transformacion_id` | uuid | no |  |
| `movimiento_inventario_id` | uuid | no |  |

Restricciones:

- `transformacion_salida_empresa_id_movimiento_inventario_id_fkey`: `FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id)`
- `transformacion_salida_empresa_id_transformacion_id_fkey`: `FOREIGN KEY (empresa_id, transformacion_id) REFERENCES transformacion(empresa_id, id)`
- `transformacion_salida_pkey`: `PRIMARY KEY (empresa_id, transformacion_id, movimiento_inventario_id)`
- `transformacion_balance`: `TRIGGER DEFERRABLE INITIALLY DEFERRED`
- triggers: `transformacion_balance`

## Funciones

| Función | Seguridad | Dueño | search_path fijo | EXECUTE para nexia_app |
|---|---|---|---|---|
| `_aprobacion_consumir(p_aprobacion uuid, p_permiso text, p_objeto uuid, p_contenido text)` | SECURITY DEFINER | nexia_motor | sí | no |
| `_asiento_validar(a asiento)` | invoker | postgres | — | sí |
| `_contabilidad_llave(p_empresa uuid)` | invoker | postgres | — | sí |
| `_costo_cabecera(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_base text, p_fuente_tipo text, p_fuente_id uuid, p_compensa uuid, p_autorizado uuid, p_motivo text, p_referencia uuid, p_contenido text, OUT o_id uuid, OUT o_nueva boolean)` | SECURITY DEFINER | nexia_motor | sí | no |
| `_costo_linea(p_operacion uuid, p_linea integer, p_objeto uuid, p_componente uuid, p_importe numeric, p_cantidad numeric, p_mov uuid)` | SECURITY DEFINER | nexia_motor | sí | no |
| `_efecto_linea(p_documento uuid, p_efecto text, p_clave text)` | invoker | postgres | — | sí |
| `_exigir_permiso(p_permiso text)` | invoker | postgres | — | sí |
| `_exigir_via(p text)` | invoker | postgres | — | sí |
| `_huella(p jsonb)` | invoker | postgres | — | sí |
| `_objeto_cuenta(p_objeto uuid, p_momento timestamp with time zone)` | invoker | postgres | — | sí |
| `_periodo_contable_tomar(p_empresa uuid, p_periodo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `_sesion_valida(p_token text)` | SECURITY DEFINER | nexia_seguridad | sí | no |
| `_sesiones_revocar(p_usuario uuid)` | SECURITY DEFINER | nexia_seguridad | sí | no |
| `_usuario_en_otra_empresa(p_usuario uuid, p_empresa uuid)` | SECURITY DEFINER | nexia_seguridad | sí | no |
| `_valor_libros_me(p_cuenta text, p_anexo uuid, p_moneda text, p_me numeric, p_fecha date, p_documento uuid)` | invoker | postgres | — | sí |
| `_via(p text)` | invoker | postgres | — | sí |
| `app_empresa_id()` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `app_origen()` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `app_usuario_id()` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `aprobacion_emitir(p_permiso text, p_objeto uuid, p_contenido text, p_motivo text, p_horas integer)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `asiento_extornar(p_asiento uuid, p_clave text, p_fecha date, p_glosa text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `asiento_proyectar(p_evento uuid, p_glosa text)` | invoker | postgres | — | sí |
| `asiento_registrar(p_clave text, p_documento uuid, p_evento uuid, p_plantilla_version uuid, p_fecha date, p_origen text, p_glosa text, p_lineas jsonb)` | invoker | postgres | — | sí |
| `cif_tasa(p_fijos numeric, p_real numeric, p_normal numeric, OUT tasa numeric, OUT absorbido numeric, OUT no_absorbido numeric)` | invoker | postgres | — | sí |
| `clave_economica(p_clave text, p_documento uuid)` | invoker | postgres | — | sí |
| `conciliacion(p_periodo text)` | invoker | postgres | — | sí |
| `contabilidad_fuente_asiento_manual(p_documento uuid)` | SECURITY DEFINER | nexia_mod_contabilidad | sí | sí |
| `contabilidad_regla(p_empresa uuid, p_documento uuid, OUT exigible boolean, OUT fecha_minima date, OUT motivo text)` | invoker | postgres | — | sí |
| `costo_acumular(p_clave text, p_documento uuid, p_evento uuid, p_periodo text, p_fuente_tipo text, p_fuente_id uuid, p_objeto uuid, p_componente uuid, p_importe numeric, p_cantidad numeric, p_mov uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `costo_balance_periodo(p_periodo text)` | invoker | postgres | — | sí |
| `costo_compensar(p_clave text, p_operacion uuid, p_aprobacion uuid, p_motivo text, p_periodo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `costo_consolidado(p_objeto uuid, p_fecha date)` | invoker | postgres | — | sí |
| `costo_periodo_cerrar(p_periodo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `costo_saldo(p_objeto uuid, p_componente uuid)` | invoker | postgres | — | sí |
| `costo_salida(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_objeto uuid, p_fraccion numeric, p_cantidad numeric)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `costo_salida_importe(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_objeto uuid, p_importe numeric, p_referencia uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `costo_transferir(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_origen uuid, p_componente uuid, p_destinos jsonb, p_base text, p_mov uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `costo_transferir_fraccion(p_clave text, p_documento uuid, p_evento uuid, p_periodo text, p_origen uuid, p_destino uuid, p_fraccion numeric, p_cantidad numeric, p_mov uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `documento_linea_declarar(p_modulo text, p_documento uuid, p_efecto text, p_concepto text, p_linea integer, p_valorizacion text, p_cantidad numeric, p_importe numeric, p_fuente_tipo text, p_fuente_id uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `documento_transicionar(p_documento uuid, p_estado text, p_serie text, p_aprobacion uuid, p_motivo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `est_clave_sol_estado()` | SECURITY DEFINER | nexia_motor | sí | sí |
| `est_clave_sol_guardar(p_tercero uuid, p_usuario_sol text, p_clave_sol text, p_llave text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `est_clave_sol_usar(p_tercero uuid, p_llave text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `evento_descartar(p_evento uuid, p_suscriptor text, p_aprobacion uuid, p_motivo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `evento_marcar_error(p_evento uuid, p_suscriptor text, p_error text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `evento_marcar_procesado(p_evento uuid, p_suscriptor text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `evento_publicar(p_tipo text, p_version integer, p_agregado_tipo text, p_agregado_id uuid, p_documento uuid, p_datos jsonb, p_suscriptores text[], p_compensa uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `evento_reclamar(p_evento uuid, p_suscriptor text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `evidencia_verificar(p_archivo uuid, p_bytes bytea)` | invoker | postgres | — | sí |
| `ingreso_intento(p_clave text, p_maximo integer, p_ventana_s integer)` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `inv_ajustar_precio(p_linea integer, p_documento uuid, p_evento uuid, p_item uuid, p_ubicacion uuid, p_importe numeric, p_cantidad numeric, p_documentos uuid[], p_con_costo boolean, p_fecha date)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `inv_compensar(p_clave text, p_movimiento uuid, p_cantidad numeric)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `inv_registrar(p_clave text, p_documento uuid, p_evento uuid, p_tipo text, p_lote uuid, p_origen uuid, p_destino uuid, p_objeto uuid, p_cantidad numeric, p_unidad text, p_costo_total numeric, p_fecha date)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `modulo_activar(p_modulo text, p_edicion text, p_desde date, p_fecha_corte date)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `modulo_alcance(p_modulo text, p_fecha date)` | invoker | postgres | — | sí |
| `modulo_habilitado(p_modulo text, p_fecha date)` | invoker | postgres | — | sí |
| `modulo_suspender(p_modulo text, p_motivo text, p_forzar boolean)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `objeto_costo_cuenta_asignar(p_objeto uuid, p_cuenta text, p_evento uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `objeto_costo_reabrir(p_objeto uuid, p_aprobacion uuid, p_motivo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `periodo_cerrar(p_periodo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `periodo_crear(p_modulo text, p_periodo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `periodo_reabrir(p_modulo text, p_periodo text, p_aprobacion uuid, p_motivo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `plantilla_seleccionar(p_tipo_evento text, p_condiciones text[], p_fecha date)` | invoker | postgres | — | sí |
| `rol_crear(p_codigo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `rol_permiso_otorgar(p_rol uuid, p_permiso text, p_aprobacion uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `rol_permiso_revocar(p_rol uuid, p_permiso text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `sesion_abrir(p_correo text, p_clave text, p_ruc_empresa text, p_horas integer)` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `sesion_abrir_predeterminada(p_correo text, p_clave text, p_horas integer)` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `sesion_cambiar_empresa(p_token text, p_ruc text)` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `sesion_cerrar(p_token text)` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `sesion_empresas(p_token text)` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `set_contexto(p_token text)` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `sire_credencial_estado()` | SECURITY DEFINER | nexia_motor | sí | sí |
| `sire_credencial_guardar(p_usuario_sol text, p_clave_sol text, p_client_id text, p_client_secret text, p_llave text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `sire_credencial_usar(p_llave text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `tg_asiento_guard()` | invoker | postgres | — | trigger |
| `tg_asiento_linea_guard()` | invoker | postgres | — | trigger |
| `tg_auditar()` | SECURITY DEFINER | nexia_motor | sí | trigger |
| `tg_compra_coherente()` | SECURITY DEFINER | nexia_motor | sí | trigger |
| `tg_compra_origen()` | SECURITY DEFINER | nexia_motor | sí | trigger |
| `tg_config_sensible()` | invoker | postgres | — | trigger |
| `tg_consumo_con_costo()` | invoker | postgres | — | trigger |
| `tg_contabilidad_activa()` | SECURITY DEFINER | nexia_motor | sí | trigger |
| `tg_dependencia_sin_ciclo()` | invoker | postgres | — | trigger |
| `tg_documento_efectos()` | invoker | postgres | — | trigger |
| `tg_documento_linea()` | invoker | postgres | — | trigger |
| `tg_documento_validar()` | invoker | postgres | — | trigger |
| `tg_inmutable()` | invoker | postgres | — | trigger |
| `tg_inventario_via()` | invoker | postgres | — | trigger |
| `tg_maquina_publicada()` | invoker | postgres | — | trigger |
| `tg_modulo_activo()` | SECURITY DEFINER | nexia_motor | sí | trigger |
| `tg_movimiento_costo_insert()` | invoker | postgres | — | trigger |
| `tg_objeto_costo_cuenta_inmutable()` | invoker | nexia_motor | — | trigger |
| `tg_objeto_costo_validar()` | invoker | postgres | — | trigger |
| `tg_operacion_cuadre()` | invoker | postgres | — | trigger |
| `tg_operacion_fuente()` | invoker | postgres | — | trigger |
| `tg_permisos_incompatibles()` | invoker | postgres | — | trigger |
| `tg_pertenencia_validar()` | invoker | postgres | — | trigger |
| `tg_plantilla_linea_inmutable()` | invoker | postgres | — | trigger |
| `tg_plantilla_version_inmutable()` | invoker | postgres | — | trigger |
| `tg_saldo_no_negativo()` | invoker | postgres | — | trigger |
| `tg_transformacion_balance()` | invoker | postgres | — | trigger |
| `tg_venta_coherente()` | SECURITY DEFINER | nexia_motor | sí | trigger |
| `tg_venta_origen()` | SECURITY DEFINER | nexia_motor | sí | trigger |
| `usuario_cambiar_clave(p_actual text, p_nueva text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `usuario_crear(p_correo text, p_nombre text, p_clave text, p_rol uuid, p_aprobacion uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `usuario_restablecer_clave(p_usuario uuid, p_nueva text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `usuario_rol_asignar(p_usuario uuid, p_rol uuid, p_aprobacion uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `usuario_rol_quitar(p_usuario uuid, p_rol uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `usuario_sumar(p_correo text, p_rol uuid, p_aprobacion uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `usuario_tiene_permiso(p_empresa uuid, p_usuario uuid, p_permiso text)` | invoker | postgres | — | sí |
| `venta_cpe_emisor_guardar(p_establecimiento text, p_nombre_comercial text, p_cuenta_detracciones text, p_url text, p_usuario text, p_clave text, p_certificado text, p_titular text, p_vence date, p_llave text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `venta_cpe_emisor_usar(p_llave text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `venta_gre_credencial_guardar(p_client_id text, p_client_secret text, p_url_token text, p_url_api text, p_llave text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `venta_gre_credencial_usar(p_llave text)` | SECURITY DEFINER | nexia_motor | sí | sí |

## Roles

| Rol | LOGIN en el DDL | BYPASSRLS | Uso |
|---|---|---|---|
| `nexia_app` | sí | no | Aplicación: lee y escribe con RLS; no escribe libro de costos, kárdex, aprobaciones ni entregas; no lee hashes |
| `nexia_mod_almacenes` | no | no |  |
| `nexia_mod_comercial` | no | no |  |
| `nexia_mod_compras` | no | no |  |
| `nexia_mod_confeccion` | no | no |  |
| `nexia_mod_contabilidad` | no | no |  |
| `nexia_mod_control` | no | no |  |
| `nexia_mod_exportacion` | no | no |  |
| `nexia_mod_manufactura` | no | no |  |
| `nexia_mod_planillas` | no | no |  |
| `nexia_mod_tesoreria` | no | no |  |
| `nexia_mod_textil` | no | no |  |
| `nexia_mod_ventas` | no | no |  |
| `nexia_motor` | no | no | Dueño de las funciones del motor (SECURITY DEFINER); sin sesiones ni contexto |
| `nexia_seguridad` | no | no | Dueño de sesiones, contexto y credenciales; único que lee `clave_hash` |

Ningún rol se crea con contraseña: el arnés de pruebas habilita `nexia_app` con una clave de prueba; en producción la credencial la entrega el gestor de secretos (274).

## Vistas

- `inv_balance_lote` (security_invoker): ingresos, consumos, ventas y devoluciones, pérdidas, compensaciones y existencia por lote (161, I6).
