# Resultados de pruebas · Fase 2

Ejecución real del 23/11/2026 en PostgreSQL 16.15 local. Se reproducen con los comandos de `MANUAL_INSTALACION.md` §5.

## Resumen

| Suite | Qué prueba | Resultado |
|---|---|---|
| Backend `backend/tests` (pytest) | Unitarias (DTO, errores, límite de intentos), de módulo (equivalencia Alembic = DDL aprobado) e integración por endpoint contra una base creada con Alembic | 87 de 87 pasan |
| DDL v0.6 `docs/fase-1/pruebas_diseno/pruebas_ddl_v06.py` | Regresión de diseño T01–T96 y críticas R4 T97–T106, como `nexia_app`, con 15 pruebas de sesiones concurrentes | 105 de 105 pasan |
| Caso integral `caso_integral_v06.py` | 26 pasos hilo → FOB con conciliación por objeto, fuente y cuenta en cada paso; oráculo independiente | Sin diferencias; oráculo coincide |
| Interfaz | Compilación de producción (`vite build`) y recorrido real con Chrome sin interfaz: inicio de sesión, tablero, asientos, balance, asiento nuevo, trazabilidad (capturas en `capturas/`) | Compila; las pantallas muestran datos registrados por la API |

## Críticas de R4 (evidencia)

| Obs. | Prueba | Tipo | Resultado |
|---|---|---|---|
| 368 | T97 · Credenciales nulas, vacías o con hash vacío nunca autentican | positiva y negativa | PASA: 9 combinaciones nulas o inválidas rechazadas (NX004); la credencial válida abre sesión |
| 367 | T98 · La aplicación no escribe roles, permisos, asignaciones, licencias ni periodos de forma directa | positiva y negativa | PASA: 7 escrituras directas rechazadas por privilegio |
| 367 | T99 · Roles por función: permiso, sin autoasignación ni autoampliación, aprobación para lo sensible | positiva y negativa | PASA: sin permiso rechazado: NX011; ampliar su propio rol rechazado: NX012; asignarse un rol rechazado: NX012; permiso sensible sin aprobación rechazado: NX035; con aprobación de U3 pasa; asignar rol con permiso sensible sin aprobación  |
| 367 | T100 · Configuración sensible solo con su permiso; periodo cerrado se reabre solo con aprobación | positiva y negativa | PASA: rechazado: NX011; rechazado: NX011; rechazado: NX011; rechazado: NX011; rechazado: NX035; con aprobación de U3 el periodo se reabre |
| 367, 276 | T101 · Dos administradores asignan a la vez roles incompatibles al mismo usuario: una asignación se rechaza | concurrente | PASA: una asignación pasa; la otra NX010 (la verificación se serializa por empresa) |
| 370 | T102 · Efectos obligatorios íntegros: evento del tipo declarado, efectos ligados al documento, kárdex y libro iguales a contabilidad | positiva y negativa | PASA: evento de otro tipo rechazado: NX120; kárdex sin evento rechazado: NX121; kárdex 100 vs 241101 90 rechazado: NX122; libro 7 vs 231201 8 rechazado: NX122; íntegro: confirma |
| 371 | T103 · Una sola regla de obligación contable: el histórico confirmado después de activar exige asiento con fecha ≥ corte | positiva y negativa | PASA: sin asiento rechazado: NX120 (la confirmación usa la misma regla que el asiento); asiento del 25/10 rechazado: NX111; asiento del 02/11 confirma; regla: exigible, fecha mínima 2026-11-01 |
| 377, 371 | T104 · Contabilidad suspendida: ninguna escritura contable, y la confirmación deja de exigir asiento (misma regla) | positiva y negativa | PASA: rechazado: NX130; rechazado: NX130; rechazado: NX130; rechazado: NX130; rechazado: NX130; el documento con efecto asiento confirma sin asiento porque la regla única lo declara no exigible |
| 377 | T105 · Suspensión concurrente con un registro contable: el registro espera y se rechaza; en el orden inverso la suspensión espera | concurrente | PASA: suspensión primero → el registro espera la fila de licencia y se rechaza (NX130), 0 asientos; registro primero → la suspensión espera y llega después, 1 asiento |
| fase 2 (autorización contable) | T106 · Registrar a mano y extornar exigen su permiso, por función o por INSERT directo | positiva y negativa | PASA: usuario de consulta: registrar rechazado: NX011; INSERT directo rechazado: NX011; extornar rechazado: NX011; con permiso registra |

## Backend: pruebas por archivo

| Archivo | Prueba | Resultado |
|---|---|---|
| `integration/test_get_auth_empresas.py` | test_lista_las_empresas_del_usuario_y_marca_la_actual | PASA |
| `integration/test_get_auth_empresas.py` | test_no_lista_empresas_ajenas | PASA |
| `integration/test_get_auth_empresas.py` | test_sin_token_responde_401 | PASA |
| `integration/test_get_auth_sesion.py` | test_sesion_devuelve_usuario_empresa_menu_y_permisos | PASA |
| `integration/test_get_auth_sesion.py` | test_sesion_menu_refleja_modulo_suspendido | PASA |
| `integration/test_get_auth_sesion.py` | test_sesion_sin_token_responde_401 | PASA |
| `integration/test_get_auth_sesion.py` | test_sesion_con_token_mal_formado_responde_401 | PASA |
| `integration/test_get_auth_sesion.py` | test_sesion_de_usuario_que_perdio_el_acceso_responde_401 | PASA |
| `integration/test_get_contabilidad_balance.py` | test_balance_de_comprobacion_acumula_saldos_por_periodo | PASA |
| `integration/test_get_contabilidad_balance.py` | test_balance_por_nivel_dos | PASA |
| `integration/test_get_contabilidad_balance.py` | test_balance_no_incluye_otra_empresa | PASA |
| `integration/test_get_contabilidad_balance.py` | test_periodo_mal_formado_responde_422 | PASA |
| `integration/test_get_tercero.py` | test_ver_tercero_propio | PASA |
| `integration/test_get_tercero.py` | test_tercero_de_otra_empresa_no_existe_para_la_sesion | PASA |
| `integration/test_get_tercero.py` | test_id_que_no_es_uuid_responde_422 | PASA |
| `integration/test_get_terceros.py` | test_lista_solo_los_terceros_de_la_empresa_de_la_sesion | PASA |
| `integration/test_get_terceros.py` | test_busca_por_nombre_o_documento | PASA |
| `integration/test_get_terceros.py` | test_limite_fuera_de_rango_responde_422 | PASA |
| `integration/test_get_terceros.py` | test_busqueda_con_comodines_sql_no_rompe | PASA |
| `integration/test_post_auth_empresa.py` | test_cambiar_a_otra_empresa_del_usuario | PASA |
| `integration/test_post_auth_empresa.py` | test_cambiar_a_empresa_ajena_responde_403 | PASA |
| `integration/test_post_auth_empresa.py` | test_cambiar_empresa_sin_token_responde_401 | PASA |
| `integration/test_post_auth_empresa.py` | test_cambiar_empresa_con_token_inexistente_responde_401 | PASA |
| `integration/test_post_auth_empresa.py` | test_cambiar_empresa_ruc_mal_formado_responde_422 | PASA |
| `integration/test_post_auth_login.py` | test_login_correcto_devuelve_token_y_empresas | PASA |
| `integration/test_post_auth_login.py` | test_login_clave_errada_responde_401 | PASA |
| `integration/test_post_auth_login.py` | test_login_correo_inexistente_responde_401 | PASA |
| `integration/test_post_auth_login.py` | test_login_usuario_inactivo_responde_401 | PASA |
| `integration/test_post_auth_login.py` | test_login_sin_clave_responde_422 | PASA |
| `integration/test_post_auth_login.py` | test_login_clave_nula_responde_422 | PASA |
| `integration/test_post_auth_login.py` | test_login_propiedad_extra_responde_422 | PASA |
| `integration/test_post_auth_login.py` | test_login_clave_corta_responde_422 | PASA |
| `integration/test_post_auth_login.py` | test_login_inyeccion_sql_en_correo_no_autentica | PASA |
| `integration/test_post_auth_login.py` | test_login_limita_intentos_por_minuto | PASA |
| `integration/test_post_auth_logout.py` | test_logout_revoca_el_token | PASA |
| `integration/test_post_auth_logout.py` | test_logout_sin_token_responde_401 | PASA |
| `integration/test_post_contabilidad_asiento_extorno.py` | test_extorno_invierte_lineas_y_marca_el_original | PASA |
| `integration/test_post_contabilidad_asiento_extorno.py` | test_segundo_extorno_responde_409 | PASA |
| `integration/test_post_contabilidad_asiento_extorno.py` | test_extornar_sin_permiso_responde_403 | PASA |
| `integration/test_post_contabilidad_asiento_extorno.py` | test_extornar_asiento_de_otra_empresa_no_lo_toca | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_registra_contabiliza_y_confirma_su_documento | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_descuadrado_responde_409_y_no_deja_rastro | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_cuenta_agrupadora_no_recibe_movimiento | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_cuenta_que_pide_anexo_sin_anexo_responde_409 | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_periodo_cerrado_responde_409 | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_usuario_sin_permiso_de_registro_responde_403 | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_contabilidad_suspendida_no_admite_asientos | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_clave_de_idempotencia_repetida_devuelve_el_mismo_asiento | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_linea_con_cargo_y_abono_responde_422 | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_una_sola_linea_responde_422 | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_importe_con_tres_decimales_responde_422 | PASA |
| `integration/test_post_contabilidad_asientos.py` | test_dos_registros_simultaneos_numeran_sin_duplicar | PASA |
| `integration/test_post_contabilidad_periodo_cierre.py` | test_cerrar_periodo | PASA |
| `integration/test_post_contabilidad_periodo_cierre.py` | test_cerrar_sin_permiso_responde_403 | PASA |
| `integration/test_post_contabilidad_periodo_cierre.py` | test_cerrar_periodo_inexistente_responde_404 | PASA |
| `integration/test_post_contabilidad_periodo_cierre.py` | test_no_cierra_el_periodo_de_otra_empresa | PASA |
| `integration/test_post_terceros.py` | test_crear_tercero_persiste_en_la_empresa_de_la_sesion | PASA |
| `integration/test_post_terceros.py` | test_crear_tercero_duplicado_responde_409 | PASA |
| `integration/test_post_terceros.py` | test_el_mismo_documento_puede_existir_en_otra_empresa | PASA |
| `integration/test_post_terceros.py` | test_ruc_con_longitud_invalida_responde_422 | PASA |
| `integration/test_post_terceros.py` | test_tipo_de_documento_desconocido_responde_422 | PASA |
| `integration/test_post_terceros.py` | test_propiedad_extra_empresa_id_responde_422 | PASA |
| `integration/test_post_terceros.py` | test_texto_con_html_se_guarda_literal | PASA |
| `integration/test_post_terceros.py` | test_sin_token_responde_401 | PASA |
| `integration/test_post_terceros.py` | test_usuario_sin_permiso_de_maestros_responde_403_y_no_persiste | PASA |
| `integration/test_put_terceros.py` | test_actualizar_nombre_y_roles | PASA |
| `integration/test_put_terceros.py` | test_no_se_cambia_el_documento_de_identidad | PASA |
| `integration/test_put_terceros.py` | test_actualizar_tercero_de_otra_empresa_responde_404_y_no_lo_cambia | PASA |
| `modulos/test_migraciones_equivalencia.py` | test_ddl_de_la_migracion_es_el_ddl_aprobado | PASA |
| `modulos/test_migraciones_equivalencia.py` | test_base_migrada_equivale_a_base_creada_con_el_ddl | PASA |
| `unit/comun/test_errores.py` | test_credenciales_invalidas_es_401 | PASA |
| `unit/comun/test_errores.py` | test_falta_de_permiso_es_403 | PASA |
| `unit/comun/test_errores.py` | test_inexistente_es_404 | PASA |
| `unit/comun/test_errores.py` | test_regla_de_negocio_es_409 | PASA |
| `unit/comun/test_errores.py` | test_privilegio_y_rls_son_403 | PASA |
| `unit/comun/test_errores.py` | test_duplicado_es_409_y_error_desconocido_no_expone_detalle | PASA |
| `unit/comun/test_limite.py` | test_permite_hasta_el_maximo_y_luego_rechaza | PASA |
| `unit/comun/test_limite.py` | test_claves_distintas_no_se_afectan | PASA |
| `unit/comun/test_limite.py` | test_la_ventana_vence | PASA |
| `unit/contabilidad/test_esquemas.py` | test_linea_valida_con_cargo | PASA |
| `unit/contabilidad/test_esquemas.py` | test_lineas_invalidas[datos0] | PASA |
| `unit/contabilidad/test_esquemas.py` | test_lineas_invalidas[datos1] | PASA |
| `unit/contabilidad/test_esquemas.py` | test_lineas_invalidas[datos2] | PASA |
| `unit/contabilidad/test_esquemas.py` | test_lineas_invalidas[datos3] | PASA |
| `unit/contabilidad/test_esquemas.py` | test_lineas_invalidas[datos4] | PASA |
| `unit/contabilidad/test_esquemas.py` | test_lineas_invalidas[datos5] | PASA |
| `unit/contabilidad/test_esquemas.py` | test_asiento_exige_dos_lineas_y_glosa | PASA |

## Regresión de diseño

Las 95 pruebas de v0.5 se mantienen (T01–T96). Adaptaciones justificadas por v0.6, todas porque la escritura ahora exige permiso (367): T07 y T56 corren con un usuario que tiene el permiso de configuración para que la barrera evaluada siga siendo RLS o el CHECK; T40 prueba el CHECK del periodo como migración y verifica además que la aplicación ya no escribe periodos; T45 y T64 suspenden módulos con el usuario que tiene la licencia. Detalle en `docs/fase-1/pruebas_diseno/resultados_v06.json`.
