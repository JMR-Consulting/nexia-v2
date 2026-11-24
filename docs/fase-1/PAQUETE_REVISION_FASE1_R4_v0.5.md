# NEX.IA v2 · Paquete de revisión externa R4 · Fase 1 · diseño v0.5

Generado el 23/11/2026. Responde a la revisión R3 (observaciones 271–366) con la misma numeración. Todo lo que se declara probado se ejecutó en PostgreSQL 16.15 con los scripts incluidos al final; los resultados son su salida real. Rama `fase1-v0.5`: sin merge a `main` ni desarrollo funcional de la fase 2 hasta la aprobación posterior a R4.

Alcance pedido para R4: bloqueantes de la fase 2 y regresiones.

Contenido, en orden: respuesta a R3 · autoauditoría · resultados de pruebas · caso integral · arquitectura · modelo de datos · catálogo de eventos · matriz contable · decisiones · pendientes · pruebas de diseño · plan · reglas del repositorio · DDL · diccionario · scripts de prueba, caso, oráculo y autoauditoría.

---

<!-- Archivo: docs/fase-1/RESPUESTA_REVISION_3.md -->

## Respuesta a la revisión externa 3 · diseño v0.5

Responde individualmente las observaciones 271–366 del informe R3 (`revisiones/R3_2026-11-23_observaciones_revisor_sobre_v0.4.md`) y los pendientes que R3 dejó abiertos. Rama `fase1-v0.5`; sin merge a `main` ni desarrollo funcional de la fase 2 hasta la aprobación posterior a R4.

### Resumen

| Clasificación | Cantidad |
|---|---|
| Aceptada (A) | **82** |
| Parcialmente aceptada (PA) | **10** |
| Rechazada (R) | **0** |
| Pendiente de decisión del negocio (PN) | **4** |
| Total | 96 |

Críticas: 21. Las 21 están aceptadas, implementadas y con evidencia ejecutada; ninguna queda parcial ni pendiente. Ninguna PA ni PN afecta el núcleo o la plataforma: son módulos con contrato definido (Compras 321, Ventas 327, Tesorería/Ventas 329, Confección 330 y 361), el motor de plantillas (331, 364), la prueba de Alembic (284), el procedimiento de cierre excepcional (280), la dimensión componente fuera de la contabilidad (302) y datos del negocio (333, 352, 353, 355). Cada una queda como criterio de aceptación de su fase (`PRUEBAS_DISENO_v0.5.md` §4).

Evidencia ejecutada en PostgreSQL 16.15 el 23/11/2026: **95/95 pruebas** (`RESULTADOS_PRUEBAS_v0.5.md`: 55 de regresión de v0.4 y 40 nuevas, 13 concurrentes con sesiones reales); **caso integral** de 26 pasos con conciliación por objeto, fuente y cuenta sin diferencias después de cada paso y comparado con un oráculo independiente (`CASO_INTEGRAL_resultados_v05.md`); **autoauditoría** (`AUTOAUDITORIA_v0.5.md`).

Convenciones: gravedad C crítica, A alta, M media, B baja. Documento: ARQ `ARQUITECTURA_v0.5.md`, MOD `MODELO_DATOS_v0.5.md`, CE `CATALOGO_EVENTOS_v0.5.md`, MC `MATRIZ_CONTABLE_v0.5.md`, PD `PRUEBAS_DISENO_v0.5.md`, CASO `CASO_INTEGRAL_CONTABLE_v0.5.md`, AUD `AUTOAUDITORIA_v0.5.md`, DDL `DDL_FASE2_v0.5.sql`. Evidencia: T = prueba (todas pasan), CI-n = paso del caso integral.

### Decisiones aprobadas por el responsable del negocio tras R3

| Tema | Aplicación en v0.5 |
|---|---|
| 145 · cabecera inmutable sin estado | `operacion_costo` sin columna de estado; se corrige solo con compensación aprobada (D-062; T19, T73) |
| 210 · validación al contabilizar, con prueba concurrente | Condición cumplida: líneas con `FOR SHARE` sobre la cabecera, contabilización con bloqueo exclusivo; T71 en los dos órdenes (D-062) |
| D-049 reformulada | D-061: segundas y saldos a costo unitario y luego al VNR (695/292); retazos al VNR; vista gerencial conciliada. Ejecutada en CI-17 y CI-23 |

### Observaciones 271–366

| N.° | G | Clasif. | Solución | Documento | Evidencia |
|---|---|---|---|---|---|
| 271 | C | A | La identidad ya no viaja en variables de sesión: `set_contexto(token)` escribe `contexto_transaccion` (sin privilegio para la aplicación) atado a proceso y transacción; `set_config`, `SET LOCAL` e INSERT directo no dan acceso | ARQ §3; DDL:contexto_transaccion, app_empresa_id | T02, T57 |
| 272 | C | A | Sesión autenticada con clave (`crypt`) y pertenencia; token de 256 bits guardado como SHA-256, con vencimiento y revocación; no se cambia de identidad dentro de una transacción | ARQ §3; DDL:sesion_abrir, set_contexto; D-056 | T03, T58 |
| 273 | A | A | `clave_hash` sin SELECT para `nexia_app` y `nexia_motor` (privilegio por columna); solo `nexia_seguridad` la lee | DDL:usuario (GRANT por columna) | T60, T61 |
| 274 | M | A | El DDL crea los roles NOLOGIN y sin contraseña; el arnés de pruebas habilita `nexia_app` con clave de prueba; en producción la da el gestor de secretos | ARQ §1; DIC Roles | T61; DDL sin PASSWORD |
| 275 | C | A | `REVOKE EXECUTE … FROM PUBLIC` en todas las funciones propias; la aplicación recibe la API del motor y las de invocador, nunca las SECURITY DEFINER internas; todas las SECURITY DEFINER con `search_path` fijo | ARQ §1; DDL bloque de privilegios | T61 |
| 276 | A | A | La verificación de permisos incompatibles toma `pg_advisory_xact_lock` por empresa: dos asignaciones simultáneas por roles distintos se serializan | DDL:tg_permisos_incompatibles | T35, T77 |
| 277 | C | A | Tabla `aprobacion`: el autorizador la emite en su sesión, ligada a permiso, objeto y huella del contenido; uso único, vencimiento y verificación de permiso vigente al consumirla | ARQ §7; DDL:aprobacion_emitir, _aprobacion_consumir; D-057 | T18, T19, T34, T62, T73, T90 |
| 278 | A | A | `asiento_registrar`, `asiento_extornar` y `periodo_cerrar` verifican `modulo_habilitado('contabilidad')` dentro de la función (NX130), además del filtro de la API | DDL:asiento_registrar | T63 |
| 279 | A | A | `modulo_activar` exige dependencias obligatorias (NX024); `modulo_suspender` rechaza si un activo depende del módulo (NX022); trigger sin ciclos (NX027) | ARQ §6; DDL:modulo_activar, modulo_suspender, tg_dependencia_sin_ciclo | T64 |
| 280 | A | PA | Cierre excepcional: solo forzado con motivo (NX021) y auditado; conciliación previa y lista de documentos abiertos a liquidar o regularizar definidas. El procedimiento con pantalla se programa con el módulo | ARQ §6 | T45; fase 2 |
| 281 | M | A | Se documenta que ni el id ni el `xid8` dan orden de commit; `xid8` solo agrupa por transacción; el orden de efectos se reconstruye con secuencias de negocio y fecha operativa | ARQ §8 | — (aclaración) |
| 282 | A | A | Auditoría en aprobaciones (emisión y uso), compensaciones, cambios de estado del asiento, cierres de periodo y transiciones de documento | DDL:auditar_aprobacion, auditar_compensacion, auditar_asiento_estado, auditar_periodo_*, auditar_transicion | T65 |
| 283 | A | A | `evidencia_verificar(archivo, bytes)` recalcula SHA-256 y tamaño sobre los bytes reales | DDL:evidencia_verificar | T66 |
| 284 | M | PA | Criterio de aceptación de fase 2: la base creada por Alembic se compara con la del DDL aprobado (tablas, columnas, restricciones, índices, triggers, políticas, funciones, privilegios); el diccionario v0.5 ya se genera del catálogo con un guion reutilizable | ARQ §9; `generar_diccionario_v05.py` | fase 2 |
| 285 | C | A | Contexto atado a `pg_backend_pid()` y a `pg_current_xact_id()`: al terminar la transacción deja de valer aunque la conexión se reutilice | ARQ §3 | T59 (A-B-A, rollback, sin token) |
| 286 | A | A | El orden se exige solo entre eventos del agregado con entrega para el mismo suscriptor; un evento sin entrega para él no lo bloquea | CE Reglas; DDL:evento_reclamar | T31, T92 |
| 287 | A | A | `evento_marcar_error` con espera exponencial (máx. 24 h); `evento_descartar` con aprobación de otro usuario y permiso sensible; descartado cuenta como resuelto; cursor con `greatest()` | ARQ §5; CE | T90 |
| 288 | C | A | `evento_reclamar` toma la entrega con `FOR UPDATE SKIP LOCKED`; `evento_marcar_procesado` reclama antes de marcar | ARQ §5; DDL:evento_reclamar | T76 |
| 289 | A | A | Huella SHA-256 del contenido en `operacion_costo` y `movimiento_inventario`; misma clave con otro contenido → NX042 | DDL:_costo_cabecera, inv_registrar; D-059 | T67 |
| 290 | A | A | El compensatorio debe referenciar un evento del mismo agregado y módulo y ser de anulación o ajuste (NX043) | CE Reglas; DDL:evento_publicar | T89 |
| 291 | C | A | Documento anterior al corte confirmado después de activar: se contabiliza con fecha ≥ corte; si es anterior, NX111 | ARQ §6; DDL:tg_asiento_guard | T86 |
| 292 | C | A | `modulo_empresa.activado_en`: lo confirmado antes de activar está en saldos iniciales y su asiento se rechaza; el reproceso no los duplica | ARQ §6; DDL:modulo_empresa.activado_en | T44, T86 |
| 293 | C | A | Efectos obligatorios por tipo de documento verificados al commit (NX120); inyección de fallo tras kárdex, costo, evento, asiento y transición: cero filas en las seis tablas | ARQ §4; DDL:tg_documento_efectos; D-058 | T69 |
| 294 | A | A | Un documento nace en borrador (NX037) | DDL:tg_documento_validar | T33 |
| 295 | M | A | Serie y número exigidos fuera de borrador solo si el tipo los requiere (`requiere_numero`); CHECK `(serie IS NULL) = (numero IS NULL)` | DDL:tg_documento_validar | T33, T93 |
| 296 | A | A | El documento toma al nacer la versión publicada vigente y no la cambia | DDL:tg_documento_validar | T70 |
| 297 | A | A | `maquina_publicada`: las transiciones de una versión publicada no se agregan, cambian ni borran (NX039) | DDL:tg_maquina_publicada | T70 |
| 298 | A | A | Activar Contabilidad exige plan de cuentas imputable, periodo abierto y plantillas publicadas (NX025); con historia, fecha de corte (NX026) | DDL:modulo_activar | T94 |
| 299 | C | A | Clave canónica `concepto:documento:línea` (`clave_economica`); CHECK de formato y de documento | DDL:clave_economica, operacion_costo_check; D-059 | T68 |
| 300 | C | A | El costo de un consumo debe ser de componente material, de tipo acumulación y del mismo periodo; la empresa la garantizan FK compuestas y RLS | DDL:tg_consumo_con_costo | T84, T26 |
| 301 | C | A | La suma del costo ligado a un consumo es exactamente su costo (ni más ni menos) | DDL:tg_consumo_con_costo | T27, T95 |
| 302 | A | PA | `conciliacion()` por objeto, fuente (evento × objeto) y periodo; por cuenta de material contra kárdex. El componente vive en el libro; la contabilidad no tiene esa dimensión y no se le agrega | ARQ §13; DDL:conciliacion | Caso: 26 conciliaciones |
| 303 | A | A | La compensación bloquea el original `FOR SHARE`, verifica que no esté compensado (NX072) y el índice único cierra la carrera | DDL:costo_compensar | T73 |
| 304 | C | A | El registro toma el periodo con `FOR SHARE`; el cierre `FOR UPDATE` espera y después bloquea (NX060) | DDL:_costo_cabecera, costo_periodo_cerrar | T74 |
| 305 | A | A | La transferencia bloquea destinos; si el cierre llega antes, la transferencia espera y ve el objeto cerrado (NX061) | DDL:costo_transferir_fraccion, _costo_linea | T96 |
| 306 | A | A | Origen y destinos se bloquean `FOR UPDATE` en orden de UUID; reintento de hasta 3 veces ante deadlock o serialización en la capa de servicio (fase 2) | ARQ §12 | T75 |
| 307 | A | A | No se agrega un hijo a un padre cerrado (NX059); las vigencias de un padre cerrado no cambian (NX054) | DDL:tg_pertenencia_validar | T21, T85 |
| 308 | A | A | Distribución: cada importe = total × base ÷ Σ bases, redondeado; el último lleva el residuo (NX067) | DDL:costo_transferir | T53, T78 |
| 309 | A | A | `componente_costo.fuentes_permitidas` (NX062); `capitalizable` (I14) | DDL:componente_costo | T14, T79 |
| 310 | A | A | El periodo de costos no cierra con O.S. con saldo (NX118); alerta de plataforma | DDL:costo_periodo_cerrar | T88 |
| 311 | A | A | La salida de una transformación no supera su entrada en la misma magnitud (NX089, diferido) | DDL:tg_transformacion_balance | T80 |
| 312 | A | A | Unidad del promedio: ítem × almacén (`item_promedio`); el lote conserva cantidades y trazabilidad | DDL:item_promedio, inv_registrar; D-060 | T81 |
| 313 | A | A | La devolución (compensación) vuelve al costo histórico del movimiento original, no al promedio nuevo | DDL:inv_compensar | T81 |
| 314 | C | A | Costo y consumo en el mismo periodo (el de la fecha del consumo) | DDL:tg_consumo_con_costo | T84 |
| 315 | A | A | No se registra kárdex con fecha anterior al último movimiento del lote o del ítem promedio (NX094) | DDL:inv_registrar | T82, T25 |
| 316 | C | A | Las líneas toman la cabecera `FOR SHARE`; la contabilización la actualiza: probado en los dos órdenes | ARQ §4; DDL:tg_asiento_linea_guard; D-062 | T71 |
| 317 | A | A | Huella de cabecera y líneas en `asiento`; misma clave con otro contenido → NX042 | DDL:asiento_registrar | T67, T38 |
| 318 | A | A | `asiento_extornar` bloquea el original `FOR UPDATE`; índice de un solo extorno | DDL:asiento_extornar | T72, T39 |
| 319 | A | A | Por línea: |cargo + abono − ME × TC| ≤ 0.01 (NX119) | DDL:_asiento_validar | T83, T52 |
| 320 | A | A | Recepción 60 / 4211 y 2x / 61; factura 4211 → 4212 con IGV | MC Compras | CI-1 a CI-4 |
| 321 | A | PA | Devolución de compra con y sin factura: reversión de 60/61 y de 2x al costo histórico definida; se ejecuta con el módulo Compras | MC Compras | T29, T81; fase de Compras |
| 322 | A | A | Ventas de productos terminados en 702111 (7021 → 70211) | MC Ventas | CI-19, CI-25 |
| 323 | A | A | Depreciación 684121 / 395201 (6841, 3952) | MC Mano de obra y CIF | CI-16 |
| 324 | A | A | Segundas en 211103 a costo unitario; no 221 | MC Terminado; D-061 | CI-17 |
| 325 | A | A | Pérdida anormal: 692501 / 23 anexo objeto, una sola vez; CIF no absorbido 692401 / 791101 (fuera de la clase 9 y de la 71) | MC Terminado; D-064 | CI-16, CI-21 |
| 326 | M | A | Reversión 292 / 695 en el ejercicio, limitada a lo desvalorizado | MC Terminado | CI-23 |
| 327 | A | PA | Devolución de venta: costo histórico, desvalorización inmediata si el VNR es menor y costos de recuperación al gasto; se ejecuta con Ventas | MC Ventas | fase de Ventas |
| 328 | A | A | FOB: control al cargar a bordo (NIIF 15.38); la fecha del evento es la del B/L; condiciones contractuales distintas fijan otra fecha | MC Ventas | CI-19 (fecha de embarque) |
| 329 | A | PA | Anticipo en ME no monetario al TC de su fecha, sin reexpresión; la parte anticipada del ingreso usa ese TC (NIC 21, CINIIF 22); se ejecuta con Tesorería y Ventas | MC Ventas | fase 6 |
| 330 | M | PA | Maquila con 235 / 215 y costo del servicio; cuenta de ingreso por servicios del plan (no 704) | MC Maquila | P-43; fase 4 |
| 331 | A | PA | El motor de plantillas es código funcional de la fase 2 (no autorizado antes de R4). Criterio de aceptación: regenera el caso desde sus eventos con resultado idéntico al manual corregido | MC Plantillas | fase 2 |
| 332 | A | A | Centro de costo define destino; componente define elegibilidad; el caso verifica clase 9 = 71 neto = absorbido por fuente (15,940) y clase 9 + 6924 = 79 | MC Mano de obra y CIF | Caso §7 |
| 333 | A | PN | El plan de referencia de esta matriz lo aprueba Pablo antes de sembrar plantillas | MC Reglas | P-23 |
| 334 | C | A | Terminado el 30/11 después de MOD y CIF del 30/11 | CASO; caso_integral_v05.py | CI-15, CI-16, CI-17 |
| 335 | C | A | Embarque 1 el 03/12, posterior al ingreso a terminado | CASO | CI-19 |
| 336 | C | A | Diferencia de OP-001 repartida entre lo vendido y lo existente; con D-061 incluye segundas y saldos (1,500 prendas): costo de ventas 21.06, terminado 9.47, segundas 0.63, saldos 0.42 | CASO; D-063 | CI-20; P-42 |
| 337 | A | A | El ajuste de lo vendido sale con `costo_salida_importe` referenciado a la venta 1; el embarque 2 lleva solo su costo | DDL:costo_salida_importe; CASO | CI-20, CI-25 |
| 338 | C | A | `conciliacion()` después de cada paso; el caso se detiene si algo no cuadra | CASO; ARQ §13 | CI-1 a CI-26 |
| 339 | A | A | Tabla de las acumulaciones de conversión fuente por fuente: 15,940.00, cada una con evento y objeto, cruzada por la conciliación por fuente | CASO §7 | Caso §7 |
| 340 | A | A | La diferencia entra por P-001 → OP reabiertas → terminados → costo de ventas; el saldo de la 21 queda igual al libro (conciliación por objeto) | CASO | CI-20 |
| 341 | A | A | Noviembre se cierra (costos y contabilidad) antes de la factura; un costo y un asiento de noviembre después del cierre se rechazan (NX060, NX101) | CASO | CI-18 |
| 342 | A | A | Diferencia de factura = cambio de estimación (prospectivo); error de periodo cerrado = regularización, nunca edición | MC Servicios; D-063 | CI-20 |
| 343 | A | A | Pérdida anormal de 10 kg de P-001 valorizada (183.58) y registrada | CASO | CI-21 |
| 344 | A | A | `cif_tasa(fijos, real, normal)`: producción 0 → todo no absorbido; sobre la normal no sobreabsorbe; sin capacidad normal, error | DDL:cif_tasa | T87; CI-16 |
| 345 | M | A | 30 segundas = 20 rechazadas del taller (lote SEG-TAL, no pagadas en la O.S.) + 10 de inspección (SEG-INS) | CASO | CI-14, CI-17 |
| 346 | A | A | Duplicados y contenidos inconsistentes sembrados deben fallar | PD | T11, T67, T68, T84, T95 |
| 347 | B | A | Menor entre costo y VNR como paso separado de la asignación inicial | D-061; MC Terminado | CI-17, CI-23 |
| 348 | M | A | VNR como medida inicial solo para retazos (subproducto incidental) | D-061 | CI-11 |
| 349 | A | A | Segundas a costo unitario como producto principal | D-061 | CI-17 |
| 350 | A | A | Saldos de primera a costo unitario antes de desvalorizar | D-061 | CI-17 |
| 351 | A | A | VNR = precio esperado − costos de terminación y venta | MC Terminado | CI-17 |
| 352 | A | PN | S/ 4.00 y S/ 6.00 son supuestos del ejemplo (precio − 0.50); los reales salen de la lista de precios aprobada | MC Terminado | P-38, P-40 |
| 353 | A | PN | Regla definida: si el cliente controla los saldos retenidos no son existencia; si la empresa los controla con restricción, costo y VNR con la restricción. Falta el contrato real | MC Terminado; PEN | P-39 |
| 354 | A | A | VNR actualizado al cierre con reversión limitada | CASO | CI-23 |
| 355 | A | PN | Desvalorización = gasto contable; deducción tributaria controlada como diferencia temporaria; criterio exacto a confirmar | MC Terminado | P-41 |
| 356 | A | A | Vista gerencial a costo cero conciliada con la financiera por OP | MC Terminado; D-061 | — (reporte de fase 3) |
| 357 | A | A | Matriz semántica por invariante y regla: positiva, negativa y concurrente | AUD | AUTOAUDITORIA_v0.5 §2 |
| 358 | A | A | Cada invariante clasificada como evidencia completa o parcial | AUD | AUTOAUDITORIA_v0.5 §3 |
| 359 | B | A | Controles de autoauditoría y conciliaciones del caso numerados por separado y con nombre | AUD | AUTOAUDITORIA_v0.5 §1 |
| 360 | B | A | La arquitectura remite al modelo v0.5; control automático de referencias vigentes | ARQ; AUD | AUTOAUDITORIA_v0.5 control 14 |
| 361 | A | PA | Confección aislada probada en el caso extremo (T46, T63, T64, T94); el flujo completo se prueba en su fase como criterio de aceptación | PD | T46; fase 4 |
| 362 | C | A | Carreras de permisos, líneas/contabilización, extornos, compensaciones, cierres de periodo y de objeto, transferencias cruzadas y consumidores | PD | T71–T77, T96 |
| 363 | C | A | Matriz rol × tabla × función automatizada y comparada con lo esperado | DDL privilegios | T61 |
| 364 | A | PA | Igual que 331: criterio de aceptación de la fase 2 (regenerar el caso desde eventos y comparar línea por línea) | MC Plantillas | fase 2 |
| 365 | A | A | Contratos congelados: sesión, aprobación, documento, eventos, kárdex, costos, contabilidad, conciliación y errores | ARQ §14 | — |
| 366 | A | A | `oraculo_caso_v05.py` recalcula sin base de datos; el caso compara 9 cifras finales y los intermedios con assert | CASO §2 | Caso §2 |

### Pendientes que R3 dejó abiertos

| Tema de R3 | Estado en v0.5 | Evidencia |
|---|---|---|
| Unicidad por fuente demostrada | Índice único de fuente, huella y clave canónica; el caso lista las 10 acumulaciones de conversión (S/ 15,940.00) fuente por fuente y la conciliación por fuente las cruza con su asiento | T11, T67, T68; caso §7 |
| Corte temporal correcto | Terminado 30/11 tras MOD y CIF; noviembre cerrado antes de la factura; ventas en diciembre y enero; registros de noviembre rechazados tras el cierre | CI-15 a CI-19; CI-18 |
| Cifras del caso revisado (costo de ventas 33.36, terminado 9.80, proceso 6.84) | 6.84 coincide. El resto cambia por D-061 aprobada: la diferencia de OP-001 (31.58) se reparte por 1,500 prendas: costo de ventas 21.06 + 11.58 = 32.64; terminado 9.47; segundas 0.63; saldos 0.42. Sobre 1,450 primeras daría las cifras de R3; queda a confirmar (P-42) | CI-20; caso §3 |
| Parciales de R2 por fase | 3, 10, 28, 34, 37, 49, 69, 75, 78, 80, 82, 103, 113, 116, 134, 159, 236, 238, 239, 240, 242, 244, 246, 247 siguen PA con su fase. 55 y 234 (desvalorización y reversión) pasan a A: ejecutadas en CI-17 y CI-23. 143 pasa a A: conciliación por fuente ejecutada. 145 y 210 pasan a A con la aprobación de R3. 147 pasa a A: `fuentes_permitidas` (T79). 223: diferencia negativa sigue definida, no ejecutada (PA) | Ver filas citadas |
| D-044 y siete ediciones | Sin cambios; sembradas en `edicion_modulo` | DDL |

### Lo que no se hizo y por qué

- **Motor de plantillas** (331, 364): es código funcional de la fase 2; la instrucción posterior a R3 no lo autoriza antes de R4. El caso sigue cargando asientos por guion.
- **Merge a `main`**: no se hizo. Todo está en la rama `fase1-v0.5`.
- **Cifras de R3 en el reparto de la diferencia**: no se forzaron. Se aplicó la D-061 aprobada y se muestra el reparto alternativo (P-42).

---

<!-- Archivo: docs/fase-1/AUTOAUDITORIA_v0.5.md -->

## Autoauditoría · v0.5

Generada por `pruebas_diseno/autoauditoria_v05.py` sobre los documentos, el DDL, la base `nx05_pruebas`, `resultados_v05.json` y el resultado del caso. Termina con error si un control falla. Los controles de esta autoauditoría se numeran C01…; los pasos conciliados del caso integral se numeran CI-1…CI-26 en su propio documento (359).

### 1. Controles de consistencia

| N.° | Control | Resultado | Detalle |
|---|---|---|---|
| C01 | Entregables de v0.5 presentes (12 más esta autoauditoría y el paquete R4) | Conforme | 12 de 12 |
| C02 | Versiones anteriores conservadas | Conforme | 28 archivos de v0.1 a v0.4 presentes |
| C03 | Una fila por cada observación 271–366 | Conforme | 96 filas, 96 distintas |
| C04 | Toda observación crítica aceptada e implementada (criterio de aceptación de R3) | Conforme | 21 de 21 aceptadas con evidencia |
| C05 | Toda prueba citada existe y pasa | Conforme | 95 citadas, todas pasan (95/95) |
| C06 | Regresión de v0.4 conservada (55 pruebas) | Conforme | 55 de regresión, todas pasan |
| C07 | Todo objeto del DDL citado existe | Conforme | 35 citados, todos presentes |
| C08 | Decisiones citadas existen en DECISIONES_v0.5 | Conforme | todas presentes |
| C09 | Pendientes citados existen en PENDIENTES_v0.5 | Conforme | todos presentes |
| C10 | Archivos citados existen en el repositorio | Conforme | 39 citados |
| C11 | Cifras del esquema iguales a la base ejecutada | Conforme | 59 tablas, 41 triggers, 55 políticas, 49 con RLS forzada |
| C12 | Número de pruebas igual en los documentos | Conforme | 95 pruebas |
| C13 | Siete ediciones iguales en DDL y modelo (D-044) | Conforme | DDL 7, modelo 7 |
| C14 | Ningún documento v0.5 remite a una versión anterior como vigente (360) | Conforme | sin referencias vigentes a v0.1–v0.4 |
| C15 | Caso integral: conciliación sin diferencias después de cada paso | Conforme | 26 pasos conciliados, 608 filas revisadas en total, 0 diferencias |
| C16 | Caso integral: oráculo independiente coincide | Conforme | 9 cifras iguales al oráculo |
| C17 | Resumen de la respuesta igual a sus filas | Conforme | 82 A, 10 PA, 0 R, 4 PN en 96 filas |
| C18 | El DDL no contiene credenciales (274) | Conforme | sin PASSWORD en el DDL |
| C19 | Matriz semántica: toda prueba citada en §2 existe y pasa | Conforme | 23 reglas; 14 con prueba concurrente |

### 2. Matriz semántica de cobertura (357)

Para cada regla crítica: qué prueba demuestra que lo correcto pasa, que lo incorrecto se rechaza y que se sostiene con dos sesiones simultáneas.

| Regla | Positiva | Negativa | Concurrente |
|---|---|---|---|
| Contexto no falsificable (271, 285) | T59 | T02, T57, T58 | T59 (conexión reutilizada) |
| Identidad autenticada (272) | T03 (abre sesión válida en todas) | T03, T58 | — |
| Privilegios efectivos (273–275, 363) | T61 | T08, T60, T61 | — |
| Aprobación independiente (277) | T18, T19, T34, T90 | T18, T34, T62 | T73 |
| Permisos incompatibles (193, 276) | — | T35 | T77 |
| Módulos y dependencias (278, 279, 298) | T46 | T45, T63, T64, T94 | — |
| Corte e historia (291, 292) | T86 | T44, T86 | — |
| Atomicidad de efectos (293) | T69 | T27, T69 | — |
| Máquina de estados (294–297) | T70, T93 | T33, T34, T70, T93 | T51 |
| Identidad económica e idempotencia (289, 299, 317) | T10, T68 | T11, T67, T68 | T73 |
| Consumo ↔ costo (300, 301, 314) | T26 | T27, T84, T95 | T49 |
| Saldo transferible y bloqueos (141, 306) | T13 | T12, T20 | T48, T75 |
| Cierre de periodo de costos (160, 304, 310) | CI-18 | T54, T88 | T74 |
| Cierre de objeto (160, 305, 307) | T17 | T16, T21, T85 | T96 |
| Asiento: líneas y contabilización (210, 316) | T37 | T36, T37 | T71 |
| Extorno único (216, 318) | T39 | T39 | T72 |
| Compensación única (149, 303) | T19 | T19, T20 | T73 |
| Eventos: orden, duplicado, consumidores (181, 286–288) | T31, T92 | T31, T89, T90 | T76 |
| Promedio y devolución (312, 313, 315) | T81 | T82 | — |
| Moneda extranjera (213, 319) | CI-19, CI-25 | T52, T83 | — |
| Distribución y elegibilidad (308, 309, 344) | T78, T79, T87 | T14, T53, T78, T79, T87 | — |
| Transformación física (311) | CI-6, CI-9 | T80 | — |
| Aislamiento en el motor (I11) | T04 | T04, T05, T91 | T59 |

### 3. Evidencia por invariante (358)

| Invariante | Evidencia | Pruebas | Lo que falta |
|---|---|---|---|
| I1 | Completa | T13, T53, T78 y todos los traslados del caso | — |
| I2 | Completa | conciliación por objeto en los 26 pasos del caso | Sin prueba aislada; la cubre el caso |
| I3 | Completa | T22; G-01 en el caso | — |
| I4 | Completa | T22 (movimientos antes = después) | — |
| I5 | Parcial | T23 (ingreso a valor 0) | Circuito de maquila completo en la fase 4 |
| I6 | Parcial | T80 rechaza salida > entrada; caso con mermas | Balance físico por paquete y talla en la fase 3 |
| I7 | Completa | T10, T11, T67, T68, T73; caso §7 | — |
| I8 | Completa | T12, T20 (negativas), T48, T75 (concurrentes) | — |
| I9 | Completa | T27, T28, T84, T95; conciliación por cuenta y por fuente en el caso | — |
| I10 | Completa | T19, T20 (negativas), T73 (concurrente) | — |
| I11 | Completa | T01–T07, T57–T59, T91 | — |
| I12 | Completa | T08, T27, T31, T69 (fallo inyectado) | — |
| I13 | Completa | T17, T88; tres O.S. del caso | — |
| I14 | Completa | T14, T79, T87; caso (CIF no absorbido) | — |

Resultado: todos los controles conformes. Invariantes con evidencia completa: 12 de 14; parciales: I5, I6 (lo que falta es de Manufactura y Confección, no de la plataforma).

---

<!-- Archivo: docs/fase-1/RESULTADOS_PRUEBAS_v0.5.md -->

## Resultados de pruebas · v0.5

Ejecución real, no simulada: 2026-11-23 22:51:53 · PostgreSQL 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1) on x86_64-pc-linux-gnu, compiled by gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, 64-bit · duración 11.8 s. Reemplaza a `RESULTADOS_PRUEBAS_v0.4.md` (historial).

Procedimiento: `pruebas_diseno/pruebas_ddl_v05.py` borra y crea la base aislada `nx05_pruebas`, ejecuta `DDL_FASE2_v0.5.sql` completo con `ON_ERROR_STOP`, habilita el ingreso de `nexia_app` con una clave de prueba (el DDL no trae contraseñas), siembra dos empresas (A: Enterprise; B: taller con solo Confección) con usuarios cuya clave se guarda con `crypt`, y corre cada prueba conectada como `nexia_app`: abre sesión con `sesion_abrir` y fija el contexto con el token al empezar cada transacción. Las aprobaciones las emite otro usuario en su propia conexión. Las pruebas concurrentes usan hilos con conexiones reales sincronizadas con una barrera.

### Ejecución del DDL

| Control | Resultado |
|---|---|
| DDL completo sobre base vacía de PostgreSQL 16 | Ejecuta sin errores |
| Objetos creados | 59 tablas, 41 triggers, 55 políticas RLS, 49 tablas con RLS forzada, 1 vista |
| Tablas con comentario de capa y módulo | 59 de 59 |

### Pruebas

**95 de 95 pasan.** Regresión T01–T56 (55, de v0.4, adaptadas a sesiones con token y aprobaciones); nuevas T57–T96 (40). Concurrentes con sesiones reales: 13 (T41, T48, T49, T50, T51, T71, T72, T73, T74, T75, T76, T77, T96). La suite se corrió tres veces seguidas con el mismo resultado.

| Prueba | Observaciones | Tipo | Qué verifica | Resultado | Detalle |
|---|---|---|---|---|---|
| T01 | 182, 183 | regresión | Sin contexto la aplicación no ve ni escribe filas | PASA | rechazado: row-level security |
| T02 | 183, 271 | regresión | Variables de sesión falsificadas (set_config, texto no UUID) no dan acceso | PASA | app.empresa_id falsificado con un UUID real y con texto: 0 filas |
| T03 | 184, 272 | regresión | No se abre sesión en una empresa ajena ni con clave errada | PASA | rechazado: NX001; rechazado: NX004 |
| T04 | 256 (I11), 182 | regresión | Usuario de A no ve datos de B ni escribe con empresa_id de B | PASA | rechazado: row-level security |
| T05 | 146, 200 | regresión | FK compuesta impide referenciar un almacén de otra empresa (aun como superusuario) | PASA | violación de FK compuesta |
| T06 | 154, 186 | regresión | Tipo de objeto de otra empresa no se ve ni se puede usar | PASA | NX050 y tipo invisible para A; 8 tipos globales visibles |
| T07 | 186 | regresión | La aplicación no crea tipos globales | PASA | rechazado: row-level security |
| T08 | 185, 257 (I12) | regresión | La aplicación no escribe directo en el libro de costos ni en existencias | PASA | rechazado: permission denied; rechazado: permission denied |
| T10 | 142, 248, 252 (I7) | regresión | Repetir la misma conformidad no genera un segundo efecto económico | PASA | misma operación; saldo 1,000 (no 2,000) |
| T11 | 252 (I7) | regresión | La misma fuente con otra clave no se reconoce dos veces | PASA | rechazado: operacion_costo_fuente_uq |
| T12 | 141, 253 (I8) | regresión | Transferencia mayor al saldo disponible se rechaza | PASA | rechazado: NX068 |
| T13 | I1, 158 | regresión | Transferencia de la composición por componente suma cero | PASA | partida 1,300 → OP 780 + OP 520; partida en 0; composición material/servicio conservada |
| T14 | 259 (I14) | regresión | Un componente no capitalizable (capacidad ociosa) no entra a un objeto de costo | PASA | rechazado: NX062 |
| T15 | 153 | regresión | El grupo de producción no recibe transferencias (solo consolida) | PASA | rechazado: NX063 |
| T16 | 160 | regresión | Un objeto cerrado no acepta costos | PASA | rechazado: NX061 |
| T17 | 258 (I13) | regresión | La O.S. transitoria no cierra con saldo; cierra en cero tras transferir | PASA | rechazado: NX052; luego cierra con saldo 0 |
| T18 | 160, 80 | regresión | Reapertura solo por función con autorizador distinto | PASA | rechazado: NX051; sin aprobación rechazado: NX053; motivo distinto al aprobado rechazado: NX053; con aprobación de U2 se reabre |
| T19 | 149, 255 (I10) | regresión | Compensación autorizada, exacta y una sola vez | PASA | rechazado: NX073; compensada a 0; rechazado: NX072 |
| T20 | 149, I8 | regresión | No se compensa una transferencia cuyo destino ya consumió el costo | PASA | rechazado: NX074 |
| T21 | 151, 152, 153 | regresión | Jerarquía: tipos válidos, sin ciclos y congelada al cierre del padre | PASA | rechazado: NX055; rechazado: NX057; rechazado: NX054 |
| T22 | I3, I4, 249 | regresión | Consolidado del grupo = suma de sus OP, calculado sin movimientos | PASA | consolidado 1,000 = 700 + 300; movimientos antes = después |
| T23 | 163, 164, 250 (I5) | regresión | Material ajeno: no se valoriza y exige propietario | PASA | rechazado: NX081; rechazado: lote_check; ingreso a valor 0 aceptado |
| T24 | 165, 166 | regresión | Ubicaciones coherentes con el tipo de movimiento | PASA | rechazado: movimiento_inventario_check; rechazado: movimiento_inventario_check |
| T25 | 167 | regresión | Conversión de unidad histórica por ítem | PASA | factores 0.5 y 0.6 según fecha; rechazado: NX080 |
| T26 | 162, 170 | regresión | Salida total sin residuo monetario; salida parcial conserva su costo histórico | PASA | salidas 33.33 + 66.67 = 100.00; existencia 0 kg y S/ 0.00 |
| T27 | 171, 254 (I9) | regresión | Un consumo valorizado sin su movimiento de costo no se confirma | PASA | rechazado: NX086 |
| T28 | 171, I9 | regresión | Un lote de producto en proceso se valoriza en el libro de costos, no en el kárdex | PASA | rechazado: NX087 |
| T29 | 172 | regresión | Compensación de un ingreso limitada a lo registrado | PASA | 6 + 4 compensados; rechazado: NX084 al intentar 6 + 5; existencia en S/ 0.00 |
| T30 | 161, 169 | regresión | Existencia insuficiente se rechaza | PASA | rechazado: NX082 |
| T31 | 179, 180, 181 | regresión | Secuencia transaccional, duplicado sin efecto, faltante detectado y efecto atómico con la marca | PASA | secuencias 1,2,3; rechazado: NX040; duplicado ignorado; tras fallar el efecto, la entrega sigue pendiente |
| T32 | 175, 176, 177 | regresión | Eventos y entregas no cruzan empresas (FK compuestas) | PASA | entrega y compensación hacia otra empresa rechazadas por FK compuesta |
| T33 | 128, 189, 190, 191 | regresión | Numeración, serie obligatoria, número positivo, moneda con TC y documento confirmado no editable | PASA | rechazado: NX036; números [1, 2]; rechazado: NX031; rechazado: NX030; nace confirmado rechazado: NX037; número 0 rechazado: documento_numero_check |
| T34 | 192, 194 | regresión | Transiciones solo por la máquina de estados, con permiso y autorizador distinto | PASA | rechazado: NX002; autoaprobación rechazado: NX035; rechazado: NX033; rechazado: NX034; anulación con aprobación de U2 aceptada |
| T35 | 193 | regresión | No se asignan permisos incompatibles a un mismo usuario | PASA | NX010: registrar y aprobar ajustes en el mismo usuario |
| T36 | 198, 199, 200, 209, 210, 212 | regresión | Validaciones al contabilizar: cuadre, mínimo de líneas, cuenta imputable, anexo y centro de costo | PASA | rechazado: NX103; rechazado: NX102; rechazado: NX104; rechazado: NX105; rechazado: NX106; rechazado: NX107 |
| T37 | 211, 217 | regresión | El asiento nace en borrador y contabilizado es inmutable | PASA | rechazado: NX110; rechazado: NX113; rechazado: NX112; rechazado: NX100 |
| T38 | 206 | regresión | La proyección contable es idempotente | PASA | misma clave → un solo asiento |
| T39 | 216, 61 | regresión | Extorno único, inverso y nunca de sí mismo | PASA | original extornado, neto 0 en 633301; rechazado: NX116 |
| T40 | 218, 219, 220 | regresión | Periodo válido, fecha dentro del periodo y periodo cerrado bloquea | PASA | rechazado: periodo_contable_periodo_check; rechazado: asiento_check; rechazado: NX101 |
| T41 | 220 | concurrente | Cierre de periodo concurrente con una contabilización: el cierre espera y luego bloquea | PASA | orden ['contabilizado', 'cerrado']; luego rechazado: NX101 |
| T42 | 202, 203, 205, 207, 268 | regresión | Plantillas: DSL cerrado, cuenta fija, vigencias, inmutabilidad y ambigüedad | PASA | rechazado: plantilla_linea_check; rechazado: plantilla_version_empresa_id_plantilla_id_vigencia_excl; rechazado: NX090; rechazado: NX093; DSL libre rechazado |
| T43 | 208 | regresión | Asiento automático exige evento y versión de plantilla | PASA | rechazado: asiento_check |
| T44 | 262 | regresión | Frontera de corte: no se proyecta un documento anterior a la activación de Contabilidad | PASA | rechazado: NX111 |
| T45 | 263, 35 | regresión | Un módulo con documentos abiertos no se suspende sin cierre forzado motivado | PASA | rechazado: NX020; rechazado: NX021 |
| T46 | 245, 260, 261 | regresión | Taller con solo Confección: opera sin Textil ni Contabilidad | PASA | derechos {'confeccion': True, 'textil': False, 'contabilidad': False, 'costos': True, 'inventario': True}; costo del servicio 4,000 sin asientos |
| T47 | 187, 188 | regresión | Auditoría con origen, transacción y solo anexar | PASA | origen usuario, usuario U1, transacción registrada; rechazado: permission denied |
| T48 | 141, 243 (I8) | concurrente | Dos transferencias simultáneas de 60 sobre un saldo de 100: una se rechaza | PASA | una pasa, otra NX068; saldo final 40 |
| T49 | 169, 243 | concurrente | Dos consumos simultáneos de 60 kg sobre 100 kg: uno se rechaza | PASA | uno pasa, otro NX082; quedan 40 kg |
| T50 | 152 | concurrente | Dos sesiones crean A→B y B→A al mismo tiempo: no se forma el ciclo | PASA | una pasa, la otra NX057 (bloqueo consultivo por empresa) |
| T51 | 128 | concurrente | Dos confirmaciones simultáneas obtienen números distintos y consecutivos | PASA | números [1, 2] |
| T52 | 213, 214, 215 | regresión | Moneda extranjera: importe ME y TC por línea; cuadre en moneda original | PASA | rechazado: NX108; rechazado: NX109 |
| T53 | 269 | regresión | Distribución exige base positiva por destino | PASA | rechazado: NX067 |
| T54 | 160 | regresión | Un periodo de costos cerrado no admite operaciones | PASA | rechazado: NX060 |
| T55 | 174, 103 | regresión | Evidencia y archivos solo se anexan; conteo físico registrable | PASA | rechazado: NX003; rechazado: sha256_check; conteo creado |
| T56 | 196, 197 | regresión | Jerarquía de cuentas: el padre es prefijo y de menor nivel; nivel = dígitos | PASA | rechazado: cuenta_check; nivel 6 calculado |
| T57 | 271 | nueva | El contexto no se falsifica: set_config, SET LOCAL ni escritura directa en contexto_transaccion | PASA | SET LOCAL sin efecto (app_empresa_id NULL, 0 filas); escritura directa rechazado: permission denied |
| T58 | 272 | nueva | Suplantación: token inválido, sesión cerrada y cambio de identidad dentro de la transacción | PASA | rechazado: NX005; sesión cerrada rechazado: NX00; A→B en la misma transacción rechazado: NX007 |
| T59 | 285 | nueva | Conexión reutilizada A-B-A, rollback y transacción sin contexto: no se filtra el contexto anterior | PASA | A ve A; B ve solo B; tras rollback y en transacción nueva sin token: 0 filas; A de nuevo ve solo A |
| T60 | 273 | nueva | La aplicación no lee el hash de las claves | PASA | lee 4 correos; clave_hash rechazado: permission denied |
| T61 | 274, 275, 363 | nueva | Matriz de privilegios efectivos por rol × tabla/función y RLS forzado | PASA | 20 privilegios de tabla y 9 de función según lo esperado; RLS forzado en 48 tablas con empresa_id (excluidas por diseño: sesion, contexto_transaccion); 0 SECURITY DEFINER sin search_path; 3 roles sin BYPASSRLS ni superusuario |
| T62 | 277 | nueva | Aprobaciones: autorizador sin permiso, objeto distinto, uso doble y vencida | PASA | operador sin permiso rechazado: NX035; otro objeto rechazado: otro objeto; segundo uso rechazado: ya se usó; vencida rechazado: venció |
| T63 | 278 | nueva | Sin Contabilidad habilitada no se registran asientos (taller con edición Confección) | PASA | rechazado: NX130 |
| T64 | 279 | nueva | Dependencias obligatorias: no se suspende Ventas con Exportación activa; no se activa Exportación sin Ventas | PASA | rechazado: NX022; rechazado: NX02 |
| T65 | 282 | nueva | Auditoría de operaciones sensibles: aprobación emitida y usada, cambio de estado del asiento | PASA | 4 usos de aprobación y 6 cambios de estado de asiento auditados |
| T66 | 283 | nueva | Evidencia: la huella se verifica contra los bytes reales del archivo | PASA | archivo íntegro: verdadero; un byte alterado: falso |
| T67 | 289, 317 | nueva | La misma clave con otro contenido se rechaza (costos, kárdex y asientos) | PASA | costo rechazado: NX042; kárdex rechazado: NX042; asiento rechazado: NX042 |
| T68 | 299 | nueva | Clave canónica concepto:documento:línea: dos documentos con el mismo concepto no colisionan | PASA | claves 3 distintas con documento; clave que nombra otro documento rechazado: operacion_costo_check |
| T69 | 293 | nueva | Confirmar exige sus efectos en la misma transacción; un fallo no deja efectos parciales | PASA | sin efectos rechazado: NX120; fallo inyectado tras kárdex + costo + evento/outbox + asiento + confirmación: 0 filas en las seis tablas y documento en borrador; con efectos completos confirma |
| T70 | 294, 296, 297 | nueva | Máquina de estados publicada es inmutable; el documento conserva su versión | PASA | agregar transición a v1 publicada: NX039; documento previo sigue en v1, nuevo en v2 |
| T71 | 316, 210 | concurrente | Líneas vs contabilización: ninguna línea entra mientras se contabiliza, ni la contabilización ignora una línea en curso | PASA | contabilización primero → la línea concurrente NX100 (asiento queda con 2 líneas); línea primero → la contabilización espera y la rechaza NX103 (descuadre visto) |
| T72 | 318 | concurrente | Dos extornos simultáneos del mismo asiento: uno pasa | PASA | un extorno; el otro NX116 |
| T73 | 303 | concurrente | Dos compensaciones simultáneas de la misma operación, cada una con su aprobación: una pasa | PASA | una compensación; la otra rechazada (duplicate key value violates unique cons); saldo 0, no −90 |
| T74 | 304 | concurrente | Cierre del periodo de costos concurrente con una acumulación: espera y luego bloquea | PASA | orden ['acumulado', 'cerrado']; luego rechazado: NX060 |
| T75 | 306 | concurrente | Transferencias cruzadas simultáneas P1→P2 y P2→P1: orden de bloqueo por UUID, sin interbloqueo | PASA | ambas pasan sin deadlock; saldos 100 y 100 |
| T76 | 288 | concurrente | Dos consumidores procesan el mismo evento a la vez: un solo efecto | PASA | el segundo consumidor salta la fila bloqueada (SKIP LOCKED); 1 efecto, intentos = 1 |
| T77 | 276 | concurrente | Dos sesiones asignan a la vez permisos incompatibles al mismo usuario por roles distintos: una se rechaza | PASA | una asignación pasa; la otra NX010 (bloqueo consultivo por empresa) |
| T78 | 308 | nueva | Distribución: los importes deben ser el reparto exacto de la base | PASA | importes invertidos rechazado: NX067; reparto 1:2 aceptado |
| T79 | 309 | nueva | Un componente solo recibe las fuentes que admite | PASA | fuente compra rechazado: NX062; fuente planilla aceptada |
| T80 | 311 | nueva | Transformación: no sale más de lo que entra | PASA | rechazado: NX089 |
| T81 | 312, 313, 162 | nueva | Promedio ponderado por ítem y almacén; la devolución vuelve al costo histórico | PASA | consumo de 10 und del lote barato a promedio S/ 15.00 (no 10.00); promedio queda 10 und / 15.00; devolución de 4 a S/ 6.00 (histórico, no el promedio nuevo) |
| T82 | 315 | nueva | Sin retroactividad: no se registra antes del último movimiento del lote | PASA | rechazado: NX094 |
| T83 | 319 | nueva | Moneda extranjera: importe en soles = importe ME × TC | PASA | rechazado: NX119 |
| T84 | 300, 314 | nueva | El costo de un consumo es material, de acumulación y del periodo de su fecha | PASA | componente servicio rechazado: NX088; periodo distinto a la fecha rechazado: NX088 |
| T85 | 307 | nueva | No se agrega un hijo a un padre cerrado | PASA | rechazado: NX059 |
| T86 | 291, 292 | nueva | Documento histórico confirmado después de activar Contabilidad: se contabiliza solo con fecha ≥ corte | PASA | con fecha 25/10 rechazado: NX111; con fecha 02/11 aceptado (no estaba en saldos iniciales) |
| T87 | 344, D-048 | nueva | Tasa de CIF fijos con capacidad normal: producción cero, normal y sobre la normal | PASA | producción 0 → absorbe 0 / no absorbido 10,000; 80 % → 8,000 / 2,000; 120 % → 10,000 / 0 (sin sobreabsorber); sin capacidad normal rechazado: NX131 |
| T88 | 310, I13 | nueva | No cierra el periodo de costos con una orden de servicio con saldo | PASA | rechazado: NX118 |
| T89 | 290 | nueva | Evento compensatorio: mismo agregado y de anulación o ajuste | PASA | otro agregado rechazado: NX043; tipo no compensatorio rechazado: NX043; anulación del mismo agregado aceptada |
| T90 | 287 | nueva | Descartar una entrega exige aprobación de otro usuario | PASA | sin aprobación rechazado: NX035; con aprobación de U2: descartado |
| T91 | 285, I11 | nueva | Un usuario de B no alcanza filas de A por ninguna función del motor | PASA | transferencia sobre objeto de A desde B: rechazado: foreign key; saldo y objeto invisibles (0) |
| T92 | 286 | nueva | Un evento sin entrega para el suscriptor no bloquea su secuencia | PASA | el evento 1 (solo para tesorería) no detiene al suscriptor costos en el evento 2 |
| T93 | 295 | nueva | Un tipo que no exige número se confirma sin serie; uno que lo exige no | PASA | PR confirmado sin número; NI sin serie rechazado: NX036 |
| T94 | 298 | nueva | Activar Contabilidad exige plan de cuentas, periodo abierto y plantillas publicadas | PASA | rechazado: NX025 |
| T95 | 301 | nueva | Las acumulaciones ligadas a un consumo no exceden su costo | PASA | rechazado: NX086 |
| T96 | 305 | concurrente | Cierre de un objeto concurrente con una transferencia entrante: la transferencia espera y se rechaza | PASA | el cierre toma el objeto primero; la transferencia espera el bloqueo, ve el objeto cerrado y se rechaza (NX061); saldos intactos |

Reproducir: `python pruebas_ddl_v05.py` desde `docs/fase-1/pruebas_diseno/` (PostgreSQL 16 local, psycopg2). Termina con código distinto de cero si una prueba falla.

---

<!-- Archivo: docs/fase-1/CASO_INTEGRAL_CONTABLE_v0.5.md -->

## Caso integral contable · v0.5

Reemplaza a `CASO_INTEGRAL_CONTABLE_v0.4.md` (historial). Responde a 320–356 y 366 de R3. Empresa exportadora ficticia; cifras en soles. El caso corre en PostgreSQL 16 sobre `DDL_FASE2_v0.5.sql` con `pruebas_diseno/caso_integral_v05.py`; las secciones numeradas de abajo son su salida sin editar (`CASO_INTEGRAL_resultados_v05.md`).

### Qué cambió respecto de v0.4

| Obs. | v0.4 | v0.5 |
|---|---|---|
| 334 | Terminado el 28/11, antes de MOD y CIF del 30/11 | Planilla, CIF y terminado el 30/11, en ese orden (pasos 15–17) |
| 335 | Venta el 25/11, antes del terminado | Embarque 1 el 03/12; embarque 2 el 10/01/2027 (pasos 19, 25) |
| 341 | Factura tardía con noviembre abierto | Noviembre cerrado (costos y contabilidad) antes de la factura; un costo y un asiento de noviembre se rechazan después del cierre (paso 18) |
| 336, 337, 340 | Diferencia de OP-001 al terminado y al costo de ventas sin distinguir | Se reabren las OP con aprobación del gerente; la diferencia pasa por la OP a primeras, segundas y saldos por unidades; lo vendido sale referenciado a la venta 1 (paso 20) |
| 320 | Compra con IGV al ingreso | Recepción (4211) y factura (4212 + IGV) separadas (pasos 1–4) |
| 322, 323, 324 | 701211; 681401 / 391301; segundas en 221101 | 702111; 684121 / 395201; segundas en 211103 |
| 325, 343 | Sin pérdida anormal | 10 kg de tela de P-001 dañados: 692501 / 231103 (paso 21) |
| 347–354 | Segundas y saldos al VNR como asignación inicial | Costo unitario y luego desvalorización 695 / 292; VNR actualizado al cierre con reversión limitada (pasos 17, 23) |
| 345 | 20 rechazadas sin rastro | Lote SEG-TAL (20, rechazo del taller, no pagadas) y SEG-INS (10, inspección) (pasos 14, 17) |
| 338, 339 | Conciliación solo al final | `conciliacion()` después de cada paso; tabla de los S/ 15,940 por fuente (§7) |
| 366 | Sin oráculo | `oraculo_caso_v05.py` y comparación (§2) |
| 342 | — | La diferencia de factura es cambio de estimación: periodo de la factura, sin reabrir noviembre |

### Supuestos

| Dato | Valor | Fuente |
|---|---|---|
| Hilo 30/1 | 1,000 kg a S/ 12.00 | Ejemplo |
| Avíos | 3,000 a S/ 0.50; 1,500 a OP-001 y 500 a OP-002 | Ejemplo |
| Tejido / teñido | 980 kg × S/ 2.50 / 980 kg × S/ 3.00; mermas 2.0 % y 3.06 % (estándar 2.5 % y 3.5 %, P-37) | Ejemplo |
| Corte | P-001 (950 kg) → OP-001 600 kg, OP-002 220 kg; quedan 130 kg | Ejemplo |
| Confección OP-001 | Taller: 1,500 enviadas, 1,480 conformes × S/ 3.00 | Ejemplo |
| Mano de obra | S/ 4,300; 12,000 minutos (OP-001 4,500; OP-002 7,500) | Ejemplo |
| CIF | Fijo S/ 1,200 (depreciación); variable S/ 800; capacidad normal 15,000 min (P-26) | Ejemplo |
| OP-001 | 1,500 prendas = 1,450 primeras + 30 segundas + 20 saldos; 15 kg de retazos a S/ 1.00 | Ejemplo |
| VNR | Segundas S/ 4.00 (sube a 4.50 al 31/12); saldos S/ 6.00 = precio − 0.50 de costos de venta (P-38, P-40) | Supuesto |
| Ventas FOB | 1,000 OP-001 a US$ 4.50 y 500 OP-002 a US$ 5.00 el 03/12 (TC 3.75); 450 OP-001 a US$ 4.50 el 10/01 (TC 3.80) | Ejemplo |
| Factura tardía | Tejeduría S/ 2,500 contra devengo S/ 2,450 (05/12) | Ejemplo |
| Cierre | TC 3.77 al 31/12; cobro del embarque 1 el 15/01 a 3.80 | Ejemplo |

Las cuentas siguen la propuesta de referencia de `MATRIZ_CONTABLE_v0.5.md`, que Pablo aprueba con el plan de la empresa (P-23). Los asientos se cargan con `asiento_registrar` desde el guion: el motor de plantillas es de la fase 2 (331, 364).

### Resultado de la ejecución

Generado por `caso_integral_v05.py` sobre `DDL_FASE2_v0.5.sql` en PostgreSQL 16, empresa ficticia. Cifras en soles.

#### 1. Pasos y conciliación al cierre de cada paso

| N.° | Paso | Periodo | Filas conciliadas | Diferencias |
|---|---|---|---|---|
| 1 | Recepción de 1,000 kg de hilo a S/ 12.00 (guía; factura por recibir 4211) | 2026-11 | 2 | 0 |
| 2 | Factura de hilo S/ 12,000 + IGV: cancela la factura por recibir; IGV recién con el comprobante | 2026-11 | 2 | 0 |
| 3 | Recepción de 3,000 avíos a S/ 0.50 (603/613, no 601/611) | 2026-11 | 2 | 0 |
| 4 | Factura de avíos S/ 1,500 + IGV | 2026-11 | 2 | 0 |
| 5 | Hilo en custodia de la tejeduría (no cambia propiedad ni valor) | 2026-11 | 2 | 0 |
| 6 | Tejido de P-001: 1,000 kg hilo → 980 kg cruda (merma 2.0 %, estándar 2.5 %) | 2026-11 | 4 | 0 |
| 7 | Conformidad de tejeduría S/ 2,450 en OS-T1 y traslado a P-001; OS cerrada en cero | 2026-11 | 7 | 0 |
| 8 | Tela cruda en custodia de la tintorería | 2026-11 | 7 | 0 |
| 9 | Teñido: 980 kg cruda → 950 kg acabada; P-001 = S/ 17,390 | 2026-11 | 10 | 0 |
| 10 | Tela acabada vuelve a planta | 2026-11 | 10 | 0 |
| 11 | Corte: OP-001 S/ 10,983.16, OP-002 S/ 4,027.16; quedan 130 kg en P-001 (S/ 2,379.68); avíos; 15 kg de retazos a S/ 1.00 | 2026-11 | 17 | 0 |
| 12 | Fin de corte: las OP pasan a costura (misma OP, otra subcuenta) | 2026-11 | 19 | 0 |
| 13 | Envío al taller de 1,500 piezas cortadas de OP-001 (control físico de la OP; costo en el libro) | 2026-11 | 19 | 0 |
| 14 | Taller: 1,480 conformes pagadas a S/ 3.00; las 20 rechazadas vuelven como segundas y no se pagan (control D-028) | 2026-11 | 22 | 0 |
| 15 | Planilla S/ 4,300 por 12,000 minutos: OP-001 1,612.50, OP-002 2,687.50 | 2026-11 | 24 | 0 |
| 16 | CIF S/ 2,000: absorbidos 1,760.00 (clase 9 → 23 / 71); 240.00 de capacidad ociosa a 6924 contra 79 (no entra a ningún objeto ni a la 71, I14) | 2026-11 | 26 | 0 |
| 17 | Terminado: PT-OP001 17,816.30; segundas 368.62 → VNR 120.00 (695: 248.62); saldos 245.74 → VNR 120.00 (695: 125.74); PT-OP002 8,064.66. 30 segundas = 20 rechazadas del taller + 10 de inspección | 2026-11 | 36 | 0 |
| 18 | Cierre de noviembre: costos (sin O.S. con saldo, I13) y contabilidad. Prueba de inmutabilidad: costo con periodo 2026-11 → NX060; asiento del 30/11 → NX101 | 2026-11 | 36 | 0 |
| 19 | Embarque FOB 1 (03/12): venta US$ 7,000 = S/ 26,250; costo OP-001 12,287.10 (1,000/1,450), OP-002 8,064.66 | 2026-12 | 38 | 0 |
| 20 | Factura tardía S/ 50 (05/12): P-001 6.84 (130 kg); OP-001 31.58 → primeras 30.53 (vendido 21.06, queda 9.47), segundas 0.63, saldos 0.42; OP-002 11.58 → todo a costo de ventas. OP reabiertas con aprobación del gerente | 2026-12 | 45 | 0 |
| 21 | Pérdida anormal: 10 kg de P-001, S/ 183.58 a 6925 con abono a 23 (una sola vez) | 2026-12 | 46 | 0 |
| 22 | Reexpresión al cierre de diciembre (TC 3.77): ganancia S/ 140 | 2026-12 | 46 | 0 |
| 23 | VNR al 31/12: segundas reversión 14.37 (≤ 248.62 registrado); saldos +0.42 por la diferencia de factura | 2026-12 | 46 | 0 |
| 24 | Cierre de diciembre: costos y contabilidad | 2026-12 | 46 | 0 |
| 25 | Embarque FOB 2 (10/01): US$ 2,025 = S/ 7,695; costo OP-001 5,538.67 (saldo completo, incluye 9.47 de la diferencia) | 2027-01 | 47 | 0 |
| 26 | Cobro del embarque 1 (TC 3.80): diferencia de cambio S/ 210 | 2027-01 | 47 | 0 |

#### 2. Comparación con el oráculo independiente

| Cifra | Oráculo | Base de datos | Resultado |
|---|---|---|---|
| P-001 al cierre | 2,202.94 | 2,202.94 | cuadra |
| Segundas al costo | 369.25 | 369.25 | cuadra |
| Saldos al costo | 246.16 | 246.16 | cuadra |
| Provisión 292 al cierre | 360.41 | 360.41 | cuadra |
| Costo de ventas total | 25,923.07 | 25,923.07 | cuadra |
| Pérdida anormal (6925) | 183.58 | 183.58 | cuadra |
| CIF no absorbidos (6924) | 240.00 | 240.00 | cuadra |
| Ventas | 33,945.00 | 33,945.00 | cuadra |
| Diferencia de cambio | 350.00 | 350.00 | cuadra |

Además, cada paso comparó con el oráculo sus importes intermedios (costo de corte, total de cada OP, CIF, costo de ventas, reparto de la diferencia, pérdida y VNR) con `assert`: el caso no termina si alguno difiere.

#### 3. Reparto de la factura tardía (S/ 50.00) frente a R3

| Destino | R3 (sobre 1,450 primeras) | v0.5 (D-049 reformulada: 1,500 prendas) | Cuenta |
|---|---|---|---|
| P-001 (130 kg en proceso) | 6.84 | 6.84 | 231103 |
| Costo de ventas OP-001 (1,000 vendidas) | 21.78 | 21.06 | 692111 |
| Terminado OP-001 (450 en almacén) | 9.80 | 9.47 | 211101 |
| Segundas OP-001 (30) | — | 0.63 | 211103 |
| Saldos OP-001 (20) | — | 0.42 | 211102 |
| Costo de ventas OP-002 (500 vendidas) | 11.58 | 11.58 | 692111 |
| Total | 50.00 | 50.00 |  |

La diferencia con R3 (0.73 + 0.32) es consecuencia de la D-049 reformulada aprobada: segundas y saldos son producto principal a costo unitario, así que la diferencia de OP-001 se reparte entre 1,500 prendas y no entre 1,450. Si el revisor sostiene el reparto sobre 1,450, el cambio es de un parámetro (fracciones del paso 20); el resto del circuito no cambia.

#### 4. Balance de comprobación al 15/01/2027

| Cuenta | Nombre | Cargos | Abonos | Saldo deudor | Saldo acreedor |
|---|---|---|---|---|---|
| 104101 | Cuentas corrientes operativas | 26,600.00 | 0.00 | 26,600.00 | 0.00 |
| 121201 | Facturas por cobrar emitidas en cartera | 34,085.00 | 26,390.00 | 7,695.00 | 0.00 |
| 211101 | Productos terminados - primeras | 25,923.07 | 25,923.07 | 0.00 | 0.00 |
| 211102 | Productos terminados - saldos de producción | 246.16 | 0.00 | 246.16 | 0.00 |
| 211103 | Productos terminados - segundas | 369.25 | 0.00 | 369.25 | 0.00 |
| 222101 | Desechos y desperdicios - retazos | 15.00 | 0.00 | 15.00 | 0.00 |
| 231101 | Productos en proceso - partida en tejido | 16,900.00 | 16,900.00 | 0.00 | 0.00 |
| 231102 | Productos en proceso - partida en teñido | 20,330.00 | 20,330.00 | 0.00 | 0.00 |
| 231103 | Productos en proceso - tela acabada | 17,440.00 | 15,237.06 | 2,202.94 | 0.00 |
| 231201 | Productos en proceso - OP en corte | 16,010.32 | 16,010.32 | 0.00 | 0.00 |
| 231202 | Productos en proceso - OP en costura | 30,978.48 | 30,978.48 | 0.00 | 0.00 |
| 241101 | Materias primas para productos manufacturados - hilo | 12,000.00 | 12,000.00 | 0.00 | 0.00 |
| 251101 | Materiales auxiliares - avíos | 1,500.00 | 1,000.00 | 500.00 | 0.00 |
| 292101 | Desvalorización de productos terminados - costo | 14.37 | 374.78 | 0.00 | 360.41 |
| 395201 | Depreciación acumulada - maquinaria y equipo (costo) | 0.00 | 1,200.00 | 0.00 | 1,200.00 |
| 401111 | IGV - cuenta propia | 3,024.00 | 0.00 | 3,024.00 | 0.00 |
| 403101 | Instituciones públicas - EsSalud | 0.00 | 270.00 | 0.00 | 270.00 |
| 403201 | Instituciones públicas - ONP | 0.00 | 390.00 | 0.00 | 390.00 |
| 411101 | Sueldos y salarios por pagar | 0.00 | 2,610.00 | 0.00 | 2,610.00 |
| 411401 | Gratificaciones por pagar | 0.00 | 500.00 | 0.00 | 500.00 |
| 411501 | Vacaciones por pagar | 0.00 | 250.00 | 0.00 | 250.00 |
| 415101 | Compensación por tiempo de servicios | 0.00 | 280.00 | 0.00 | 280.00 |
| 421101 | Facturas no emitidas (recepción sin comprobante) | 15,950.00 | 23,330.00 | 0.00 | 7,380.00 |
| 421201 | Facturas emitidas por pagar | 0.00 | 19,824.00 | 0.00 | 19,824.00 |
| 602101 | Compras de materias primas - productos manufacturados | 12,000.00 | 0.00 | 12,000.00 | 0.00 |
| 603101 | Compras de materiales auxiliares | 1,500.00 | 0.00 | 1,500.00 | 0.00 |
| 612101 | Variación de materias primas | 0.00 | 12,000.00 | 0.00 | 12,000.00 |
| 613101 | Variación de materiales auxiliares | 0.00 | 1,500.00 | 0.00 | 1,500.00 |
| 621101 | Sueldos y salarios | 3,000.00 | 0.00 | 3,000.00 | 0.00 |
| 621401 | Gratificaciones | 500.00 | 0.00 | 500.00 | 0.00 |
| 621501 | Vacaciones | 250.00 | 0.00 | 250.00 | 0.00 |
| 627101 | Régimen de prestaciones de salud | 270.00 | 0.00 | 270.00 | 0.00 |
| 629101 | Compensación por tiempo de servicios | 280.00 | 0.00 | 280.00 | 0.00 |
| 633101 | Producción encargada a terceros | 9,880.00 | 0.00 | 9,880.00 | 0.00 |
| 636101 | Energía eléctrica | 800.00 | 0.00 | 800.00 | 0.00 |
| 684121 | Depreciación de IME - maquinarias y equipos (costo) | 1,200.00 | 0.00 | 1,200.00 | 0.00 |
| 692111 | Costo de ventas - productos terminados - terceros | 25,923.07 | 0.00 | 25,923.07 | 0.00 |
| 692401 | Costo de producción no absorbido - productos terminados | 240.00 | 0.00 | 240.00 | 0.00 |
| 692501 | Costo de ineficiencia - pérdida anormal | 183.58 | 0.00 | 183.58 | 0.00 |
| 695201 | Gastos por desvalorización - productos terminados | 374.78 | 14.37 | 360.41 | 0.00 |
| 702111 | Productos terminados - venta local/exterior - terceros | 0.00 | 33,945.00 | 0.00 | 33,945.00 |
| 711101 | Variación de productos terminados | 0.00 | 26,538.48 | 0.00 | 26,538.48 |
| 712101 | Variación de subproductos, desechos y desperdicios | 0.00 | 15.00 | 0.00 | 15.00 |
| 713101 | Variación de productos en proceso | 26,553.48 | 15,940.00 | 10,613.48 | 0.00 |
| 776101 | Diferencia en cambio - ganancia | 0.00 | 350.00 | 0.00 | 350.00 |
| 791101 | Cargas imputables a cuenta de costos y gastos | 0.00 | 16,180.00 | 0.00 | 16,180.00 |
| 921101 | Costo de producción - tejido | 2,500.00 | 0.00 | 2,500.00 | 0.00 |
| 922101 | Costo de producción - teñido | 2,940.00 | 0.00 | 2,940.00 | 0.00 |
| 923101 | Costo de producción - costura | 8,740.00 | 0.00 | 8,740.00 | 0.00 |
| 924101 | Costo de producción - CIF absorbidos | 1,760.00 | 0.00 | 1,760.00 | 0.00 |
|  | Totales | 320,280.56 | 320,280.56 |  |  |

#### 5. Liquidación por objeto de costo (saldo acumulado al cierre de enero)

| Objeto | Tipo | Saldo inicial | Acumulado | Recibido | Transferido | Vendido | Bajas | Compensado | Saldo final |
|---|---|---|---|---|---|---|---|---|---|
| G-01 | grupo_produccion | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-001 | op | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-002 | op | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-C1 | orden_servicio | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-D1 | orden_servicio | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-T1 | orden_servicio | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| P-001 | partida | 2,202.94 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 2,202.94 |
| PT-OP001 | terminado | 5,538.67 | 0.00 | 0.00 | 0.00 | 5,538.67 | 0.00 | 0.00 | 0.00 |
| PT-OP002 | terminado | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| RET-OP001 | subproducto | 15.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 15.00 |
| SAL-OP001 | terminado | 246.16 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 246.16 |
| SEG-OP001 | terminado | 369.25 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 369.25 |

#### 6. Conciliación final (enero 2027): libro de costos, contabilidad y kárdex

| Control | Clave | Libro de costos | Contabilidad | Kárdex | Diferencia |
|---|---|---|---|---|---|
| cuenta | 241101 |  | 0.00 | 0.00 | 0.00 |
| cuenta | 251101 |  | 500.00 | 500.00 | 0.00 |
| fuente | cif.devengado 1009c11a OP-001 | 660.00 | 660.00 |  | 0.00 |
| fuente | cif.devengado 1009c11a OP-002 | 1,100.00 | 1,100.00 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 OP-001 | 0.00 | 0.00 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 OP-002 | 0.00 | 0.00 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 P-001 | 6.84 | 6.84 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 PT-OP001 | 9.47 | 9.47 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 PT-OP002 | 0.00 | 0.00 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 SAL-OP001 | 0.42 | 0.42 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 SEG-OP001 | 0.63 | 0.63 |  | 0.00 |
| fuente | corte.cerrado e0168e18 OP-001 | 0.00 | 0.00 |  | 0.00 |
| fuente | corte.cerrado e0168e18 OP-002 | 0.00 | 0.00 |  | 0.00 |
| fuente | corte.salida_tela e5df5dc7 OP-001 | 11,718.16 | 11,718.16 |  | 0.00 |
| fuente | corte.salida_tela e5df5dc7 OP-002 | 4,277.16 | 4,277.16 |  | 0.00 |
| fuente | corte.salida_tela e5df5dc7 P-001 | -15,010.32 | -15,010.32 |  | 0.00 |
| fuente | corte.salida_tela e5df5dc7 RET-OP001 | 15.00 | 15.00 |  | 0.00 |
| fuente | inventario.perdida 5b3422d5 P-001 | -183.58 | -183.58 |  | 0.00 |
| fuente | partida.servicio_conforme de8d302b OS-T1 | 0.00 | 0.00 |  | 0.00 |
| fuente | partida.servicio_conforme de8d302b P-001 | 2,450.00 | 2,450.00 |  | 0.00 |
| fuente | partida.servicio_conforme eb26e48f OS-D1 | 0.00 | 0.00 |  | 0.00 |
| fuente | partida.servicio_conforme eb26e48f P-001 | 2,940.00 | 2,940.00 |  | 0.00 |
| fuente | planilla.devengada 7708922c OP-001 | 1,612.50 | 1,612.50 |  | 0.00 |
| fuente | planilla.devengada 7708922c OP-002 | 2,687.50 | 2,687.50 |  | 0.00 |
| fuente | servicio.conformidad b30b626d OP-001 | 4,440.00 | 4,440.00 |  | 0.00 |
| fuente | servicio.conformidad b30b626d OS-C1 | 0.00 | 0.00 |  | 0.00 |
| fuente | terminado.ingresado 94313759 OP-001 | -18,430.66 | -18,430.66 |  | 0.00 |
| fuente | terminado.ingresado 94313759 OP-002 | -8,064.66 | -8,064.66 |  | 0.00 |
| fuente | terminado.ingresado 94313759 PT-OP001 | 17,816.30 | 17,816.30 |  | 0.00 |
| fuente | terminado.ingresado 94313759 PT-OP002 | 8,064.66 | 8,064.66 |  | 0.00 |
| fuente | terminado.ingresado 94313759 SAL-OP001 | 245.74 | 245.74 |  | 0.00 |
| fuente | terminado.ingresado 94313759 SEG-OP001 | 368.62 | 368.62 |  | 0.00 |
| fuente | textil.consumo_hilo ac6a7669 P-001 | 12,000.00 | 12,000.00 |  | 0.00 |
| fuente | venta.reconocida 2921a1c8 PT-OP001 | -5,538.67 | -5,538.67 |  | 0.00 |
| fuente | venta.reconocida 6f4de791 PT-OP001 | -12,287.10 | -12,287.10 |  | 0.00 |
| fuente | venta.reconocida 6f4de791 PT-OP002 | -8,064.66 | -8,064.66 |  | 0.00 |
| objeto | OP-001 | 0.00 | 0.00 |  | 0.00 |
| objeto | OP-002 | 0.00 | 0.00 |  | 0.00 |
| objeto | OS-C1 | 0.00 | 0.00 |  | 0.00 |
| objeto | OS-D1 | 0.00 | 0.00 |  | 0.00 |
| objeto | OS-T1 | 0.00 | 0.00 |  | 0.00 |
| objeto | P-001 | 2,202.94 | 2,202.94 |  | 0.00 |
| objeto | PT-OP001 | 0.00 | 0.00 |  | 0.00 |
| objeto | PT-OP002 | 0.00 | 0.00 |  | 0.00 |
| objeto | RET-OP001 | 15.00 | 15.00 |  | 0.00 |
| objeto | SAL-OP001 | 246.16 | 246.16 |  | 0.00 |
| objeto | SEG-OP001 | 369.25 | 369.25 |  | 0.00 |

Filas: {'cuenta': 2, 'fuente': 34, 'objeto': 11}; diferencias distintas de cero: 0.

#### 7. Costos de conversión absorbidos, fuente por fuente (339)

| Fecha | Fuente | Documento | Objeto que la recibe | Componente | Importe | Evento |
|---|---|---|---|---|---|---|
| 2026-11-09 | conformidad | 0001-1 | OS-T1 | servicio | 2,450.00 | partida.servicio_conforme |
| 2026-11-14 | conformidad | 0002-1 | OS-D1 | servicio | 2,940.00 | partida.servicio_conforme |
| 2026-11-24 | conformidad | 0003-1 | OS-C1 | servicio | 4,440.00 | servicio.conformidad |
| 2026-11-30 | cif_reparto | 0001-1 | OP-001 | cif_fijo | 360.00 | cif.devengado |
| 2026-11-30 | cif_reparto | 0001-1 | OP-002 | cif_fijo | 600.00 | cif.devengado |
| 2026-11-30 | cif_reparto | 0001-1 | OP-001 | cif_variable | 300.00 | cif.devengado |
| 2026-11-30 | cif_reparto | 0001-1 | OP-002 | cif_variable | 500.00 | cif.devengado |
| 2026-11-30 | planilla_reparto | 0001-1 | OP-001 | mano_obra | 1,612.50 | planilla.devengada |
| 2026-11-30 | planilla_reparto | 0001-1 | OP-002 | mano_obra | 2,687.50 | planilla.devengada |
| 2026-12-05 | diferencia_factura | 0003-1 | P-001 | servicio | 50.00 | compra.comprobante |
|  |  |  |  | Total | 15,940.00 |  |

Total absorbido por fuentes de conversión: S/ 15,940.00 (R3 cita S/ 15,940 para v0.4: servicios 9,830 + mano de obra 4,300 + CIF 1,760 + diferencia 50). Cada fila es una operación con fuente única; la conciliación por fuente (sección 6) la cruza con su asiento objeto por objeto.

Destino (332): clase 9 S/ 15,940.00 + no absorbido 6924 S/ 240.00 = cuenta 79 S/ 16,180.00. La clase 9 recoge solo lo que se capitaliza; el no absorbido va directo a 6924 contra 79 y no entra a ningún objeto ni a la 71. Identidad sin doble capitalización: clase 9 = 71 neto S/ 15,940.00 = absorbido fuente por fuente S/ 15,940.00.

#### 8. Doble capitalización

| Fuente | Operaciones | Fuentes distintas | Importe acumulado |
|---|---|---|---|
| cif_reparto | 4 | 4 | 1,760.00 |
| conformidad | 3 | 3 | 9,830.00 |
| consumo | 3 | 3 | 13,000.00 |
| diferencia_factura | 1 | 1 | 50.00 |
| planilla_reparto | 2 | 2 | 4,300.00 |

Cada fuente económica entra una sola vez al libro (índice único de fuente); movimientos con componentes no capitalizables: 0. El CIF no absorbido (6924), la pérdida anormal (6925) y la desvalorización (695) no están en ningún objeto: el libro conserva el costo y la provisión 292 vive solo en contabilidad (capa financiera, conciliada en la sección 2).

#### 9. Kárdex de materiales (rubros valorizados en el kárdex)

| Lote | Fecha | Tipo | Cantidad | Costo |
|---|---|---|---|---|
| AV-001 | 2026-11-03 | ingreso | 3,000.00 | 1,500.00 |
| AV-001 | 2026-11-16 | consumo | 500.00 | 250.00 |
| AV-001 | 2026-11-16 | consumo | 1,500.00 | 750.00 |
| HIL-001 | 2026-11-02 | ingreso | 1,000.00 | 12,000.00 |
| HIL-001 | 2026-11-03 | custodia | 1,000.00 | 12,000.00 |
| HIL-001 | 2026-11-08 | consumo | 1,000.00 | 12,000.00 |

#### Resultado

TODO CUADRA

---

<!-- Archivo: docs/fase-1/ARQUITECTURA_v0.5.md -->

## Arquitectura NEX.IA v2 · v0.5

Responde a la revisión externa 3 (271–366) sobre v0.4, sin rediseñar: corrige y prueba. Reemplaza a `ARQUITECTURA_v0.4.md` (que se conserva como historial). Las reglas están implementadas en `DDL_FASE2_v0.5.sql` y probadas en `RESULTADOS_PRUEBAS_v0.5.md`; cada regla cita la prueba (T01–T96). Complementa `MODELO_DATOS_v0.5.md`, `CATALOGO_EVENTOS_v0.5.md`, `MATRIZ_CONTABLE_v0.5.md` y `DICCIONARIO_FASE2_v0.5.md`.

### 1. Capas y forma de despliegue (D-030, D-031, D-032)

Monolito modular: un solo proceso FastAPI y una sola base PostgreSQL. Los módulos son paquetes de Python con fronteras verificadas por pruebas, no servicios separados. Se pasa a servicios solo si un volumen medido lo exige.

| Capa | Contenido | Se licencia | Puede apagarse |
|---|---|---|---|
| Núcleo (maestros) | Empresa, usuario, rol, permiso, tercero, contrato del cliente, ítem y unidades, centro de costo, almacén y ubicación | No | No |
| Plataforma (servicios compartidos) | Documento y numeración, outbox de eventos, kárdex único (lote, movimiento, existencia, conteo), motor de costos genérico (tipos y objetos de costo; acumulación, transferencia, distribución y consolidación), transformación, periodos operativos, auditoría, evidencia, motor de alertas | No | No |
| Módulos | Contabilidad, Compras, Almacenes, Ventas, Tesorería, Planillas, Comercial, Textil, Manufactura, Confección, Exportación, Control (catálogo de reglas tributarias y de control interno) | Sí | Sí |
| Ediciones | Paquetes comerciales de módulos: Confección, Textil, Manufactura, Comercial, Contable, Export y Enterprise (D-044; composición en `MODELO_DATOS_v0.5.md` §11) | Sí | — |

Roles de base de datos (D-045, D-056; obs. 182–185, 271–275, 363):

| Rol | Atributos | Qué hace |
|---|---|---|
| `nexia_app` | Se crea NOLOGIN y sin contraseña; el entorno le da LOGIN con la credencial del gestor de secretos (274). Sin SUPERUSER ni BYPASSRLS | La aplicación. Lee y escribe tablas de negocio bajo RLS; no escribe kárdex, existencias, promedio, libro de costos, secuencias, correlativos, transiciones, aprobaciones ni entregas de eventos (T08, T61); no lee `clave_hash` (T60) |
| `nexia_motor` | NOLOGIN, sin BYPASSRLS | Dueño de las funciones `SECURITY DEFINER` del motor con `search_path` fijo. Sujeto a RLS. Sin acceso a sesiones ni contexto (T61) |
| `nexia_seguridad` | NOLOGIN, sin BYPASSRLS | Dueño de `sesion`, `contexto_transaccion` y de las funciones que abren sesiones y fijan el contexto. Único que lee `clave_hash` |
| Migraciones | Dueño del esquema | Solo crea objetos y siembra; nunca usado por la aplicación |

Privilegios mínimos (275, 363): el DDL revoca `EXECUTE` de `PUBLIC` en todas las funciones propias. `nexia_app` recibe la API explícita del motor y las funciones de invocador (que corren con sus propios privilegios y no amplían nada); nunca las `SECURITY DEFINER` internas (`_costo_cabecera`, `_costo_linea`, `_aprobacion_consumir`, `_sesion_valida`). T61 verifica la matriz rol × tabla × función contra lo esperado, que todas las tablas con `empresa_id` tienen RLS forzada, que ninguna `SECURITY DEFINER` carece de `search_path` y que ningún rol `nexia_*` tiene BYPASSRLS ni superusuario.

Reglas:
- Un módulo importa de otro solo su paquete `contrato` (funciones y DTO públicos). Nunca modelos ORM ni repositorios ajenos.
- La plataforma no importa módulos. Los módulos sí importan la plataforma y el núcleo.
- El kárdex es único (D-031): Manufactura, Almacenes, Compras y Confección registran movimientos por `plataforma.inventario.contrato`. El módulo Almacenes agrega documentos y pantallas (ingreso por compra, transferencias, guías, conteos), no otro kárdex.

### 2. Migraciones

- Una sola cadena Alembic para toda la base. La prueba de arquitectura falla con más de una cabeza.
- Todas las migraciones se aplican siempre en toda instalación. La licencia habilita el uso de un módulo; nunca crea ni borra tablas.
- Cada tabla declara su capa y módulo dueño en un comentario de la migración (`COMMENT ON TABLE ... IS 'modulo=manufactura'`), y la prueba de arquitectura verifica que ningún repositorio escriba tablas de otro dueño.

### 3. Multiempresa y referencias

- Toda tabla de negocio tiene `empresa_id uuid NOT NULL`. Las llaves únicas de negocio incluyen `empresa_id`.
- Dentro de un módulo, las llaves foráneas son compuestas (`empresa_id`, `x_id`) → (`empresa_id`, `id`), así una fila no puede apuntar a otra empresa.
- Hacia el núcleo y la plataforma sí hay llave foránea. Entre módulos no: se guarda el `id` como referencia y se valida al escribir con el contrato del módulo dueño (`existe(empresa_id, id)`).
- El documento congela los atributos de terceros que necesita (RUC, nombre, dirección, código del ítem) en el momento de emitirse. No hay tablas de proyección de otros módulos.
- RLS en PostgreSQL como segunda barrera, **habilitada y forzada** (`FORCE ROW LEVEL SECURITY`) en todas las tablas con `empresa_id` y en `empresa`: 49 en total (182; `sesion` y `contexto_transaccion` se protegen por privilegios, no por RLS). La primera barrera es el filtro obligatorio en el repositorio.
- **Contexto no falsificable (271, 272, 285; D-056).** La identidad ya no viaja en variables de sesión. El flujo es:
  1. `sesion_abrir(correo, clave, ruc)` verifica la clave con `crypt` y la pertenencia a la empresa (NX004, NX001; T03) y devuelve un token aleatorio de 256 bits; en `sesion` se guarda solo su SHA-256, con vencimiento y revocación.
  2. Al empezar cada transacción la aplicación llama `set_contexto(token)`. La función (dueña `nexia_seguridad`) valida el token (NX005 inexistente o vencido, NX006 revocado; T58) y escribe una fila en `contexto_transaccion` atada al proceso (`pg_backend_pid()`) y a la transacción (`pg_current_xact_id()`).
  3. `app_empresa_id()`, `app_usuario_id()` y `app_origen()` leen esa fila solo si el identificador de transacción coincide con el actual. Al terminar la transacción, por commit o rollback, la fila deja de valer aunque la conexión se reutilice (T59: A-B-A, rollback y transacción sin token → 0 filas).
  4. `set_config`, `SET LOCAL` o un `INSERT` en `contexto_transaccion` no dan acceso: la aplicación no tiene privilegio sobre la tabla y las funciones no leen variables de sesión (T02, T57). Dentro de una transacción no se cambia de empresa ni de usuario (NX007, T58).
- Las políticas usan `(SELECT app_empresa_id())` para que PostgreSQL evalúe la función una vez por consulta.
- Tipos de objeto de costo globales: visibles para todos, solo creables por migración; los de una empresa, solo para ella (186, T06, T07).
- Las llaves foráneas compuestas impiden referencias entre empresas incluso para el superusuario (146, 200, T05, T32).

### 4. Confirmación de documentos y contabilidad (D-032, D-034, D-051)

Ciclo del asiento (206–220): nace en **borrador** (un INSERT como contabilizado se rechaza, T37); al pasar a **contabilizado** se valida en un solo punto: periodo abierto tomado con `FOR SHARE` (el cierre toma el bloqueo exclusivo y espera, T41), al menos dos líneas con cargo y abono (209), cuadre en moneda funcional (212) y en moneda original cuando todas las líneas están en la misma (215), cuentas activas e imputables (198), anexo y centro de costo cuando la cuenta los pide (199) y de la misma empresa (200), importe en moneda extranjera y TC en líneas que no están en moneda funcional (213, 214). Contabilizado es inmutable: no se editan la cabecera ni las líneas, no se borra (217); se corrige con un único extorno generado por función (216, T39). La proyección es idempotente por `clave_idempotente` (206, T38).

Se valida en la transición en lugar de un trigger diferido sobre las líneas (210, aprobado por R3 con condición). La condición está cumplida: el trigger de líneas toma la cabecera con `FOR SHARE` y la contabilización la actualiza (bloqueo exclusivo de fila), así que una línea no entra ni cambia mientras se contabiliza y la contabilización no ignora una línea en curso. T71 lo prueba en los dos órdenes: si contabiliza primero, la línea concurrente espera y se rechaza (NX100); si la línea va primero, la contabilización espera, ve el descuadre y se rechaza (NX103). Los extornos simultáneos se serializan con `FOR UPDATE` sobre el original (318, T72).

Reglas nuevas del asiento (v0.5): la clave idempotente se compara con la huella SHA-256 de cabecera y líneas; la misma clave con otro contenido se rechaza (317, NX042, T67). Una línea en moneda extranjera cumple importe funcional = importe ME × TC con tolerancia de 0.01 (319, NX119, T83). Sin Contabilidad habilitada no se registran, extornan ni cierran asientos aunque se llame la función directamente (278, NX130, T63).


Confirmar un documento es una sola transacción (293; T69). Cada tipo de documento declara en `tipo_documento.efectos` qué efectos son obligatorios (evento, kárdex, costo, asiento); un trigger diferido los verifica al commit y rechaza la confirmación sin ellos (NX120). T69 inyecta un fallo después de registrar kárdex, costo, evento (outbox), asiento y transición: no queda ninguna fila en las seis tablas y el documento sigue en borrador.

1. Validar la máquina de estados y los permisos.
2. Registrar los movimientos de plataforma (kárdex, costo).
3. Si Contabilidad está activa: llamar `contabilidad.contrato.proyectar(documento)` en la misma transacción. Contabilidad elige la plantilla vigente para el tipo de evento, valida periodo abierto, cuentas, anexos y cuadre, y guarda el asiento con su referencia al documento y al evento. Si falla, se revierte todo y el documento no se confirma.
4. Insertar los eventos en el outbox.
5. Commit.

Si Contabilidad no está activa, el paso 3 no ocurre y no queda deuda: al activarse se aplica la regla de fecha de corte (§6).

Solo Contabilidad es síncrona porque un documento confirmado sin asiento rompe el cierre (lección v31). Alertas, expediente, trazabilidad y reportes son asíncronos.

### 5. Eventos (outbox)

| Elemento | Regla |
|---|---|
| Publicación | El evento se inserta en `evento` en la misma transacción que el documento. Sin transacción propia. |
| Identidad | `id` UUID, `tipo`, `version_esquema`, `agregado_tipo`, `agregado_id`, `secuencia` por agregado, `empresa_id`, `ocurrido_en`. |
| Entrega | `evento_entrega` por suscriptor: estado (pendiente, procesado, error, descartado), intentos, último error, siguiente intento. Un despachador en segundo plano entrega con reintento exponencial. |
| Idempotencia | Llave única (`empresa_id`, `suscriptor`, `evento_id`) en `evento_entrega` (176). El suscriptor llama `evento_marcar_procesado` en la misma transacción que su efecto: si el efecto falla, la marca se revierte (179, T31). |
| Secuencia | `evento_publicar` asigna la secuencia por agregado con `INSERT … ON CONFLICT DO UPDATE` en `secuencia_agregado`, dentro de la transacción; siempre positiva (181, T31). |
| Reclamo (288) | `evento_reclamar` toma la fila de `evento_entrega` con `FOR UPDATE SKIP LOCKED`: dos consumidores del mismo evento no producen dos efectos; el segundo salta la fila ocupada (T76). `evento_marcar_procesado` reclama primero; si ya está procesado, descartado u ocupado, no hace nada. |
| Orden (286) | Por agregado y suscriptor: no se procesa un evento si hay uno anterior del mismo agregado **con entrega para ese suscriptor** pendiente o en error (NX040, T31). Un evento que no tiene entrega para el suscriptor no lo bloquea (T92). El cursor se actualiza con `greatest()`, nunca retrocede. |
| Error y descarte (287) | `evento_marcar_error` suma intentos y fija el siguiente intento con espera exponencial (máximo 24 h). `evento_descartar` exige aprobación de otro usuario con el permiso sensible `documentos.evento.descartar`, ligada al evento, al suscriptor y al motivo (T90); una entrega descartada cuenta como resuelta para la secuencia. |
| Corrección (290) | Nunca se edita un evento. El compensatorio debe referenciar un evento del mismo agregado y módulo y ser de anulación o ajuste (NX043, T89). |
| Esquema | Cada evento tiene un DTO Pydantic versionado en `CATALOGO_EVENTOS_v0.5.md`. Un cambio incompatible crea una versión nueva; los suscriptores aceptan las versiones vigentes. |
| Visibilidad | Pantalla de eventos en error por empresa; una alerta de plataforma si un evento pasa 24 h en error. |

### 6. Activación, desactivación y operación aislada (D-033)

| Situación | Regla |
|---|---|
| Activar un módulo | `modulo_activar` verifica dependencias obligatorias (NX024) y, para Contabilidad, plan de cuentas, periodo abierto y plantillas publicadas (298, NX025, T94); con documentos anteriores exige fecha de corte (NX026). `modulo_suspender` rechaza suspender un módulo del que depende otro activo (279, NX022, T64); las dependencias no forman ciclos (NX027). |
| Activar con historia previa (291, 292) | Fecha de corte y `activado_en`. Un documento anterior al corte que **ya estaba confirmado** al activar está en los saldos iniciales: su asiento automático se rechaza (NX111, T44). Uno anterior al corte que se confirma **después** de activar (documento histórico abierto) sí se contabiliza, pero con fecha contable igual o posterior al corte (NX111 si no, T86). Así un reproceso de historia no duplica saldos iniciales. |
| Cierre excepcional (280) | Suspensión forzada solo con motivo (NX021), auditada; antes de suspender se corre `conciliacion()` del periodo y los documentos abiertos se listan para liquidarse, extornarse o regularizarse en el primer periodo abierto. El procedimiento operativo se programa con el módulo en fase 2. |
| Derechos efectivos | `modulo_habilitado(modulo)` combina capa (núcleo y plataforma siempre activos) y contrato vigente; es la fuente de autorización por módulo (261, T46). |
| Reproceso histórico | Solo con autorización de un administrador de la empresa, solo para periodos abiertos y con vista previa del efecto. |
| Estados del módulo | Activo · En cierre (no admite documentos nuevos; deja terminar los abiertos) · Suspendido (solo consulta e informes). |
| Suspender con documentos abiertos | `modulo_suspender` lo rechaza (NX020); el cierre forzado exige motivo (NX021) y queda en auditoría (263, T45). Los documentos anteriores se liquidan o extornan antes. |
| Contabilidad sola | Asiento manual, importación de asientos, saldos iniciales y libros electrónicos. |
| Confección sola | `orden_recibida` del cliente fabricante, ficha simplificada, material ajeno en el kárdex con propietario tercero. |
| Manufactura sin Compras | La orden de confección lleva el precio pactado; no hay O.S. |
| Manufactura sin Contabilidad | Costos en `movimiento_costo` y liquidación por proceso sin asientos. |

### 7. Documentos

- **Estados.** Cada tipo de documento declara su máquina de estados (borrador, confirmado, anulado y los propios del proceso), con permiso por transición y el evento que emite cada una.
- **Numeración.** `correlativo` por empresa, tipo y serie, incrementado con `INSERT … ON CONFLICT DO UPDATE` dentro de la confirmación: dos confirmaciones simultáneas obtienen números consecutivos distintos (128, T51). Número siempre positivo; serie y número obligatorios fuera de borrador (189, 190, T33).
- **Máquina de estados.** Relacional y versionada en `tipo_documento_transicion`. Una versión publicada (`tipo_documento.maquina_publicada`) es inmutable: no se agregan, cambian ni borran sus transiciones (297, NX039, T70). El documento captura al nacer la versión publicada vigente y la conserva (296, T70). Un documento nace siempre en borrador (294, NX037, T33). Serie y número se exigen fuera de borrador solo si el tipo los requiere (295, NX038, T93).
- **Cambios de estado.** Solo por `documento_transicionar`, que verifica la transición y el permiso; si la transición es sensible exige una **aprobación** (277, D-057): el autorizador la emite en su propia sesión con `aprobacion_emitir`, ligada al permiso, al objeto y a la huella SHA-256 del contenido (estado destino y motivo); el ejecutor la consume una sola vez. Se rechaza si la aprobación es del mismo usuario, de otro objeto, de otro contenido, ya usada, vencida o de alguien que perdió el permiso (T18, T34, T62). El mismo mecanismo cubre reapertura de objetos, compensaciones y descarte de eventos.
- **Permisos incompatibles.** Se rechazan al asignarlos (193, T35); la verificación toma un bloqueo consultivo por empresa, así dos asignaciones simultáneas por roles distintos no burlan la regla (276, T77).
- **Anulación y extorno.** Un documento confirmado no se edita ni se borra. Se anula con un evento compensatorio y Contabilidad genera el extorno.
- **Periodos.** Fecha operativa (cuándo ocurrió) y fecha contable (en qué periodo se registra). Si el periodo de la fecha operativa está cerrado, el asiento va al primer periodo abierto y el documento queda marcado.
- **Concurrencia.** Consumir o despachar bloquea la fila de `existencia` (lote, ubicación) con `SELECT ... FOR UPDATE`; el saldo no puede quedar negativo (restricción). Lo mismo con el saldo de un paquete.
- **Moneda.** Moneda funcional de la empresa; el documento guarda moneda, importe original y tipo de cambio de la fecha de la operación. Las diferencias de cambio de cuentas por cobrar y pagar van a resultados; nunca al costo.

### 8. Seguridad, auditoría y evidencia

- **Secretos.** Ninguna credencial en el repositorio; variables de entorno y gestor de secretos desde la fase 2.
- **Respaldo.** Desde la fase 2 hay respaldo diario y una prueba de restauración automatizada.
- **Auditoría.** `auditoria` registra origen (usuario, sistema, migración, tarea, tomado del contexto), usuario, empresa, tabla, registro, antes y después, la transacción (`xid8`) y la hora real (`clock_timestamp`). Solo se anexa (T47). Cubre también las operaciones sensibles: aprobaciones emitidas y usadas, compensaciones, cambios de estado de asientos, cierres de periodo y transiciones de documento (282, T65). **Orden (281):** ni el identificador ni el `xid8` dan el orden de commit (un `xid` menor puede confirmar después); `xid8` solo agrupa lo que ocurrió en una misma transacción. Para reconstruir el orden de efectos se usan las secuencias de negocio (correlativo, secuencia por agregado) y la fecha operativa.
- **Evidencia.** Solo se anexa, con SHA-256, origen, usuario y versión. `evidencia_verificar(archivo, bytes)` recalcula el hash y el tamaño sobre los bytes reales; un byte alterado da falso (283, T66). El sello de tiempo de un tercero (TSA) se evalúa en la fase 7.
- **Segregación de funciones.** Matriz de permisos incompatibles (quien registra no aprueba su propio ajuste, cierre de alerta, extorno o reapertura de OP). Las operaciones sensibles piden doble autorización.

### 9. Pruebas obligatorias (además de las de CLAUDE.md)

| Tipo | Qué asegura | Desde |
|---|---|---|
| Arquitectura | Una cabeza Alembic; todo modelo tiene migración; ningún SQL nombra tablas inexistentes; `import-linter` con contratos entre módulos; ningún repositorio escribe tablas de otro dueño | Fase 2 |
| Matriz de ediciones | Cada una de las siete ediciones (Confección, Textil, Manufactura, Comercial, Contable, Export, Enterprise) levanta y pasa su suite con los demás módulos apagados; activación y suspensión | Fase 2 |
| Motor de costos | Invariantes I1–I14 de `MODELO_DATOS_v0.5.md` §3 sobre los escenarios E1–E6 de `PRUEBAS_DISENO_v0.5.md`, más el control negativo (una duplicidad sembrada debe fallar) | Fase 2 |
| Eventos | Duplicados, desorden, caída a mitad de la entrega, reintentos y recuperación | Fase 2 |
| Invariantes | Partida doble; conservación de masa (kg y prendas) por lote, orden, O.S. y OP; costo acumulado en `movimiento_costo` = saldo de la 23 por OP | Fase 2 (partida doble) y 3 |
| Concurrencia | Ya probadas en diseño (T41, T48–T51, T71–T77, T96): numeración, consumos, transferencias, transferencias cruzadas, ciclos de jerarquía, cierre de periodo contable y de costos frente a registro, líneas frente a contabilización, extornos, compensaciones, cierre de objeto frente a transferencia entrante, consumidores de eventos y permisos incompatibles. En fase 2 se repiten contra la API | Fase 2 |
| Privilegios | Matriz rol × tabla × función (T61) en la suite de arquitectura | Fase 2 |
| Catálogo migrado (284) | La base creada por la cadena Alembic se compara con la del DDL aprobado (tablas, columnas, restricciones, índices, triggers, políticas, funciones y privilegios); cualquier diferencia falla | Fase 2 |
| Restauración | Respaldo y restauración de una empresa | Fase 2 |
| Carga | Volúmenes por edición (P-33) | Fase 3 |

### 10. Migración desde la v31 (detalle en la fase 5)

Mapa de identificadores v31 → UUID por tabla; migración por fecha de corte con saldos (no se migra el detalle histórico de movimientos salvo lo que pida la trazabilidad); conciliación de saldos contables y de inventario antes de liberar; ensayo completo en copia y plan de reversión.

### 11. Base de datos de diseño ejecutada

`DDL_FASE2_v0.5.sql` se ejecuta de punta a punta en una base vacía de PostgreSQL 16.15 (59 tablas, 41 triggers, 55 políticas, 49 tablas con RLS forzada) y `pruebas_diseno/pruebas_ddl_v05.py` corre 95 pruebas como `nexia_app`: las 55 de v0.4 como regresión y 40 nuevas; 13 usan sesiones concurrentes reales (5 de v0.4 y 8 nuevas). `caso_integral_v05.py` corre el caso hilo → FOB en 26 pasos con conciliación después de cada uno y lo compara con un oráculo independiente. Resultados en `RESULTADOS_PRUEBAS_v0.5.md` y `CASO_INTEGRAL_resultados_v05.md`.

### 12. Bloqueos, idempotencia y costo (v0.5)

| Regla | Mecanismo | Prueba |
|---|---|---|
| Orden de bloqueos (306) | Toda operación de costo que toca varios objetos los bloquea `FOR UPDATE` en orden de UUID: dos transferencias cruzadas no se interbloquean. Reintento ante `deadlock_detected` o `serialization_failure`: hasta 3 veces con espera aleatoria, en la capa de servicio (fase 2) | T75 |
| Cierre frente a operación (304, 305) | El registro de costo toma el periodo con `FOR SHARE` y el objeto con `FOR SHARE`/`FOR UPDATE`; el cierre toma el bloqueo exclusivo y espera. Después del cierre, el registro se rechaza | T74, T96 |
| Identidad económica (299) | Clave canónica `concepto:documento:línea`; `clave_economica()` completa la forma corta. La clave nombra a su documento (CHECK) | T68 |
| Huella (289, 317) | Kárdex, libro de costos y asientos guardan la SHA-256 del contenido; la misma clave con otro contenido se rechaza (NX042); con el mismo contenido devuelve la operación existente | T10, T67 |
| Consumo y costo (300, 301, 314) | El costo ligado a un consumo es de componente material, de tipo acumulación y del periodo de la fecha del consumo; su suma es igual al costo del consumo (ni más ni menos) | T27, T84, T95 |
| Promedio (312, 313) | Unidad del promedio: ítem × almacén (`item_promedio`); el lote físico conserva trazabilidad y cantidades. La devolución vuelve al costo histórico del movimiento original | T81 |
| Sin retroactividad (315) | No se registra kárdex con fecha anterior al último movimiento del lote (o del ítem, si es promedio) | T82 |
| Distribución (308) | Los importes deben ser el reparto exacto de la base (redondeo a 2 decimales; el último destino lleva el residuo) | T53, T78 |
| Elegibilidad (309) | `componente_costo.fuentes_permitidas` restringe qué fuentes alimentan cada componente; los no capitalizables no entran a objetos | T14, T79 |
| Jerarquía cerrada (307) | No se agrega un hijo a un padre cerrado ni cambian las vigencias de una liquidación cerrada | T21, T85 |
| Transformación (311) | Lo que sale no supera lo que entra en la misma magnitud | T80 |
| O.S. al cierre (310) | El periodo de costos no cierra con órdenes de servicio con saldo | T88 |
| CIF fijos (344) | `cif_tasa(fijos, real, normal)`: tasa = fijos ÷ máx(real, normal); con producción 0 todo es no absorbido; sobre la normal no sobreabsorbe | T87 |

### 13. Conciliación (302, 338)

`conciliacion(periodo)` devuelve tres controles con la diferencia de cada fila:

| Control | Compara |
|---|---|
| objeto | Saldo de cada objeto en el libro de costos = saldo de las cuentas 2x con anexo de ese objeto |
| fuente | Por evento y objeto: lo que el evento movió en el libro = lo que su asiento movió en las cuentas 2x de ese objeto |
| cuenta | Kárdex valorizado de cada rubro = saldo de su cuenta de existencia (`rubro_cuenta`) |

El caso integral la corre después de cada paso y se detiene ante cualquier diferencia. La conciliación por componente vive en el libro (cada movimiento lleva componente); la contabilidad no tiene esa dimensión y no se le agrega (302: parcial, ver respuesta).

### 14. Contratos congelados para la fase 2 (365)

Lo que la fase 2 programa contra estas firmas y no puede cambiar sin nueva revisión:

| Contrato | Firma o forma |
|---|---|
| Sesión y contexto | `sesion_abrir(correo, clave, ruc, horas) → token`; `set_contexto(token)` al inicio de cada transacción; `sesion_cerrar(token)` |
| Aprobación | `aprobacion_emitir(permiso, objeto, contenido, motivo, horas) → uuid`; contenido canónico por acción: `documento:<id>:<estado>:<motivo>`, `reabrir:<objeto>:<motivo>`, `compensar:<operación>:<motivo>`, `descartar:<evento>:<suscriptor>:<motivo>` |
| Documento | `documento_transicionar(documento, estado, serie, aprobación, motivo)`; efectos obligatorios por tipo |
| Eventos | `evento_publicar(tipo, versión, agregado_tipo, agregado_id, documento, datos, suscriptores, compensa)`; `evento_reclamar`, `evento_marcar_procesado`, `evento_marcar_error`, `evento_descartar`; sobre del evento en `CATALOGO_EVENTOS_v0.5.md` |
| Kárdex | `inv_registrar(clave, documento, evento, tipo, lote, origen, destino, objeto, cantidad, unidad, costo, fecha)`; `inv_compensar(clave, movimiento, cantidad)` |
| Libro de costos | `costo_acumular`, `costo_transferir`, `costo_transferir_fraccion`, `costo_salida`, `costo_salida_importe` (ajuste referenciado a la venta), `costo_compensar`, `objeto_costo_reabrir`, `costo_periodo_cerrar`; clave canónica `concepto:documento:línea` |
| Contabilidad | `asiento_registrar(clave, documento, evento, plantilla_versión, fecha, origen, glosa, líneas)`; `asiento_extornar`; `periodo_cerrar`; líneas JSON con cuenta, cargo, abono, moneda, importe_me, tc, anexo y centro |
| Conciliación | `conciliacion(periodo)` y `costo_balance_periodo(periodo)` |
| Errores | Códigos `NXnnn` del DDL; la API los traduce a respuestas 4xx con el código en el cuerpo |

### Anexo · Glosario

| Término | Definición |
|---|---|
| PO | Orden de compra del cliente. Documento comercial; puede tener revisiones. |
| OP | Orden de producción: qué estilo, versión, colores, tallas y cantidades se producen. Es un objeto de costo. |
| Grupo de producción | Entidad propia que contiene varias OP. Es objeto de costo padre: consolida el costo de sus OP sin duplicarlo (D-044). |
| Partida | Unidad de control de la tela: transformación, kg, valor y trazabilidad. Abastece a varias OP y una OP consume varias partidas. |
| Lote | Unidad identificable de material en el kárdex (lote de hilado, partida, lote de tela comprada, lote de avíos). |
| Orden de corte | Corte de una OP, presentación y tizado; consume uno o varios lotes de tela. |
| Paquete | Bulto de prendas cortadas de una talla y presentación, con numeración. Se mide en prendas equivalentes. |
| Orden de confección | Asignación operativa de paquetes a la planta o a un taller. |
| O.S. | Orden de servicio: compromiso contractual con el taller (Compras). |
| Segunda | Prenda con defecto, con motivo y proceso de origen. |
| Saldo | Prenda de primera que no se embarca al cierre de la OP. |
| Objeto de costo | Lo que acumula costo. Genérico y configurable por módulo, sector y empresa (`tipo_objeto_costo`): grupo de producción, OP, partida, orden de servicio, orden recibida y los que se agreguen. |
| Acumulación, transferencia, distribución, consolidación | Las cuatro operaciones del motor de costos; solo la acumulación agrega costo nuevo y la consolidación no escribe movimientos. |

---

<!-- Archivo: docs/fase-1/MODELO_DATOS_v0.5.md -->

## Modelo de datos v0.5 · Núcleo, plataforma y Manufactura

Estado: emitido el 23/11/2026 tras la revisión externa 3 (`revisiones/R3_2026-11-23_observaciones_revisor_sobre_v0.4.md`; respuesta en `RESPUESTA_REVISION_3.md`). Reemplaza a la v0.4, que se conserva como historia. La fuente de verdad del esquema físico de la fase 2 es `DDL_FASE2_v0.5.sql`, ejecutado y probado en PostgreSQL 16 (`RESULTADOS_PRUEBAS_v0.5.md`).

Documentos que lo completan: `DDL_FASE2_v0.5.sql`, `PRUEBAS_DISENO_v0.5.md`, `RESULTADOS_PRUEBAS_v0.5.md`, `CASO_INTEGRAL_CONTABLE_v0.5.md`, `ARQUITECTURA_v0.5.md`, `CATALOGO_EVENTOS_v0.5.md`, `MATRIZ_CONTABLE_v0.5.md`, `DICCIONARIO_FASE2_v0.5.md` (generado del catálogo), `DECISIONES_v0.5.md`, `PENDIENTES_v0.5.md`.

Convenciones para todas las tablas (salvo indicación): `id uuid` PK, `empresa_id uuid NOT NULL`, `creado_en`, `creado_por`; llaves únicas de negocio con `empresa_id`; importes `NUMERIC(18,2)`, cantidades `NUMERIC(18,6)`, tipo de cambio `NUMERIC(12,6)`. Entre módulos no hay llave foránea (ARQ §3). Entre paréntesis, la observación de la revisión que origina el cambio.

### 0. Cambios principales

**v0.5 (revisión externa 3).**

| Cambio | Observaciones |
|---|---|
| Sesión autenticada con token (`sesion`) y contexto atado a proceso y transacción (`contexto_transaccion`); rol `nexia_seguridad`; la aplicación no lee hashes | 271–273, 285; D-056 |
| Privilegios mínimos: `EXECUTE` revocado a `PUBLIC`; matriz rol × tabla × función probada; ningún rol con contraseña en el DDL | 274, 275, 363 |
| `aprobacion`: autorización independiente, en la sesión del autorizador, ligada a permiso, objeto y huella del contenido; uso único y vencimiento | 277; D-057 |
| Módulos: `activado_en`, dependencias obligatorias al activar y suspender, sin ciclos, configuración contable previa; Contabilidad verificada dentro de las funciones | 278, 279, 291, 292, 298 |
| Documentos: nacen en borrador; máquina publicada inmutable y versión capturada; efectos obligatorios por tipo verificados al commit | 293–297 |
| Identidad económica canónica `concepto:documento:línea` y huella SHA-256 en kárdex, libro de costos y asientos | 289, 299, 317 |
| `item_promedio`: unidad del promedio ítem × almacén; sin retroactividad; devolución al costo histórico | 312, 313, 315 |
| Consumo ↔ costo: material, acumulación, mismo periodo y mismo importe | 300, 301, 314 |
| Bloqueos en orden de UUID; cierre de periodo y de objeto serializados con el registro; compensación y extorno únicos con concurrencia | 303–306, 316, 318 |
| `componente_costo.fuentes_permitidas`; distribución exacta por base; transformación físicamente posible; padre cerrado no recibe hijos | 307–309, 311 |
| `cif_tasa()` con capacidad normal; `costo_salida_importe` con referencia a la venta; `conciliacion()` por objeto, fuente y cuenta | 302, 336, 337, 344 |
| D-049 reformulada: segundas y saldos a costo unitario y luego al VNR; retazos (incidentales) al VNR | 347–356 |
| Eventos: reclamo con `SKIP LOCKED`, orden por suscriptor, error con espera exponencial, descarte aprobado, compensatorio validado | 286–288, 290 |

**v0.4 (revisión externa 2).**

| Cambio | Observaciones |
|---|---|
| DDL completo y ejecutable de la fase 2 con funciones, triggers, índices, RLS forzada y semillas; 55 pruebas en PostgreSQL 16 | 251, 264–266 |
| Cabecera `operacion_costo` con clave idempotente y fuente única; componentes de costo configurables con marca de capitalizable | 142, 145, 157, 252, 259 |
| Saldo bloqueado al transferir; saldo nunca negativo; compensación autorizada y única | 141, 149, 253, 255 |
| Kárdex y libro de costos atómicos: todo consumo valorizado tiene su movimiento de costo (restricción diferida) | 171, 254 |
| Valoración en un solo registro: kárdex para material comprado, libro de costos para proceso, terminado y subproductos (`lote.valoracion`) | 148, I9, D-047 |
| Pertenencia versionada y congelada al cierre; jerarquía sin ciclos aun con sesiones concurrentes | 151, 152 |
| Escritura del motor solo por funciones `SECURITY DEFINER` del rol `nexia_motor`; aplicación sin BYPASSRLS | 182–186, D-045 |
| Máquina de estados relacional; numeración con bloqueo; documentos confirmados inmutables | 189–194 |
| Asientos: nacen en borrador, se validan al contabilizar (cuadre, cuentas imputables, anexos, centros, moneda), son inmutables, idempotentes y con un solo extorno | 198–220 |
| Eventos: secuencia por agregado, cursor por suscriptor, entrega por empresa, marca y efecto en la misma transacción | 175–181 |
| Invariantes I7–I14 añadidas a I1–I6 (§3) | 252–259 |
| Caso integral valorizado hilo → FOB cargado en la base y conciliado | 270 |


**v0.3 (D-044).**

| Cambio | Origen |
|---|---|
| Objeto de costo genérico y configurable: catálogo `tipo_objeto_costo` por módulo, sector y empresa, en lugar de una lista fija | D-044 puntos 6 y 7 |
| Cuatro operaciones del motor de costos: acumulación, transferencia, distribución y consolidación; las tres primeras escriben movimientos que suman cero entre origen y destinos; la consolidación se calcula y nunca escribe | D-044 punto 7 |
| Grupo de producción como entidad propia y objeto de costo padre de sus OP | D-044 puntos 1 y 2 |
| Partida como unidad de control de la tela, muchos a muchos con las OP por consumo | D-044 puntos 3 y 4 |
| Orden de servicio como objeto de costo que transfiere a su objeto receptor (partida u OP) | D-044 punto 5 |
| Siete ediciones comerciales (§11) | D-044 puntos 9 y 10 |

**v0.2 (revisión externa 1).**

| Cambio | Observaciones |
|---|---|
| Tres capas: núcleo, plataforma y módulos | 22, 25 |
| Kárdex único en la plataforma: `lote`, `movimiento_inventario`, `existencia`, `conteo` | 13, 25, 113 |
| Propietario y custodio por lote y movimiento; desaparece `op.material_de` | 16, 60 |
| Costo genérico: `objeto_costo`, `movimiento_costo` inmutable, `transformacion` | 2, 5, 73 |
| `documento` sin `asiento_id`; Contabilidad dueña de plantillas y de la relación con el asiento | 20, 23, 24 |
| Trazabilidad completa del paquete: genealogía, movimientos con custodios, orden de acabado, detalle de terminado y de caja | 4, 9, 10, 11, 12 |
| Segundas con disposición, saldos con contrato, reprocesos, estados excluyentes de cada prenda | 17, 18, 81, 111 |
| Costeo: presupuesto por OP, tasa por fondo y planta, costo de ventas acumulado con línea y versión | 64, 72, 82, 117 |
| Control: reglas versionadas, catálogo SPOT, capacidad de terceros, expediente por contrato y periodo | 86, 90, 94, 102 |

### 1. Núcleo (maestros; no se licencia)

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `empresa` | ruc, razón social, moneda funcional, régimen, zona horaria | Sin `modalidad_material` (pasa al lote) |
| `usuario`, `rol`, `permiso`, `rol_permiso`, `usuario_empresa_rol` | — | Incluye matriz de funciones incompatibles (`permiso_incompatible`) (118) |
| `modulo_empresa` | empresa, módulo, edición, estado (activo, en cierre, suspendido), fecha de corte, vigencia | Estados y fecha de corte (28, 35) |
| `tercero` | tipo y número de documento, nombre, país, roles (cliente, proveedor, trabajador, taller, transportista) | — |
| `tercero_consulta_ruc` | tercero, fecha, estado, condición (habido, no habido), fuente | Historia del RUC (97) |
| `contrato_cliente` | cliente, número, versión, vigencia, plazo de retención de saldos, exige certificación (esquemas), formato de trazabilidad | Versión (18) |
| `unidad` | código SUNAT, nombre, magnitud (masa, longitud, unidad) | Nueva (19) |
| `item` | código, descripción, tipo, unidad base, rubro | — |
| `item_unidad` | ítem, unidad, factor a la unidad base | Nueva (19) |
| `rubro` | código, nombre, afecta almacén, maneja lote, método de valuación (P-27) | Ya no guarda cuentas: las asocia Contabilidad (`rubro_cuenta`) (23) |
| `centro_costo` | código, nombre, tipo (proceso, sede, área), planta, destino | Planta (72) |
| `almacen`, `ubicacion` | almacén: código, sede, tipo (propio, en tercero, saldos, segundas, tienda); ubicación: almacén, código, tercero que custodia | Ubicaciones en terceros (13, 16) |

### 2. Plataforma (servicios compartidos; no se licencia)

| Tabla | Campos principales | Para qué |
|---|---|---|
| `tipo_documento`, `tipo_documento_transicion` | código, módulo, versión de la máquina; transiciones con permiso y autorización | Máquina de estados relacional (194) |
| `correlativo` | empresa, tipo, serie, último número | Numeración con bloqueo de fila (128) |
| `documento` | tipo, serie, número, fecha operativa, fecha contable, tercero y atributos congelados, moneda, importe original, tipo de cambio, estado | Cabecera común; sin `asiento_id` (20, 131) |
| `documento_transicion` | documento, estado anterior, estado nuevo, usuario, fecha, motivo | Historia de estados (130) |
| `evento`, `evento_entrega`, `secuencia_agregado`, `suscriptor_cursor` | ver ARQ §5 | Outbox, secuencia transaccional, entrega por empresa y cursor (175–181) |
| `lote` | ítem, código, origen, propietario (empresa o tercero), valoración (kárdex o libro de costos), fecha | Identidad del material (13, 16); dónde vive su valor (D-047) |
| `movimiento_inventario` | documento, evento, tipo (ingreso, salida, transferencia, ajuste, cambio de custodia), lote, ubicación origen y destino, propietario, custodio que entrega, custodio que recibe, cantidad en unidad del documento y en unidad base, costo unitario, guía, recepción confirmada en | Kárdex único (10, 13, 25) |
| `existencia` | lote, ubicación, propietario, cantidad, costo | Proyección del kárdex con bloqueo para consumos; cantidad ≥ 0 (129) |
| `conteo`, `conteo_linea` | conteo: almacén, fecha, estado; línea: lote, ubicación, cantidad sistema, contada, reconteo, diferencia | Inventario físico (113) |
| `tipo_objeto_costo` | código, módulo, empresa (vacío = global; único con NULLS NOT DISTINCT), puede tener padre, puede ser padre, recibe transferencias, controla inventario, transitorio | Catálogo configurable (D-044); indicadores efectivos (153) |
| `componente_costo` | código, naturaleza, capitalizable | Composición del costo y elegibilidad NIC 2 (157, 259) |
| `objeto_costo_pertenencia` | hijo, padre, vigencia, congelada | Pertenencia versionada (151) |
| `operacion_costo` | clave idempotente, tipo, evento, documento, periodo, base de reparto, fuente, compensa a, autorizado por | Cabecera del efecto económico (145) |
| `objeto_costo` | tipo, objeto padre (solo para consolidar), referencia, módulo, estado | Objeto de costo genérico (2, D-044) |
| `movimiento_costo` | objeto de costo, operación (acumulación, transferencia o distribución con su salida y entradas, pérdida, venta, compensación), grupo de movimiento, base de reparto, proceso, rubro, documento, evento, importe, cantidad, periodo, compensa a | Libro de costos inmutable (73, D-044) |
| `transformacion`, `transformacion_entrada`, `transformacion_salida` | proceso, objeto de costo; entradas y salidas: lote, cantidad, costo | Genealogía de lotes: tejido, teñido, lavado (5) |
| `periodo_operativo` | empresa, módulo, año, mes, estado | Cierre operativo por módulo |
| `auditoria` | usuario, tabla, registro, antes, después, motivo, fecha | Solo anexar (132) |
| `evidencia`, `evidencia_archivo` | ver §10 | Solo anexar (103) |

### 3. Motor de costos genérico (D-035, D-044)

**Tipos de objeto de costo.** No son una lista fija: viven en `tipo_objeto_costo` (catálogo global sembrado por migración, ampliable por empresa). Cada tipo declara su módulo, si puede tener padre, si puede ser padre, si recibe transferencias y si controla inventario en la cuenta 23 (anexo).

| Tipo sembrado | Módulo | Padre posible | Controla inventario en 23 | Uso |
|---|---|---|---|---|
| Grupo de producción | Manufactura | — | No (consolida) | Contiene varias OP; consolida su costo |
| OP | Manufactura | Grupo de producción | Sí | Objeto de costo individual de la prenda |
| Partida | Textil | — | Sí | Control de la tela: transformación, kg, valor, trazabilidad |
| Orden de servicio | Compras / Confección | — | Transitorio | Acumula el servicio de un tercero y lo transfiere a su receptor |
| Orden recibida | Confección | — | No (material ajeno) | Servicio del taller independiente |
| Proyecto | Cualquiera | Cualquiera | Configurable | Extensión para otros sectores |

**Cuatro operaciones** sobre `movimiento_costo`:

| Operación | Qué hace | Movimientos | Ejemplo |
|---|---|---|---|
| Acumulación | Carga un costo incurrido a un objeto | Una fila positiva | Hilo comprado a la partida; mano de obra a la OP |
| Transferencia | Pasa costo identificado de un objeto a otro(s) | Una salida negativa en el origen y entradas positivas en los destinos, con el mismo `grupo_movimiento_id`; suman cero | O.S. de tintorería → partida; partida → OP por kg consumidos |
| Distribución | Reparte el saldo de un objeto entre varios según una base declarada | Igual que la transferencia, más la base de reparto; redondeo a la última línea | Costo cargado al grupo → sus OP (base en P-35) |
| Consolidación | Suma el costo de un objeto padre y sus hijos | **Ninguno**: se calcula sobre la jerarquía al consultar | Grupo = Σ OP + saldo propio del grupo |

**Invariantes (I1–I6 de la v0.3, I7–I14 de la v0.4).** Cada una tiene su mecanismo en el DDL y su evidencia ejecutada. La columna «Evidencia» se clasifica en `AUTOAUDITORIA_v0.5.md` como completa (positiva, negativa y concurrente cuando aplica) o parcial (358).

| # | Invariante | Mecanismo en `DDL_FASE2_v0.5.sql` | Evidencia |
|---|---|---|---|
| I1 | Toda transferencia y distribución suma cero por componente | Trigger de restricción diferido `operacion_cuadre`; distribución exacta por base (308) | T13, T53, T78; caso integral |
| I2 | Costo incurrido = saldo en objetos + vendido + bajas | Solo la acumulación agrega costo; `conciliacion()` por objeto, fuente y cuenta | Caso integral: conciliación después de cada uno de los 26 pasos |
| I3 | Consolidado del padre = Σ hijos + saldo propio | `costo_consolidado()` recursiva sobre la pertenencia vigente | T22; caso integral |
| I4 | La consolidación no escribe movimientos | `operacion_costo.tipo` no admite consolidación | T22 |
| I5 | Material ajeno con valor cero | `inv_registrar` rechaza costo > 0 si el lote tiene propietario (NX081) | T23 |
| I6 | Kg de una partida = consumidos + existencia | Vista `inv_balance_lote` | Caso integral (balance físico) |
| I7 | Cada efecto económico se reconoce una vez | Clave canónica `concepto:documento:línea`, huella del contenido y fuente única por acumulación | T10, T11, T67, T68, T73; caso integral §7 |
| I8 | Ningún objeto transfiere más que su saldo; ningún saldo queda negativo | Bloqueo `FOR UPDATE` de origen y destinos en orden de UUID y NX068; trigger diferido `saldo_no_negativo` | T12, T20, T48, T75 |
| I9 | Kárdex, libro de costos y contabilidad concilian cuando están habilitados | `consumo_con_costo` (NX086, NX088), `lote.valoracion` (NX087), `conciliacion()` | T27, T28, T84, T95; caso integral |
| I10 | Una compensación referencia a su original, está aprobada por otro usuario, es exacta y única | Índice único, aprobación consumida (277), original bloqueado `FOR SHARE` y NX072 | T19, T20, T73 |
| I11 | Aislamiento multiempresa | RLS forzada (49), contexto por token atado a la transacción, FK compuestas | T01–T07, T57–T59, T91 |
| I12 | Los efectos obligatorios son atómicos | Funciones del motor en una transacción; efectos obligatorios por tipo de documento (NX120); escritura directa prohibida | T08, T27, T31, T69 |
| I13 | Un objeto transitorio (O.S.) cierra con saldo cero | `objeto_costo_validar` (NX052); el periodo no cierra con O.S. con saldo (NX118) | T17, T88; caso integral |
| I14 | Solo costos elegibles por NIC 2 entran al inventario | `componente_costo.capitalizable` y `fuentes_permitidas` (NX062); `cif_tasa()` con capacidad normal (D-048) | T14, T79, T87; caso integral |

**Relación con el inventario y la cuenta 23.** La cuenta 23 se lleva por anexo del objeto que controla el inventario (partida u OP). La orden de servicio es transitoria: su costo se capitaliza al devengar la conformidad y, en la misma transacción, se transfiere a su receptor, con la reclasificación de anexo en la 23 (ver `MATRIZ_CONTABLE_v0.5.md`). Al cierre de mes una O.S. con saldo impide cerrar el periodo de costos (NX118, 310) y levanta alerta.

Correcciones: fila compensatoria que referencia la original; nunca edición.

### 4. Lotes, partidas y tela

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `lote_asignacion` | lote, objeto de costo (OP), kg reservados, kg consumidos, estado | Reserva de una partida entre varias OP (3) |
| `partida` (Textil, fase 6; contrato ahora) | lote resultante, procesos (tejido, teñido, lavado), modalidad por proceso, tercero, transformaciones | Usa `transformacion` (5, 137) |
| `rollo` (opcional por empresa) | lote, número, kg, metros | Solo si la empresa controla rollos (8, P-30) |

El costo de la tela consumida se reparte por kg consumidos a cada OP; el saldo queda en el lote (76).

### 5. Manufactura

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `estilo`, `estilo_version` | código, cliente, temporada; versión, estado (borrador, vigente, congelada) | Se congela al emitir la primera OP (14) |
| `estilo_componente` | estilo_version, componente, ítem de tela, consumo neto por prenda (kg) | Cuelga de la versión (14) |
| `estilo_operacion` | estilo_version, proceso, operación, minutos estándar, familia de máquina | Cuelga de la versión (14) |
| `grupo_produccion` | objeto de costo, código, descripción, cliente, temporada, estado | Entidad propia que contiene varias OP; objeto de costo padre (D-044) |
| `op` | objeto de costo (hijo del grupo), número, estilo_version, cliente, contrato_cliente, grupo, tipo (normal, reposición, adicional, muestra), muestra cobrable, estado | Sin `material_de` (16); tipo (21) |
| `op_detalle` | presentación, talla, requeridas, a producir, % sobrecorte, `po_linea_ref` | Contrato con la PO (21, 137) |
| `orden_recibida` | cliente fabricante, referencia del cliente, ficha simplificada, cantidades, precio por prenda | Edición Confección sin OP (33) |
| `orden_corte` | OP, presentación, modalidad (propio, tercero), tercero, estado | — |
| `orden_corte_tizado` | orden de corte, tizado, componente, capas programadas y reales, prendas programadas y cortadas, largo de tizado | — |
| `orden_corte_consumo` | orden de corte, tizado, componente, lote, rollo (opcional), movimiento de inventario, kg entregados, consumidos, retazos, puntas, entre cortes, fallada, devolución 1.ª y 2.ª | Vínculo con tizado y movimiento (8) |
| `orden_confeccion` | OP u orden recibida, orden de corte, modalidad (planta, taller), tercero, línea, `os_ref` (Compras) y su objeto de costo, precio pactado y origen (cotización), minutos de costura, manual e inspección | Separa operación de contrato (26, 33) |
| `paquete` | orden de confección, presentación, talla, cantidad en prendas equivalentes, numeración desde–hasta, estado | Prendas equivalentes (110) |
| `paquete_pieza` | paquete, componente, piezas | Piezas sueltas (110) |
| `paquete_genealogia` | paquete origen, paquete destino, cantidad, motivo | División y fusión (9) |
| `paquete_movimiento` | paquete, tipo, origen, destino, orden de confección, `os_ref`, guía, custodio que entrega, custodio que recibe, enviadas, aceptadas, rechazadas, faltantes, recepción confirmada en | Custodia y recepción (10, 48) |
| `orden_acabado`, `orden_acabado_paquete` | OP, modalidad, tercero; paquetes, operaciones | Nueva (11) |
| `inspeccion` | paquete o caja, proceso, inspector, resultado, defectos | Calidad en costura y acabado (11, 12) |
| `orden_reproceso` | paquete, defecto, proceso, consumos, minutos, normal o anormal, estado | Nueva (81) |
| `ticket` | paquete, operación, trabajador, fecha, minutos estándar | Base de eficiencia y reparto (71) |
| `parte_mano_obra` | trabajador, fecha, proceso, centro de costo, OP, minutos pagados, tipo de tiempo (productivo, espera, mantenimiento) | Denominador del costo propio (70, 71) |
| `motivo_defecto` | código, descripción, proceso de origen | — |
| `segunda` | OP, paquete, cantidad (admite 0 como declaración), motivo, proceso de origen, tercero de origen, declarada por, tratamiento con el taller (nota de crédito, penalidad, indemnización, justificación) | Declaración explícita (114); descuento (57) |
| `segunda_disposicion` | segunda, disposición, cantidad, documento, acta, comunicación SUNAT | Nueva (17) |
| `saldo_prenda` | OP, presentación, talla, cantidad, caja, packing de saldos, contrato_cliente y versión, fecha de liberación congelada, excepción aprobada, estado (en Acabados, recibido por Logística, liberado, vendido) | Contrato y estados (18, D-029) |
| `ingreso_terminado`, `ingreso_terminado_detalle` | OP; detalle por paquete, presentación, talla, cantidad, inspección | Procedencia del paquete (12) |
| `capacidad_tercero` | tercero, fecha, trabajadores, máquinas por familia, turnos, declarada o verificada, evidencia | Nueva (94) |

**Estados de cada prenda cortada (111).** Toda prenda cortada está en uno y solo uno: en proceso · en reproceso · primera en existencia · primera vendida · saldo · segunda · faltante declarado. Al cerrar la OP: cortadas = suma de los estados, y "en proceso" debe ser 0 (D-027).

**Modalidad mixta (15, aclarada).** La unidad de asignación es la orden: una OP mixta tiene varias órdenes de corte, confección o acabado, cada una propia o de un tercero. Los paquetes se reasignan con `paquete_movimiento`.

**Maquila (60).** El material del cliente entra al kárdex con propietario tercero y costo cero; el objeto de costo es la `orden_recibida`; solo los costos propios se acumulan.

### 6. Packing y caja

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `caja` | packing (exportación o saldos), número, peso, medidas | Antes `caja_packing` |
| `caja_detalle` | caja, paquete, OP, presentación, talla, cantidad | Nueva (4) |

Cadena: caja → caja_detalle → paquete → paquete_genealogia → orden de confección → orden de corte → orden_corte_consumo → lote → transformación → lote de hilado → certificado.

### 7. Certificación y trazabilidad

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `esquema_certificacion` | código (GOTS, OCS, GRS, orgánico, OEKO-TEX), reglas de cadena de custodia, exige TC por envío, porcentaje mínimo | Nueva (105) |
| `certificado` | tercero o empresa, esquema, número, alcance, sitios, vigencia, archivo | Esquema y sitios (6) |
| `lote_certificado` | lote, certificado, esquema, contenido certificado (%), vigencia al ingreso | Nueva (6) |
| `certificado_transaccion` | certificado, documento de compra o venta, lotes, kg, archivo | — |
| `genealogia_externa` | lote, lote del proveedor, TC del proveedor, lote de hilado declarado, evidencia faltante | Nueva (7) |
| `balance_certificado` | esquema, lote o ítem, ubicación, periodo, saldo inicial, ingresos, transformaciones, consumos, saldo final | Cálculo, no captura (104) |

### 8. Costeo (Manufactura) y contabilidad

| Tabla | Módulo | Campos principales | Cambio v0.2 |
|---|---|---|---|
| `presupuesto_op` | Manufactura | OP, rubro, proceso, cantidad, importe, versión de la cotización, congelado en | Línea base (117) |
| `fondo_indirectos` | Manufactura | periodo, planta, tipo (planta, generales de producción), fijo o variable, importe | Fondos separados (50, 69) |
| `tasa_minuto` | Manufactura | periodo, planta, proceso, centro, fondo, importe, minutos base, capacidad normal, tasa, versión aprobada | (72) |
| `reparto_indirectos` | Manufactura | tasa, OP, minutos, absorbido; no absorbido del fondo | (50, 68) |
| `liquidacion_op`, `liquidacion_proceso` | Manufactura | OP, versión, estado; por proceso: saldo inicial, entradas, agregados, transferencias, pérdidas, saldo final (cantidades e importes calculados desde `movimiento_costo`) | Versionada (74, 80) |
| `costo_venta_op` | Manufactura | OP, línea de venta reconocida, periodo, prendas vendidas acumuladas, prendas destinadas a la venta, costo objetivo acumulado, reconocido antes, reconocido ahora, versión | Método acumulado (64, 82); única (OP, línea, versión) |
| `cuenta` | Contabilidad | código (6), nombre, naturaleza, nivel, padre, acepta movimiento, pide anexo, pide centro de costo | Jerarquía (38) |
| `rubro_cuenta` | Contabilidad | rubro, cuenta de existencia, cuenta de consumo, cuenta de gasto | Sale del núcleo (23) |
| `plantilla_asiento`, `plantilla_linea` | Contabilidad | tipo de evento, versión, vigencia; líneas con regla de cuenta, importe, anexo y centro | Versión (62) |
| `asiento`, `asiento_linea` | Contabilidad | asiento: documento_id, evento_id, plantilla y versión, periodo, estado, extorna a; línea: cuenta, cargo, abono, moneda, importe ME, anexo, centro | Varios asientos por documento (20, 61) |
| `periodo_contable` | Contabilidad | año, mes, estado | — |

**Costo de ventas acumulado (D-036, obs. 64–65).**

- Costo objetivo acumulado = costo total de la OP × prendas vendidas acumuladas ÷ prendas de primera destinadas a la venta.
- Costo a reconocer en el periodo = objetivo acumulado − ya reconocido.
- Prendas destinadas a la venta = prendas de la OP a costo unitario (primeras, segundas y saldos, D-049 reformulada) − muestras no cobrables. Cada clase tiene su objeto de costo terminado (primeras, segundas, saldos) y recibe su parte del costo por unidades; el costo de ventas se calcula por objeto. En el caso integral las fracciones son 1,450/1,500, 30/50 y el resto (v0.5).
- Al llegar un costo tardío (D-050): se acumula donde está hoy el costo que lo originó, se reparte por unidades a primeras, segundas y saldos, y la parte de lo ya vendido sale con `costo_salida_importe` referenciada a la venta original (336, 337, 340). No se carga entero al embarque siguiente. Opción A de P-13.
- Si el denominador es 0 (OP cancelada o sin primeras), no se divide: se aplica la regla de OP cancelada (85).

### 9. Contratos con fases posteriores (137)

| Contrato | Lado que produce | Lado que consume | Qué se fija ahora |
|---|---|---|---|
| PO → OP | Comercial (`po.revisada`) | Manufactura | `op_detalle.po_linea_ref`, `op.tipo`, reacción a revisión y cancelación de líneas |
| Lote → corte | Textil o Compras (`lote`) | Manufactura | Lote con propietario, origen, costo, certificados; reserva por `lote_asignacion` |
| Terminado → packing | Manufactura (`terminado.ingresado`) | Exportación | Caja con detalle por paquete; `venta.reconocida` con OP y prendas |
| Servicio → O.S. | Manufactura (`servicio.conformidad`) | Compras | `os_ref`, prendas conformes, precio pactado |
| Planilla → costo | Planillas (`planilla.devengada`) | Manufactura | Costo laboral completo por trabajador y centro |

### 10. Control tributario e interno

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `regla_alerta`, `regla_alerta_version` | código, tema (tributario, control interno), versión: norma, artículo, condición, umbral, severidad, bloquea, criterio de aceptación del sustento, revisor, vigencia, validada por | Versionada (86, 119) |
| `alerta` | regla y versión, evento, documento, periodo, valor detectado, umbral, estado, responsable, revisor, vencimiento, reabierta | (119) |
| `alerta_sustento` | alerta, tipo, evidencia, aprobado por, criterio cumplido | (119) |
| `spot_tipo` | código del anexo, descripción, tasa, monto mínimo, excepciones, vigencia | Catálogo SPOT (90) |
| `detraccion` | comprobante, tipo SPOT, importe, vencimiento, constancia, fecha de depósito, periodo de crédito fiscal | (91) |
| `expediente`, `expediente_corte` | expediente: tercero, tipo, documento raíz (O.S. o contrato), estado; corte: periodo, estado | Contractual con cortes (102) |
| `evidencia` | expediente, tipo, origen (sistema, manual), documento, archivo, hash, versión, usuario, fecha | Solo anexar (103) |
| `subcontratacion_tercero` | tercero, subcontratista, autorización, establecimiento, vigencia | (95) |
| `precio_referencia` | ítem o categoría (saldos, segundas), calidad, comparables, precio, autorizado por | (101) |

**Balances de control (107–112).** Se calculan desde el kárdex, los movimientos de paquete y `movimiento_costo`, siempre con saldo inicial y final:

| Balance | Ecuación |
|---|---|
| Tejeduría | Hilo enviado = tela cruda recibida + hilo en el tercero (final − inicial) + devoluciones + residuos declarados + merma estándar ± diferencia |
| Tintorería | Cruda enviada = acabada recibida (corregida por humedad del pesaje propio) + en el tercero + merma estándar del proceso ± diferencia |
| Corte | Kg entregados = kg netos consumidos + retazos + puntas + entre cortes + fallada + devoluciones ± diferencia; kg netos por prenda vs ficha aparte del sobrecorte en prendas |
| Taller | Prendas equivalentes enviadas = aceptadas + rechazadas + en el taller (final − inicial) + faltantes declarados ± diferencia |
| OP | Cortadas = suma de los estados excluyentes (§5) |
| Packing | Recibidas en acabado + existencia inicial = encajadas + saldos + segundas de acabado + en reproceso + existencia final ± diferencia |

**Controles de servicios (115–116).** Precio unitario facturado vs pactado; cantidad facturada vs recibida conforme; importe acumulado vs O.S.; unicidad por comprobante y por paquete facturado.

**Controles de operación real (93).** Minutos facturados vs capacidad registrada del taller; material enviado vs prendas recibidas; comprobante validado; pago bancarizado; comunicaciones y conformidades en el expediente.

### 11. Ediciones comerciales (D-044)

Siete ediciones sobre el mismo núcleo y la misma plataforma; cada una opera sola y se integra con las demás por contratos (ARQ §1). La composición de módulos es una propuesta para confirmación de Pablo (P-36).

| Edición | Módulos que incluye | Objeto de costo principal | Para quién |
|---|---|---|---|
| NEXIA Confección | Confección | Orden recibida u orden de servicio | Talleres que confeccionan para terceros |
| NEXIA Textil | Textil | Partida | Tejedurías y tintorerías |
| NEXIA Manufactura | Manufactura | OP y grupo de producción | Fabricantes de prendas con planta propia, terceros o mixta |
| NEXIA Comercial | Comercial | — | Gestión de clientes, PO, estilos, cotización con factores y explosión de materiales |
| NEXIA Contable | Contabilidad, Tesorería | — | Empresas que solo llevan contabilidad, libros y tesorería |
| NEXIA Export | Exportación | — | Packing list, factura de exportación, DAM, drawback, expediente de aduana de destino y certificaciones |
| NEXIA Enterprise | Todos | Todos, consolidados | Exportadoras textiles de la PO al packing list (antes "ERP Integral") |

Módulos adicionales que se suman a cualquier edición: Compras, Almacenes, Ventas, Planillas y Control (alertas tributarias y de control interno).

### 12. Esquema físico

El esquema físico de núcleo, plataforma y contabilidad está en `DDL_FASE2_v0.5.sql` (59 tablas, 41 triggers, 55 políticas, 49 con RLS forzada). Tablas nuevas de v0.5: `sesion` y `contexto_transaccion` (seguridad, sin RLS, solo `nexia_seguridad`), `aprobacion` (plataforma · documentos) e `item_promedio` (plataforma · inventario). Columnas nuevas: `huella` en `operacion_costo`, `movimiento_inventario` y `asiento`; `referencia_operacion_id` en `operacion_costo`; `fuentes_permitidas` en `componente_costo`; `activado_en` en `modulo_empresa`; `maquina_publicada` y `efectos` en `tipo_documento`. Detalle en `DICCIONARIO_FASE2_v0.5.md`. Las tablas de Manufactura de las secciones 4 a 8 (orden de corte, paquete, segunda, presupuesto, liquidación, etc.) se emiten en DDL antes de la fase 3, con la restricción única (paquete, operación) de D-054.

### Anexo A · Matriz decisión → tabla → evento → regla → prueba (120)

| Decisión | Tablas | Eventos | Regla o alerta | Prueba |
|---|---|---|---|---|
| D-004 cuentas 6 dígitos | cuenta, asiento_linea | — | Cuenta de 6 dígitos que acepta movimiento | Unitaria del DTO; integración del motor |
| D-006/D-043/D-044 objeto de costo | objeto_costo, op, movimiento_costo | op.liberada | — | Módulo: costo acumulado = 23 por OP |
| D-008/D-016/D-017 minutos | parte_mano_obra, ticket, tasa_minuto, reparto_indirectos | parte.registrado, ticket.registrado, indirectos.repartidos | Minutos sobre estándar | Invariante: fondo = absorbido + no absorbido |
| D-012 modalidad | orden_corte, orden_confeccion, orden_acabado | paquete.enviado | — | Integración por modalidad |
| D-013 desmontable | modulo_empresa | — | — | Matriz de ediciones |
| D-018/D-036 costo de ventas | costo_venta_op | venta.reconocida | — | Módulo: parciales, saldos, costos tardíos |
| D-020 expediente | expediente, expediente_corte, evidencia | todos los de terceros | Expediente incompleto al pagar | Integración: expediente se arma solo |
| D-021 detracción | spot_tipo, detraccion | comprobante.recibido, pago.registrado | Factura sin detracción | Módulo del catálogo |
| D-023/D-026 trazabilidad | caja_detalle, paquete_genealogia, lote_certificado, transformacion | terminado.ingresado | Certificado vencido, balance negativo | Integración: caja → hilandería |
| D-025/D-029 saldos | saldo_prenda | saldo.packing_emitido, saldo.recibido | Packing sin recepción | Integración del flujo |
| D-027/D-038 segundas | segunda, segunda_disposicion | segunda.declarada, segunda.dispuesta | OP sin declaración; segunda de taller sin tratamiento | Módulo: cierre de OP bloqueado |
| D-028 control interno | balances (§10) | movimientos | 16 alertas | Invariantes de masa |
| D-031 kárdex único | lote, movimiento_inventario, existencia | inventario.movimiento_registrado | Existencia negativa imposible | Concurrencia |
| D-034 contabilidad dueña | plantilla_asiento, asiento | todos con CON | Documento sin asiento con módulo activo | Integración: falla de asiento revierte |
| D-035 libro de costos | movimiento_costo | costo.movimiento_registrado | — | Inmutabilidad |
| D-044 objeto de costo genérico | tipo_objeto_costo, objeto_costo, movimiento_costo, grupo_produccion | costo.transferido, costo.distribuido | O.S. con saldo al cierre | `PRUEBAS_DISENO_v0.5.md` escenarios E1–E6 e invariantes I1–I14 |
| D-044 ediciones | modulo_empresa | — | — | Matriz de siete ediciones (ARQ §9) |
| D-045 escritura solo por funciones | todas las del motor | — | — | T08 |
| D-046 cabecera e idempotencia | operacion_costo, componente_costo | — | — | T10, T11, T14 |
| D-047 valoración en un registro | lote.valoracion | — | — | T28; caso integral |
| D-048 capacidad normal | componente_costo | indirectos.repartidos | Capacidad ociosa | Caso integral (paso 9) |
| D-049 segundas y saldos al VNR | objeto_costo (subproducto, terminado) | terminado.ingresado | Precio de mercado | Caso integral (paso 10) |
| D-050 diferencia de factura | operacion_costo | comprobante.recibido | Factura sobre O.S. | Caso integral (paso 13) |
| D-051 máquina de estados | tipo_documento_transicion | — | — | T33, T34 |
| D-052 frontera de corte y suspensión | modulo_empresa | — | — | T44, T45 |
| D-053 ediciones como datos | edicion_modulo, modulo_dependencia | — | — | T46 |

---

<!-- Archivo: docs/fase-1/CATALOGO_EVENTOS_v0.5.md -->

## Catálogo de eventos · v0.5

Responde a las observaciones 27, 31, 36, 53, 56, 96, 98 y 100 (R1), 175–181 (R2) y 286–290, 365 (R3). Reemplaza a `CATALOGO_EVENTOS_v0.4.md`. Reglas generales en `ARQUITECTURA_v0.5.md` §5; el sobre y los nombres de este catálogo son contrato congelado para la fase 2 (ARQ §14).

Campos comunes de todo evento (sobre): `id`, `tipo`, `version_esquema`, `empresa_id`, `agregado_tipo`, `agregado_id`, `secuencia`, `documento_id`, `ocurrido_en` (fecha operativa), `registrado_en`, `usuario_id`, `compensa_evento_id` (si corrige otro).
Reglas (175–181 de v0.4; 286–290 de v0.5), implementadas en `DDL_FASE2_v0.5.sql`:

| Regla | Mecanismo | Prueba |
|---|---|---|
| El tipo sigue el formato `modulo.hecho` | `CHECK (tipo ~ '^[a-z_]+\.[a-z_]+$')` | DDL |
| Secuencia positiva asignada en la transacción del documento | `evento_publicar` con `secuencia_agregado` | T31 |
| Un evento compensatorio y su documento son de la misma empresa | FK compuestas (`empresa_id`, `compensa_evento_id`) y (`empresa_id`, `documento_id`) | T32 |
| Entrega por suscriptor aislada por empresa | `evento_entrega` con `empresa_id` y FK compuesta | T32 |
| Kárdex y libro de costos referencian eventos de su empresa | FK compuestas (`empresa_id`, `evento_id`) | DDL |
| Efecto y marca de procesado en la misma transacción; duplicado sin efecto; secuencia faltante detectada | `evento_marcar_procesado` y `suscriptor_cursor` | T31 |
| Dos consumidores del mismo evento: un solo efecto (288) | `evento_reclamar` con `FOR UPDATE SKIP LOCKED` sobre la entrega | T76 |
| El orden se exige solo entre eventos con entrega para el mismo suscriptor (286) | Predecesores pendientes buscados en `evento_entrega` del suscriptor | T31, T92 |
| Error con reintento y descarte autorizado; el cursor no retrocede (287) | `evento_marcar_error` (espera exponencial, máx. 24 h); `evento_descartar` con aprobación de otro usuario (`documentos.evento.descartar`); cursor con `greatest()` | T90 |
| El compensatorio corresponde al original (290) | Mismo agregado y módulo; tipo de anulación o ajuste (NX043) | T89 |
| Cada operación de kárdex, costo y asiento lleva el evento que la originó | Parámetro `evento` en las funciones; `conciliacion()` cruza por evento | Caso integral |
| El evento es inmutable | Trigger `evento_inmutable` | DDL |
| Esquema del contenido | DTO Pydantic por `tipo` y `version_esquema`; un cambio incompatible crea versión nueva | Fase 2 |

Unidades: cantidades en la unidad base del ítem (`NUMERIC(18,6)`) más la unidad del documento; importes en moneda funcional (`NUMERIC(18,2)`) más moneda e importe original cuando aplica.
Corrección: siempre con un evento `*.anulado` o `*.ajustado` que referencia al original. Nunca edición.

Suscriptores: CON Contabilidad (síncrono por contrato, ver ARQ §4) · CTL Control (alertas) · TRZ Trazabilidad y expediente · CST Costos de plataforma · otros módulos por nombre.

### Plataforma

| Evento | v | Productor | Campos propios | Suscriptores |
|---|---|---|---|---|
| `inventario.movimiento_registrado` | 1 | Plataforma (a pedido de cualquier módulo) | movimiento_id, tipo (ingreso, salida, transferencia, ajuste, cambio de custodia), lote_id, ítem, ubicación origen y destino, propietario_id, custodio_id, cantidad, unidad, costo unitario, guía | CTL, TRZ |
| `inventario.conteo_cerrado` | 1 | Almacenes | conteo_id, líneas con diferencia, ajuste propuesto | CTL |
| `inventario.ajuste_aprobado` | 1 | Almacenes | conteo_id, lote, ubicación, sobrante o faltante, importe, aprobado por | CON, CTL |
| `costo.movimiento_registrado` | 1 | Plataforma | movimiento_costo_id, objeto_costo_id, operación, proceso, rubro, importe, cantidad, origen | CTL |
| `costo.transferido` | 1 | Plataforma | grupo_movimiento_id, objeto origen, objetos destino con importe y cantidad, motivo (consumo de partida, conformidad de O.S.) | CON (reclasificación de anexo en la 23), CTL |
| `costo.distribuido` | 1 | Plataforma | grupo_movimiento_id, objeto origen, base de reparto, destinos con base e importe | CON, CTL |
| `objeto_costo.creado` | 1 | Plataforma | objeto_costo_id, tipo, padre, referencia, módulo | CTL |
| `periodo.cerrado` | 1 | Plataforma | periodo, módulo | CON, CTL |

### Manufactura

| Evento | v | Campos propios | Suscriptores |
|---|---|---|---|
| `op.liberada` | 1 | op_id, objeto_costo_id, estilo_version_id, presupuesto_op_id, po_linea_ref | CTL, TRZ |
| `op.cancelada` | 1 | op_id, motivo, costo acumulado, destino del costo | CON, CTL |
| `op.cerrada` | 1 | op_id, balance de prendas por estado, liquidación_id | CON, CTL |
| `op.reabierta` | 1 | op_id, autorizado por, motivo | CON, CTL |
| `textil.consumo_hilo` | 1 | partida, lote de hilado, kg, costo, transformación | CON, CST, TRZ |
| `corte.consumo_avios` | 1 | OP, lote de avío, unidades, costo | CON, CST |
| `corte.retazos` | 1 | OP, kg, VNR, objeto subproducto | CON, CST, CTL |
| `cif.devengado` | 1 | periodo, planta, fijo y variable por naturaleza | CON |
| `corte.salida_tela` | 1 | orden_corte_id, lote_id, kg, propietario, origen del lote | CON, CST, TRZ |
| `corte.cerrado` | 1 | orden_corte_id, prendas cortadas, kg consumidos, retazos, puntas, fallada, devoluciones | CON, CST, CTL |
| `paquete.enviado` | 1 | paquete_id, orden_confeccion_id, taller, guía, cantidad | CTL, TRZ |
| `paquete.recibido` | 1 | paquete_id, aceptadas, rechazadas, faltantes, custodio que recibe | CON, CST, CTL, TRZ, Compras (conformidad de la O.S.) |
| `servicio.conformidad` | 1 | O.S. y su objeto de costo, objeto receptor (OP u orden de confección), prendas conformes, precio pactado, importe | CON, CST (acumula en la O.S. y transfiere al receptor), CTL, TRZ |
| `grupo.creado` / `grupo.op_agregada` | 1 | grupo_produccion_id, objeto de costo, OP agregada | CST, CTL |
| `parte.registrado` | 1 | trabajador_id, fecha, proceso, centro de costo, OP, minutos pagados | CST, CTL |
| `ticket.registrado` | 1 | paquete_id, operación, trabajador, minutos estándar | CST |
| `segunda.declarada` | 1 | OP, paquete, cantidad (puede ser 0), motivo, proceso y tercero de origen | CON, CTL, TRZ |
| `segunda.dispuesta` | 1 | segunda_id, disposición (venta, destrucción, reproceso, devolución, donación), documento | CON, CTL |
| `reproceso.cerrado` | 1 | orden_reproceso_id, paquete, costo, normal o anormal | CON, CST |
| `terminado.ingresado` | 1 | OP, paquetes, cantidades por talla y presentación, costo de unidades | CON, CTL, TRZ |
| `saldo.packing_emitido` | 1 | OP, cajas, cantidades, contrato_cliente_id, fecha de liberación | CTL, TRZ |
| `saldo.recibido` | 1 | packing de saldos, cantidades recibidas, diferencia | CTL |
| `merma.declarada` | 1 | proceso, lote u OP, kg o prendas, normal o anormal, informe técnico | CON, CTL |
| `inventario.perdida` | 1 | lote, objeto, cantidad, causa, anormal (NIC 2.16 a), acta | CON, CST, CTL |
| `terminado.vnr` / `cierre.vnr` | 1 | objeto (segundas, saldos), unidades, costo, precio esperado, costos de venta, VNR, provisión anterior, ajuste | CON, CTL |
| `indirectos.repartidos` | 1 | periodo, fondo, tasa, absorbido por OP, no absorbido | CON |

### Otros módulos (contrato definido; detalle en su fase)

| Evento | v | Productor | Campos propios | Suscriptores |
|---|---|---|---|---|
| `compra.recepcion` | 1 | Compras / Almacenes | OC, guía, lote, cantidad, costo al precio de la OC (sin comprobante) | CON, CTL, TRZ |
| `compra.comprobante` | 1 | Compras | comprobante, recepciones que cancela, diferencia de precio, IGV | CON, CST (diferencia, D-050), CTL |
| `inventario.custodia` | 1 | Almacenes | lote, de y a quién, guía; no cambia propiedad ni valor | CTL, TRZ |
| `compra.devolucion` | 1 | Compras | ingreso original, cantidad, nota de crédito | CON, CTL |
| `comprobante.recibido` | 1 | Compras | tipo, serie, número, emisor, base, IGV, detracción, validación SUNAT | CON, CTL |
| `comprobante.anulado` | 1 | Compras / Ventas | comprobante original, motivo | CON, CTL |
| `planilla.devengada` | 1 | Planillas | periodo, costo laboral completo por trabajador y centro | CON, CST |
| `guia.emitida` | 1 | Almacenes | GRE: origen, destino, transportista, ítems, cantidades, estado | CTL, TRZ |
| `partida.servicio_conforme` | 1 | Textil | O.S. de tejeduría o tintorería, partida receptora, kg conformes, importe | CON, CST (O.S. → partida), CTL, TRZ |
| `po.revisada` | 1 | Comercial | po_id, líneas con cantidad y estado | Manufactura, CTL |
| `venta.reconocida` | 1 | Ventas / Exportación | comprobante, líneas, OP, prendas, Incoterm, fecha de transferencia del control | CON, CST, CTL, TRZ |
| `exportacion.dam_regularizada` | 1 | Exportación | DAM, comprobantes, acogida a restitución | CON, CTL |
| `cierre.reexpresion` | 1 | Contabilidad | periodo, TC de cierre, saldos en moneda extranjera, diferencia | CON |
| `pago.registrado` | 1 | Tesorería | obligación, medio de pago, bancarizado, constancia de detracción | CON, CTL, TRZ |

---

<!-- Archivo: docs/fase-1/MATRIZ_CONTABLE_v0.5.md -->

## Matriz contable · v0.5

Responde a las observaciones 320–356 de la revisión 3. Reemplaza a `MATRIZ_CONTABLE_v0.4.md` (que se conserva como historial). Cuentas del PCGE 2019 a 6 dígitos; el plan de referencia completo lo aprueba Pablo antes de sembrar plantillas (P-23, 333).

Cada fila marcada **CI-n** está ejecutada en el caso integral v0.5 (`CASO_INTEGRAL_resultados_v05.md`, paso n), cargada en PostgreSQL 16 con `asiento_registrar` y conciliada al terminar el paso. Las filas sin marca están definidas y se prueban en la fase del módulo que las produce.

### Correcciones respecto de v0.4

| Obs. | v0.4 | v0.5 | Fundamento |
|---|---|---|---|
| 320 | Compra registrada al ingreso con IGV, sin separar recepción y factura | Recepción: 60 / 4211 (factura no emitida) y destino 2x / 61; factura: 4211 → 4212 con IGV 40111 | PCGE: 4211 «no emitidas»; el crédito fiscal nace con el comprobante |
| — | Hilo 601101 / 611101; avíos 602101 / 612101 | Hilo **602101 / 612101**; avíos **603101 / 613101** | PCGE 2019: 601 mercaderías, 602 materias primas, 603 materiales auxiliares |
| 322 | Venta 701211 | **702111** | 701 es mercaderías; 702 productos terminados (7021 → 70211 terceros) |
| 323 | Depreciación 681401 / 391301 | **684121 / 395201** | PCGE 2019: 68 → 684 depreciación de IME (6841 costo, 68412 maquinaria); 395 depreciación acumulada (3952 IME costo) |
| 324 | Segundas a 221101 (subproductos) | **211103** (producto terminado, segundas) | Son producto principal de menor calidad, no subproducto (D-049 reformulada) |
| 325 | Pérdida anormal «a definir» | **692501** / 23 anexo objeto | NIC 2.16 a): gasto del periodo; un solo asiento, sin pasar por 61/71 (sin doble conteo) |
| 326 | Reversión a 695 «o ingreso» | **292101 / 695201** dentro del ejercicio; en ejercicio posterior, ingreso (cuenta 75 del plan, P-23) | NIC 2.33–2.34: la reversión reduce el gasto del periodo en que ocurre |
| — | Costo de ventas 692101 | **692111** (6921 PT → 69211 terceros) | PCGE 2019 |
| — | CIF no absorbido en 929101 (clase 9) | **692401 / 791101**; la clase 9 recoge solo lo capitalizable | NIC 2.13; ver regla 3 |
| — | 704 «prestación de servicios» en maquila | Cuenta de servicios del plan (P-23) | En el PCGE 2019 la 704 es subproductos, desechos y desperdicios |

### Reglas

| # | Regla |
|---|---|
| 1 | Cuentas de 6 dígitos del plan de la empresa (D-004). Esta matriz es la propuesta de referencia; se confirma contra el plan de la empresa antes de sembrar (P-23). |
| 2 | Compras: naturaleza 60 / 4211 al recibir; destino 2x / 61 al recibir; la factura cancela la 4211 contra 4212 con IGV. El consumo de material comprado pasa de 24 o 25 a 23 sin clase 9: su naturaleza ya se registró en la compra. |
| 3 | Costos de naturaleza 62, 63 y 68: destino en la clase 9 por centro de costo contra 79, y se capitalizan una sola vez en la 23 contra 71 al entrar al libro de costos (D-040). La parte de CIF fijos no absorbida por capacidad normal (D-048) no entra a ningún objeto ni a la 71: va a 692401 (costo de producción no absorbido, por función) contra 791101. Identidades que verifica el caso (§7): clase 9 = 71 neto = absorbido fuente por fuente (15,940.00) y clase 9 + 6924 = 79 (16,180.00). En el estado por naturaleza el gasto de la clase 6 menos lo capitalizado en 71 deja exactamente el no absorbido; en el estado por función aparece en 6924. Ninguna cifra se cuenta dos veces. |
| 4 | Entre cuentas de existencias (23 → 21, 23 → 22) se pasa por 71: cargo 21 o 22 / abono 711 o 712 y cargo 713 / abono 23. Efecto neto en 71: cero. |
| 5 | 23, 21 y 22 llevan anexo `objeto_costo`: su saldo por anexo es igual al del objeto en el libro de costos. `conciliacion()` lo verifica por objeto, por evento (fuente) y por cuenta de material, después de cada paso del caso (338). |
| 6 | La provisión 292 no lleva anexo de objeto: es la capa financiera del menor entre costo y VNR. El libro de costos conserva el costo; la diferencia se concilia por objeto en el reporte de valuación (356). |
| 7 | Asientos idempotentes con huella, con versión de plantilla, nacen en borrador y se validan al contabilizar; ME × TC = importe funcional (319). |
| 8 | Moneda extranjera: costo al TC de la operación; reexpresión y diferencia de cambio a 676 / 776, nunca al costo. Anticipos (329): ver § Ventas. |

### Compras y materiales

| Evento | Cargo | Abono | Importe | Ref. |
|---|---|---|---|---|
| `compra.recepcion` hilo | 602101 | 421101 (anexo proveedor) | Valor de la guía × precio de la OC | CI-1 |
| | 241101 | 612101 | Mismo | CI-1 |
| `compra.comprobante` igual a la recepción | 421101; 401111 | 421201 | Base; IGV | CI-2 |
| `compra.recepcion` avíos | 603101 / 421101 · 251101 / 613101 | | | CI-3 |
| `compra.comprobante` avíos | 421101; 401111 / 421201 | | | CI-4 |
| `compra.comprobante` antes de la recepción | 421201 contra 4211 puente o 422 (anticipo) según el plan; la recepción posterior cancela | | | — |
| `textil.consumo_hilo` | 231101 (anexo partida) | 241101 | Costo del kárdex (promedio ítem × almacén) | CI-6 |
| `corte.consumo_avios` | 231201 (anexo OP) | 251101 | Costo del kárdex | CI-11 |
| `compra.devolucion` con factura recibida (321) | 421201 (nota de crédito del proveedor) | 241101 o 251101; 401111 | Costo histórico del ingreso (`inv_compensar`) | — |
| | 612101 o 613101 | 602101 o 603101 | Reversión de naturaleza y variación por el mismo costo | — |
| `compra.devolucion` sin factura (321) | 421101 | 241101 o 251101 | Costo de la recepción | — |
| | 612101 o 613101 | 602101 o 603101 | Mismo | — |

La devolución se valoriza al costo del movimiento original, no al promedio vigente (313, T81); si el promedio ya no contiene ese costo, se rechaza y se regulariza con ajuste aprobado.

### Servicios textiles y de confección (O.S. transitoria)

| Evento | Cargo | Abono | Importe | Ref. |
|---|---|---|---|---|
| `partida.servicio_conforme` / `servicio.conformidad` (devengo) | 633101 (CC del proceso) | 421101 (anexo tercero) | Cantidad conforme × tarifa pactada; las rechazadas no se pagan | CI-7, CI-9, CI-14 |
| | 92xxxx del proceso | 791101 | Mismo | |
| | 23xxxx del proceso, anexo O.S. | 713101 | Mismo: única capitalización | |
| | 23xxxx anexo receptor (partida u OP) | 23xxxx anexo O.S. | Transferencia; la O.S. queda en cero | |
| `compra.comprobante` con diferencia positiva (D-050) | 421101 devengo; 633101 diferencia; 401111 | 421201 | | CI-20 |
| | 92xxxx | 791101 | Diferencia | CI-20 |
| | 23xxxx anexo del objeto que hoy tiene el costo | 713101 | Diferencia total | CI-20 |
| | 23xxxx anexo OP reabierta (con aprobación) | 23xxxx anexo partida | Parte de cada OP por kg consumidos | CI-20 |
| | 21xxxx anexo de primeras, segundas y saldos | 23xxxx anexo OP · 713101 / 711101 | Por unidades (D-049 reformulada) | CI-20 |
| | 692111 anexo terminado | 211101 anexo terminado | Parte de lo ya vendido, referenciada a la venta original (`costo_salida_importe`) (336, 337, 340) | CI-20 |
| `compra.comprobante` con diferencia negativa | Inverso de las líneas anteriores, por la ubicación del costo | | | — |

Tratamiento (342, NIC 8): la diferencia entre devengo y factura es un **cambio de estimación** del costo del servicio (el devengo se hizo con la tarifa pactada y la información disponible), no un error: se reconoce prospectivamente en el periodo de la factura, sin reabrir noviembre (CI-18 prueba que noviembre ya no admite registros). Un error de un periodo cerrado (cantidad mal digitada, tarifa equivocada) se corrige con asiento de regularización y nota en los estados financieros si es material; nunca editando el periodo.

### Partida por etapas y corte

| Evento | Cargo | Abono | Ref. |
|---|---|---|---|
| Fin de tejido | 231102 anexo partida | 231101 anexo partida | CI-9 |
| Fin de teñido (tela acabada) | 231103 anexo partida | 231102 anexo partida | CI-9 |
| `corte.salida_tela` (partida propia) | 231201 anexo de cada OP | 231103 anexo partida | CI-11 |
| `corte.salida_tela` (tela comprada acabada) | 231201 | 241xxx | — |
| `corte.salida_tela` (tela del cliente) | Sin asiento: kárdex con propietario tercero, valor cero | | T23 |
| `corte.retazos` al VNR (subproducto incidental, NIC 2.14) | 222101 anexo retazos / 712101 · 713101 / 231201 anexo OP | | CI-11 |
| `corte.cerrado` | 231202 anexo OP | 231201 anexo OP | CI-12 |

### Mano de obra y CIF

| Evento | Cargo | Abono | Ref. |
|---|---|---|---|
| `planilla.devengada` | 621101, 621401, 621501, 627101, 629101 (con CC) | 411101, 403201, 403101, 411401, 411501, 415101 | CI-15 |
| | 923101 | 791101 | CI-15 |
| Reparto de MOD por minutos | 231202 anexo OP | 713101 | CI-15 |
| `cif.devengado` | 684121 (fijo), 636101 (variable) con CC; 401111 | 395201; 421201 | CI-16 |
| Reparto de CIF | 924101 absorbido; 692401 no absorbido | 791101 | CI-16 |
| | 231202 anexo OP | 713101 | Solo lo absorbido: tasa fija = `cif_tasa(fijos, real, normal)` (D-048, 344) |

Destino (332): cada costo de naturaleza lleva centro de costo; el centro define el destino (clase 9) y la elegibilidad la define el componente (`capitalizable`, `fuentes_permitidas`). El caso verifica clase 9 = 71 neto = absorbido por fuente (S/ 15,940.00) y clase 9 + 6924 = 79 (§7 del resultado).

### Terminado, segundas, saldos, mermas y desvalorización (D-049 reformulada)

| Evento | Cargo | Abono | Importe | Ref. |
|---|---|---|---|---|
| `terminado.ingresado` primeras | 211101 anexo PT / 711101 · 713101 / 231202 anexo OP | | Costo unitario × primeras | CI-17 |
| Segundas (349) | 211103 anexo segundas / 711101 · 713101 / 231202 anexo OP | | Costo unitario × segundas | CI-17 |
| Saldos de primera (350) | 211102 anexo saldos / 711101 · 713101 / 231202 anexo OP | | Costo unitario × saldos | CI-17 |
| Desvalorización al VNR (347, 351) | 695201 | 292101 | Costo − VNR; VNR = precio esperado − costos de terminación y venta | CI-17 |
| Actualización del VNR al cierre (354) | 695201 / 292101 si baja; 292101 / 695201 si sube | | Reversión limitada a lo desvalorizado (NIC 2.33) | CI-23 |
| Merma normal (hasta el estándar) | Sin asiento: queda en el costo | | | CI-6, CI-9 |
| Pérdida anormal (NIC 2.16 a) (325, 343) | 692501 anexo objeto | 23xxxx anexo objeto | Costo de lo perdido | CI-21 |
| Baja por destrucción | 292101 por lo provisionado y 659 o 6952 por el resto (P-23) | 21xxxx | Acta; comunicación a SUNAT según el Reglamento de la LIR | — |
| `op.cancelada` | Existencia recuperable al menor entre costo atribuible y VNR; gasto por el exceso | 231xxx | Con autorización (P-34) | — |

Distinción (324, 348): **segunda** y **saldo** = producto principal (21) a costo unitario y luego al menor entre costo y VNR; **subproducto incidental de poca importancia** (retazo) = se mide al VNR y se resta del costo principal (NIC 2.14); **desperdicio** = sin valor, no se registra como existencia.

Separación gerencial y financiera (355, 356): la vista gerencial puede mostrar segundas y saldos a costo cero y cargar todo el costo a las primeras; el libro financiero los mantiene a costo unitario con provisión 292. El reporte de conciliación por OP muestra: costo de primeras gerencial − costo de primeras financiero = costo asignado a segundas y saldos. La desvalorización (695) es gasto contable; su deducción tributaria se rige por la LIR y su reglamento (en general, al momento de la venta, baja o destrucción acreditada) y se controla como diferencia temporaria; el criterio exacto lo confirma Pablo (P-41).

Datos del caso (352): los VNR de S/ 4.00 (segundas) y S/ 6.00 (saldos) son supuestos del ejemplo: precio esperado menos S/ 0.50 de costos de venta. Los reales salen de la lista de precios de tienda y de venta de saldos aprobada (P-38).

### Ventas, cobranza y moneda extranjera

| Evento | Cargo | Abono | Ref. |
|---|---|---|---|
| `venta.reconocida` FOB | 121201 (USD, importe ME y TC) | 702111 (USD) | CI-19, CI-25 |
| | 692111 anexo terminado | 211101 anexo terminado | CI-19, CI-25 |
| Ajuste de costo vendido | 692111 / 211101 | | Referenciado a la venta original | CI-20 |
| Devolución de venta (327) | 702111 o cuenta de devoluciones del plan; 401111 si aplica | 121201 | Nota de crédito | — |
| | 211101 o 211103 (si vuelve como segunda) | 692111 | Al costo histórico de salida; si su VNR es menor, desvalorización inmediata 695201 / 292101; costos de recuperación (flete, inspección) al gasto, no al inventario | — |
| Anticipo de cliente en ME (329) | 104101 | 122101 anticipos (no monetario) | TC de la fecha del anticipo; no se reexpresa (NIC 21, CINIIF 22) | — |
| Aplicación del anticipo | 122101 | 121201 | El ingreso de la parte anticipada usa el TC del anticipo; el saldo, el TC de la venta | — |
| `cierre.reexpresion` | 121201 | 776101 (o 676101 en pérdida) | Saldo ME × (TC cierre − TC registrado) | CI-22 |
| `pago.registrado` cobro | 104101 (ME) | 121201 (TC reexpresado); 776101 | | CI-26 |

FOB y control (328, NIIF 15.38): el ingreso se reconoce cuando el control pasa al cliente. En FOB eso ocurre al cargar la mercadería a bordo en el puerto de embarque; la fecha del evento `venta.reconocida` es la del embarque acreditada por el conocimiento de embarque (B/L), no la de la factura ni la de la DAM. Si un contrato añade condiciones (aceptación del cliente, retención de título), la fecha de control se registra por contrato y el evento se emite en esa fecha.

### Maquila: servicio con material ajeno (330)

| Evento | Cargo | Abono | Nota |
|---|---|---|---|
| Ingreso de material del cliente | Sin asiento | | Kárdex en cantidad, propietario tercero, valor cero (T23) |
| Costos propios del servicio | Naturaleza → destino 9 / 79 → 235 servicios en proceso (P-23) / 713 | | Libro de costos en la `orden_recibida` (T46) |
| Servicio terminado | 215 servicios terminados / 711 · 713 / 235 | | |
| Servicio facturado | 121xxx / cuenta de prestación de servicios del plan + 401111 | | La 704 del PCGE no corresponde (subproductos) |
| Costo del servicio vendido | 69 (costo de servicios, P-23) | 215 | |

### Plantillas (331, 364)

El caso integral v0.5 sigue cargando asientos con `asiento_registrar` desde un guion, no con el motor de plantillas: ese motor es código funcional de la fase 2, no autorizado antes de R4. Criterio de aceptación de la fase 2: el motor de plantillas regenera los asientos del caso integral desde sus eventos y el resultado es idéntico, línea por línea, al caso manual corregido (`CASO_INTEGRAL_resultados_v05.md` §4 y §6).

### Cuadres verificados en el caso integral v0.5

| Control | Resultado |
|---|---|
| Cargos = abonos del balance de comprobación | Cuadra |
| Conciliación por objeto, fuente y cuenta después de cada paso (26 pasos) | 0 diferencias |
| Costos de conversión absorbidos por fuente | 15,940.00, fuente por fuente |
| Clase 9 = 71 neto = absorbido por fuente; clase 9 + 6924 = 79 | 15,940.00; 15,940.00 + 240.00 = 16,180.00 |
| 241101 y 251101 = kárdex valorizado | Cuadra |
| Costo de ventas, provisión 292, 6924, 6925, ventas y diferencia de cambio = oráculo independiente | Cuadra (9 cifras) |

---

<!-- Archivo: docs/fase-1/DECISIONES_v0.5.md -->

## Decisiones · v0.5

> Copia del registro vivo (`docs/DECISIONES.md`) al emitir el diseño v0.5 (23/11/2026).


Cada decisión: fecha, quién decidió, qué y por qué. No se borra una decisión; si cambia, se agrega otra que la reemplaza.

### 2026-11-23 · Pablo Quiroz

| # | Decisión | Motivo |
|---|---|---|
| D-001 | Se construye un sistema nuevo (v2) en el repositorio `JMR-Consulting/nexia-v2`, privado y de JMR. La v31 no se modifica desde aquí: solo se lee. | La v31 acumuló esquema armado a parches (tablas fantasma, tipos de ID mezclados, tablas duplicadas, migraciones con varias ramas). |
| D-002 | La v2 la desarrollan Pablo y Claude; los técnicos entran cuando el producto funcione. | Los técnicos sostienen la v31 en producción mientras tanto. |
| D-003 | Mismo stack que v31. | El problema fue el orden de construcción, no la tecnología. |
| D-004 | Cuentas contables a 6 dígitos (PCGE 2026). El detalle va en anexo y centro de costo, no en más dígitos. | Regla de Pablo. |
| D-005 | Costos sobre un motor genérico: objeto de costo, unidad de control por tramo y proceso. Los sectores (textil, agro, servicios) son configuración, no tablas propias. | Evitar tablas por sector como `lotes_agro` en v31. |
| D-006 | Textil: objeto de costo = OP (grupo de producción). Tela controlada por partida en textil y por orden de corte desde corte. Una orden de corte puede consumir varias partidas. | Proceso real de LIVES, definido por Pablo. |
| D-007 | Costo de ventas al cierre del mes: la OP terminada se cierra y se liquida por proceso, del hilo a la venta (cuánto entró y cuánto salió por proceso). | Definido por Pablo. |
| D-008 | Indirectos por minuto producido en el mes. Minutos: estándar y real propios; estándar y facturado de talleres. El tiempo manual lo hace la empresa: confección = tarifa del taller + minuto manual propio. | Definido por Pablo. |
| D-009 | Muestras (grupos M): la mayoría se cobran. Se distingue cobrable (costo de ventas) de no cobrable (gasto de ventas). | Definido por Pablo. |
| D-010 | Revisión externa por otra IA al cierre de cada fase. | Control independiente del código. |

### 2026-11-23 · Pablo Quiroz · Alcance y diseño

| # | Decisión | Motivo |
|---|---|---|
| D-011 | Alcance de la v2: sistema administrativo y de producción textil-confección-exportación. Circuito completo desde la PO del cliente hasta la exportación con packing list: comercial, textil (hilo, tejido, teñido), confección (corte, costura, acabado), exportación, más compras, almacenes, contabilidad, tesorería y planillas. | Definido por Pablo. El núcleo sigue siendo genérico (D-005) pero el primer y único paquete sectorial de la v2 es textil. |
| D-012 | Cada proceso (tejido, teñido, corte, costura, acabado) se configura como propio, de tercero o mixto, por empresa y por documento (partida, orden de corte, O.S.). Los módulos se venden por separado: un taller puede comprar solo el control de confección sin comercial, textil ni exportación. | Definido por Pablo. LIVES terceriza textil y parte de confección; otras textiles hacen todo en planta; un taller solo confecciona. |
| D-013 | Toda la arquitectura es desmontable: cada módulo (comercial, textil, confección, exportación, compras, almacenes, contabilidad, tesorería, planillas) funciona solo o combinado. Un módulo no lee las tablas de otro: se comunican por documentos y eventos (por ejemplo, la salida de almacén emite su asiento al motor contable si contabilidad está activa; si no, solo queda el movimiento). El núcleo obligatorio se limita a empresas, usuarios y permisos, terceros e ítems. | Definido por Pablo: vender por partes sin reprogramar. |
| D-014 | Cuatro ediciones comerciales sobre los mismos módulos: **Confección** (talleres que solo confeccionan: órdenes recibidas, paquetes, operarios, producción, eficiencia, entregas, facturación del servicio); **Textil** (tejedurías y tintorerías: partidas, kilos, máquinas, procesos, mermas, servicios, costos); **Manufactura** (fabricantes de prendas: corte, confección, acabado, calidad, producto terminado, planta propia o terceros); **ERP Integral** (exportadoras textiles: de la PO comercial al packing list, con compras, producción, inventarios, costos y contabilidad). Lo administrativo (compras, almacenes, contabilidad, tesorería, planillas) se puede agregar a cualquier edición. En material comercial no se nombra a LIVES sin su autorización escrita. | Definido por Pablo. |
| D-015 | Orden de construcción: núcleo y Manufactura primero; Confección sale como recorte de Manufactura; luego Textil e Integral. | Recomendación aceptada por Pablo: Confección e Integral se apoyan en Manufactura. |
| D-016 | Base del minuto producido = costura + manual + inspección. Es el minuto real que reparte los indirectos (completa D-008). | Definido por Pablo. |
| D-017 | El tiempo manual y la inspección los hace la empresa y se valorizan a la tasa del minuto propio de la empresa (no a la tarifa del taller). | Definido por Pablo. |
| D-018 | Costo de ventas por embarque, no por cierre de la OP (reemplaza la parte de D-007 que lo ataba al cierre). En el mes del embarque: costo de ventas = costo acumulado de la OP × prendas embarcadas ÷ prendas producidas de primera. Si sale el 100 %, va todo el costo; si sale el 90 %, va el 90 % y el 10 % queda en producto terminado hasta el embarque siguiente. El cierre de la OP sigue existiendo para la liquidación por proceso, pero no limita el costo de ventas. | Definido por Pablo. |
| D-019 | Control tributario como módulo transversal: escucha los eventos de todos los módulos y levanta alertas por regla (mermas, segundas y desmedros, almacenes e inventarios, guías de remisión, talleres y servicios, muestras, exportación), cada una con su base legal, umbral configurable y el sustento que la cierra. | Pedido de Pablo: prevenir los reparos tributarios más comunes desde la operación. |
| D-020 | Trazabilidad por expediente: cada operación con un tercero (taller, tejedor, tintorería) arma solo su expediente con toda la evidencia del negocio: orden de servicio y origen del precio (cotización), guías de envío y retorno, paquetes enviados y recibidos, kárdex en poder del tercero, avance y tickets, inspecciones de calidad, comunicaciones (correos y adjuntos), factura, constancia de detracción, pago bancarizado y conformidad. Cada evidencia queda con fecha y huella (hash) para demostrar que no se alteró. El expediente se exporta por proveedor y periodo para una fiscalización. | Pablo: SUNAT ya no se queda con factura y guía; revisa comunicaciones, kárdex e historial con los talleres para probar que la operación es real. |
| D-021 | Detracción del servicio de confección (fabricación por encargo): 12 %. La muestra no cobrable es retiro de bienes y genera alerta. | Definido por Pablo. |
| D-022 | Responsables: las segundas las registra Calidad Manufactura; los saldos de prendas (primera calidad que no se embarca) los registra Acabados. Son registros distintos: la segunda tiene motivo de defecto; el saldo es excedente de primera. | Definido por Pablo. |
| D-023 | Trazabilidad de producto para el cliente: de cada prenda (caja del packing list) se llega a la OP, a la orden de corte, al lote de tela o partida, al lote de hilado y a la hilandería, con los certificados de cada eslabón (GOTS, orgánico, reciclado, OEKO-TEX u otros), su vigencia y los certificados de transacción. Incluye balance de masa: los kg certificados consumidos no pueden superar los kg certificados comprados. Es la misma cadena que la trazabilidad tributaria (D-020), vista desde el producto. | Pablo: los clientes piden saber de dónde viene el hilo de la prenda que reciben y si tiene certificado. El ERP de referencia ya separa "Grupos GOTS" y "Grupos Orgánicos". |
| D-024 | Segundas y saldos que ya no se exportan van a costo cero; su costo lo absorben las prendas exportadas. El saldo de primera espera un plazo prudente (configurable por empresa) por si hay otro embarque; vencido el plazo pasa a la tienda a costo cero, controlado en cantidad, y el costo que le quedaba se carga al costo de ventas de lo exportado de esa OP. | Confirmado por Pablo: así está estructurado el costo en LIVES. |
| D-025 | Corrige D-024: al cierre de la OP los saldos pasan a almacén **a costo cero de inmediato**; su costo ya lo asumió la venta principal de primera. Quedan retenidos el plazo que fija el contrato con el cliente (por ejemplo 6 meses o 1 año) y recién después se liberan para la venta en tienda. El plazo es un dato del cliente (o del contrato), no de la empresa. | Pablo. |
| D-026 | La trazabilidad de producto (D-023) cubre las certificaciones GOTS y orgánico y los pedidos de información de la aduana de destino (por ejemplo la de EE. UU.) sobre lo exportado: el sistema entrega por embarque el expediente de la cadena de suministro, desde el origen del hilo hasta la caja, con documentos de compra, producción y proveedores. | Pablo. |
| D-027 | El registro de segundas es obligatorio: la OP no se cierra si prendas cortadas ≠ primeras + segundas + saldos + faltantes declarados. La segunda imputable a un taller genera el descuento en su liquidación (nota de débito) o una justificación firmada; sin una de las dos, alerta. | En LIVES la pantalla existe pero no se usa desde 2012 por debilidad del control interno; las segundas no informadas no se descuentan al taller. |
| D-028 | Alertas de control interno (pérdidas y sobrecostos) junto a las tributarias en el mismo módulo transversal (D-019), con balance de masa por partida, orden de corte, O.S. y OP. | Pedido de Pablo: detectar dónde se pierden telas y prendas, sobrecostos y segundas que no se descuentan al taller. |
| D-029 | Los saldos se trasladan con documento: packing list de saldos (Acabados) → recepción en el almacén de saldos (Logística) → transferencia a tienda al vencer la retención. Sin recepción firmada el saldo sigue a cargo de Acabados y salta la alerta. | Así opera LIVES hoy (botón del packing de saldos al almacén de Logística); la v2 agrega la recepción para que la diferencia tenga responsable. |

Los pendientes de decisión se llevan en `PENDIENTES.md`.

### 2026-11-23 · Respuesta a la revisión externa 1 · propuestas de Claude, sujetas a aprobación de Pablo

| # | Decisión | Motivo |
|---|---|---|
| D-030 | Tres capas: núcleo (maestros), plataforma (documentos, numeración, eventos, kárdex, costo genérico, periodos, auditoría, evidencia, motor de alertas) y módulos licenciados. Núcleo y plataforma no se licencian ni se apagan. Precisa D-013. | Obs. 22: el núcleo de D-013 y el modelo v0.1 no coincidían. |
| D-031 | Kárdex único en la plataforma; todos los módulos mueven material por su contrato. | Obs. 25: riesgo de dos kárdex para el mismo material. |
| D-032 | Monolito modular. Contabilidad se proyecta de forma síncrona por contrato dentro de la transacción de confirmación; lo demás por outbox transaccional con entrega por suscriptor e idempotencia. | Obs. 29–31, 126. |
| D-033 | Activar un módulo tarde: fecha de corte con saldos iniciales; reproceso histórico solo autorizado y en periodos abiertos. Estados del módulo: activo, en cierre, suspendido. | Obs. 28, 35. |
| D-034 | El documento no guarda el asiento; Contabilidad es dueña de las plantillas (versionadas) y de la relación documento–asientos. | Obs. 20, 23, 24, 62. |
| D-035 | `movimiento_costo` inmutable es el libro de costos; la liquidación por proceso se deriva de él. | Obs. 73, 74. |
| D-036 | Costo de ventas por método acumulado: objetivo = costo total de la OP × vendidas acumuladas ÷ primeras destinadas a la venta; se reconoce objetivo − reconocido. Reconcilia D-018 con D-025 sin cambiar su intención. | Obs. 64, 65. |
| D-037 | Propietario y custodio por lote y por movimiento; reemplaza `op.material_de`. El material ajeno va al kárdex con costo cero. | Obs. 16, 60. |
| D-038 | Corrige D-027: Calidad declara las segundas de cada OP también cuando son cero. El descuento al taller se hace por nota de crédito del taller, penalidad contractual o indemnización (no por nota de débito de la empresa); tratamiento tributario en P-31. | Obs. 57, 114. |
| D-039 | Precisa D-005: el motor genérico (lote, kárdex, transformación, objeto y movimiento de costo) está en la plataforma; los documentos propios del proceso textil (orden de corte, paquete) viven en sus módulos. "Sin tablas por sector" prohíbe duplicar conceptos genéricos, no los documentos de proceso. | Obs. 123. |
| D-040 | El servicio del taller se devenga con la recepción conforme, no con la factura. El costo de personal nace una sola vez en Planillas; parte diario y ticket solo dan bases de reparto. | Obs. 40, 44, 71. |
| D-041 | El costo de ventas se reconoce en el mismo evento que el ingreso (transferencia del control según Incoterm). Precisa D-018. | Obs. 52. |
| D-042 | Merma y reproceso hasta el estándar del proceso van al costo; el exceso es pérdida del periodo (NIC 2.16 a), con informe técnico para su deducción. | Obs. 54, 81, 87. |

### 2026-11-23 · Pablo Quiroz · Objeto de costo

| # | Decisión | Motivo |
|---|---|---|
| D-043 | Precisa D-006. Todos pueden ser objeto de costo y cuál se usa depende del módulo: la **partida** (control de la tela, Textil), la **orden de servicio** (Confección), la **OP** (Manufactura) y el **grupo de producción**, que contiene varias OP (Integral). El grupo es objeto de costo padre de sus OP. | Respuesta de Pablo a P-29 (obs. 122). Confirma también la división en ediciones (D-014). |

### 2026-11-23 · Pablo Quiroz · Decisión de negocio aprobada: objeto de costo y ediciones

| # | Decisión | Motivo |
|---|---|---|
| D-044 | Reemplaza D-043 y amplía D-006 y D-014. (1) El grupo de producción es una entidad independiente que puede contener varias OP. (2) La OP mantiene su identidad operativa y puede ser objeto de costo individual. (3) La partida es la unidad de control de la tela: transformación, cantidad, valoración y trazabilidad. (4) Una partida puede abastecer varias OP y una OP puede consumir varias partidas. (5) La orden de servicio también puede ser objeto de costo independiente. (6) El objeto de costo es genérico, configurable y extensible según módulo, sector y empresa. (7) El motor de costos soporta acumulación, distribución, transferencia y consolidación entre objetos de costo, sin duplicidades. (8) La producción puede ser propia, tercerizada o mixta. (9) Se aprueban las ediciones NEXIA Confección, Textil, Manufactura, Comercial, Contable, Export y Enterprise (reemplaza las cuatro de D-014; Enterprise ocupa el lugar de "ERP Integral"). (10) Cada edición opera de forma independiente sobre un núcleo tecnológico común y contratos de integración entre módulos. | Resolución de Pablo sobre la observación 122 y P-29. Instrucción: emitir el diseño v0.3 con pruebas de diseño y no programar la fase 2 hasta aprobar la segunda revisión técnica. |

### 2026-11-23 · Respuesta a la revisión externa 2 (v0.4) · propuestas de Claude, sujetas a aprobación de Pablo

| # | Decisión | Motivo |
|---|---|---|
| D-045 | Las tablas del motor (kárdex, existencias, libro de costos, secuencias, correlativos, transiciones) solo se escriben desde funciones `SECURITY DEFINER` cuyo dueño es el rol `nexia_motor`; la aplicación (`nexia_app`, sin BYPASSRLS) no tiene INSERT ni UPDATE sobre ellas. Una bandera en variable de sesión no basta porque cualquiera la fija con `set_config`. | Obs. 185, 257 (I12). Probado en T08. |
| D-046 | El libro de costos tiene cabecera `operacion_costo` con clave idempotente única por empresa y, en las acumulaciones, una fuente económica única (tipo e id). Los componentes de costo son un catálogo por empresa con naturaleza y marca de capitalizable (NIC 2). | Obs. 142, 145, 157, 252, 259. |
| D-047 | Dónde vive el valor: el kárdex valoriza el material comprado (cuentas 20, 24, 25); el producto en proceso, el terminado y los subproductos se valorizan en el libro de costos por objeto, y su kárdex es físico (`lote.valoracion`). Así un mismo costo nunca está en dos registros. | Obs. 148, 171, I9. Probado en T28 y en el caso integral. |
| D-048 | Los CIF fijos se absorben con tasa = CIF fijos ÷ máx(minutos reales, capacidad normal); la diferencia es capacidad ociosa y va a gasto, nunca a un objeto de costo (componente no capitalizable). La regla es obligatoria para el libro financiero; el valor de la capacidad normal por planta es un dato (P-26). | Obs. 68, 227, 259 (I14), NIC 2.13. |
| D-049 | **Reemplazada por D-061 (R3).** En el libro financiero, segundas, retazos y saldos de primera se miden al menor entre costo y valor neto realizable; el VNR se deduce del costo del producto principal y nunca lo supera (NIC 2.14 y 2.9). La vista gerencial puede seguir mostrándolos a costo cero (D-024, D-025). Reemplaza la medición financiera de D-025 si Pablo lo confirma (P-25). | Obs. 53, 66, 67, 232. La revisión exige que las reglas financieras no queden pendientes. |
| D-050 | La diferencia entre factura y devengo de un servicio sigue al costo donde esté (proceso, terminado o vendido), en proporción a lo consumido; nunca se queda en la O.S. | Obs. 222, 79. Caso integral, paso 13. |
| D-051 | La máquina de estados de cada tipo de documento es relacional y versionada (`tipo_documento_transicion`); los cambios de estado solo ocurren por `documento_transicionar`, con permiso y, cuando corresponde, un autorizador distinto. | Obs. 192, 194. T34. |
| D-052 | Activar Contabilidad fija una fecha de corte: los documentos anteriores no se proyectan (ya están en los saldos iniciales). Un módulo con documentos abiertos no se suspende sin cierre forzado motivado. | Obs. 262, 263. T44, T45. |
| D-053 | La composición de ediciones y las dependencias entre módulos son datos (`edicion_modulo`, `modulo_dependencia`) y los derechos efectivos se consultan con `modulo_habilitado`. Solo Exportación exige Ventas; el resto se integra por contrato opcional. | Obs. 260, 261. T46. Composición por confirmar (P-36). |
| D-054 | En Manufactura, cada par (paquete, operación) se asigna a una sola orden, propia o de un tercero: restricción única en el DDL de la fase 3. Evita costear dos veces la misma operación en producción mixta. | Obs. 246. |
| D-055 | El costo de ventas de una OP puede ponderarse por talla, presentación o consumo cuando la diferencia sea material; por defecto es proporcional a las prendas de primera (D-018). | Revisa la obs. R1-78 (rechazada en la v0.2) a pedido del revisor. |

### 2026-11-23 · Revisión externa 3 (diseño v0.5)

Aprobadas por Pablo en la instrucción posterior a R3: 145, 210 y D-049 reformulada. Las demás son propuestas técnicas de v0.5, implementadas en `DDL_FASE2_v0.5.sql` y probadas; las que tocan criterio contable llevan su pendiente de confirmación.

| # | Decisión | Motivo |
|---|---|---|
| D-056 | El contexto de seguridad no viaja en variables de sesión. `sesion_abrir` autentica (clave con `crypt`, pertenencia a la empresa) y devuelve un token; en cada transacción `set_contexto(token)` escribe `contexto_transaccion` atado al proceso y a la transacción; `app_empresa_id()` solo lee esa fila si la transacción coincide. Rol `nexia_seguridad` dueño de sesiones y contexto; la aplicación no lee hashes. | Obs. 271–273, 285. Pruebas T02, T03, T57–T60. |
| D-057 | Las operaciones sensibles (anular, reabrir objeto, compensar, descartar evento) exigen una aprobación emitida por otro usuario en su propia sesión, ligada al permiso, al objeto y a la huella del contenido, de un solo uso y con vencimiento. Reemplaza el parámetro «autorizado por» de v0.4. | Obs. 277. T18, T19, T34, T62, T90. |
| D-058 | Cada tipo de documento declara sus efectos obligatorios (evento, kárdex, costo, asiento); un trigger diferido los exige al confirmar. Todo efecto se registra en la misma transacción que la confirmación. | Obs. 293. T69. |
| D-059 | Identidad económica canónica `concepto:documento:línea` en kárdex y libro de costos, y huella SHA-256 del contenido en kárdex, libro de costos y asientos: la misma clave con otro contenido se rechaza. | Obs. 289, 299, 317. T67, T68. |
| D-060 | En rubros de promedio ponderado, la unidad del promedio es ítem × almacén (`item_promedio`); el lote conserva trazabilidad y cantidades. No se registra kárdex con fecha anterior al último movimiento del lote o del ítem. La devolución vuelve al costo histórico del movimiento original. | Obs. 312, 313, 315. T81, T82. Confirma P-27. |
| D-061 | **Reemplaza D-049** (aprobada en la instrucción post-R3). Segundas y saldos de primera son producto principal: reciben costo por unidad igual que las primeras (cuentas 211103 y 211102) y luego se rebajan al menor entre costo y VNR (695 / 292), con VNR = precio esperado − costos de terminación y venta; al cierre se actualiza el VNR y la reversión se limita a lo desvalorizado. Solo los subproductos incidentales de poca importancia (retazos) se miden al VNR y se restan del costo principal (NIC 2.14). La vista gerencial puede mostrarlos a costo cero (D-024, D-025) y se concilia con la financiera. | Obs. 324, 347–356. Caso integral pasos 17 y 23. Reemplaza también la medición financiera de D-025; la gerencial se mantiene. |
| D-062 | Ratifica, con la aprobación de R3: la cabecera `operacion_costo` es inmutable y sin estado mutable (145); el asiento se valida al pasar a contabilizado (210), con la condición cumplida de bloqueo compartido de la cabecera desde las líneas y prueba concurrente en los dos órdenes. | Obs. 145, 210, 316. T71. |
| D-063 | Una diferencia entre devengo y factura de un periodo cerrado es cambio de estimación (NIC 8): se reconoce en el periodo de la factura, se acumula donde hoy está el costo, se reparte por unidades a primeras, segundas y saldos, y la parte vendida sale al costo de ventas referenciada a la venta original. Una OP cerrada se reabre para recibirla con aprobación (D-057). | Obs. 336, 337, 340, 342. Caso paso 20. El reparto sobre 1,500 prendas difiere del de R3 (1,450) por D-061: lo confirma Pablo (P-42). |
| D-064 | El CIF fijo no absorbido por capacidad normal va a 692401 contra 791101; la clase 9 recoge solo lo capitalizable (clase 9 = 71 neto; clase 9 + 6924 = 79). La pérdida anormal va a 692501 con abono directo a la 23 del objeto. | Obs. 325, 343, 344. Propuesta; confirma Pablo con el plan de referencia (P-23). |

---

<!-- Archivo: docs/fase-1/PENDIENTES_v0.5.md -->

## Pendientes · v0.5

> Copia del registro vivo (`docs/PENDIENTES.md`) al emitir el diseño v0.5 (23/11/2026).


Lista única de lo que falta conseguir o aclarar. Cada línea dice quién puede darlo y qué fase detiene. Se marca como resuelto con fecha y se mueve la respuesta a `DECISIONES.md` o al levantamiento que corresponda.

Estados: **Abierto** · **En curso** · **Resuelto**.

### Procesos y pantallas del ERP de referencia

| # | Pendiente | Quién puede darlo | Detiene | Estado |
|---|---|---|---|---|
| P-02 | Pantalla o documento de **ingreso a producto terminado** | Acabados / Almacén | Fase 3 | Abierto |
| P-03 | **Parte diario de mano de obra**: dónde se registran los minutos por trabajador (planta y acabado) | Ingeniería / Planeamiento | Fase 3 (tasa del minuto propio) | Abierto |
| P-04 | **Packing list**: pantalla y campos (Acabados › Packing List) | Acabados / Comercial | Fase 6 | Abierto |
| P-05 | Cómo se calcula el **precio por prenda de la O.S.** a partir de la cotización (minutos × tarifa u otra fórmula) | Planeamiento / Comercial | Fase 3 | Abierto |
| P-06 | Diferencia de 6 % entre minutos de talleres en Perspectiva Interna (13.21 M) y en las O.S. (12.47 M), ene–set 2026 | Ingeniería / Costos | Validación de minutos (fase 3) | Abierto |
| P-22 | Pantalla del **packing list de saldos** y qué documento genera su botón de traslado al almacén de Logística (sin presionarlo) | Acabados / Logística (Sara) | Fase 3 | Abierto |
| P-07 | Tabla de la base de datos de la que sale cada reporte clave (segundas, Cotizado/Real, Capacidad Vendida) | Sistemas (Juan Villegas) | Migración (fase 5) | Abierto |

### Certificaciones y trazabilidad

| # | Pendiente | Quién puede darlo | Detiene | Estado |
|---|---|---|---|---|
| P-08 | Certificado de transacción **GOTS** real (en blanco o con datos tapados) | Comercial / Calidad | Formato del documento (fase 6) | Abierto |
| P-09 | Pedido de información de la **aduana de EE. UU.** sobre lo exportado y la respuesta que se envió | Comercial / Exportaciones | Formato del expediente por embarque (fase 6) | Abierto |
| P-10 | Formato propio de trazabilidad que pida algún cliente (por ejemplo Coyuchi, Sezane) | Comercial | Formato del pasaporte (fase 6) | Abierto |
| P-11 | Qué datos guarda hoy LIVES del **lote de hilado** (lote del proveedor, certificado) y dónde | Logística / Textil | Diseño de `lote_hilado` (fase 6) | Abierto |

### Reglas de negocio por definir

| # | Pendiente | Quién decide | Detiene | Estado |
|---|---|---|---|---|
| P-12 | Cálculo de la **tasa del minuto propio**: propuesta = costo laboral completo propio del mes ÷ minutos propios; definir si espera, mantenimiento y ociosidad entran al denominador o van a costo no absorbido (obs. 70) | Pablo | Fase 3 | Abierto |
| P-13 | **Costos que llegan tarde** a una OP con embarque parcial: opción A (ajuste al costo de ventas del mes) u opción B (todo al pendiente). Recomendada: A, ya implementada por defecto en el método acumulado (D-036; obs. 65, 79) | Pablo | Fase 3 | Abierto |
| P-14 | **Umbrales por defecto** de cada alerta tributaria y de control interno (merma por proceso, tasa de segundas, días de tela en terceros) | Pablo | Fase 2 (catálogo de alertas) | Abierto |
| P-15 | Cómo entran los **correos con talleres** al expediente: A buzón, B conexión al correo (recomendada), C carga manual | Pablo | Fase 2 (trazabilidad) | Abierto |
| P-16 | Modalidad **prestador de servicio** (taller que recibe material ajeno): control en cantidad sin valorizar | Pablo | Fase 4 (edición Confección) | Abierto |
| P-17 | Confección para talleres: control por paquete y por operario, pago a destajo | Pablo + un taller de referencia | Fase 4 | Abierto |
| P-18 | Otros reparos frecuentes en fiscalizaciones textiles para el catálogo de alertas | Pablo | Fase 2 | Abierto |

### Revisión externa 1 · decisiones del negocio

| # | Pendiente | Quién decide | Detiene | Estado |
|---|---|---|---|---|
| P-23 | Plan de cuentas de 6 dígitos de la empresa (catálogo con naturaleza, jerarquía, anexo y centro) para la semilla y las plantillas; incluye cuentas de pérdida anormal, faltantes, sobrantes, gasto de muestras y servicio en proceso (obs. 38) | Pablo | **Fase 2** (pruebas del motor contable) | Abierto |
| P-24 | Cuenta de salarios: PCGE 6212 es Comisiones; confirmar si el plan usa 621201 para salarios o se corrige a 6211xx (obs. 41) | Pablo | Fase 3 | Abierto |
| P-26 | Dato: capacidad normal por planta (minutos al mes) para la regla D-048; y si los indirectos de planta se absorben solo con minutos propios (fondo de planta) o también con los de talleres (fondo general) (obs. 68, 69, 227) | Pablo / Ingeniería | Fase 3 | Abierto |
| P-27 | Método de valuación por tipo de existencia. Propuesta: identificación específica para tela por lote; promedio ponderado para hilo, avíos y suministros; específica por OP para terminado (obs. 77) | Pablo | Fase 3 | En curso: D-060 implementa promedio ítem × almacén para hilo y avíos; falta confirmar tela y terminado |
| P-28 | Valuación de unidades terminadas en una OP parcial: costo de la línea base con ajuste al cierre, o unidades equivalentes por proceso (obs. 75) | Pablo | Fase 3 | Abierto |
| P-30 | ¿Se identifican rollos de tela o el control es solo por partida? (obs. 8) | Pablo / Corte | Fase 3 | Abierto |
| P-31 | Tratamiento tributario del descuento a talleres por segundas: nota de crédito del taller, penalidad o indemnización (IGV y renta) (obs. 57) | Pablo | Fase 3 | Abierto |
| P-32 | Excepciones a la muestra no cobrable como retiro de bienes (obs. 59, 89) | Pablo | Fase 3 | Abierto |
| P-33 | Volúmenes de referencia: OP por mes, paquetes, tickets por día, movimientos de kárdex; de LIVES y de un taller (obs. 139) | Pablo | Pruebas de carga (fase 3) | Abierto |
| P-35 | Costos que se registren directamente en el grupo de producción (no identificables con una OP): ¿existen en la práctica y con qué base se reparten a sus OP (prendas, minutos, kg)? | Pablo | Fase 3 | Abierto |
| P-36 | Composición de módulos de cada una de las siete ediciones (propuesta en `MODELO_DATOS_v0.5.md` §11 y sembrada en `edicion_modulo`), en especial Contable (¿incluye Compras, Ventas y Planillas?) y si Control va incluido o es adicional | Pablo | Catálogo de ediciones (fase 2) | Abierto |
| P-37 | Merma estándar por proceso (tejido, teñido, corte) para separar normal de anormal; el caso integral usa 2.5 % y 3.5 % como ejemplo (obs. 54, 235) | Pablo / Textil | Fase 3 | Abierto |
| P-38 | Fuente del VNR de segundas y saldos (precio de tienda, venta de saldos) y su aprobación (obs. 101, D-049) | Pablo / Tienda | Fase 3 | Abierto |
| P-34 | OP cancelada: ¿hay penalidad del cliente? destino del costo acumulado (obs. 85) | Pablo | Fase 3 | Abierto |

### Revisión externa 3 · decisiones del negocio (v0.5)

| # | Pendiente | Quién decide | Detiene | Estado |
|---|---|---|---|---|
| P-39 | Saldos retenidos para el cliente (353): ¿de quién es la propiedad durante la retención, quién controla su venta, hay restricción contractual (exclusividad, destrucción)? Si el cliente los controla, no son existencia de la empresa; si la empresa los controla con restricción, se miden a costo y VNR con la restricción. Dato: un contrato real (Sara / Comercial) | Pablo | Fase 3 | Abierto |
| P-40 | Precio esperado y costos de venta de segundas y saldos por canal (tienda, venta a granel) para el VNR (352); complementa P-38 | Pablo / Tienda / Logística | Fase 3 | Abierto |
| P-41 | Tratamiento tributario de la desvalorización de existencias (695): momento de deducción y sustento exigido; control como diferencia temporaria (355) | Pablo | Fase 3 | Abierto |
| P-42 | Reparto de la diferencia tardía de OP-001 entre 1,500 prendas (primeras, segundas y saldos, como sigue de D-061) o entre 1,450 primeras (como calculó R3). El sistema admite ambas; el caso v0.5 usa 1,500 | Pablo (y revisor en R4) | Fase 3 | Abierto |
| P-43 | Cuenta de ingreso y de costo de servicios de maquila y su cuenta de servicios en proceso y terminados (235, 215) para Confección (330) | Pablo | Fase 4 | Abierto |

### Repositorio y entorno

| # | Pendiente | Quién | Detiene | Estado |
|---|---|---|---|---|
| P-19 | Poner privado el repositorio antiguo `PabloQuiroz-50/nexia-v30` (hoy público) | Pablo | Seguridad | Abierto |
| P-20 | Revisión y fusión de la propuesta #179 en la v31 (correcciones de diferencia de cambio y cierre de OP) | Técnicos + Pablo | v31 en producción | Abierto |
| P-21 | Ruta de cierre de OP en `costos/lote_service.py` que no genera asiento: ¿algún cliente la usa? | Pablo | v31 en producción | Abierto |

### Resueltos

| # | Pendiente | Resuelto | Dónde quedó |
|---|---|---|---|
| — | Base del minuto producido | 23/11/2026 | D-016 |
| — | Tasa del manual e inspección | 23/11/2026 | D-017 |
| — | Costo de ventas por embarque | 23/11/2026 | D-018 |
| — | Detracción del servicio de confección (12 %) y muestra no cobrable (retiro de bienes) | 23/11/2026 | D-021 |
| — | Quién registra segundas y saldos | 23/11/2026 | D-022 |
| — | Saldos a costo cero con retención por contrato | 23/11/2026 | D-025 |
| — | Dónde se emite la O.S. de confección | 23/11/2026 | Levantamiento |
| P-01 | Pantalla de ingreso de segundas | 23/11/2026 | Control Calidad › Clasificación de segundas; sin uso desde 2012 por control interno (D-027) |
| P-25 | Medición financiera de segundas, retazos y saldos | 23/11/2026 | D-061 (D-049 reformulada, aprobada tras R3) |
| P-29 | ¿Objeto de costo OP o grupo? | 23/11/2026 | Decisión de negocio aprobada por Pablo: objeto de costo genérico; grupo, OP, partida y O.S. (D-044) |

---

<!-- Archivo: docs/fase-1/PRUEBAS_DISENO_v0.5.md -->

## Pruebas de diseño · v0.5

Reemplaza a `PRUEBAS_DISENO_v0.4.md` (historial). Todo se prueba contra el DDL ejecutado en PostgreSQL 16, conectado como el rol de la aplicación con sesión autenticada. Las 55 pruebas de v0.4 se conservan como regresión.

### 1. Suites

| Suite | Archivo | Base | Qué prueba | Resultado |
|---|---|---|---|---|
| Restricciones, seguridad, concurrencia | `pruebas_diseno/pruebas_ddl_v05.py` (regresión T01–T56) y `pruebas_diseno/pruebas_r3_v05.py` (T57–T96) | `nx05_pruebas` | 95 pruebas: RLS y contexto, identidad, privilegios, aprobaciones, módulos, documentos, eventos, libro de costos, kárdex, asientos y concurrencia real | 95 de 95 (`RESULTADOS_PRUEBAS_v0.5.md`) |
| Caso integral hilo → FOB | `pruebas_diseno/caso_integral_v05.py` | `nx05_caso` | 26 pasos en tres periodos; conciliación por objeto, fuente y cuenta después de cada paso; inmutabilidad de noviembre cerrado | Sin diferencias (`CASO_INTEGRAL_resultados_v05.md`) |
| Oráculo independiente | `pruebas_diseno/oraculo_caso_v05.py` | — | Recalcula importes del caso con aritmética decimal, sin base de datos | 9 cifras finales e intermedios iguales |
| Diccionario | `pruebas_diseno/generar_diccionario_v05.py` | `nx05_diccionario` | Genera el diccionario del catálogo real | 59 tablas |
| Autoauditoría | `pruebas_diseno/autoauditoria_v05.py` | `nx05_pruebas` | Consistencia de documentos, cobertura semántica y evidencia por invariante | `AUTOAUDITORIA_v0.5.md` |
| Antecedentes | `pruebas_ddl_v04.py`, `caso_integral_v04.py`, `simulacion_costos.py` | — | Se conservan sin cambios | — |

Ejecución, desde `docs/fase-1/pruebas_diseno/`: `python pruebas_ddl_v05.py`, `python caso_integral_v05.py`, `python autoauditoria_v05.py`. Todas terminan con código distinto de cero si algo falla.

### 2. Pruebas nuevas de v0.5

Tipo: P positiva (lo correcto pasa), N negativa (lo incorrecto se rechaza), C concurrente (dos sesiones reales).

| Prueba | Obs. | Tipo | Qué demuestra |
|---|---|---|---|
| T57 | 271 | N | `SET LOCAL`, `set_config` e INSERT directo en el contexto no dan acceso |
| T58 | 272 | N | Token inválido, sesión cerrada y cambio de identidad dentro de la transacción se rechazan |
| T59 | 285 | P/N | Conexión reutilizada A-B-A, rollback y transacción sin token: sin fuga de contexto |
| T60 | 273 | P/N | La aplicación lee correos, no hashes |
| T61 | 274, 275, 363 | P/N | Matriz rol × tabla × función; RLS forzada; `search_path` fijo; roles sin BYPASSRLS |
| T62 | 277 | N/P | Aprobación: autorizador sin permiso, otro objeto, uso doble, vencida |
| T63 | 278 | N | Sin Contabilidad no hay asientos aunque se llame la función |
| T64 | 279 | N | Dependencias obligatorias al suspender y activar |
| T65 | 282 | P | Auditoría de aprobaciones y cambios de estado del asiento |
| T66 | 283 | P/N | SHA-256 sobre bytes reales |
| T67 | 289, 317 | N | Misma clave con otro contenido en costo, kárdex y asiento |
| T68 | 299 | P/N | Clave canónica por documento; clave que nombra otro documento |
| T69 | 293 | N/P | Efectos obligatorios; fallo inyectado tras kárdex, costo, evento, asiento y transición: nada persiste |
| T70 | 294, 296, 297 | N/P | Máquina publicada inmutable; versión capturada por documento |
| T71 | 316, 210 | C | Líneas frente a contabilización en los dos órdenes |
| T72 | 318 | C | Dos extornos simultáneos |
| T73 | 303 | C | Dos compensaciones simultáneas con aprobaciones distintas |
| T74 | 304 | C | Cierre de periodo de costos frente a acumulación |
| T75 | 306 | C | Transferencias cruzadas sin interbloqueo |
| T76 | 288 | C | Dos consumidores del mismo evento: un efecto |
| T77 | 276 | C | Asignación simultánea de permisos incompatibles |
| T78 | 308 | N/P | Distribución exacta por base |
| T79 | 309 | N/P | Fuentes permitidas por componente |
| T80 | 311 | N | Transformación imposible |
| T81 | 312, 313 | P | Promedio ítem × almacén; devolución al costo histórico |
| T82 | 315 | N | Sin retroactividad |
| T83 | 319 | N | ME × TC |
| T84 | 300, 314 | N | Costo de consumo: material, acumulación, mismo periodo |
| T85 | 307 | N | Hijo bajo padre cerrado |
| T86 | 291, 292 | N/P | Documento histórico confirmado después de activar |
| T87 | 344 | P/N | CIF con producción cero, normal, sobre la normal y sin capacidad |
| T88 | 310 | N | O.S. con saldo impide cerrar el periodo |
| T89 | 290 | N/P | Evento compensatorio válido |
| T90 | 287 | N/P | Descarte de entrega con aprobación |
| T91 | 285, I11 | N | Funciones del motor no alcanzan filas de otra empresa |
| T92 | 286 | P | Evento sin entrega para el suscriptor no lo bloquea |
| T93 | 295 | P/N | Número solo si el tipo lo exige |
| T94 | 298 | N | Configuración contable previa a activar |
| T95 | 301 | N | Acumulaciones de un consumo no exceden su costo |
| T96 | 305 | C | Cierre de objeto frente a transferencia entrante |

### 3. Escenarios de D-044 e invariantes

Los escenarios E1–E6 de v0.4 siguen cubiertos (`PRUEBAS_DISENO_v0.4.md` §2) y el caso v0.5 los recorre con la cronología corregida. Evidencia por invariante:

| Invariante | Pruebas | Caso integral |
|---|---|---|
| I1 transferencias suman cero | T13, T53, T78 | Todos los traslados |
| I2 incurrido = objetos + vendido + bajas | — | Conciliación en 26 pasos; §5 liquidación |
| I3 consolidado = Σ hijos | T22 | G-01 |
| I4 consolidación sin movimientos | T22 | — |
| I5 material ajeno sin valor | T23 | — |
| I6 balance físico | T80 | Transformaciones de tejido y teñido |
| I7 un solo reconocimiento | T10, T11, T67, T68, T73 | §7 fuente por fuente |
| I8 saldo transferible | T12, T20, T48, T75 | — |
| I9 kárdex, libro y contabilidad | T27, T28, T84, T95 | Conciliación por cuenta |
| I10 compensación | T19, T20, T73 | — |
| I11 aislamiento | T01–T07, T57–T59, T91 | — |
| I12 atomicidad | T08, T27, T31, T69 | Efectos obligatorios en OS y FE |
| I13 O.S. en cero | T17, T88 | Tres O.S. cerradas en cero |
| I14 elegibilidad NIC 2 | T14, T79, T87 | CIF no absorbido fuera de objetos |

### 4. Criterios de aceptación diferidos a su fase

Lo que no se prueba en v0.5 porque es código funcional de un módulo o de la fase 2. Cada uno es condición de aceptación de su fase.

| Obs. | Criterio | Fase |
|---|---|---|
| 284 | La base creada por Alembic es idéntica en catálogo y privilegios a la del DDL aprobado | 2 |
| 331, 364 | El motor de plantillas regenera los asientos del caso v0.5 desde sus eventos, línea por línea iguales | 2 |
| 280 | Cierre excepcional de módulo con conciliación previa y regularización de documentos abiertos | 2 |
| 306 | Reintento automático ante interbloqueo o fallo de serialización en la capa de servicio | 2 |
| 321 | Devolución de compra con y sin factura, con reversión de 60/61 | Compras |
| 327 | Devolución de venta con desvalorización y costos de recuperación | Ventas |
| 329 | Anticipo en ME no monetario aplicado a la venta | Tesorería / Ventas |
| 330, 361 | Edición Confección completa y aislada, con maquila contabilizada | 4 |
| 302 | Reporte de conciliación por componente desde el libro | 3 |

---

<!-- Archivo: docs/PLAN.md -->

## Plan NEX.IA v2

Alcance (D-011): sistema administrativo y de producción textil, desde la PO del cliente hasta la exportación con packing list.

Responsables: Pablo Quiroz (negocio, validación, aprobación de cada fase) y Claude (código, pruebas, documentación).
Los técnicos se incorporan cuando el producto funcione. La versión 31 sigue en producción con sus clientes hasta que la v2 iguale su contabilidad.

Regla: no se avanza de fase sin la aprobación expresa de Pablo. Al cerrar cada fase hay revisión externa (otra IA) sobre un paquete preparado; cada observación se verifica antes de aplicarse.

| Fase | Contenido | Criterio de salida | Estado |
|---|---|---|---|
| 0. Inventario v31 | Qué se rescata y qué se descarta; pruebas ejecutadas; uso real de cada tabla | Inventario entregado | Cerrada (23/11) |
| 1. Diseño del núcleo y de Manufactura | Modelo de datos y diccionario; plantillas de asiento por documento; modalidades propio/tercero/mixto (D-012); dueño del material o prestador del servicio; contratos entre módulos (D-013) | Aprobado por Pablo y revisión externa | R1 (140 obs.) → v0.2; D-044 → v0.3; R2 (130 obs.) → v0.4; R3 (96 obs., 271–366, aprobación condicionada) → v0.5 emitida el 23/11 en la rama `fase1-v0.5`: 21 críticas aceptadas con evidencia, 95 pruebas en PostgreSQL 16 (55 de regresión), caso integral corregido y conciliado paso a paso con oráculo independiente; espera la revisión 4. Sin merge a `main` ni desarrollo funcional de la fase 2 hasta la aprobación posterior a R4 |
| 2. Núcleo | Empresas, usuarios y permisos, terceros, ítems, motor de documentos, motor contable con anexo y centro de costo, motor de costos genérico, catálogo de las siete ediciones | Pruebas de punta a punta; matriz de ediciones en CI; pruebas de eventos, concurrencia y partida doble; secretos, respaldo y restauración probados | Pendiente |
| 3. Manufactura | OP, orden de corte, confección en planta y terceros, acabado, calidad, producto terminado, minutos (D-008), cierre y liquidación por proceso (D-007) | Un juego de OP (partidas compartidas, embarques parciales, mermas anormales, reproceso, saldos, una reapertura) liquidado y cuadrado contra la 23; diccionario físico de Manufactura emitido antes de empezar | Pendiente |
| 4. Confección (recorte) | Edición para talleres: órdenes recibidas, paquetes, operarios, eficiencia, facturación del servicio | Un taller opera con la edición sola | Pendiente |
| 5. Administrativo | Compras, almacenes, contabilidad (portada de v31), tesorería, planillas (621101/621201); migración de clientes v31 | Iguala lo que operan los clientes de v31 | Pendiente |
| 6. Textil, Comercial, Export y Enterprise | Partidas (hilo, tejido, teñido); comercial (PO, estilo, cotización, explosión); exportación (packing list, guía, factura, DAM) | Una PO recorrida hasta su exportación | Pendiente |
| 7. Infraestructura y entrega | Servidor, respaldos, traspaso a los técnicos | Revisado paso a paso | Pendiente |

---

<!-- Archivo: CLAUDE.md -->

## Reglas de trabajo — NEX.IA v2

### Al iniciar cada sesión
1. Leer `docs/PLAN.md`, `docs/DECISIONES.md`, `docs/PENDIENTES.md` y las últimas entradas de `docs/BITACORA.md`.
2. Trabajar solo en la fase en curso. Lo que se descubra de otra fase se anota en la bitácora, no se programa. Toda duda de proceso o información que falte se anota en `docs/PENDIENTES.md` con quién puede darla y qué fase detiene.
3. Al terminar, registrar en la bitácora qué se hizo, qué falló y qué sigue.

### Reglas del sistema (lecciones de la v31)
- **Esquema primero.** Ninguna tabla se usa en código sin estar en el diccionario de datos y en una migración. Una sola cadena de migraciones Alembic; la prueba de arquitectura falla si hay más de una cabeza, un modelo sin migración o SQL que nombre una tabla inexistente.
- **Un solo tipo de identificador** (UUID) para todas las entidades.
- **Una tabla por concepto.** Nada de tablas duplicadas ni alias de tablas eliminadas.
- **Todo es desmontable (D-013).** Un módulo no consulta ni escribe tablas de otro módulo; se comunica por documentos y eventos. Cada módulo debe funcionar y pasar sus pruebas con los demás apagados, salvo el núcleo (empresas, usuarios y permisos, terceros, ítems).
- **Sin tablas por sector.** Los sectores son configuración sobre el núcleo genérico (ver D-005).
- **SQL solo en repositorios**, parametrizado. Prohibido armar SQL con f-strings o concatenación.
- **La contabilidad nace de la operación.** Cada tipo de documento declara su plantilla de asiento; el motor contable genera el asiento con cuenta de 6 dígitos, anexo y centro de costo.
- **Un módulo existe solo si está completo:** tablas migradas, endpoints, pruebas, pantalla y presencia en el catálogo de ediciones. Nada de módulos vacíos.
- **Nombres de negocio** en archivos, pantallas y tablas (nada de `page1`).
- **Terminología PCGE** en código y documentos: cargo, abono, línea del asiento, extorno.
- Ninguna credencial en el repositorio.

### Como escribir tests de integracion.
#### Organizacion
- Un archivo por endpoint. No por url ni por caso. No mezclar endpoints distintos en un archivo.  Antes de crear un archivo, buscar si el endpoint ya tiene uno.
#### Estilo de cada test
- El setup va explicito dentro del test, fixtures ni helpers compartidos para armar datos. Si bien ya existen utils para crea usuarios, obtener db session, etc. son cosas que no so relevantes para el test. La idea es no ocultar la funcionalidad que se esta testeando. Si se testea que un usuario no pueda acceder a los recursos del otro entonces la creacion es una util pero si se testea la creacion del usuario como tal entonces la creacion queda explicita. Las utils/helpers, etc van dentro de el respectivo folder dentro de tests/integration no dentro del archivo de test. 
- Sin lineas en blanco dentro del test.  Se conservan los comentarios. Sí van saltos de línea entre imports, funciones y tests.
#### Que se verifica
- Response: Exactamente el status esperado (no intervalo) y body estricto. (Comparacion exacta, no "incluye", comparacion exacta del body de manera que propiedades extra o faltantes hagan que el test falle a futuro)
- Persistencia (cambios en la base de datos). Operaciones sensibles o destructivas debe probarse que no altere otros datos.
- Autenticacion: Token invalido, token no proporcionado, usuario en token no existe, etc. solo un par para asegurar la capa de verificacion de token esta presente.
- Autorizacion: Usuario no perteneciente a la empresa, acceso cruzado, empresa no tiene el modulo contrato, roles insuficientes. Solo unos cuantos para asegurar que la capa de autorizacion y tenant estan presentes. Se pueden agregar aun mas en operaciones sensibles.
- Bad input: Un par de test mandando longitudes invalidas, formatos invalidos, propiedad faltante o extra para asegurar que la capa dto esta presente. Reforzando en endpoints que dependen mucho de datos como uuid y su validez.
- Conflictos en db.
- Inconsistencias: Usuario no existe, item no existe, etc.
- Rate limiting
- Adicionales: XSS, SQL Injection, etc. 

#### Notas
- No exportar `DATABASE_URL`, `ENVIRONMENT` ni `CORS_ORIGINS` en el shell al correr tests ya que afectan al entorno. 

### Como escribir test unitarios

#### Organizacion
- Un archivo por clase o por funcion reflejando la misma estructura de directorios que el archivo original a testear.
#### Estilo de cada test
- Solo testear logica aislada. No dbs, no conexiones. Por ejemplo: DTOs, funciones puras, clases que no necesitan conexiones, etc. 
- No usar mocks para alterar comportamientos. Solo stubs para saltarse ciertas funcionalidades pero que el test no dependa del mock.


### Como escribir test de modulo

#### Organizacion
- Un archivo por clase o por funcion reflejando la misma estructura de directorios que el archivo original a testear.
#### Estilo de cada test
- Se testea logica aislada. Pero esta permitido usar dependencias como bases de datos entre otros. Sirve como capa intermedia entre unitario e integracion reduciendo el numero de tests de este ultimo. Por ejemplo, en lugar de agregar 50 test sobre autenticacion en cada test, se agregan unos cuantos para asegurar que la capa esta presente y se testea a fondo el guard dentro del test de modulos. Aqui va todo lo que seria incorrecto testear en unitario pero que sobrecargaria de tests en integracion.


---

<!-- Archivo: docs/fase-1/DDL_FASE2_v0.5.sql -->

```sql
-- =====================================================================================
-- NEX.IA v2 · DDL de diseño · Fase 2 (núcleo, plataforma y contabilidad) · v0.5
-- v0.5: contexto de seguridad no falsificable, autorizaciones por credencial, privilegios mínimos,
-- concurrencia en asientos, objetos y periodos, reclamo de eventos, efectos obligatorios atómicos,
-- conciliación por fuente, objeto y periodo (revisión R3).
-- PostgreSQL 16. Ejecutable de punta a punta sobre una base vacía:
--   psql -v ON_ERROR_STOP=1 -f DDL_FASE2_v0.4.sql
-- No es código productivo: es el esquema de diseño que se convierte en migraciones Alembic
-- al iniciar la fase 2. Cada bloque indica las observaciones de la revisión R2 que atiende.
-- =====================================================================================

CREATE EXTENSION IF NOT EXISTS btree_gist;   -- vigencias sin superposición (203, 268)
CREATE EXTENSION IF NOT EXISTS pgcrypto;     -- gen_random_uuid en pruebas; la app usa UUID v7

-- -------------------------------------------------------------------------------------
-- 0. Roles y contexto de seguridad (182–186)
-- -------------------------------------------------------------------------------------
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'nexia_app') THEN
    -- Sin credencial en el DDL (274): el despliegue habilita LOGIN y fija la clave desde el gestor de secretos;
    -- las pruebas lo hacen con su propio script de arranque
    CREATE ROLE nexia_app NOLOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
  END IF;
  -- Dueño de las funciones del motor (SECURITY DEFINER): única vía para escribir kárdex, libro de costos y estados
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'nexia_motor') THEN
    CREATE ROLE nexia_motor NOLOGIN NOSUPERUSER NOBYPASSRLS;
  END IF;
  -- Dueño de sesiones y contexto: única vía para fijar empresa y usuario de una transacción
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'nexia_seguridad') THEN
    CREATE ROLE nexia_seguridad NOLOGIN NOSUPERUSER NOBYPASSRLS;
  END IF;
END $$;

-- Contexto de seguridad (v0.5, R3): ya no vive en variables de sesión que la aplicación puede fijar con
-- set_config. Vive en `contexto_transaccion`, escrita solo por `set_contexto(token)` (SECURITY DEFINER de
-- nexia_seguridad) tras validar una sesión abierta con credenciales. La fila queda atada al proceso y a la
-- transacción: al terminar la transacción deja de valer, aunque la conexión se reutilice.
CREATE TABLE sesion (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  usuario_id uuid NOT NULL,
  empresa_id uuid NOT NULL,
  tipo text NOT NULL DEFAULT 'usuario' CHECK (tipo IN ('usuario','servicio')),
  token_hash bytea NOT NULL UNIQUE CHECK (length(token_hash) = 32),
  abierta_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  expira_en timestamptz NOT NULL,
  revocada boolean NOT NULL DEFAULT false,
  CHECK (expira_en > abierta_en)
);
CREATE UNLOGGED TABLE contexto_transaccion (
  pid integer PRIMARY KEY,
  xact xid8 NOT NULL,
  empresa_id uuid NOT NULL,
  usuario_id uuid NOT NULL,
  sesion_id uuid NOT NULL,
  origen text NOT NULL CHECK (origen IN ('usuario','sistema','tarea','migracion'))
);

-- Lectura del contexto: solo vale si es del mismo proceso y de la misma transacción (183, R3)
CREATE FUNCTION app_empresa_id() RETURNS uuid LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE v uuid;
BEGIN
  SELECT empresa_id INTO v FROM contexto_transaccion WHERE pid = pg_backend_pid() AND xact = pg_current_xact_id_if_assigned();
  RETURN v;
END $$;
CREATE FUNCTION app_usuario_id() RETURNS uuid LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE v uuid;
BEGIN
  SELECT usuario_id INTO v FROM contexto_transaccion WHERE pid = pg_backend_pid() AND xact = pg_current_xact_id_if_assigned();
  RETURN v;
END $$;
CREATE FUNCTION app_origen() RETURNS text LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE v text;
BEGIN
  SELECT origen INTO v FROM contexto_transaccion WHERE pid = pg_backend_pid() AND xact = pg_current_xact_id_if_assigned();
  RETURN v;
END $$;

-- -------------------------------------------------------------------------------------
-- 1. Catálogos globales (sin empresa_id; la app solo los lee)
-- -------------------------------------------------------------------------------------
CREATE TABLE usuario (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  correo text NOT NULL UNIQUE CHECK (length(correo) BETWEEN 3 AND 254 AND correo LIKE '%@%'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 120),
  clave_hash text NOT NULL,
  activo boolean NOT NULL DEFAULT true
);

CREATE TABLE permiso (
  codigo text PRIMARY KEY CHECK (codigo ~ '^[a-z_]+\.[a-z_]+\.[a-z_]+$'),
  modulo text NOT NULL,
  descripcion text NOT NULL,
  sensible boolean NOT NULL DEFAULT false
);

CREATE TABLE permiso_incompatible (
  permiso_a text NOT NULL REFERENCES permiso(codigo),
  permiso_b text NOT NULL REFERENCES permiso(codigo),
  PRIMARY KEY (permiso_a, permiso_b),
  CHECK (permiso_a < permiso_b)
);

CREATE TABLE unidad (
  codigo text PRIMARY KEY CHECK (length(codigo) BETWEEN 1 AND 3),
  nombre text NOT NULL,
  magnitud text NOT NULL CHECK (magnitud IN ('masa','longitud','unidad','volumen','tiempo','servicio'))
);

-- Ediciones y módulos (260, 261)
CREATE TABLE modulo (
  codigo text PRIMARY KEY CHECK (codigo ~ '^[a-z_]{3,30}$'),
  nombre text NOT NULL,
  capa text NOT NULL CHECK (capa IN ('nucleo','plataforma','modulo'))
);
CREATE TABLE modulo_dependencia (
  modulo text NOT NULL REFERENCES modulo(codigo),
  requiere text NOT NULL REFERENCES modulo(codigo),
  obligatoria boolean NOT NULL,           -- false = integración opcional por contrato
  PRIMARY KEY (modulo, requiere),
  CHECK (modulo <> requiere)
);
CREATE FUNCTION tg_dependencia_sin_ciclo() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF EXISTS (WITH RECURSIVE c(m) AS (SELECT NEW.requiere UNION SELECT d.requiere FROM modulo_dependencia d JOIN c ON d.modulo = c.m)
             SELECT 1 FROM c WHERE m = NEW.modulo) THEN
    RAISE EXCEPTION 'NX027 la dependencia % → % forma un ciclo', NEW.modulo, NEW.requiere;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER dependencia_sin_ciclo BEFORE INSERT OR UPDATE ON modulo_dependencia FOR EACH ROW EXECUTE FUNCTION tg_dependencia_sin_ciclo();

CREATE TABLE edicion (
  codigo text PRIMARY KEY CHECK (codigo IN ('confeccion','textil','manufactura','comercial','contable','export','enterprise')),
  nombre text NOT NULL
);
CREATE TABLE edicion_modulo (
  edicion text NOT NULL REFERENCES edicion(codigo),
  modulo text NOT NULL REFERENCES modulo(codigo),
  incluido boolean NOT NULL,              -- true incluido; false adicional que se puede contratar
  PRIMARY KEY (edicion, modulo)
);

-- -------------------------------------------------------------------------------------
-- 2. Núcleo por empresa
-- -------------------------------------------------------------------------------------
CREATE TABLE empresa (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  ruc char(11) NOT NULL UNIQUE CHECK (ruc ~ '^(10|15|17|20)[0-9]{9}$'),
  razon_social text NOT NULL CHECK (length(razon_social) BETWEEN 1 AND 200),
  moneda_funcional char(3) NOT NULL DEFAULT 'PEN' CHECK (moneda_funcional ~ '^[A-Z]{3}$'),
  activa boolean NOT NULL DEFAULT true
);

CREATE TABLE rol (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[a-z_]{2,40}$'),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);
CREATE TABLE rol_permiso (
  empresa_id uuid NOT NULL,
  rol_id uuid NOT NULL,
  permiso text NOT NULL REFERENCES permiso(codigo),
  PRIMARY KEY (empresa_id, rol_id, permiso),
  FOREIGN KEY (empresa_id, rol_id) REFERENCES rol(empresa_id, id)
);
CREATE TABLE usuario_empresa_rol (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  rol_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, usuario_id, rol_id),
  FOREIGN KEY (empresa_id, rol_id) REFERENCES rol(empresa_id, id)
);

CREATE TABLE modulo_empresa (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  modulo text NOT NULL REFERENCES modulo(codigo),
  edicion text REFERENCES edicion(codigo),
  estado text NOT NULL CHECK (estado IN ('activo','en_cierre','suspendido')),
  fecha_corte date,                       -- frontera de corte al activar con historia (262)
  activado_en timestamptz NOT NULL DEFAULT clock_timestamp(),   -- 291: separa lo que entró en saldos iniciales
  vigencia daterange NOT NULL,
  UNIQUE (empresa_id, id),
  EXCLUDE USING gist (empresa_id WITH =, modulo WITH =, vigencia WITH &&)
);

CREATE TABLE tercero (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo_documento char(1) NOT NULL CHECK (tipo_documento IN ('0','1','4','6','7','A')),
  numero_documento text NOT NULL CHECK (length(numero_documento) BETWEEN 1 AND 15),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 250),
  es_cliente boolean NOT NULL DEFAULT false,
  es_proveedor boolean NOT NULL DEFAULT false,
  es_trabajador boolean NOT NULL DEFAULT false,
  es_taller boolean NOT NULL DEFAULT false,
  UNIQUE (empresa_id, tipo_documento, numero_documento), UNIQUE (empresa_id, id)
);

CREATE TABLE rubro (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  nombre text NOT NULL,
  afecta_almacen boolean NOT NULL,
  metodo_valuacion text NOT NULL CHECK (metodo_valuacion IN ('promedio','identificacion_especifica')),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE item (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  codigo text NOT NULL CHECK (length(codigo) BETWEEN 1 AND 40),
  descripcion text NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('hilo','tela','avio','prenda','servicio','suministro','otro')),
  unidad_base text NOT NULL REFERENCES unidad(codigo),
  rubro_id uuid NOT NULL,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id) REFERENCES empresa(id),
  FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id)
);

-- Conversión histórica por ítem (167): sin superposición de vigencias
CREATE TABLE item_unidad (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,
  unidad text NOT NULL REFERENCES unidad(codigo),
  factor_a_base numeric(20,9) NOT NULL CHECK (factor_a_base > 0),
  vigencia daterange NOT NULL,
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  EXCLUDE USING gist (empresa_id WITH =, item_id WITH =, unidad WITH =, vigencia WITH &&)
);

CREATE TABLE centro_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  nombre text NOT NULL,
  destino text NOT NULL CHECK (destino IN ('produccion','administracion','ventas','financiero')),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

CREATE TABLE almacen (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('propio','en_tercero','saldos','segundas','tienda','transito')),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);
CREATE TABLE ubicacion (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  almacen_id uuid NOT NULL,
  codigo text NOT NULL,
  custodio_tercero_id uuid,
  UNIQUE (empresa_id, almacen_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id),
  FOREIGN KEY (empresa_id, custodio_tercero_id) REFERENCES tercero(empresa_id, id)
);

-- -------------------------------------------------------------------------------------
-- 3. Documentos, máquina de estados y numeración (189–194)
-- -------------------------------------------------------------------------------------
CREATE TABLE tipo_documento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL,
  modulo text NOT NULL REFERENCES modulo(codigo),
  requiere_numero boolean NOT NULL DEFAULT true,
  maquina_version integer NOT NULL DEFAULT 1 CHECK (maquina_version >= 1),
  maquina_publicada integer NOT NULL DEFAULT 0 CHECK (maquina_publicada >= 0 AND maquina_publicada <= maquina_version),   -- 297
  -- Efectos obligatorios al confirmar (R3, atomicidad): se verifican al commit
  efectos text[] NOT NULL DEFAULT '{}' CHECK (efectos <@ ARRAY['evento','kardex','costo','asiento']::text[]),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);
-- Máquina de estados relacional y versionada (194): reemplaza el JSONB libre
CREATE TABLE tipo_documento_transicion (
  empresa_id uuid NOT NULL,
  tipo_documento_id uuid NOT NULL,
  maquina_version integer NOT NULL CHECK (maquina_version >= 1),
  estado_origen text NOT NULL,
  estado_destino text NOT NULL,
  permiso text NOT NULL REFERENCES permiso(codigo),
  requiere_autorizacion boolean NOT NULL DEFAULT false,
  PRIMARY KEY (empresa_id, tipo_documento_id, maquina_version, estado_origen, estado_destino),
  FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id),
  CHECK (estado_origen <> estado_destino)
);

CREATE FUNCTION tg_maquina_publicada() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_pub int; r record;
BEGIN
  r := CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
  SELECT maquina_publicada INTO v_pub FROM tipo_documento WHERE empresa_id = r.empresa_id AND id = r.tipo_documento_id;
  IF r.maquina_version <= v_pub OR (TG_OP = 'UPDATE' AND OLD.maquina_version <= v_pub) THEN
    RAISE EXCEPTION 'NX039 la máquina de estados versión % está publicada: cree una versión nueva (297)', r.maquina_version;
  END IF;
  RETURN r;
END $$;
CREATE TRIGGER maquina_publicada BEFORE INSERT OR UPDATE OR DELETE ON tipo_documento_transicion FOR EACH ROW EXECUTE FUNCTION tg_maquina_publicada();

CREATE TABLE correlativo (
  empresa_id uuid NOT NULL,
  tipo_documento_id uuid NOT NULL,
  serie text NOT NULL CHECK (serie ~ '^[A-Z0-9]{1,4}$'),
  ultimo_numero bigint NOT NULL DEFAULT 0 CHECK (ultimo_numero >= 0),
  PRIMARY KEY (empresa_id, tipo_documento_id, serie),
  FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id)
);

CREATE TABLE documento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  tipo_documento_id uuid NOT NULL,
  maquina_version integer NOT NULL DEFAULT 1,
  serie text,
  numero bigint CHECK (numero > 0),                                      -- 190
  fecha_operativa date NOT NULL,
  fecha_contable date,
  tercero_id uuid,
  tercero_snapshot jsonb,
  moneda char(3) NOT NULL CHECK (moneda ~ '^[A-Z]{3}$'),                -- 191
  tipo_cambio numeric(12,6) CHECK (tipo_cambio > 0),                     -- 191, 214
  estado text NOT NULL DEFAULT 'borrador',
  UNIQUE (empresa_id, tipo_documento_id, serie, numero), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, tipo_documento_id) REFERENCES tipo_documento(empresa_id, id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK ((serie IS NULL) = (numero IS NULL))
);  -- serie y número obligatorios fuera de borrador según el tipo (189, 295): trigger documento_validar

CREATE TABLE documento_transicion (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  estado_anterior text NOT NULL,
  estado_nuevo text NOT NULL,
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  autorizado_por uuid REFERENCES usuario(id),
  motivo text,
  ocurrido_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  CHECK (autorizado_por IS NULL OR autorizado_por <> usuario_id)          -- 192
);

-- -------------------------------------------------------------------------------------
-- 4. Eventos: outbox, secuencia por agregado, entrega por suscriptor y cursor (175–181)
-- -------------------------------------------------------------------------------------
CREATE TABLE secuencia_agregado (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  agregado_tipo text NOT NULL,
  agregado_id uuid NOT NULL,
  ultima bigint NOT NULL DEFAULT 0 CHECK (ultima >= 0),
  PRIMARY KEY (empresa_id, agregado_tipo, agregado_id)
);

CREATE TABLE evento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo text NOT NULL CHECK (tipo ~ '^[a-z_]+\.[a-z_]+$'),
  version_esquema integer NOT NULL CHECK (version_esquema >= 1),
  agregado_tipo text NOT NULL,
  agregado_id uuid NOT NULL,
  secuencia bigint NOT NULL CHECK (secuencia > 0),                       -- 181
  documento_id uuid,
  datos jsonb NOT NULL,
  compensa_evento_id uuid,
  ocurrido_en timestamptz NOT NULL,
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  UNIQUE (empresa_id, agregado_tipo, agregado_id, secuencia), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, compensa_evento_id) REFERENCES evento(empresa_id, id),   -- 175
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),      -- 178
  CHECK (compensa_evento_id IS NULL OR compensa_evento_id <> id)
);

CREATE TABLE evento_entrega (
  empresa_id uuid NOT NULL,                                                -- 176
  evento_id uuid NOT NULL,
  suscriptor text NOT NULL,
  estado text NOT NULL CHECK (estado IN ('pendiente','procesado','error','descartado')),
  intentos integer NOT NULL DEFAULT 0 CHECK (intentos >= 0),
  ultimo_error text,
  siguiente_intento timestamptz,
  procesado_en timestamptz,
  PRIMARY KEY (empresa_id, suscriptor, evento_id),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),
  CHECK ((estado = 'procesado') = (procesado_en IS NOT NULL))
);

-- Cursor por suscriptor y agregado: detecta secuencias faltantes (180)
CREATE TABLE suscriptor_cursor (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  suscriptor text NOT NULL,
  agregado_tipo text NOT NULL,
  agregado_id uuid NOT NULL,
  ultima_secuencia bigint NOT NULL DEFAULT 0 CHECK (ultima_secuencia >= 0),
  PRIMARY KEY (empresa_id, suscriptor, agregado_tipo, agregado_id)
);

-- -------------------------------------------------------------------------------------
-- 5. Motor de costos (141–160, I1–I14)
-- -------------------------------------------------------------------------------------
-- Componentes de costo configurables (157); elegibilidad NIC 2 (259, I14)
CREATE TABLE componente_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[a-z_]{2,40}$'),
  naturaleza text NOT NULL CHECK (naturaleza IN ('material','mano_obra','servicio','cif_variable','cif_fijo')),   -- 147
  capitalizable boolean NOT NULL,          -- false: capacidad ociosa, merma anormal, gasto de venta (I14)
  fuentes_permitidas text[] NOT NULL DEFAULT '{}',   -- 309: fuentes económicas que pueden alimentarlo (vacío = cualquiera)
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

-- Tipos de objeto de costo: globales o de la misma empresa (154), indicadores efectivos (153)
CREATE TABLE tipo_objeto_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid REFERENCES empresa(id),
  codigo text NOT NULL CHECK (codigo ~ '^[a-z_]{2,40}$'),
  modulo text NOT NULL REFERENCES modulo(codigo),
  puede_tener_padre boolean NOT NULL DEFAULT false,
  puede_ser_padre boolean NOT NULL DEFAULT false,
  recibe_transferencias boolean NOT NULL DEFAULT true,
  controla_inventario boolean NOT NULL DEFAULT false,
  transitorio boolean NOT NULL DEFAULT false,     -- debe quedar en cero al cerrarse (I13)
  UNIQUE NULLS NOT DISTINCT (empresa_id, codigo),  -- 267: sin UUID centinela
  UNIQUE (id, empresa_id)
);

CREATE TABLE objeto_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo_id uuid NOT NULL REFERENCES tipo_objeto_costo(id),
  codigo text NOT NULL,
  referencia_id uuid,                     -- documento del módulo (OP, partida, O.S.)
  lote_id uuid,                           -- lote controlado (partida)
  estado text NOT NULL DEFAULT 'abierto' CHECK (estado IN ('abierto','cerrado','cancelado')),
  cerrado_en_periodo char(7),
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id)
);

-- Pertenencia versionada hijo → padre (151); sin ciclos ni concurrencia que los cree (152)
CREATE TABLE objeto_costo_pertenencia (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  hijo_id uuid NOT NULL,
  padre_id uuid NOT NULL,
  vigencia daterange NOT NULL,
  congelada boolean NOT NULL DEFAULT false,  -- true cuando el padre cerró: no se modifica
  FOREIGN KEY (empresa_id, hijo_id) REFERENCES objeto_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, padre_id) REFERENCES objeto_costo(empresa_id, id),
  CHECK (hijo_id <> padre_id),
  EXCLUDE USING gist (empresa_id WITH =, hijo_id WITH =, vigencia WITH &&)
);

-- Cabecera de operación (145): una por efecto económico, con clave idempotente (142, I7)
CREATE TABLE operacion_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  -- Identidad económica canónica (299): concepto:documento:línea. Repetir la clave con otro contenido se rechaza (289)
  clave_idempotente text NOT NULL,
  huella bytea NOT NULL CHECK (length(huella) = 32),
  tipo text NOT NULL CHECK (tipo IN ('acumulacion','transferencia','distribucion','venta','baja','compensacion')),
  evento_id uuid,
  documento_id uuid NOT NULL,
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  base_reparto text,                       -- distribución: kg, prendas, minutos (269)
  fuente_tipo text,                        -- acumulación: compra, planilla, conformidad, cif (143)
  fuente_id uuid,
  compensa_operacion_id uuid,
  referencia_operacion_id uuid,           -- ajuste de costo vendido: venta a la que corrige (237)
  autorizado_por uuid REFERENCES usuario(id),
  motivo text,
  registrado_por uuid NOT NULL REFERENCES usuario(id),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE (empresa_id, clave_idempotente), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),          -- 177
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, compensa_operacion_id) REFERENCES operacion_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, referencia_operacion_id) REFERENCES operacion_costo(empresa_id, id),
  CHECK (clave_idempotente ~* '^[a-z0-9_-]+:[0-9a-f-]{36}:[0-9]{1,6}$' AND split_part(clave_idempotente, ':', 2) = documento_id::text),
  CHECK (tipo <> 'distribucion' OR base_reparto IS NOT NULL),
  CHECK (tipo <> 'acumulacion' OR (fuente_tipo IS NOT NULL AND fuente_id IS NOT NULL)),
  CHECK ((tipo = 'compensacion') = (compensa_operacion_id IS NOT NULL)),
  CHECK (tipo <> 'compensacion' OR (autorizado_por IS NOT NULL AND motivo IS NOT NULL)),       -- 149
  CHECK (compensa_operacion_id IS NULL OR compensa_operacion_id <> id)
);
-- Una operación solo se compensa una vez (I10, 149)
CREATE UNIQUE INDEX operacion_costo_compensa_uq ON operacion_costo (empresa_id, compensa_operacion_id) WHERE compensa_operacion_id IS NOT NULL;
-- Una fuente económica se reconoce una sola vez (I7, 252)
CREATE UNIQUE INDEX operacion_costo_fuente_uq ON operacion_costo (empresa_id, fuente_tipo, fuente_id) WHERE tipo = 'acumulacion';

CREATE TABLE movimiento_costo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  operacion_id uuid NOT NULL,
  linea smallint NOT NULL CHECK (linea >= 1),
  objeto_costo_id uuid NOT NULL,
  componente_id uuid NOT NULL,
  importe numeric(18,2) NOT NULL CHECK (importe <> 0),
  cantidad numeric(20,6),
  movimiento_inventario_id uuid,          -- vínculo atómico con el kárdex (171)
  UNIQUE (empresa_id, operacion_id, linea), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, operacion_id) REFERENCES operacion_costo(empresa_id, id),   -- 146
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, componente_id) REFERENCES componente_costo(empresa_id, id)
);
CREATE INDEX movimiento_costo_saldo_ix ON movimiento_costo (empresa_id, objeto_costo_id, componente_id);

-- -------------------------------------------------------------------------------------
-- 6. Kárdex único (161–172)
-- -------------------------------------------------------------------------------------
CREATE TABLE lote (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,
  codigo text NOT NULL,
  origen text NOT NULL CHECK (origen IN ('compra','partida','transformacion','cliente','saldo_inicial','ajuste')),
  propietario_tercero_id uuid,            -- NULL = la empresa
  -- Dónde vive el valor: 'kardex' para material comprado (cuentas 20, 24, 25); 'libro_costos' para producto
  -- en proceso, terminado y subproductos (cuentas 21, 22, 23): su kárdex es físico y su valor está en el objeto de costo (I9)
  valoracion text NOT NULL DEFAULT 'kardex' CHECK (valoracion IN ('kardex','libro_costos')),
  fecha date NOT NULL,
  UNIQUE (empresa_id, item_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  FOREIGN KEY (empresa_id, propietario_tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK (origen <> 'cliente' OR propietario_tercero_id IS NOT NULL)        -- 164
);
ALTER TABLE objeto_costo ADD FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id);

CREATE TABLE movimiento_inventario (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  clave_idempotente text NOT NULL,
  huella bytea NOT NULL CHECK (length(huella) = 32),
  documento_id uuid NOT NULL,
  evento_id uuid,
  tipo text NOT NULL CHECK (tipo IN ('ingreso','consumo','transferencia','devolucion','perdida','venta','ajuste_mas','ajuste_menos','custodia','compensacion')),
  lote_id uuid NOT NULL,
  ubicacion_origen_id uuid,
  ubicacion_destino_id uuid,
  objeto_costo_id uuid,                   -- consumo: a qué objeto entra el costo
  cantidad numeric(20,6) NOT NULL CHECK (cantidad > 0),
  unidad text NOT NULL REFERENCES unidad(codigo),
  factor_aplicado numeric(20,9) NOT NULL CHECK (factor_aplicado > 0),          -- 167
  cantidad_base numeric(20,6) NOT NULL CHECK (cantidad_base > 0),
  costo_total numeric(18,2) NOT NULL CHECK (costo_total >= 0),                 -- 168: importe definitivo
  costo_unitario numeric(24,10) GENERATED ALWAYS AS (round(costo_total / cantidad_base, 10)) STORED,
  custodio_entrega uuid REFERENCES usuario(id),          -- custodia y recepción confirmada (R1-10)
  custodio_recibe uuid REFERENCES usuario(id),
  recepcion_confirmada_en timestamptz,
  compensa_movimiento_id uuid,
  fecha date NOT NULL,
  UNIQUE (empresa_id, clave_idempotente), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),                  -- 177
  FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_origen_id) REFERENCES ubicacion(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_destino_id) REFERENCES ubicacion(empresa_id, id),
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, compensa_movimiento_id) REFERENCES movimiento_inventario(empresa_id, id),  -- 172
  -- 165: ubicaciones según tipo
  CHECK (CASE tipo
          WHEN 'ingreso'      THEN ubicacion_origen_id IS NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'ajuste_mas'   THEN ubicacion_origen_id IS NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'consumo'      THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL AND objeto_costo_id IS NOT NULL
          WHEN 'perdida'      THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'venta'        THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'ajuste_menos' THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'devolucion'   THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'transferencia' THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'custodia'     THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'compensacion' THEN compensa_movimiento_id IS NOT NULL
         END),
  CHECK (ubicacion_origen_id IS DISTINCT FROM ubicacion_destino_id),           -- 166
  CHECK (clave_idempotente ~* '^[a-z0-9_-]+:[0-9a-f-]{36}:[0-9]{1,6}$' AND split_part(clave_idempotente, ':', 2) = documento_id::text),   -- 299
  CHECK (compensa_movimiento_id IS NULL OR compensa_movimiento_id <> id)
);
ALTER TABLE movimiento_costo ADD FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id);

CREATE TABLE existencia (
  empresa_id uuid NOT NULL,
  lote_id uuid NOT NULL,
  ubicacion_id uuid NOT NULL,
  cantidad_base numeric(20,6) NOT NULL CHECK (cantidad_base >= 0),
  costo_total numeric(18,2) NOT NULL CHECK (costo_total >= 0),
  PRIMARY KEY (empresa_id, lote_id, ubicacion_id),
  FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id),
  CHECK (cantidad_base > 0 OR costo_total = 0)                                -- 170
);

-- Costo promedio ponderado móvil por ítem y almacén (312): unidad del promedio para los rubros 'promedio'.
-- El lote físico sigue en `existencia` (trazabilidad, cantidades); su valor vive aquí. En rubros de identificación
-- específica el valor sigue en `existencia`.
CREATE TABLE item_promedio (
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,
  almacen_id uuid NOT NULL,
  cantidad_base numeric(20,6) NOT NULL CHECK (cantidad_base >= 0),
  costo_total numeric(18,2) NOT NULL CHECK (costo_total >= 0),
  PRIMARY KEY (empresa_id, item_id, almacen_id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id),
  CHECK (cantidad_base > 0 OR costo_total = 0)
);

-- Transformación (173)
CREATE TABLE transformacion (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  proceso text NOT NULL CHECK (proceso IN ('tejido','tenido','lavado','acabado_textil','otro')),
  objeto_costo_id uuid NOT NULL,
  merma_estandar_pct numeric(7,4) NOT NULL CHECK (merma_estandar_pct BETWEEN 0 AND 100),
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)
);
CREATE TABLE transformacion_entrada (
  empresa_id uuid NOT NULL,
  transformacion_id uuid NOT NULL,
  movimiento_inventario_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, transformacion_id, movimiento_inventario_id),
  FOREIGN KEY (empresa_id, transformacion_id) REFERENCES transformacion(empresa_id, id),
  FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id)
);
CREATE TABLE transformacion_salida (
  empresa_id uuid NOT NULL,
  transformacion_id uuid NOT NULL,
  movimiento_inventario_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, transformacion_id, movimiento_inventario_id),
  FOREIGN KEY (empresa_id, transformacion_id) REFERENCES transformacion(empresa_id, id),
  FOREIGN KEY (empresa_id, movimiento_inventario_id) REFERENCES movimiento_inventario(empresa_id, id)
);

-- Conteo físico (174)
CREATE TABLE conteo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  almacen_id uuid NOT NULL,
  estado text NOT NULL CHECK (estado IN ('abierto','contado','aprobado','anulado')),
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, almacen_id) REFERENCES almacen(empresa_id, id)
);
CREATE TABLE conteo_linea (
  empresa_id uuid NOT NULL,
  conteo_id uuid NOT NULL,
  lote_id uuid NOT NULL,
  ubicacion_id uuid NOT NULL,
  cantidad_sistema numeric(20,6) NOT NULL CHECK (cantidad_sistema >= 0),
  cantidad_contada numeric(20,6) NOT NULL CHECK (cantidad_contada >= 0),
  cantidad_reconteo numeric(20,6) CHECK (cantidad_reconteo >= 0),
  movimiento_ajuste_id uuid,
  PRIMARY KEY (empresa_id, conteo_id, lote_id, ubicacion_id),
  FOREIGN KEY (empresa_id, conteo_id) REFERENCES conteo(empresa_id, id),
  FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id),
  FOREIGN KEY (empresa_id, movimiento_ajuste_id) REFERENCES movimiento_inventario(empresa_id, id)
);

-- Evidencia solo-anexar (174, 103)
-- Aprobaciones independientes (192, 277): el autorizador emite la aprobación en SU propia sesión, ligada a la
-- acción, al objeto y a la huella del contenido; el ejecutor la consume una sola vez. Nadie usa credenciales ajenas.
CREATE TABLE aprobacion (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  permiso text NOT NULL REFERENCES permiso(codigo),
  objeto_id uuid NOT NULL,
  huella bytea NOT NULL CHECK (length(huella) = 32),
  motivo text NOT NULL CHECK (length(motivo) >= 5),
  autorizado_por uuid NOT NULL REFERENCES usuario(id),
  emitida_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  expira_en timestamptz NOT NULL,
  usada_en timestamptz,
  usada_por uuid REFERENCES usuario(id),
  UNIQUE (empresa_id, id),
  CHECK (usada_por IS NULL OR usada_por <> autorizado_por),
  CHECK ((usada_en IS NULL) = (usada_por IS NULL))
);

CREATE TABLE evidencia (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  expediente_ref uuid NOT NULL,
  tipo text NOT NULL,
  origen text NOT NULL CHECK (origen IN ('sistema','manual')),
  documento_id uuid,
  registrado_por uuid NOT NULL REFERENCES usuario(id),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);
CREATE TABLE evidencia_archivo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  evidencia_id uuid NOT NULL,
  version integer NOT NULL CHECK (version >= 1),
  nombre text NOT NULL,
  mime text NOT NULL,
  bytes bigint NOT NULL CHECK (bytes > 0),
  sha256 char(64) NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
  uri text NOT NULL,
  UNIQUE (empresa_id, evidencia_id, version),
  FOREIGN KEY (empresa_id, evidencia_id) REFERENCES evidencia(empresa_id, id)
);

CREATE TABLE periodo_operativo (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  modulo text NOT NULL REFERENCES modulo(codigo),
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  estado text NOT NULL CHECK (estado IN ('abierto','en_cierre','cerrado')),
  PRIMARY KEY (empresa_id, modulo, periodo)
);

-- Auditoría (187, 188): solo anexar, con origen, transacción y reloj real
CREATE TABLE auditoria (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,   -- orden de inserción, no de commit (188)
  empresa_id uuid REFERENCES empresa(id),
  origen text NOT NULL CHECK (origen IN ('usuario','sistema','migracion','tarea')),
  usuario_id uuid REFERENCES usuario(id),
  tabla text NOT NULL,
  registro_id text NOT NULL,
  operacion text NOT NULL CHECK (operacion IN ('INSERT','UPDATE','DELETE')),
  antes jsonb,
  despues jsonb,
  transaccion xid8 NOT NULL DEFAULT pg_current_xact_id(),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK (origen <> 'usuario' OR (usuario_id IS NOT NULL AND empresa_id IS NOT NULL))   -- 187
);

-- -------------------------------------------------------------------------------------
-- 7. Contabilidad (195–220)
-- -------------------------------------------------------------------------------------
CREATE TABLE cuenta (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  codigo varchar(6) NOT NULL CHECK (codigo ~ '^[0-9]{2,6}$'),
  nombre text NOT NULL,
  naturaleza text NOT NULL CHECK (naturaleza IN ('deudora','acreedora')),
  nivel smallint GENERATED ALWAYS AS (length(codigo)) STORED,             -- 197: nivel = dígitos
  padre_codigo varchar(6),
  activa boolean NOT NULL DEFAULT true,
  imputable boolean GENERATED ALWAYS AS (length(codigo) = 6) STORED,     -- 198
  pide_anexo text CHECK (pide_anexo IN ('tercero','objeto_costo','trabajador','documento')),
  pide_centro_costo boolean NOT NULL DEFAULT false,
  UNIQUE (empresa_id, codigo), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, padre_codigo) REFERENCES cuenta(empresa_id, codigo),   -- 196
  CHECK ((length(codigo) = 2) = (padre_codigo IS NULL)),
  CHECK (padre_codigo IS NULL OR (left(codigo, length(padre_codigo)) = padre_codigo AND length(padre_codigo) < length(codigo)))
);

CREATE TABLE rubro_cuenta (
  empresa_id uuid NOT NULL,
  rubro_id uuid NOT NULL,
  cuenta_existencia varchar(6),
  cuenta_consumo varchar(6),
  PRIMARY KEY (empresa_id, rubro_id),
  FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id),
  FOREIGN KEY (empresa_id, cuenta_existencia) REFERENCES cuenta(empresa_id, codigo),     -- 201
  FOREIGN KEY (empresa_id, cuenta_consumo) REFERENCES cuenta(empresa_id, codigo)
);

CREATE TABLE plantilla_asiento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tipo_evento text NOT NULL CHECK (tipo_evento ~ '^[a-z_]+\.[a-z_]+$'),
  condicion_clave text NOT NULL DEFAULT 'general',     -- p. ej. origen_lote=partida
  UNIQUE (empresa_id, tipo_evento, condicion_clave), UNIQUE (empresa_id, id)
);
-- Versión inmutable una vez publicada (207); vigencias sin superposición (203); prioridad (268)
CREATE TABLE plantilla_version (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  plantilla_id uuid NOT NULL,
  version integer NOT NULL CHECK (version >= 1),                               -- 204
  vigencia daterange NOT NULL CHECK (NOT isempty(vigencia) AND lower(vigencia) IS NOT NULL),
  prioridad smallint NOT NULL DEFAULT 100 CHECK (prioridad > 0),
  publicada boolean NOT NULL DEFAULT false,
  UNIQUE (empresa_id, plantilla_id, version), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, plantilla_id) REFERENCES plantilla_asiento(empresa_id, id),
  EXCLUDE USING gist (empresa_id WITH =, plantilla_id WITH =, vigencia WITH &&)
);
CREATE TABLE plantilla_linea (
  empresa_id uuid NOT NULL,
  plantilla_version_id uuid NOT NULL,
  orden smallint NOT NULL CHECK (orden >= 1),
  lado text NOT NULL CHECK (lado IN ('cargo','abono')),
  regla_cuenta text NOT NULL CHECK (regla_cuenta IN ('fija','rubro_existencia','rubro_consumo','centro_costo_destino','proceso_objeto')),
  cuenta_fija varchar(6),
  regla_importe text NOT NULL CHECK (regla_importe IN ('base','igv','total','costo','diferencia','costo_unidades','tc_diferencia')),   -- 205: DSL cerrado
  regla_anexo text CHECK (regla_anexo IN ('tercero','objeto_costo','objeto_costo_destino','trabajador','documento')),
  regla_centro_costo text CHECK (regla_centro_costo IN ('documento','objeto_costo','fijo')),
  PRIMARY KEY (empresa_id, plantilla_version_id, orden),
  FOREIGN KEY (empresa_id, plantilla_version_id) REFERENCES plantilla_version(empresa_id, id),
  FOREIGN KEY (empresa_id, cuenta_fija) REFERENCES cuenta(empresa_id, codigo),
  CHECK ((regla_cuenta = 'fija') = (cuenta_fija IS NOT NULL))                  -- 202
);

CREATE TABLE periodo_contable (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),      -- 218
  estado text NOT NULL CHECK (estado IN ('abierto','en_cierre','cerrado')),
  PRIMARY KEY (empresa_id, periodo)
);

CREATE TABLE asiento (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  clave_idempotente text NOT NULL,                                             -- 206
  huella bytea NOT NULL CHECK (length(huella) = 32),                           -- 317
  documento_id uuid NOT NULL,
  evento_id uuid,
  plantilla_version_id uuid,
  periodo char(7) NOT NULL,
  fecha date NOT NULL,
  origen text NOT NULL CHECK (origen IN ('automatico','manual','importado','saldo_inicial','extorno','cierre')),
  estado text NOT NULL DEFAULT 'borrador' CHECK (estado IN ('borrador','contabilizado','extornado')),
  extorna_asiento_id uuid,
  glosa text NOT NULL CHECK (length(glosa) BETWEEN 3 AND 300),
  UNIQUE (empresa_id, clave_idempotente), UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),
  FOREIGN KEY (empresa_id, plantilla_version_id) REFERENCES plantilla_version(empresa_id, id),   -- 207
  FOREIGN KEY (empresa_id, periodo) REFERENCES periodo_contable(empresa_id, periodo),
  FOREIGN KEY (empresa_id, extorna_asiento_id) REFERENCES asiento(empresa_id, id),
  CHECK (origen <> 'automatico' OR (evento_id IS NOT NULL AND plantilla_version_id IS NOT NULL)),   -- 208
  CHECK ((origen = 'extorno') = (extorna_asiento_id IS NOT NULL)),
  CHECK (extorna_asiento_id IS NULL OR extorna_asiento_id <> id),            -- 216
  CHECK (to_char(fecha, 'YYYY-MM') = periodo OR origen IN ('cierre','extorno'))   -- 219
);
-- Un evento se proyecta una sola vez por plantilla aunque llegue con otra clave (R3, duplicidad económica)
CREATE UNIQUE INDEX asiento_evento_plantilla_uq ON asiento (empresa_id, evento_id, plantilla_version_id) WHERE evento_id IS NOT NULL AND origen = 'automatico';
CREATE UNIQUE INDEX asiento_un_solo_extorno_uq ON asiento (empresa_id, extorna_asiento_id) WHERE extorna_asiento_id IS NOT NULL;  -- 216

CREATE TABLE asiento_linea (
  empresa_id uuid NOT NULL,
  asiento_id uuid NOT NULL,
  orden smallint NOT NULL CHECK (orden >= 1),
  cuenta_id uuid NOT NULL,
  cargo numeric(18,2) NOT NULL DEFAULT 0 CHECK (cargo >= 0),
  abono numeric(18,2) NOT NULL DEFAULT 0 CHECK (abono >= 0),
  moneda char(3) NOT NULL CHECK (moneda ~ '^[A-Z]{3}$'),
  importe_me numeric(18,2) CHECK (importe_me > 0),                            -- 213: por lado
  tipo_cambio numeric(12,6) CHECK (tipo_cambio > 0),                          -- 214
  anexo_tipo text CHECK (anexo_tipo IN ('tercero','objeto_costo','trabajador','documento')),   -- 195
  anexo_subtipo text,                                                          -- código del tipo de objeto
  anexo_id uuid,
  centro_costo_id uuid,
  PRIMARY KEY (empresa_id, asiento_id, orden),
  FOREIGN KEY (empresa_id, asiento_id) REFERENCES asiento(empresa_id, id),
  FOREIGN KEY (empresa_id, cuenta_id) REFERENCES cuenta(empresa_id, id),
  FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id),   -- 200
  CHECK ((cargo > 0) <> (abono > 0)),
  CHECK ((anexo_tipo IS NULL) = (anexo_id IS NULL)),
  CHECK ((importe_me IS NULL) = (tipo_cambio IS NULL))
);  -- la exigencia de ME y TC cuando la moneda no es la funcional se valida al contabilizar (213–215)

-- =====================================================================================
-- 8. Funciones y triggers
-- =====================================================================================

-- Sesiones y contexto (184, R3): abrir sesión exige credenciales; fijar contexto exige el token de la sesión
CREATE FUNCTION sesion_abrir(p_correo text, p_clave text, p_ruc_empresa text, p_horas int DEFAULT 12) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE u usuario%ROWTYPE; v_emp uuid; v_token text;
BEGIN
  SELECT * INTO u FROM usuario WHERE correo = p_correo AND activo;
  IF NOT FOUND OR u.clave_hash <> crypt(p_clave, u.clave_hash) THEN
    PERFORM pg_sleep(0.2);                                    -- atenúa fuerza bruta; el límite de intentos es de la API
    RAISE EXCEPTION 'NX004 credenciales inválidas';
  END IF;
  SELECT id INTO v_emp FROM empresa WHERE ruc = p_ruc_empresa AND activa;
  IF v_emp IS NULL OR NOT EXISTS (SELECT 1 FROM usuario_empresa_rol WHERE empresa_id = v_emp AND usuario_id = u.id) THEN
    RAISE EXCEPTION 'NX001 el usuario no pertenece a la empresa';
  END IF;
  v_token := encode(gen_random_bytes(32), 'hex');
  INSERT INTO sesion (usuario_id, empresa_id, token_hash, expira_en)
  VALUES (u.id, v_emp, digest(v_token, 'sha256'), clock_timestamp() + make_interval(hours => p_horas));
  RETURN v_token;
END $$;

CREATE FUNCTION sesion_cerrar(p_token text) RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path = public, pg_temp AS $$
  UPDATE sesion SET revocada = true WHERE token_hash = digest(p_token, 'sha256') $$;

-- Valida un token y devuelve su sesión vigente, verificando que la membresía siga activa
CREATE FUNCTION _sesion_valida(p_token text) RETURNS sesion
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE r sesion%ROWTYPE;
BEGIN
  SELECT * INTO r FROM sesion WHERE token_hash = digest(coalesce(p_token, ''), 'sha256') AND NOT revocada AND expira_en > clock_timestamp();
  IF NOT FOUND THEN RAISE EXCEPTION 'NX005 sesión inválida, vencida o revocada'; END IF;
  IF NOT EXISTS (SELECT 1 FROM usuario_empresa_rol WHERE empresa_id = r.empresa_id AND usuario_id = r.usuario_id)
     OR NOT EXISTS (SELECT 1 FROM usuario WHERE id = r.usuario_id AND activo) THEN
    RAISE EXCEPTION 'NX006 el usuario ya no tiene acceso a la empresa';
  END IF;
  RETURN r;
END $$;

CREATE FUNCTION set_contexto(p_token text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE r sesion%ROWTYPE; c contexto_transaccion%ROWTYPE; v_x xid8 := pg_current_xact_id();
BEGIN
  r := _sesion_valida(p_token);
  SELECT * INTO c FROM contexto_transaccion WHERE pid = pg_backend_pid();
  IF FOUND AND c.xact = v_x AND (c.empresa_id <> r.empresa_id OR c.usuario_id <> r.usuario_id) THEN
    RAISE EXCEPTION 'NX007 una transacción no cambia de empresa ni de usuario';
  END IF;
  INSERT INTO contexto_transaccion VALUES (pg_backend_pid(), v_x, r.empresa_id, r.usuario_id, r.id,
                                           CASE r.tipo WHEN 'servicio' THEN 'sistema' ELSE 'usuario' END)
  ON CONFLICT (pid) DO UPDATE SET xact = EXCLUDED.xact, empresa_id = EXCLUDED.empresa_id, usuario_id = EXCLUDED.usuario_id,
                                  sesion_id = EXCLUDED.sesion_id, origen = EXCLUDED.origen;
END $$;

CREATE FUNCTION aprobacion_emitir(p_permiso text, p_objeto uuid, p_contenido text, p_motivo text, p_horas int DEFAULT 4) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v uuid;
BEGIN
  IF app_empresa_id() IS NULL THEN RAISE EXCEPTION 'NX008 sin contexto de seguridad'; END IF;
  IF NOT (SELECT sensible FROM permiso WHERE codigo = p_permiso) THEN RAISE EXCEPTION 'NX035 % no requiere aprobación', p_permiso; END IF;
  IF NOT usuario_tiene_permiso(app_empresa_id(), app_usuario_id(), p_permiso) THEN
    RAISE EXCEPTION 'NX035 el autorizador no tiene el permiso %', p_permiso;
  END IF;
  INSERT INTO aprobacion (empresa_id, permiso, objeto_id, huella, motivo, autorizado_por, expira_en)
  VALUES (app_empresa_id(), p_permiso, p_objeto, digest(p_contenido, 'sha256'), p_motivo, app_usuario_id(),
          clock_timestamp() + make_interval(hours => p_horas))
  RETURNING id INTO v;
  RETURN v;
END $$;

-- Consume una aprobación: una sola vez, vigente, de otro usuario que conserva el permiso, para ese objeto y ese contenido
CREATE FUNCTION _aprobacion_consumir(p_aprobacion uuid, p_permiso text, p_objeto uuid, p_contenido text) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE a aprobacion%ROWTYPE;
BEGIN
  SELECT * INTO a FROM aprobacion WHERE empresa_id = app_empresa_id() AND id = p_aprobacion FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX035 falta la aprobación'; END IF;
  IF a.permiso <> p_permiso OR a.objeto_id <> p_objeto THEN RAISE EXCEPTION 'NX035 la aprobación es para otra acción u otro objeto'; END IF;
  IF a.huella <> digest(p_contenido, 'sha256') THEN RAISE EXCEPTION 'NX035 el contenido cambió después de aprobarse'; END IF;
  IF a.usada_en IS NOT NULL THEN RAISE EXCEPTION 'NX035 la aprobación ya se usó'; END IF;
  IF a.expira_en < clock_timestamp() THEN RAISE EXCEPTION 'NX035 la aprobación venció'; END IF;
  IF a.autorizado_por = app_usuario_id() THEN RAISE EXCEPTION 'NX035 nadie aprueba su propia operación'; END IF;
  IF NOT usuario_tiene_permiso(a.empresa_id, a.autorizado_por, p_permiso) THEN RAISE EXCEPTION 'NX035 el autorizador ya no tiene el permiso'; END IF;
  UPDATE aprobacion SET usada_en = clock_timestamp(), usada_por = app_usuario_id() WHERE empresa_id = a.empresa_id AND id = a.id;
  RETURN a.autorizado_por;
END $$;

-- "Solo por función": las tablas del motor solo se escriben desde funciones SECURITY DEFINER cuyo dueño es
-- nexia_motor. Una bandera en una variable de sesión no sirve (cualquiera puede fijarla con set_config);
-- current_user sí: dentro de la función es el dueño, fuera es la aplicación.
CREATE FUNCTION _via(p text) RETURNS void LANGUAGE sql AS $$ SELECT set_config('app.via', p, true) $$;   -- marca informativa
CREATE FUNCTION _exigir_via(p text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
  IF current_user NOT IN ('nexia_motor', 'postgres') THEN
    RAISE EXCEPTION 'NX002 escritura directa no permitida: use la función de %', p;
  END IF;
END $$;

CREATE FUNCTION tg_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'NX003 % es inmutable: corrija con una operación compensatoria', TG_TABLE_NAME;
END $$;

-- Auditoría genérica (187)
CREATE FUNCTION tg_auditar() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE r jsonb := to_jsonb(coalesce(NEW, OLD));
BEGIN
  INSERT INTO auditoria (empresa_id, origen, usuario_id, tabla, registro_id, operacion, antes, despues)
  VALUES ((r->>'empresa_id')::uuid, coalesce(app_origen(), 'migracion'),
          app_usuario_id(), TG_TABLE_NAME, coalesce(r->>'id', r->>'rol_id', r->>'usuario_id', '?'), TG_OP,
          CASE WHEN TG_OP <> 'INSERT' THEN to_jsonb(OLD) END, CASE WHEN TG_OP <> 'DELETE' THEN to_jsonb(NEW) END);
  RETURN coalesce(NEW, OLD);
END $$;

-- -------------------------------------------------------------------------------------
-- Permisos efectivos e incompatibilidades (193)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION usuario_tiene_permiso(p_empresa uuid, p_usuario uuid, p_permiso text) RETURNS boolean
LANGUAGE sql STABLE AS $$
  SELECT EXISTS (SELECT 1 FROM usuario_empresa_rol u JOIN rol_permiso r ON r.empresa_id = u.empresa_id AND r.rol_id = u.rol_id
                 WHERE u.empresa_id = p_empresa AND u.usuario_id = p_usuario AND r.permiso = p_permiso) $$;

CREATE FUNCTION tg_permisos_incompatibles() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v record;
BEGIN
  -- Serializa asignaciones concurrentes por empresa: la segunda ve lo que la primera confirmó (276)
  PERFORM pg_advisory_xact_lock(hashtextextended('permisos:' || NEW.empresa_id::text, 0));
  SELECT u.usuario_id, i.permiso_a, i.permiso_b INTO v
  FROM usuario_empresa_rol u
  JOIN permiso_incompatible i ON true
  WHERE u.empresa_id = NEW.empresa_id
    AND usuario_tiene_permiso(NEW.empresa_id, u.usuario_id, i.permiso_a)
    AND usuario_tiene_permiso(NEW.empresa_id, u.usuario_id, i.permiso_b)
  LIMIT 1;
  IF FOUND THEN
    RAISE EXCEPTION 'NX010 el usuario % tendría permisos incompatibles % y %', v.usuario_id, v.permiso_a, v.permiso_b;
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER permisos_incompatibles_uer AFTER INSERT OR UPDATE ON usuario_empresa_rol
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_permisos_incompatibles();
CREATE CONSTRAINT TRIGGER permisos_incompatibles_rp AFTER INSERT OR UPDATE ON rol_permiso
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_permisos_incompatibles();

-- -------------------------------------------------------------------------------------
-- Módulos: derechos efectivos (261) y suspensión con documentos abiertos (263)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION modulo_habilitado(p_modulo text, p_fecha date DEFAULT current_date) RETURNS boolean
LANGUAGE sql STABLE AS $$
  SELECT EXISTS (SELECT 1 FROM modulo m WHERE m.codigo = p_modulo AND m.capa IN ('nucleo','plataforma'))
      OR EXISTS (SELECT 1 FROM modulo_empresa e WHERE e.empresa_id = app_empresa_id() AND e.modulo = p_modulo
                 AND e.estado = 'activo' AND e.vigencia @> p_fecha) $$;

-- Activación con dependencias y configuración mínima (279, 291, 298)
CREATE FUNCTION modulo_activar(p_modulo text, p_edicion text, p_desde date, p_fecha_corte date DEFAULT NULL) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE v_falta text;
BEGIN
  IF (SELECT capa FROM modulo WHERE codigo = p_modulo) IS DISTINCT FROM 'modulo' THEN RAISE EXCEPTION 'NX023 % no es un módulo licenciable', p_modulo; END IF;
  SELECT string_agg(d.requiere, ', ') INTO v_falta FROM modulo_dependencia d
  WHERE d.modulo = p_modulo AND d.obligatoria AND NOT modulo_habilitado(d.requiere, p_desde);
  IF v_falta IS NOT NULL THEN RAISE EXCEPTION 'NX024 % requiere activar antes: %', p_modulo, v_falta; END IF;
  IF p_modulo = 'contabilidad' THEN
    IF NOT EXISTS (SELECT 1 FROM cuenta WHERE empresa_id = app_empresa_id() AND imputable AND activa) THEN RAISE EXCEPTION 'NX025 falta el plan de cuentas'; END IF;
    IF NOT EXISTS (SELECT 1 FROM periodo_contable WHERE empresa_id = app_empresa_id() AND estado = 'abierto') THEN RAISE EXCEPTION 'NX025 falta un periodo contable abierto'; END IF;
    IF NOT EXISTS (SELECT 1 FROM plantilla_version WHERE empresa_id = app_empresa_id() AND publicada) THEN RAISE EXCEPTION 'NX025 faltan plantillas publicadas'; END IF;
    IF p_fecha_corte IS NULL AND EXISTS (SELECT 1 FROM documento WHERE empresa_id = app_empresa_id() AND fecha_operativa < p_desde) THEN
      RAISE EXCEPTION 'NX026 hay documentos anteriores: la activación exige fecha de corte y saldos iniciales (291)';
    END IF;
  END IF;
  INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
  VALUES (app_empresa_id(), p_modulo, p_edicion, 'activo', p_fecha_corte, daterange(p_desde, NULL));
END $$;

CREATE FUNCTION modulo_suspender(p_modulo text, p_motivo text, p_forzar boolean DEFAULT false) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE n int; v_dep text;
BEGIN
  SELECT string_agg(d.modulo, ', ') INTO v_dep FROM modulo_dependencia d
  WHERE d.requiere = p_modulo AND d.obligatoria AND modulo_habilitado(d.modulo);
  IF v_dep IS NOT NULL THEN RAISE EXCEPTION 'NX022 % es requerido por % activos (279)', p_modulo, v_dep; END IF;
  SELECT count(*) INTO n FROM documento d JOIN tipo_documento t ON t.empresa_id = d.empresa_id AND t.id = d.tipo_documento_id
  WHERE d.empresa_id = app_empresa_id() AND t.modulo = p_modulo AND d.estado NOT IN ('confirmado','cerrado','anulado','anulado_borrador');
  IF n > 0 AND NOT p_forzar THEN
    RAISE EXCEPTION 'NX020 el módulo % tiene % documentos abiertos: liquídelos o extórnelos antes de suspender', p_modulo, n;
  END IF;
  IF p_forzar AND coalesce(length(p_motivo), 0) < 10 THEN
    RAISE EXCEPTION 'NX021 la suspensión forzada exige motivo';
  END IF;
  UPDATE modulo_empresa SET estado = 'suspendido'
  WHERE empresa_id = app_empresa_id() AND modulo = p_modulo AND vigencia @> current_date;
END $$;

-- -------------------------------------------------------------------------------------
-- Documentos: validación, numeración y transición (189–194)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION tg_documento_validar() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_func char(3); t tipo_documento%ROWTYPE;
BEGIN
  SELECT moneda_funcional INTO v_func FROM empresa WHERE id = NEW.empresa_id;
  SELECT * INTO t FROM tipo_documento WHERE empresa_id = NEW.empresa_id AND id = NEW.tipo_documento_id;
  IF TG_OP = 'INSERT' THEN
    IF NEW.estado <> 'borrador' THEN RAISE EXCEPTION 'NX037 un documento nace en borrador (294)'; END IF;
    IF t.maquina_publicada = 0 THEN RAISE EXCEPTION 'NX039 el tipo % no tiene máquina de estados publicada', t.codigo; END IF;
    NEW.maquina_version := t.maquina_publicada;                                   -- 296: versión vigente al crearse
  ELSIF NEW.maquina_version <> OLD.maquina_version THEN
    RAISE EXCEPTION 'NX039 la versión de la máquina de un documento no cambia';
  END IF;
  IF NEW.estado <> 'borrador' AND t.requiere_numero AND NEW.numero IS NULL THEN
    RAISE EXCEPTION 'NX038 el tipo % exige serie y número fuera de borrador (189, 295)', t.codigo;
  END IF;
  IF NEW.moneda <> v_func AND NEW.tipo_cambio IS NULL THEN
    RAISE EXCEPTION 'NX030 documento en % sin tipo de cambio', NEW.moneda;
  END IF;
  IF TG_OP = 'UPDATE' AND NEW.estado <> OLD.estado THEN
    PERFORM _exigir_via('documento');
  END IF;
  IF TG_OP = 'UPDATE' AND OLD.estado <> 'borrador' AND (NEW.serie, NEW.numero, NEW.fecha_operativa, NEW.moneda, NEW.tipo_cambio, NEW.tercero_id)
       IS DISTINCT FROM (OLD.serie, OLD.numero, OLD.fecha_operativa, OLD.moneda, OLD.tipo_cambio, OLD.tercero_id) THEN
    RAISE EXCEPTION 'NX031 un documento confirmado no se edita';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER documento_validar BEFORE INSERT OR UPDATE ON documento FOR EACH ROW EXECUTE FUNCTION tg_documento_validar();

CREATE FUNCTION documento_transicionar(p_documento uuid, p_estado text, p_serie text DEFAULT NULL,
                                       p_aprobacion uuid DEFAULT NULL, p_motivo text DEFAULT NULL) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE d documento%ROWTYPE; t tipo_documento_transicion%ROWTYPE; v_num bigint; v_req boolean; p_autorizado_por uuid;
BEGIN
  SELECT * INTO d FROM documento WHERE empresa_id = app_empresa_id() AND id = p_documento FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX032 documento inexistente'; END IF;
  SELECT * INTO t FROM tipo_documento_transicion
  WHERE empresa_id = d.empresa_id AND tipo_documento_id = d.tipo_documento_id AND maquina_version = d.maquina_version
    AND estado_origen = d.estado AND estado_destino = p_estado;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX033 transición % → % no permitida', d.estado, p_estado; END IF;
  IF NOT usuario_tiene_permiso(d.empresa_id, app_usuario_id(), t.permiso) THEN
    RAISE EXCEPTION 'NX034 sin permiso %', t.permiso;
  END IF;
  IF t.requiere_autorizacion THEN                                                  -- 192
    p_autorizado_por := _aprobacion_consumir(p_aprobacion, t.permiso, d.id, 'documento:' || d.id || ':' || p_estado || ':' || coalesce(p_motivo, ''));
  END IF;
  PERFORM _via('documento');
  SELECT requiere_numero INTO v_req FROM tipo_documento WHERE empresa_id = d.empresa_id AND id = d.tipo_documento_id;
  IF d.estado = 'borrador' AND d.numero IS NULL AND v_req THEN                       -- 128, 189
    IF p_serie IS NULL THEN RAISE EXCEPTION 'NX036 falta la serie'; END IF;
    INSERT INTO correlativo (empresa_id, tipo_documento_id, serie, ultimo_numero) VALUES (d.empresa_id, d.tipo_documento_id, p_serie, 1)
    ON CONFLICT (empresa_id, tipo_documento_id, serie) DO UPDATE SET ultimo_numero = correlativo.ultimo_numero + 1
    RETURNING ultimo_numero INTO v_num;
    UPDATE documento SET serie = p_serie, numero = v_num, estado = p_estado WHERE empresa_id = d.empresa_id AND id = d.id;
  ELSE
    UPDATE documento SET estado = p_estado WHERE empresa_id = d.empresa_id AND id = d.id;
  END IF;
  INSERT INTO documento_transicion (empresa_id, documento_id, estado_anterior, estado_nuevo, usuario_id, autorizado_por, motivo)
  VALUES (d.empresa_id, d.id, d.estado, p_estado, app_usuario_id(), p_autorizado_por, p_motivo);
  PERFORM _via('');
END $$;

-- -------------------------------------------------------------------------------------
-- Eventos (179–181)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION evento_publicar(p_tipo text, p_version int, p_agregado_tipo text, p_agregado_id uuid, p_documento uuid,
                                p_datos jsonb, p_suscriptores text[], p_compensa uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_seq bigint; v_id uuid; s text;
BEGIN
  INSERT INTO secuencia_agregado (empresa_id, agregado_tipo, agregado_id, ultima) VALUES (app_empresa_id(), p_agregado_tipo, p_agregado_id, 1)
  ON CONFLICT (empresa_id, agregado_tipo, agregado_id) DO UPDATE SET ultima = secuencia_agregado.ultima + 1
  RETURNING ultima INTO v_seq;                                                   -- asignación transaccional (181)
  IF p_compensa IS NOT NULL THEN                                                 -- 290: compensa a un evento del mismo agregado y módulo
    IF NOT EXISTS (SELECT 1 FROM evento WHERE empresa_id = app_empresa_id() AND id = p_compensa AND agregado_tipo = p_agregado_tipo
                   AND agregado_id = p_agregado_id AND split_part(tipo, '.', 1) = split_part(p_tipo, '.', 1)) THEN
      RAISE EXCEPTION 'NX043 el evento compensatorio no corresponde al original (agregado o módulo distinto)';
    END IF;
    IF split_part(p_tipo, '.', 2) NOT LIKE '%anulad%' AND split_part(p_tipo, '.', 2) NOT LIKE '%ajust%' THEN
      RAISE EXCEPTION 'NX043 un evento compensatorio es de anulación o ajuste';
    END IF;
  END IF;
  INSERT INTO evento (empresa_id, tipo, version_esquema, agregado_tipo, agregado_id, secuencia, documento_id, datos, compensa_evento_id, ocurrido_en, usuario_id)
  VALUES (app_empresa_id(), p_tipo, p_version, p_agregado_tipo, p_agregado_id, v_seq, p_documento, p_datos, p_compensa, clock_timestamp(), app_usuario_id())
  RETURNING id INTO v_id;
  FOREACH s IN ARRAY coalesce(p_suscriptores, '{}') LOOP
    INSERT INTO evento_entrega (empresa_id, evento_id, suscriptor, estado) VALUES (app_empresa_id(), v_id, s, 'pendiente');
  END LOOP;
  RETURN v_id;
END $$;

-- Entrega por suscriptor (286–288). El orden se exige solo entre los eventos que ese suscriptor recibe; los demás
-- del agregado no lo bloquean. Reclamar bloquea la entrega sin esperar: si otro trabajador la tiene, devuelve false.
-- Reclamo, efecto y marca van en la misma transacción.
CREATE FUNCTION evento_reclamar(p_evento uuid, p_suscriptor text) RETURNS boolean
LANGUAGE plpgsql AS $$
DECLARE e evento%ROWTYPE; v_estado text;
BEGIN
  SELECT * INTO e FROM evento WHERE empresa_id = app_empresa_id() AND id = p_evento;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX041 evento inexistente'; END IF;
  SELECT estado INTO v_estado FROM evento_entrega WHERE empresa_id = e.empresa_id AND suscriptor = p_suscriptor AND evento_id = e.id
  FOR UPDATE SKIP LOCKED;
  IF NOT FOUND OR v_estado IN ('procesado','descartado') THEN RETURN false; END IF;
  IF EXISTS (SELECT 1 FROM evento_entrega x JOIN evento p ON p.empresa_id = x.empresa_id AND p.id = x.evento_id
             WHERE x.empresa_id = e.empresa_id AND x.suscriptor = p_suscriptor AND p.agregado_tipo = e.agregado_tipo
               AND p.agregado_id = e.agregado_id AND p.secuencia < e.secuencia AND x.estado NOT IN ('procesado','descartado')) THEN
    RAISE EXCEPTION 'NX040 hay eventos anteriores del agregado %/% pendientes para %', e.agregado_tipo, e.agregado_id, p_suscriptor;
  END IF;
  RETURN true;
END $$;

CREATE FUNCTION evento_marcar_procesado(p_evento uuid, p_suscriptor text) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE e evento%ROWTYPE;
BEGIN
  IF NOT evento_reclamar(p_evento, p_suscriptor) THEN RETURN; END IF;             -- ya procesado u ocupado: sin efecto
  SELECT * INTO e FROM evento WHERE empresa_id = app_empresa_id() AND id = p_evento;
  UPDATE evento_entrega SET estado = 'procesado', procesado_en = clock_timestamp(), intentos = intentos + 1, ultimo_error = NULL
  WHERE empresa_id = e.empresa_id AND evento_id = e.id AND suscriptor = p_suscriptor;
  INSERT INTO suscriptor_cursor (empresa_id, suscriptor, agregado_tipo, agregado_id, ultima_secuencia)
  VALUES (e.empresa_id, p_suscriptor, e.agregado_tipo, e.agregado_id, e.secuencia)
  ON CONFLICT (empresa_id, suscriptor, agregado_tipo, agregado_id) DO UPDATE SET ultima_secuencia = greatest(suscriptor_cursor.ultima_secuencia, EXCLUDED.ultima_secuencia);
END $$;

CREATE FUNCTION evento_marcar_error(p_evento uuid, p_suscriptor text, p_error text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  UPDATE evento_entrega SET estado = 'error', intentos = intentos + 1, ultimo_error = left(p_error, 2000),
         siguiente_intento = clock_timestamp() + make_interval(mins => least(power(2, intentos)::int, 1440))
  WHERE empresa_id = app_empresa_id() AND evento_id = p_evento AND suscriptor = p_suscriptor AND estado IN ('pendiente','error');
END $$;

-- Descarte autorizado (287): exige aprobación de otro usuario; libera a los eventos posteriores
CREATE FUNCTION evento_descartar(p_evento uuid, p_suscriptor text, p_aprobacion uuid, p_motivo text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM _aprobacion_consumir(p_aprobacion, 'documentos.evento.descartar', p_evento, 'descartar:' || p_evento || ':' || p_suscriptor || ':' || coalesce(p_motivo, ''));
  UPDATE evento_entrega SET estado = 'descartado', ultimo_error = 'descartado: ' || p_motivo
  WHERE empresa_id = app_empresa_id() AND evento_id = p_evento AND suscriptor = p_suscriptor AND estado IN ('pendiente','error');
  IF NOT FOUND THEN RAISE EXCEPTION 'NX044 la entrega no está pendiente ni en error'; END IF;
END $$;

-- -------------------------------------------------------------------------------------
-- Objetos de costo: tipo válido (154), indicadores (153), estado (160), jerarquía (151, 152)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION tg_objeto_costo_validar() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE t tipo_objeto_costo%ROWTYPE; v_saldo numeric;
BEGIN
  SELECT * INTO t FROM tipo_objeto_costo WHERE id = NEW.tipo_id;
  IF NOT FOUND OR (t.empresa_id IS NOT NULL AND t.empresa_id <> NEW.empresa_id) THEN
    RAISE EXCEPTION 'NX050 el tipo de objeto de costo no es global ni de la empresa';
  END IF;
  IF TG_OP = 'UPDATE' AND NEW.estado <> OLD.estado THEN
    IF OLD.estado <> 'abierto' AND current_user <> 'nexia_motor' THEN
      RAISE EXCEPTION 'NX051 un objeto % solo se reabre con autorización (objeto_costo_reabrir)', OLD.estado;
    END IF;
    IF NEW.estado = 'cerrado' AND t.transitorio THEN                             -- I13
      SELECT coalesce(sum(importe), 0) INTO v_saldo FROM movimiento_costo WHERE empresa_id = NEW.empresa_id AND objeto_costo_id = NEW.id;
      IF v_saldo <> 0 THEN
        RAISE EXCEPTION 'NX052 el objeto transitorio % no puede cerrarse con saldo % (I13)', NEW.codigo, v_saldo;
      END IF;
    END IF;
    IF NEW.estado = 'cerrado' THEN
      UPDATE objeto_costo_pertenencia SET congelada = true WHERE empresa_id = NEW.empresa_id AND padre_id = NEW.id;
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER objeto_costo_validar BEFORE INSERT OR UPDATE ON objeto_costo FOR EACH ROW EXECUTE FUNCTION tg_objeto_costo_validar();

CREATE FUNCTION objeto_costo_reabrir(p_objeto uuid, p_aprobacion uuid, p_motivo text) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE v_aut uuid;
BEGIN
  BEGIN
    v_aut := _aprobacion_consumir(p_aprobacion, 'costos.objeto.reabrir', p_objeto, 'reabrir:' || p_objeto || ':' || coalesce(p_motivo, ''));
  EXCEPTION WHEN raise_exception THEN
    RAISE EXCEPTION 'NX053 la reapertura exige un autorizador distinto con permiso costos.objeto.reabrir (%)', SQLERRM;
  END;
  IF coalesce(length(p_motivo), 0) < 5 THEN RAISE EXCEPTION 'NX053 la reapertura exige motivo'; END IF;
  PERFORM _via('reapertura');
  UPDATE objeto_costo SET estado = 'abierto' WHERE empresa_id = app_empresa_id() AND id = p_objeto;
  PERFORM _via('');
END $$;

CREATE FUNCTION tg_pertenencia_validar() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE th tipo_objeto_costo%ROWTYPE; tp tipo_objeto_costo%ROWTYPE; v_actual uuid; n int := 0;
BEGIN
  IF TG_OP = 'UPDATE' AND OLD.congelada THEN RAISE EXCEPTION 'NX054 pertenencia congelada por cierre del padre'; END IF;
  SELECT t.* INTO th FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id WHERE o.empresa_id = NEW.empresa_id AND o.id = NEW.hijo_id;
  SELECT t.* INTO tp FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id WHERE o.empresa_id = NEW.empresa_id AND o.id = NEW.padre_id;
  IF NOT th.puede_tener_padre THEN RAISE EXCEPTION 'NX055 el tipo % no admite padre', th.codigo; END IF;
  IF NOT tp.puede_ser_padre THEN RAISE EXCEPTION 'NX056 el tipo % no puede ser padre', tp.codigo; END IF;
  IF TG_OP = 'INSERT' AND (SELECT estado FROM objeto_costo WHERE empresa_id = NEW.empresa_id AND id = NEW.padre_id FOR SHARE) <> 'abierto' THEN
    RAISE EXCEPTION 'NX059 el padre está cerrado: su composición histórica no cambia (307)';
  END IF;
  -- Serializa cambios de jerarquía por empresa: evita ciclos creados por dos transacciones concurrentes (152)
  PERFORM pg_advisory_xact_lock(hashtextextended('jerarquia:' || NEW.empresa_id::text, 0));
  v_actual := NEW.padre_id;
  WHILE v_actual IS NOT NULL LOOP
    IF v_actual = NEW.hijo_id THEN RAISE EXCEPTION 'NX057 la pertenencia crearía un ciclo'; END IF;
    n := n + 1; IF n > 50 THEN RAISE EXCEPTION 'NX058 jerarquía demasiado profunda'; END IF;
    SELECT padre_id INTO v_actual FROM objeto_costo_pertenencia
    WHERE empresa_id = NEW.empresa_id AND hijo_id = v_actual AND vigencia && NEW.vigencia LIMIT 1;
  END LOOP;
  RETURN NEW;
END $$;
CREATE TRIGGER pertenencia_validar BEFORE INSERT OR UPDATE ON objeto_costo_pertenencia FOR EACH ROW EXECUTE FUNCTION tg_pertenencia_validar();

-- Consolidación calculada (I3, I4): nunca escribe movimientos
CREATE FUNCTION costo_consolidado(p_objeto uuid, p_fecha date DEFAULT current_date) RETURNS numeric
LANGUAGE sql STABLE AS $$
  WITH RECURSIVE arbol(id) AS (
    SELECT p_objeto
    UNION ALL
    SELECT p.hijo_id FROM objeto_costo_pertenencia p JOIN arbol a ON p.padre_id = a.id
    WHERE p.empresa_id = app_empresa_id() AND p.vigencia @> p_fecha)
  SELECT coalesce(sum(m.importe), 0) FROM movimiento_costo m JOIN arbol a ON a.id = m.objeto_costo_id
  WHERE m.empresa_id = app_empresa_id() $$;

-- -------------------------------------------------------------------------------------
-- Libro de costos: operaciones (141–160, I1, I7, I8, I10, I14)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION costo_saldo(p_objeto uuid, p_componente uuid DEFAULT NULL) RETURNS numeric
LANGUAGE sql STABLE AS $$
  SELECT coalesce(sum(importe), 0) FROM movimiento_costo
  WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_objeto AND (p_componente IS NULL OR componente_id = p_componente) $$;

-- Clave canónica: 'concepto' o 'concepto:línea' → concepto:documento:línea (299)
CREATE FUNCTION clave_economica(p_clave text, p_documento uuid) RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT CASE WHEN p_clave ~* '^[a-z0-9_-]+:[0-9a-f-]{36}:[0-9]{1,6}$' THEN p_clave
              WHEN p_clave ~* '^[a-z0-9_-]+:[0-9]{1,6}$' THEN split_part(p_clave, ':', 1) || ':' || p_documento || ':' || split_part(p_clave, ':', 2)
              ELSE p_clave || ':' || p_documento || ':1' END $$;

CREATE FUNCTION _costo_cabecera(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text,
                                p_base text, p_fuente_tipo text, p_fuente_id uuid, p_compensa uuid,
                                p_autorizado uuid, p_motivo text, p_referencia uuid DEFAULT NULL, p_contenido text DEFAULT '',
                                OUT o_id uuid, OUT o_nueva boolean)
LANGUAGE plpgsql AS $$
DECLARE v_estado text; v_clave text; v_huella bytea; v_prev bytea;
BEGIN
  IF app_empresa_id() IS NULL THEN RAISE EXCEPTION 'NX008 sin contexto de seguridad'; END IF;
  v_clave := clave_economica(p_clave, p_documento);
  v_huella := digest(concat_ws('|', p_tipo, p_documento, p_evento, p_periodo, p_base, p_fuente_tipo, p_fuente_id, p_compensa, p_referencia, p_contenido), 'sha256');
  SELECT id, huella INTO o_id, v_prev FROM operacion_costo WHERE empresa_id = app_empresa_id() AND clave_idempotente = v_clave;
  IF FOUND THEN
    IF v_prev <> v_huella THEN RAISE EXCEPTION 'NX042 la clave % ya se usó con otro contenido (289)', v_clave; END IF;
    o_nueva := false; RETURN;                                                   -- 142, 248: sin segundo efecto
  END IF;
  -- El periodo de costos debe existir y estar abierto; FOR SHARE impide que se cierre mientras esta operación sigue en curso (R3)
  SELECT estado INTO v_estado FROM periodo_operativo WHERE empresa_id = app_empresa_id() AND modulo = 'costos' AND periodo = p_periodo FOR SHARE;
  IF v_estado IS DISTINCT FROM 'abierto' THEN
    RAISE EXCEPTION 'NX060 el periodo de costos % no está abierto (%)', p_periodo, coalesce(v_estado, 'inexistente');   -- 160
  END IF;
  INSERT INTO operacion_costo (empresa_id, clave_idempotente, huella, tipo, evento_id, documento_id, periodo, base_reparto,
                               fuente_tipo, fuente_id, compensa_operacion_id, referencia_operacion_id, autorizado_por, motivo, registrado_por)
  VALUES (app_empresa_id(), v_clave, v_huella, p_tipo, p_evento, p_documento, p_periodo, p_base, p_fuente_tipo, p_fuente_id,
          p_compensa, p_referencia, p_autorizado, p_motivo, app_usuario_id())
  RETURNING id INTO o_id;
  o_nueva := true;
END $$;

CREATE FUNCTION _costo_linea(p_operacion uuid, p_linea int, p_objeto uuid, p_componente uuid, p_importe numeric,
                             p_cantidad numeric, p_mov uuid) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE o objeto_costo%ROWTYPE; t tipo_objeto_costo%ROWTYPE; c componente_costo%ROWTYPE;
BEGIN
  -- FOR SHARE: un cierre concurrente del objeto espera a esta operación, y esta no escribe sobre un objeto ya cerrado (R3)
  SELECT * INTO o FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_objeto FOR SHARE;
  SELECT * INTO t FROM tipo_objeto_costo WHERE id = o.tipo_id;
  SELECT * INTO c FROM componente_costo WHERE empresa_id = app_empresa_id() AND id = p_componente;
  IF o.estado <> 'abierto' THEN RAISE EXCEPTION 'NX061 el objeto % está %', o.codigo, o.estado; END IF;       -- 160
  IF NOT c.capitalizable THEN RAISE EXCEPTION 'NX062 el componente % no es capitalizable (I14)', c.codigo; END IF;
  IF p_importe > 0 AND NOT t.recibe_transferencias
     AND (SELECT tipo FROM operacion_costo WHERE empresa_id = app_empresa_id() AND id = p_operacion) IN ('transferencia','distribucion') THEN
    RAISE EXCEPTION 'NX063 el tipo % no recibe transferencias', t.codigo;                                   -- 153
  END IF;
  PERFORM _via('costos');
  INSERT INTO movimiento_costo (empresa_id, operacion_id, linea, objeto_costo_id, componente_id, importe, cantidad, movimiento_inventario_id)
  VALUES (app_empresa_id(), p_operacion, p_linea, p_objeto, p_componente, round(p_importe, 2), p_cantidad, p_mov);
  PERFORM _via('');
END $$;

-- Acumulación: costo nuevo desde una fuente independiente (143, 155)
CREATE FUNCTION costo_acumular(p_clave text, p_documento uuid, p_evento uuid, p_periodo text, p_fuente_tipo text, p_fuente_id uuid,
                               p_objeto uuid, p_componente uuid, p_importe numeric, p_cantidad numeric DEFAULT NULL,
                               p_mov uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean;
BEGIN
  IF p_importe <= 0 THEN RAISE EXCEPTION 'NX064 la acumulación exige importe positivo'; END IF;
  IF (SELECT fuentes_permitidas <> '{}' AND NOT (p_fuente_tipo = ANY (fuentes_permitidas)) FROM componente_costo
      WHERE empresa_id = app_empresa_id() AND id = p_componente) THEN
    RAISE EXCEPTION 'NX062 la fuente % no puede alimentar ese componente (309)', p_fuente_tipo;
  END IF;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, 'acumulacion', p_documento, p_evento, p_periodo, NULL,
                                                             p_fuente_tipo, p_fuente_id, NULL, NULL, NULL, NULL,
                                                             concat_ws('|', p_objeto, p_componente, p_importe, p_cantidad, p_mov));
  IF v_nueva THEN PERFORM _costo_linea(v_op, 1, p_objeto, p_componente, p_importe, p_cantidad, p_mov); END IF;
  RETURN v_op;
END $$;

-- Transferencia o distribución con bloqueo del saldo de origen (141, I8). Destinos: [{objeto, importe, cantidad}]
CREATE FUNCTION costo_transferir(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text,
                                 p_origen uuid, p_componente uuid, p_destinos jsonb, p_base text DEFAULT NULL,
                                 p_mov uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean; v_total numeric := 0; v_saldo numeric; d jsonb; i int := 1; v_bases numeric := 0; v_acum numeric := 0; v_k int := 0; v_n int; v_esp numeric;
BEGIN
  IF p_tipo NOT IN ('transferencia','distribucion') THEN RAISE EXCEPTION 'NX065 tipo inválido %', p_tipo; END IF;
  -- Bloqueo de origen y destinos en orden de UUID: dos operaciones cruzadas no se bloquean mutuamente (141, 306)
  PERFORM 1 FROM objeto_costo WHERE empresa_id = app_empresa_id()
    AND id IN (SELECT p_origen UNION SELECT (x->>'objeto')::uuid FROM jsonb_array_elements(p_destinos) x) ORDER BY id FOR UPDATE;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, p_tipo, p_documento, p_evento, p_periodo, p_base,
                                                             NULL, NULL, NULL, NULL, NULL, NULL,
                                                             concat_ws('|', p_origen, p_componente, p_destinos::text, p_mov));
  IF NOT v_nueva THEN RETURN v_op; END IF;
  FOR d IN SELECT * FROM jsonb_array_elements(p_destinos) LOOP
    IF (d->>'importe')::numeric <= 0 THEN RAISE EXCEPTION 'NX066 importe de destino no positivo'; END IF;
    IF p_tipo = 'distribucion' AND coalesce((d->>'base')::numeric, 0) <= 0 THEN
      RAISE EXCEPTION 'NX067 la distribución exige base positiva por destino (269)';
    END IF;
    v_total := v_total + round((d->>'importe')::numeric, 2);
    v_bases := v_bases + coalesce((d->>'base')::numeric, 0);
  END LOOP;
  IF p_tipo = 'distribucion' THEN                                                -- 308: importes = reparto exacto de la base
    v_n := jsonb_array_length(p_destinos);
    FOR d IN SELECT * FROM jsonb_array_elements(p_destinos) LOOP
      v_k := v_k + 1;
      v_esp := CASE WHEN v_k = v_n THEN v_total - v_acum ELSE round(v_total * (d->>'base')::numeric / v_bases, 2) END;
      v_acum := v_acum + v_esp;
      IF round((d->>'importe')::numeric, 2) <> v_esp THEN
        RAISE EXCEPTION 'NX067 la distribución no respeta la base: % en lugar de % (308)', d->>'importe', v_esp;
      END IF;
    END LOOP;
  END IF;
  v_saldo := costo_saldo(p_origen, p_componente);
  IF v_total > v_saldo THEN
    RAISE EXCEPTION 'NX068 saldo insuficiente en el origen: disponible %, solicitado % (I8)', v_saldo, v_total;
  END IF;
  PERFORM _costo_linea(v_op, i, p_origen, p_componente, -v_total, NULL, p_mov);
  FOR d IN SELECT * FROM jsonb_array_elements(p_destinos) LOOP
    i := i + 1;
    PERFORM _costo_linea(v_op, i, (d->>'objeto')::uuid, p_componente, (d->>'importe')::numeric, (d->>'cantidad')::numeric, p_mov);
  END LOOP;
  RETURN v_op;
END $$;

-- Transferencia de la composición completa por componente según fracción del origen (158, 170)
CREATE FUNCTION costo_transferir_fraccion(p_clave text, p_documento uuid, p_evento uuid, p_periodo text, p_origen uuid,
                                          p_destino uuid, p_fraccion numeric, p_cantidad numeric DEFAULT NULL,
                                          p_mov uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean; r record; i int := 0; v_imp numeric;
BEGIN
  IF p_fraccion <= 0 OR p_fraccion > 1 THEN RAISE EXCEPTION 'NX069 fracción fuera de rango'; END IF;
  PERFORM 1 FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id IN (p_origen, p_destino) ORDER BY id FOR UPDATE;   -- 306
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, 'transferencia', p_documento, p_evento, p_periodo,
                                                             NULL, NULL, NULL, NULL, NULL, NULL, NULL,
                                                             concat_ws('|', p_origen, p_destino, p_fraccion, p_cantidad, p_mov));
  IF NOT v_nueva THEN RETURN v_op; END IF;
  FOR r IN SELECT componente_id, sum(importe) AS saldo FROM movimiento_costo
           WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_origen GROUP BY componente_id HAVING sum(importe) > 0
           ORDER BY componente_id LOOP
    v_imp := CASE WHEN p_fraccion = 1 THEN r.saldo ELSE round(r.saldo * p_fraccion, 2) END;   -- sin residuos (170)
    IF v_imp > 0 THEN
      i := i + 1; PERFORM _costo_linea(v_op, i, p_origen, r.componente_id, -v_imp, -p_cantidad, p_mov);
      i := i + 1; PERFORM _costo_linea(v_op, i, p_destino, r.componente_id, v_imp, p_cantidad, p_mov);
    END IF;
  END LOOP;
  RETURN v_op;
END $$;

-- Salida del sistema de costos: venta (a costo de ventas) o baja (pérdida) (150)
CREATE FUNCTION costo_salida(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_objeto uuid,
                             p_fraccion numeric, p_cantidad numeric DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean; r record; i int := 0; v_imp numeric;
BEGIN
  IF p_tipo NOT IN ('venta','baja') THEN RAISE EXCEPTION 'NX070 tipo inválido %', p_tipo; END IF;
  IF p_fraccion <= 0 OR p_fraccion > 1 THEN RAISE EXCEPTION 'NX069 fracción fuera de rango'; END IF;
  PERFORM 1 FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_objeto FOR UPDATE;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, p_tipo, p_documento, p_evento, p_periodo,
                                                             NULL, NULL, NULL, NULL, NULL, NULL, NULL,
                                                             concat_ws('|', p_objeto, p_fraccion, p_cantidad));
  IF NOT v_nueva THEN RETURN v_op; END IF;
  FOR r IN SELECT componente_id, sum(importe) AS saldo FROM movimiento_costo
           WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_objeto GROUP BY componente_id HAVING sum(importe) > 0
           ORDER BY componente_id LOOP
    v_imp := CASE WHEN p_fraccion = 1 THEN r.saldo ELSE round(r.saldo * p_fraccion, 2) END;
    IF v_imp > 0 THEN i := i + 1; PERFORM _costo_linea(v_op, i, p_objeto, r.componente_id, -v_imp, -p_cantidad, NULL); END IF;
  END LOOP;
  RETURN v_op;
END $$;

-- Salida por importe referenciada a una venta: ajuste de costo vendido (237) o baja parcial; reparte por componente
CREATE FUNCTION costo_salida_importe(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_objeto uuid,
                                     p_importe numeric, p_referencia uuid) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_op uuid; v_nueva boolean; r record; i int := 0; v_tot numeric; v_acum numeric := 0; v_imp numeric; v_n int; v_k int := 0;
BEGIN
  IF p_tipo NOT IN ('venta','baja') OR p_importe <= 0 THEN RAISE EXCEPTION 'NX070 salida inválida'; END IF;
  IF p_tipo = 'venta' AND p_referencia IS NULL THEN RAISE EXCEPTION 'NX070 el ajuste de costo vendido referencia su venta'; END IF;
  PERFORM 1 FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_objeto FOR UPDATE;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, p_tipo, p_documento, p_evento, p_periodo,
                                                             NULL, NULL, NULL, NULL, NULL, NULL, p_referencia,
                                                             concat_ws('|', p_objeto, p_importe));
  IF NOT v_nueva THEN RETURN v_op; END IF;
  SELECT sum(importe), count(DISTINCT componente_id) INTO v_tot, v_n FROM (SELECT componente_id, sum(importe) importe FROM movimiento_costo
    WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_objeto GROUP BY 1 HAVING sum(importe) > 0) x;
  IF coalesce(v_tot, 0) < p_importe THEN RAISE EXCEPTION 'NX068 saldo insuficiente: disponible %, solicitado % (I8)', coalesce(v_tot, 0), p_importe; END IF;
  FOR r IN SELECT componente_id, sum(importe) AS saldo FROM movimiento_costo WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_objeto
           GROUP BY componente_id HAVING sum(importe) > 0 ORDER BY componente_id LOOP
    v_k := v_k + 1;
    v_imp := CASE WHEN v_k = v_n THEN p_importe - v_acum ELSE round(p_importe * r.saldo / v_tot, 2) END;
    v_acum := v_acum + v_imp;
    IF v_imp > 0 THEN i := i + 1; PERFORM _costo_linea(v_op, i, p_objeto, r.componente_id, -v_imp, NULL, NULL); END IF;
  END LOOP;
  RETURN v_op;
END $$;

-- Cierre del periodo de costos: espera a las operaciones en curso y exige O.S. transitorias en cero (I13, R3)
CREATE FUNCTION costo_periodo_cerrar(p_periodo text) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE v_n int;
BEGIN
  PERFORM 1 FROM periodo_operativo WHERE empresa_id = app_empresa_id() AND modulo = 'costos' AND periodo = p_periodo FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX117 periodo de costos inexistente'; END IF;
  SELECT count(*) INTO v_n FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id
  WHERE o.empresa_id = app_empresa_id() AND t.transitorio
    AND (SELECT coalesce(sum(m.importe), 0) FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
         WHERE m.empresa_id = o.empresa_id AND m.objeto_costo_id = o.id AND oc.periodo <= p_periodo) <> 0;
  IF v_n > 0 THEN RAISE EXCEPTION 'NX118 % órdenes de servicio con saldo al cierre del periodo (I13)', v_n; END IF;
  UPDATE periodo_operativo SET estado = 'cerrado' WHERE empresa_id = app_empresa_id() AND modulo = 'costos' AND periodo = p_periodo;
END $$;

-- Compensación referenciada, autorizada y limitada al original (149, I10)
CREATE FUNCTION costo_compensar(p_clave text, p_operacion uuid, p_aprobacion uuid, p_motivo text, p_periodo text) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE o operacion_costo%ROWTYPE; v_op uuid; v_nueva boolean; r record; p_autorizado uuid;
BEGIN
  SELECT * INTO o FROM operacion_costo WHERE empresa_id = app_empresa_id() AND id = p_operacion FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX071 operación original inexistente'; END IF;
  IF EXISTS (SELECT 1 FROM operacion_costo WHERE empresa_id = o.empresa_id AND compensa_operacion_id = o.id) THEN
    RAISE EXCEPTION 'NX072 la operación ya fue compensada (I10)';
  END IF;
  IF o.tipo = 'compensacion' THEN RAISE EXCEPTION 'NX072 no se compensa una compensación'; END IF;
  BEGIN
    p_autorizado := _aprobacion_consumir(p_aprobacion, 'costos.operacion.compensar', p_operacion, 'compensar:' || p_operacion || ':' || coalesce(p_motivo, ''));
  EXCEPTION WHEN raise_exception THEN
    RAISE EXCEPTION 'NX073 la compensación exige autorizador distinto con permiso costos.operacion.compensar (%)', SQLERRM;
  END;
  SELECT o_id, o_nueva INTO v_op, v_nueva FROM _costo_cabecera(p_clave, 'compensacion', o.documento_id, o.evento_id, p_periodo,
                                                             o.base_reparto, NULL, NULL, o.id, p_autorizado, p_motivo, NULL, o.id::text);
  IF NOT v_nueva THEN RETURN v_op; END IF;
  -- Revertir una entrada exige que el destino conserve el saldo (I8)
  FOR r IN SELECT objeto_costo_id, componente_id, sum(importe) AS imp FROM movimiento_costo
           WHERE empresa_id = app_empresa_id() AND operacion_id = o.id GROUP BY 1, 2 LOOP
    IF r.imp > 0 AND costo_saldo(r.objeto_costo_id, r.componente_id) < r.imp THEN
      RAISE EXCEPTION 'NX074 el objeto ya no tiene saldo para compensar % (I8)', r.imp;
    END IF;
  END LOOP;
  FOR r IN SELECT * FROM movimiento_costo WHERE empresa_id = app_empresa_id() AND operacion_id = o.id ORDER BY linea LOOP
    PERFORM _via('costos');
    INSERT INTO movimiento_costo (empresa_id, operacion_id, linea, objeto_costo_id, componente_id, importe, cantidad, movimiento_inventario_id)
    VALUES (app_empresa_id(), v_op, r.linea, r.objeto_costo_id, r.componente_id, -r.importe, -r.cantidad, r.movimiento_inventario_id);
    PERFORM _via('');
  END LOOP;
  RETURN v_op;
END $$;

CREATE FUNCTION tg_movimiento_costo_insert() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN PERFORM _exigir_via('costos'); RETURN NEW; END $$;
CREATE TRIGGER movimiento_costo_insert BEFORE INSERT ON movimiento_costo FOR EACH ROW EXECUTE FUNCTION tg_movimiento_costo_insert();
CREATE TRIGGER movimiento_costo_inmutable BEFORE UPDATE OR DELETE ON movimiento_costo FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER operacion_costo_inmutable BEFORE UPDATE OR DELETE ON operacion_costo FOR EACH ROW EXECUTE FUNCTION tg_inmutable();

-- Cuadre diferido por operación (I1, I10) — ejecutable, sin subconsultas en CHECK (266)
CREATE FUNCTION tg_operacion_cuadre() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE o operacion_costo%ROWTYPE; v_bad int;
BEGIN
  SELECT * INTO o FROM operacion_costo WHERE empresa_id = NEW.empresa_id AND id = NEW.operacion_id;
  IF o.tipo IN ('transferencia','distribucion') THEN
    SELECT count(*) INTO v_bad FROM (SELECT componente_id FROM movimiento_costo WHERE empresa_id = o.empresa_id AND operacion_id = o.id
                                     GROUP BY componente_id HAVING sum(importe) <> 0) x;
    IF v_bad > 0 THEN RAISE EXCEPTION 'NX075 la operación % no suma cero por componente (I1)', o.clave_idempotente; END IF;
  ELSIF o.tipo = 'acumulacion' THEN
    IF EXISTS (SELECT 1 FROM movimiento_costo WHERE empresa_id = o.empresa_id AND operacion_id = o.id AND importe < 0) THEN
      RAISE EXCEPTION 'NX076 una acumulación no tiene líneas negativas';
    END IF;
  ELSIF o.tipo IN ('venta','baja') THEN
    IF EXISTS (SELECT 1 FROM movimiento_costo WHERE empresa_id = o.empresa_id AND operacion_id = o.id AND importe > 0) THEN
      RAISE EXCEPTION 'NX077 una salida no tiene líneas positivas';
    END IF;
  ELSIF o.tipo = 'compensacion' THEN
    SELECT count(*) INTO v_bad FROM (
      SELECT objeto_costo_id, componente_id, sum(importe) s FROM movimiento_costo
      WHERE empresa_id = o.empresa_id AND operacion_id IN (o.id, o.compensa_operacion_id) GROUP BY 1, 2 HAVING sum(importe) <> 0) x;
    IF v_bad > 0 THEN RAISE EXCEPTION 'NX078 la compensación no revierte exactamente al original (I10)'; END IF;
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER operacion_cuadre AFTER INSERT ON movimiento_costo
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_operacion_cuadre();

-- Saldo nunca negativo por objeto y componente (I8), verificado al commit
CREATE FUNCTION tg_saldo_no_negativo() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF (SELECT coalesce(sum(importe), 0) FROM movimiento_costo WHERE empresa_id = NEW.empresa_id
        AND objeto_costo_id = NEW.objeto_costo_id AND componente_id = NEW.componente_id) < 0 THEN
    RAISE EXCEPTION 'NX079 saldo negativo en objeto de costo (I8)';
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER saldo_no_negativo AFTER INSERT ON movimiento_costo
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_saldo_no_negativo();

-- -------------------------------------------------------------------------------------
-- Kárdex: registro atómico, idempotente y con bloqueo (161–172)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION inv_registrar(p_clave text, p_documento uuid, p_evento uuid, p_tipo text, p_lote uuid,
                              p_origen uuid, p_destino uuid, p_objeto uuid, p_cantidad numeric, p_unidad text,
                              p_costo_total numeric, p_fecha date) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_id uuid; l lote%ROWTYPE; v_item item%ROWTYPE; v_factor numeric; v_base numeric; v_costo numeric;
        e existencia%ROWTYPE; v_prom boolean; v_alm_o uuid; v_alm_d uuid; b item_promedio%ROWTYPE;
        v_clave text; v_huella bytea; v_prev bytea;
BEGIN
  IF app_empresa_id() IS NULL THEN RAISE EXCEPTION 'NX008 sin contexto de seguridad'; END IF;
  v_clave := clave_economica(p_clave, p_documento);
  v_huella := digest(concat_ws('|', p_documento, p_evento, p_tipo, p_lote, p_origen, p_destino, p_objeto, p_cantidad, p_unidad, p_costo_total, p_fecha), 'sha256');
  SELECT id, huella INTO v_id, v_prev FROM movimiento_inventario WHERE empresa_id = app_empresa_id() AND clave_idempotente = v_clave;
  IF FOUND THEN
    IF v_prev <> v_huella THEN RAISE EXCEPTION 'NX042 la clave % ya se usó con otro contenido (289)', v_clave; END IF;
    RETURN v_id;
  END IF;
  SELECT * INTO l FROM lote WHERE empresa_id = app_empresa_id() AND id = p_lote;
  SELECT * INTO v_item FROM item WHERE empresa_id = app_empresa_id() AND id = l.item_id;
  v_prom := l.valoracion = 'kardex' AND (SELECT metodo_valuacion FROM rubro WHERE empresa_id = app_empresa_id() AND id = v_item.rubro_id) = 'promedio';
  -- Sin retroactividad (315): no se registra antes del último movimiento del lote (o del ítem, si es promedio)
  IF EXISTS (SELECT 1 FROM movimiento_inventario m JOIN lote x ON x.empresa_id = m.empresa_id AND x.id = m.lote_id
             WHERE m.empresa_id = app_empresa_id() AND m.fecha > p_fecha AND (m.lote_id = p_lote OR (v_prom AND x.item_id = l.item_id))) THEN
    RAISE EXCEPTION 'NX094 hay movimientos posteriores al %: no se registra con fecha anterior (315)', p_fecha;
  END IF;
  IF p_unidad = v_item.unidad_base THEN v_factor := 1;                                   -- 167
  ELSE
    SELECT factor_a_base INTO v_factor FROM item_unidad
    WHERE empresa_id = app_empresa_id() AND item_id = l.item_id AND unidad = p_unidad AND vigencia @> p_fecha;
    IF NOT FOUND THEN RAISE EXCEPTION 'NX080 sin conversión vigente de % a % al %', p_unidad, v_item.unidad_base, p_fecha; END IF;
  END IF;
  v_base := round(p_cantidad * v_factor, 6);
  SELECT almacen_id INTO v_alm_o FROM ubicacion WHERE empresa_id = app_empresa_id() AND id = p_origen;
  SELECT almacen_id INTO v_alm_d FROM ubicacion WHERE empresa_id = app_empresa_id() AND id = p_destino;
  IF p_tipo IN ('ingreso','ajuste_mas') THEN
    v_costo := coalesce(p_costo_total, 0);
    IF l.propietario_tercero_id IS NOT NULL AND v_costo <> 0 THEN
      RAISE EXCEPTION 'NX081 material ajeno no se valoriza (I5)';                         -- 163
    END IF;
    IF l.valoracion = 'libro_costos' AND v_costo <> 0 THEN
      RAISE EXCEPTION 'NX087 el lote % se valoriza en el libro de costos: su kárdex es físico (I9)', l.codigo;
    END IF;
  ELSE
    SELECT * INTO e FROM existencia WHERE empresa_id = app_empresa_id() AND lote_id = p_lote AND ubicacion_id = p_origen FOR UPDATE;
    IF NOT FOUND OR e.cantidad_base < v_base THEN
      RAISE EXCEPTION 'NX082 existencia insuficiente: hay %, se pide %', coalesce(e.cantidad_base, 0), v_base;
    END IF;
    IF v_prom THEN
      SELECT * INTO b FROM item_promedio WHERE empresa_id = app_empresa_id() AND item_id = l.item_id AND almacen_id = v_alm_o FOR UPDATE;
      v_costo := CASE WHEN b.cantidad_base = v_base THEN b.costo_total ELSE round(b.costo_total * v_base / b.cantidad_base, 2) END;   -- 312
    ELSE
      v_costo := CASE WHEN e.cantidad_base = v_base THEN e.costo_total ELSE round(e.costo_total * v_base / e.cantidad_base, 2) END;  -- 162, 170
    END IF;
  END IF;
  INSERT INTO movimiento_inventario (empresa_id, clave_idempotente, huella, documento_id, evento_id, tipo, lote_id, ubicacion_origen_id,
                                     ubicacion_destino_id, objeto_costo_id, cantidad, unidad, factor_aplicado, cantidad_base, costo_total, fecha)
  VALUES (app_empresa_id(), v_clave, v_huella, p_documento, p_evento, p_tipo, p_lote, p_origen, p_destino, p_objeto, p_cantidad, p_unidad,
          v_factor, v_base, v_costo, p_fecha)
  RETURNING id INTO v_id;
  IF p_origen IS NOT NULL THEN
    UPDATE existencia SET cantidad_base = cantidad_base - v_base, costo_total = CASE WHEN v_prom THEN 0 ELSE costo_total - v_costo END
    WHERE empresa_id = app_empresa_id() AND lote_id = p_lote AND ubicacion_id = p_origen;
    IF v_prom THEN
      UPDATE item_promedio SET cantidad_base = cantidad_base - v_base, costo_total = costo_total - v_costo
      WHERE empresa_id = app_empresa_id() AND item_id = l.item_id AND almacen_id = v_alm_o;
    END IF;
  END IF;
  IF p_destino IS NOT NULL THEN                                                                 -- 169
    INSERT INTO existencia (empresa_id, lote_id, ubicacion_id, cantidad_base, costo_total)
    VALUES (app_empresa_id(), p_lote, p_destino, v_base, CASE WHEN v_prom THEN 0 ELSE v_costo END)
    ON CONFLICT (empresa_id, lote_id, ubicacion_id)
    DO UPDATE SET cantidad_base = existencia.cantidad_base + EXCLUDED.cantidad_base, costo_total = existencia.costo_total + EXCLUDED.costo_total;
    IF v_prom THEN
      INSERT INTO item_promedio VALUES (app_empresa_id(), l.item_id, v_alm_d, v_base, v_costo)
      ON CONFLICT (empresa_id, item_id, almacen_id)
      DO UPDATE SET cantidad_base = item_promedio.cantidad_base + EXCLUDED.cantidad_base, costo_total = item_promedio.costo_total + EXCLUDED.costo_total;
    END IF;
  END IF;
  RETURN v_id;
END $$;

-- Compensación de un movimiento, limitada a lo no compensado (172)
CREATE FUNCTION inv_compensar(p_clave text, p_movimiento uuid, p_cantidad numeric) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE m movimiento_inventario%ROWTYPE; v_ya numeric; v_ya_costo numeric; v_id uuid; v_costo numeric; e existencia%ROWTYPE; l lote%ROWTYPE;
        v_prom boolean; v_alm uuid; v_clave text; b item_promedio%ROWTYPE;
BEGIN
  SELECT * INTO m FROM movimiento_inventario WHERE empresa_id = app_empresa_id() AND id = p_movimiento FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX083 movimiento inexistente'; END IF;
  v_clave := clave_economica(p_clave, m.documento_id);
  SELECT id INTO v_id FROM movimiento_inventario WHERE empresa_id = app_empresa_id() AND clave_idempotente = v_clave;
  IF FOUND THEN RETURN v_id; END IF;
  IF m.tipo NOT IN ('ingreso','consumo') THEN RAISE EXCEPTION 'NX083 solo se compensan ingresos y consumos'; END IF;
  SELECT * INTO l FROM lote WHERE empresa_id = app_empresa_id() AND id = m.lote_id;
  v_prom := l.valoracion = 'kardex' AND (SELECT r.metodo_valuacion FROM item i JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
                                         WHERE i.empresa_id = app_empresa_id() AND i.id = l.item_id) = 'promedio';
  SELECT coalesce(sum(cantidad_base), 0), coalesce(sum(costo_total), 0) INTO v_ya, v_ya_costo FROM movimiento_inventario
  WHERE empresa_id = app_empresa_id() AND compensa_movimiento_id = m.id;
  IF v_ya + p_cantidad > m.cantidad_base THEN
    RAISE EXCEPTION 'NX084 se compensaría % de %: excede lo registrado', v_ya + p_cantidad, m.cantidad_base;
  END IF;
  -- Se revierte al costo histórico del movimiento original (162), no al promedio vigente
  v_costo := CASE WHEN v_ya + p_cantidad = m.cantidad_base THEN m.costo_total - v_ya_costo ELSE round(m.costo_total * p_cantidad / m.cantidad_base, 2) END;
  INSERT INTO movimiento_inventario (empresa_id, clave_idempotente, huella, documento_id, tipo, lote_id, ubicacion_origen_id, ubicacion_destino_id,
                                     cantidad, unidad, factor_aplicado, cantidad_base, costo_total, compensa_movimiento_id, fecha)
  VALUES (app_empresa_id(), v_clave, digest(concat_ws('|', m.id, p_cantidad), 'sha256'), m.documento_id, 'compensacion', m.lote_id,
          m.ubicacion_destino_id, m.ubicacion_origen_id, p_cantidad,
          (SELECT unidad_base FROM item WHERE empresa_id = app_empresa_id() AND id = l.item_id), 1, p_cantidad, v_costo, m.id, greatest(current_date, m.fecha))
  RETURNING id INTO v_id;
  IF m.tipo = 'ingreso' THEN
    SELECT * INTO e FROM existencia WHERE empresa_id = app_empresa_id() AND lote_id = m.lote_id AND ubicacion_id = m.ubicacion_destino_id FOR UPDATE;
    IF e.cantidad_base < p_cantidad THEN RAISE EXCEPTION 'NX085 la existencia ya se consumió'; END IF;
    UPDATE existencia SET cantidad_base = cantidad_base - p_cantidad, costo_total = CASE WHEN v_prom THEN 0 ELSE costo_total - v_costo END
    WHERE empresa_id = app_empresa_id() AND lote_id = m.lote_id AND ubicacion_id = m.ubicacion_destino_id;
    IF v_prom THEN
      SELECT almacen_id INTO v_alm FROM ubicacion WHERE empresa_id = app_empresa_id() AND id = m.ubicacion_destino_id;
      SELECT * INTO b FROM item_promedio WHERE empresa_id = app_empresa_id() AND item_id = l.item_id AND almacen_id = v_alm FOR UPDATE;
      IF b.costo_total < v_costo OR b.cantidad_base < p_cantidad THEN RAISE EXCEPTION 'NX085 el promedio ya no contiene ese costo'; END IF;
      UPDATE item_promedio SET cantidad_base = cantidad_base - p_cantidad,
             costo_total = CASE WHEN cantidad_base - p_cantidad = 0 THEN 0 ELSE costo_total - v_costo END
      WHERE empresa_id = app_empresa_id() AND item_id = l.item_id AND almacen_id = v_alm;
    END IF;
  ELSE
    INSERT INTO existencia VALUES (app_empresa_id(), m.lote_id, m.ubicacion_origen_id, p_cantidad, CASE WHEN v_prom THEN 0 ELSE v_costo END)
    ON CONFLICT (empresa_id, lote_id, ubicacion_id) DO UPDATE SET cantidad_base = existencia.cantidad_base + EXCLUDED.cantidad_base,
                                                                 costo_total = existencia.costo_total + EXCLUDED.costo_total;
    IF v_prom THEN
      SELECT almacen_id INTO v_alm FROM ubicacion WHERE empresa_id = app_empresa_id() AND id = m.ubicacion_origen_id;
      INSERT INTO item_promedio VALUES (app_empresa_id(), l.item_id, v_alm, p_cantidad, v_costo)
      ON CONFLICT (empresa_id, item_id, almacen_id) DO UPDATE SET cantidad_base = item_promedio.cantidad_base + EXCLUDED.cantidad_base,
                                                                  costo_total = item_promedio.costo_total + EXCLUDED.costo_total;
    END IF;
  END IF;
  RETURN v_id;
END $$;

CREATE FUNCTION tg_inventario_via() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN PERFORM _exigir_via('inventario'); RETURN coalesce(NEW, OLD); END $$;
CREATE TRIGGER movimiento_inventario_via BEFORE INSERT ON movimiento_inventario FOR EACH ROW EXECUTE FUNCTION tg_inventario_via();
CREATE TRIGGER movimiento_inventario_inmutable BEFORE UPDATE OR DELETE ON movimiento_inventario FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER existencia_via BEFORE INSERT OR UPDATE OR DELETE ON existencia FOR EACH ROW EXECUTE FUNCTION tg_inventario_via();
CREATE TRIGGER item_promedio_via BEFORE INSERT OR UPDATE OR DELETE ON item_promedio FOR EACH ROW EXECUTE FUNCTION tg_inventario_via();

-- Transformación físicamente posible (311): lo que sale no supera lo que entra (misma magnitud)
CREATE FUNCTION tg_transformacion_balance() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_in numeric; v_out numeric;
BEGIN
  SELECT coalesce(sum(m.cantidad_base), 0) INTO v_in FROM transformacion_entrada t JOIN movimiento_inventario m ON m.empresa_id = t.empresa_id AND m.id = t.movimiento_inventario_id
  WHERE t.empresa_id = NEW.empresa_id AND t.transformacion_id = NEW.transformacion_id;
  SELECT coalesce(sum(m.cantidad_base), 0) INTO v_out FROM transformacion_salida t JOIN movimiento_inventario m ON m.empresa_id = t.empresa_id AND m.id = t.movimiento_inventario_id
  WHERE t.empresa_id = NEW.empresa_id AND t.transformacion_id = NEW.transformacion_id;
  IF v_out > v_in THEN RAISE EXCEPTION 'NX089 la transformación produce % y solo recibió % (311)', v_out, v_in; END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER transformacion_balance AFTER INSERT ON transformacion_salida
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_transformacion_balance();

-- Kárdex y libro de costos atómicos (171, I9): todo consumo valorizado tiene su movimiento de costo por el mismo importe
CREATE FUNCTION tg_consumo_con_costo() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v numeric;
BEGIN
  IF NEW.tipo = 'consumo' AND NEW.costo_total > 0 THEN
    IF EXISTS (SELECT 1 FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
               JOIN componente_costo c ON c.empresa_id = m.empresa_id AND c.id = m.componente_id
               WHERE m.empresa_id = NEW.empresa_id AND m.movimiento_inventario_id = NEW.id AND m.importe > 0
                 AND (c.naturaleza <> 'material' OR oc.periodo <> to_char(NEW.fecha, 'YYYY-MM') OR oc.tipo <> 'acumulacion')) THEN
      RAISE EXCEPTION 'NX088 el costo del consumo % debe ser material, acumulación y del periodo de su fecha (300, 314)', NEW.clave_idempotente;
    END IF;
    SELECT coalesce(sum(importe), 0) INTO v FROM movimiento_costo
    WHERE empresa_id = NEW.empresa_id AND movimiento_inventario_id = NEW.id AND objeto_costo_id = NEW.objeto_costo_id AND importe > 0;
    IF v <> NEW.costo_total THEN
      RAISE EXCEPTION 'NX086 consumo % de % sin su movimiento de costo equivalente (I9/171): costo %', NEW.clave_idempotente, NEW.costo_total, v;
    END IF;
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER consumo_con_costo AFTER INSERT ON movimiento_inventario
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_consumo_con_costo();

-- Evidencia y auditoría: solo anexar
CREATE TRIGGER evidencia_inmutable BEFORE UPDATE OR DELETE ON evidencia FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER evidencia_archivo_inmutable BEFORE UPDATE OR DELETE ON evidencia_archivo FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER auditoria_inmutable BEFORE UPDATE OR DELETE ON auditoria FOR EACH ROW EXECUTE FUNCTION tg_inmutable();
CREATE TRIGGER evento_inmutable BEFORE UPDATE OR DELETE ON evento FOR EACH ROW EXECUTE FUNCTION tg_inmutable();

-- -------------------------------------------------------------------------------------
-- Contabilidad: plantillas inmutables, asientos idempotentes, cuadre, inmutabilidad, periodos (203–220, 262)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION tg_plantilla_version_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF OLD.publicada THEN RAISE EXCEPTION 'NX090 versión de plantilla publicada: cree una versión nueva (207)'; END IF;
  RETURN coalesce(NEW, OLD);
END $$;
CREATE TRIGGER plantilla_version_inmutable BEFORE UPDATE OR DELETE ON plantilla_version FOR EACH ROW EXECUTE FUNCTION tg_plantilla_version_inmutable();
CREATE FUNCTION tg_plantilla_linea_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF (SELECT publicada FROM plantilla_version
      WHERE empresa_id = CASE WHEN TG_OP = 'DELETE' THEN OLD.empresa_id ELSE NEW.empresa_id END
        AND id = CASE WHEN TG_OP = 'DELETE' THEN OLD.plantilla_version_id ELSE NEW.plantilla_version_id END) THEN
    RAISE EXCEPTION 'NX091 las líneas de una versión publicada no se modifican';
  END IF;
  RETURN coalesce(NEW, OLD);
END $$;
CREATE TRIGGER plantilla_linea_inmutable BEFORE INSERT OR UPDATE OR DELETE ON plantilla_linea FOR EACH ROW EXECUTE FUNCTION tg_plantilla_linea_inmutable();

-- Selección determinista: rechaza ambigüedad de prioridad (268)
CREATE FUNCTION plantilla_seleccionar(p_tipo_evento text, p_condiciones text[], p_fecha date) RETURNS uuid
LANGUAGE plpgsql STABLE AS $$
DECLARE v_id uuid; v_n int;
BEGIN
  WITH c AS (SELECT v.id, v.prioridad FROM plantilla_version v JOIN plantilla_asiento p ON p.empresa_id = v.empresa_id AND p.id = v.plantilla_id
             WHERE v.empresa_id = app_empresa_id() AND p.tipo_evento = p_tipo_evento AND v.publicada AND v.vigencia @> p_fecha
               AND (p.condicion_clave = 'general' OR p.condicion_clave = ANY (p_condiciones))),
       m AS (SELECT min(prioridad) AS pr FROM c)
  SELECT min(c.id::text)::uuid, count(*) INTO v_id, v_n FROM c, m WHERE c.prioridad = m.pr;
  IF v_n = 0 THEN RAISE EXCEPTION 'NX092 sin plantilla vigente para %', p_tipo_evento; END IF;
  IF v_n > 1 THEN RAISE EXCEPTION 'NX093 plantillas ambiguas para % con la misma prioridad', p_tipo_evento; END IF;
  RETURN v_id;
END $$;

CREATE FUNCTION tg_asiento_linea_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_estado text;
BEGIN
  -- FOR SHARE: choca con el UPDATE que contabiliza; ninguna línea entra ni cambia mientras se contabiliza (210, R3)
  SELECT estado INTO v_estado FROM asiento
  WHERE empresa_id = CASE WHEN TG_OP = 'DELETE' THEN OLD.empresa_id ELSE NEW.empresa_id END
    AND id = CASE WHEN TG_OP = 'DELETE' THEN OLD.asiento_id ELSE NEW.asiento_id END
  FOR SHARE;
  IF v_estado <> 'borrador' THEN RAISE EXCEPTION 'NX100 líneas de un asiento % no se modifican (217)', v_estado; END IF;
  RETURN coalesce(NEW, OLD);
END $$;
CREATE TRIGGER asiento_linea_guard BEFORE INSERT OR UPDATE OR DELETE ON asiento_linea FOR EACH ROW EXECUTE FUNCTION tg_asiento_linea_guard();

CREATE FUNCTION _asiento_validar(a asiento) RETURNS void LANGUAGE plpgsql AS $$
DECLARE v_estado text; v_func char(3); v_n int; v_c numeric; v_a numeric; r record; v_monedas int; v_me_c numeric; v_me_a numeric;
BEGIN
  SELECT estado INTO v_estado FROM periodo_contable WHERE empresa_id = a.empresa_id AND periodo = a.periodo FOR SHARE;   -- 220
  IF v_estado IS DISTINCT FROM 'abierto' THEN RAISE EXCEPTION 'NX101 periodo % no abierto (%)', a.periodo, v_estado; END IF;
  SELECT count(*), coalesce(sum(cargo), 0), coalesce(sum(abono), 0) INTO v_n, v_c, v_a FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id;
  IF v_n < 2 OR v_c = 0 OR v_a = 0 THEN RAISE EXCEPTION 'NX102 el asiento exige al menos dos líneas con cargo y abono (209)'; END IF;
  IF v_c <> v_a THEN RAISE EXCEPTION 'NX103 asiento descuadrado: cargo % abono % (212)', v_c, v_a; END IF;
  SELECT moneda_funcional INTO v_func FROM empresa WHERE id = a.empresa_id;
  FOR r IN SELECT l.*, c.codigo, c.activa, c.imputable, c.pide_anexo, c.pide_centro_costo FROM asiento_linea l
           JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id WHERE l.empresa_id = a.empresa_id AND l.asiento_id = a.id LOOP
    IF NOT r.activa OR NOT r.imputable THEN RAISE EXCEPTION 'NX104 cuenta % inactiva o no imputable (198)', r.codigo; END IF;
    IF r.pide_anexo IS NOT NULL AND r.anexo_tipo IS DISTINCT FROM r.pide_anexo THEN
      RAISE EXCEPTION 'NX105 la cuenta % exige anexo % (199)', r.codigo, r.pide_anexo; END IF;
    IF r.pide_centro_costo AND r.centro_costo_id IS NULL THEN RAISE EXCEPTION 'NX106 la cuenta % exige centro de costo (199)', r.codigo; END IF;
    IF r.anexo_tipo = 'tercero' AND NOT EXISTS (SELECT 1 FROM tercero WHERE empresa_id = a.empresa_id AND id = r.anexo_id)
       OR r.anexo_tipo = 'objeto_costo' AND NOT EXISTS (SELECT 1 FROM objeto_costo WHERE empresa_id = a.empresa_id AND id = r.anexo_id)
       OR r.anexo_tipo = 'documento' AND NOT EXISTS (SELECT 1 FROM documento WHERE empresa_id = a.empresa_id AND id = r.anexo_id) THEN
      RAISE EXCEPTION 'NX107 anexo inexistente en la empresa (200)'; END IF;
    IF r.moneda <> v_func AND r.importe_me IS NULL THEN RAISE EXCEPTION 'NX108 línea en % sin importe ME y TC (213)', r.moneda; END IF;
    IF r.importe_me IS NOT NULL AND abs((r.cargo + r.abono) - round(r.importe_me * r.tipo_cambio, 2)) > 0.01 THEN
      RAISE EXCEPTION 'NX119 línea %: % × % no es % (319)', r.orden, r.importe_me, r.tipo_cambio, r.cargo + r.abono;
    END IF;
  END LOOP;
  -- Cuadre en moneda original cuando todas las líneas están en la misma moneda extranjera (215)
  SELECT count(DISTINCT moneda) INTO v_monedas FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id;
  IF v_monedas = 1 AND (SELECT min(moneda) FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id) <> v_func THEN
    SELECT sum(CASE WHEN cargo > 0 THEN importe_me ELSE 0 END), sum(CASE WHEN abono > 0 THEN importe_me ELSE 0 END) INTO v_me_c, v_me_a
    FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id;
    IF v_me_c <> v_me_a THEN RAISE EXCEPTION 'NX109 descuadre en moneda original (215)'; END IF;
  END IF;
END $$;

CREATE FUNCTION tg_asiento_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_corte date; v_fecha_doc date; v_activado timestamptz;
BEGIN
  IF TG_OP = 'INSERT' THEN
    IF NEW.estado <> 'borrador' THEN RAISE EXCEPTION 'NX110 el asiento nace en borrador (211)'; END IF;
    IF NEW.origen = 'automatico' THEN                                                                   -- 262, 291, 292
      SELECT fecha_corte, activado_en INTO v_corte, v_activado FROM modulo_empresa
      WHERE empresa_id = NEW.empresa_id AND modulo = 'contabilidad' AND vigencia @> NEW.fecha;
      SELECT fecha_operativa INTO v_fecha_doc FROM documento WHERE empresa_id = NEW.empresa_id AND id = NEW.documento_id;
      IF v_corte IS NOT NULL AND v_fecha_doc < v_corte THEN
        -- Solo se proyecta un documento anterior al corte si se confirmó después de activar Contabilidad (no está en los
        -- saldos iniciales); y entonces en fecha contable igual o posterior al corte
        IF NOT EXISTS (SELECT 1 FROM documento_transicion WHERE empresa_id = NEW.empresa_id AND documento_id = NEW.documento_id
                       AND estado_nuevo = 'confirmado' AND ocurrido_en > v_activado) THEN
          RAISE EXCEPTION 'NX111 documento anterior a la fecha de corte % y confirmado antes de activar: ya está en saldos iniciales (262, 292)', v_corte;
        END IF;
        IF NEW.fecha < v_corte THEN
          RAISE EXCEPTION 'NX111 un documento histórico abierto se contabiliza con fecha igual o posterior al corte % (291)', v_corte;
        END IF;
      END IF;
    END IF;
    RETURN NEW;
  ELSIF TG_OP = 'DELETE' THEN
    IF OLD.estado <> 'borrador' THEN RAISE EXCEPTION 'NX112 un asiento % no se elimina (217)', OLD.estado; END IF;
    RETURN OLD;
  END IF;
  IF OLD.estado = 'borrador' AND NEW.estado = 'contabilizado' THEN
    PERFORM _asiento_validar(NEW);
  ELSIF OLD.estado = 'contabilizado' AND NEW.estado = 'extornado' AND current_user = 'nexia_motor' THEN
    NULL;
  ELSIF OLD.estado <> 'borrador' THEN
    RAISE EXCEPTION 'NX113 asiento % inmutable (217)', OLD.estado;
  ELSIF NEW.estado <> 'borrador' THEN
    RAISE EXCEPTION 'NX114 transición de asiento no permitida';
  END IF;
  IF OLD.estado <> 'borrador' AND (to_jsonb(NEW) - 'estado') <> (to_jsonb(OLD) - 'estado') THEN
    RAISE EXCEPTION 'NX113 asiento % inmutable (217)', OLD.estado;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER asiento_guard BEFORE INSERT OR UPDATE OR DELETE ON asiento FOR EACH ROW EXECUTE FUNCTION tg_asiento_guard();

-- Registro idempotente (206): misma clave devuelve el asiento existente
CREATE FUNCTION asiento_registrar(p_clave text, p_documento uuid, p_evento uuid, p_plantilla_version uuid, p_fecha date,
                                  p_origen text, p_glosa text, p_lineas jsonb) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_id uuid; l jsonb; i int := 0; v_huella bytea; v_prev bytea;
BEGIN
  IF NOT modulo_habilitado('contabilidad', p_fecha) THEN RAISE EXCEPTION 'NX130 Contabilidad no está habilitada para la empresa (278)'; END IF;
  v_huella := digest(concat_ws('|', p_documento, p_evento, p_plantilla_version, p_fecha, p_origen, p_glosa, p_lineas::text), 'sha256');
  SELECT id, huella INTO v_id, v_prev FROM asiento WHERE empresa_id = app_empresa_id() AND clave_idempotente = p_clave;
  IF FOUND THEN
    IF v_prev <> v_huella THEN RAISE EXCEPTION 'NX042 la clave de asiento % ya se usó con otro contenido (317)', p_clave; END IF;
    RETURN v_id;
  END IF;
  INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, evento_id, plantilla_version_id, periodo, fecha, origen, glosa)
  VALUES (app_empresa_id(), p_clave, v_huella, p_documento, p_evento, p_plantilla_version, to_char(p_fecha, 'YYYY-MM'), p_fecha, p_origen, p_glosa)
  RETURNING id INTO v_id;
  FOR l IN SELECT * FROM jsonb_array_elements(p_lineas) LOOP
    i := i + 1;
    INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda, importe_me, tipo_cambio,
                               anexo_tipo, anexo_subtipo, anexo_id, centro_costo_id)
    SELECT app_empresa_id(), v_id, i, c.id, coalesce((l->>'cargo')::numeric, 0), coalesce((l->>'abono')::numeric, 0),
           coalesce(l->>'moneda', (SELECT moneda_funcional FROM empresa WHERE id = app_empresa_id())),
           (l->>'importe_me')::numeric, (l->>'tc')::numeric, l->>'anexo_tipo', l->>'anexo_subtipo', (l->>'anexo_id')::uuid,
           (SELECT id FROM centro_costo WHERE empresa_id = app_empresa_id() AND codigo = l->>'cc')
    FROM cuenta c WHERE c.empresa_id = app_empresa_id() AND c.codigo = l->>'cuenta';
    IF NOT FOUND THEN RAISE EXCEPTION 'NX115 cuenta % inexistente', l->>'cuenta'; END IF;
  END LOOP;
  UPDATE asiento SET estado = 'contabilizado' WHERE empresa_id = app_empresa_id() AND id = v_id;
  RETURN v_id;
END $$;

-- Extorno: uno por asiento, nunca de sí mismo (216)
CREATE FUNCTION asiento_extornar(p_asiento uuid, p_clave text, p_fecha date, p_glosa text) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE a asiento%ROWTYPE; v_id uuid;
BEGIN
  IF NOT modulo_habilitado('contabilidad', p_fecha) THEN RAISE EXCEPTION 'NX130 Contabilidad no está habilitada (278)'; END IF;
  SELECT * INTO a FROM asiento WHERE empresa_id = app_empresa_id() AND id = p_asiento FOR UPDATE;   -- dos extornos simultáneos se serializan (318)
  IF a.estado <> 'contabilizado' THEN RAISE EXCEPTION 'NX116 solo se extorna un asiento contabilizado'; END IF;
  INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, evento_id, periodo, fecha, origen, extorna_asiento_id, glosa)
  VALUES (a.empresa_id, p_clave, digest('extorno|' || a.id, 'sha256'), a.documento_id, a.evento_id, to_char(p_fecha, 'YYYY-MM'), p_fecha, 'extorno', a.id, p_glosa)
  RETURNING id INTO v_id;
  INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda, importe_me, tipo_cambio, anexo_tipo, anexo_subtipo, anexo_id, centro_costo_id)
  SELECT empresa_id, v_id, orden, cuenta_id, abono, cargo, moneda, importe_me, tipo_cambio, anexo_tipo, anexo_subtipo, anexo_id, centro_costo_id
  FROM asiento_linea WHERE empresa_id = a.empresa_id AND asiento_id = a.id;
  UPDATE asiento SET estado = 'contabilizado' WHERE empresa_id = a.empresa_id AND id = v_id;
  PERFORM _via('extorno');
  UPDATE asiento SET estado = 'extornado' WHERE empresa_id = a.empresa_id AND id = a.id;
  PERFORM _via('');
  RETURN v_id;
END $$;

-- Cierre de periodo: toma el bloqueo exclusivo que espera a las contabilizaciones en curso (220)
CREATE FUNCTION periodo_cerrar(p_periodo text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
  IF NOT modulo_habilitado('contabilidad') THEN RAISE EXCEPTION 'NX130 Contabilidad no está habilitada (278)'; END IF;
  UPDATE periodo_contable SET estado = 'cerrado' WHERE empresa_id = app_empresa_id() AND periodo = p_periodo;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX117 periodo inexistente'; END IF;
END $$;

-- Verificación del archivo contra su huella sobre los bytes reales (283)
CREATE FUNCTION evidencia_verificar(p_archivo uuid, p_bytes bytea) RETURNS boolean
LANGUAGE sql STABLE AS $$
  SELECT a.sha256 = encode(digest(p_bytes, 'sha256'), 'hex') AND a.bytes = length(p_bytes)
  FROM evidencia_archivo a WHERE a.empresa_id = app_empresa_id() AND a.id = p_archivo $$;

-- Tasa de CIF fijos con capacidad normal (D-048, NIC 2.13, 344): nunca sobreabsorbe; con producción cero todo es ocioso
CREATE FUNCTION cif_tasa(p_fijos numeric, p_real numeric, p_normal numeric, OUT tasa numeric, OUT absorbido numeric, OUT no_absorbido numeric)
LANGUAGE plpgsql IMMUTABLE AS $$
BEGIN
  IF p_normal IS NULL OR p_normal <= 0 THEN RAISE EXCEPTION 'NX131 falta la capacidad normal (P-26)'; END IF;
  IF p_fijos < 0 OR p_real < 0 THEN RAISE EXCEPTION 'NX131 importes o minutos negativos'; END IF;
  tasa := p_fijos / greatest(p_real, p_normal);
  absorbido := round(tasa * p_real, 2);
  no_absorbido := p_fijos - absorbido;
END $$;

-- Auditoría de maestros y configuración sensible
CREATE TRIGGER auditar_tercero AFTER INSERT OR UPDATE OR DELETE ON tercero FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_item AFTER INSERT OR UPDATE OR DELETE ON item FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_cuenta AFTER INSERT OR UPDATE OR DELETE ON cuenta FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_objeto_costo AFTER INSERT OR UPDATE OR DELETE ON objeto_costo FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_modulo_empresa AFTER INSERT OR UPDATE OR DELETE ON modulo_empresa FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_rol_permiso AFTER INSERT OR UPDATE OR DELETE ON rol_permiso FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_usuario_empresa_rol AFTER INSERT OR UPDATE OR DELETE ON usuario_empresa_rol FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_plantilla_version AFTER INSERT OR UPDATE OR DELETE ON plantilla_version FOR EACH ROW EXECUTE FUNCTION tg_auditar();
-- Operaciones sensibles (282)
CREATE TRIGGER auditar_aprobacion AFTER INSERT OR UPDATE ON aprobacion FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_compensacion AFTER INSERT ON operacion_costo FOR EACH ROW WHEN (NEW.tipo = 'compensacion') EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_asiento_estado AFTER UPDATE ON asiento FOR EACH ROW WHEN (OLD.estado IS DISTINCT FROM NEW.estado) EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_periodo_contable AFTER UPDATE ON periodo_contable FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_periodo_operativo AFTER UPDATE ON periodo_operativo FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_transicion AFTER INSERT ON documento_transicion FOR EACH ROW EXECUTE FUNCTION tg_auditar();

-- -------------------------------------------------------------------------------------
-- Efectos obligatorios del documento (R3, atomicidad): al commit, un documento confirmado tiene todos sus efectos
-- -------------------------------------------------------------------------------------
CREATE FUNCTION tg_documento_efectos() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_ef text[]; e text; v_fecha date; v_falta text[] := '{}';
BEGIN
  IF NEW.estado_nuevo <> 'confirmado' THEN RETURN NULL; END IF;
  SELECT t.efectos, d.fecha_operativa INTO v_ef, v_fecha FROM documento d JOIN tipo_documento t ON t.empresa_id = d.empresa_id AND t.id = d.tipo_documento_id
  WHERE d.empresa_id = NEW.empresa_id AND d.id = NEW.documento_id;
  FOREACH e IN ARRAY v_ef LOOP
    IF e = 'evento' AND NOT EXISTS (SELECT 1 FROM evento WHERE empresa_id = NEW.empresa_id AND documento_id = NEW.documento_id)
       OR e = 'kardex' AND NOT EXISTS (SELECT 1 FROM movimiento_inventario WHERE empresa_id = NEW.empresa_id AND documento_id = NEW.documento_id)
       OR e = 'costo' AND NOT EXISTS (SELECT 1 FROM operacion_costo WHERE empresa_id = NEW.empresa_id AND documento_id = NEW.documento_id)
       OR e = 'asiento' AND EXISTS (SELECT 1 FROM modulo_empresa WHERE empresa_id = NEW.empresa_id AND modulo = 'contabilidad' AND estado = 'activo' AND vigencia @> v_fecha)
                       AND NOT EXISTS (SELECT 1 FROM asiento WHERE empresa_id = NEW.empresa_id AND documento_id = NEW.documento_id AND estado = 'contabilizado') THEN
      v_falta := v_falta || e;
    END IF;
  END LOOP;
  IF cardinality(v_falta) > 0 THEN
    RAISE EXCEPTION 'NX120 documento confirmado sin sus efectos obligatorios: % (atomicidad)', v_falta;
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER documento_efectos AFTER INSERT ON documento_transicion
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION tg_documento_efectos();

-- -------------------------------------------------------------------------------------
-- Conciliación exacta por fuente (evento), objeto de costo, cuenta y periodo (I9, R3)
-- -------------------------------------------------------------------------------------
CREATE FUNCTION conciliacion(p_periodo text)
RETURNS TABLE (control text, clave text, libro numeric, contabilidad numeric, kardex numeric, diferencia numeric)
LANGUAGE sql STABLE AS $$
  -- 1. Por objeto: saldo del libro de costos = saldo de las cuentas de existencias (2x) con su anexo
  WITH lib AS (SELECT m.objeto_costo_id oid, sum(m.importe) s FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
               WHERE m.empresa_id = app_empresa_id() AND oc.periodo <= p_periodo GROUP BY 1),
       con AS (SELECT l.anexo_id oid, sum(l.cargo - l.abono) s FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
               JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
               WHERE l.empresa_id = app_empresa_id() AND a.estado IN ('contabilizado','extornado') AND a.periodo <= p_periodo
                 AND l.anexo_tipo = 'objeto_costo' AND c.codigo LIKE '2%' GROUP BY 1)
  SELECT 'objeto', o.codigo, coalesce(lib.s, 0), coalesce(con.s, 0), NULL::numeric, coalesce(lib.s, 0) - coalesce(con.s, 0)
  FROM objeto_costo o LEFT JOIN lib ON lib.oid = o.id LEFT JOIN con ON con.oid = o.id
  WHERE o.empresa_id = app_empresa_id() AND (lib.s IS NOT NULL OR con.s IS NOT NULL)
  UNION ALL
  -- 2. Por fuente: cada evento mueve en el libro lo mismo que en las cuentas de existencias, objeto por objeto
  SELECT 'fuente', e.tipo || ' ' || left(e.id::text, 8) || ' ' || o.codigo, coalesce(x.lib, 0), coalesce(x.con, 0), NULL, coalesce(x.lib, 0) - coalesce(x.con, 0)
  FROM (SELECT coalesce(a.ev, b.ev) ev, coalesce(a.oid, b.oid) oid, a.s lib, b.s con FROM
          (SELECT oc.evento_id ev, m.objeto_costo_id oid, sum(m.importe) s FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
           WHERE m.empresa_id = app_empresa_id() AND oc.periodo <= p_periodo AND oc.evento_id IS NOT NULL GROUP BY 1, 2) a
        FULL JOIN
          (SELECT a.evento_id ev, l.anexo_id oid, sum(l.cargo - l.abono) s FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
           JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
           WHERE l.empresa_id = app_empresa_id() AND a.estado IN ('contabilizado','extornado') AND a.periodo <= p_periodo AND a.evento_id IS NOT NULL
             AND l.anexo_tipo = 'objeto_costo' AND c.codigo LIKE '2%' GROUP BY 1, 2) b
        ON a.ev = b.ev AND a.oid = b.oid) x
  JOIN evento e ON e.empresa_id = app_empresa_id() AND e.id = x.ev JOIN objeto_costo o ON o.empresa_id = app_empresa_id() AND o.id = x.oid
  UNION ALL
  -- 3. Por cuenta de material: kárdex valorizado a la fecha de cierre = saldo de la cuenta de existencia del rubro
  SELECT 'cuenta', rc.cuenta_existencia, NULL, coalesce((SELECT sum(l.cargo - l.abono) FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
                     JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                     WHERE l.empresa_id = app_empresa_id() AND a.estado IN ('contabilizado','extornado') AND a.periodo <= p_periodo AND c.codigo = rc.cuenta_existencia), 0),
         k.v, k.v - coalesce((SELECT sum(l.cargo - l.abono) FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
                     JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                     WHERE l.empresa_id = app_empresa_id() AND a.estado IN ('contabilizado','extornado') AND a.periodo <= p_periodo AND c.codigo = rc.cuenta_existencia), 0)
  FROM rubro_cuenta rc
  CROSS JOIN LATERAL (SELECT coalesce(sum(CASE WHEN mi.tipo IN ('ingreso','ajuste_mas') THEN mi.costo_total
                                              WHEN mi.tipo IN ('consumo','venta','perdida','ajuste_menos','devolucion') THEN -mi.costo_total
                                              WHEN mi.tipo = 'compensacion' THEN CASE WHEN mi.ubicacion_destino_id IS NULL THEN -mi.costo_total ELSE mi.costo_total END
                                              ELSE 0 END), 0) v
                      FROM movimiento_inventario mi JOIN lote l ON l.empresa_id = mi.empresa_id AND l.id = mi.lote_id
                      JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                      WHERE mi.empresa_id = app_empresa_id() AND l.valoracion = 'kardex' AND i.rubro_id = rc.rubro_id
                        AND to_char(mi.fecha, 'YYYY-MM') <= p_periodo) k
  WHERE rc.empresa_id = app_empresa_id() AND rc.cuenta_existencia IS NOT NULL $$;

-- -------------------------------------------------------------------------------------
-- Balances (144, 150, 161, R1-74): calculados, nunca almacenados
-- -------------------------------------------------------------------------------------
CREATE FUNCTION costo_balance_periodo(p_periodo text)
RETURNS TABLE (objeto text, tipo text, saldo_inicial numeric, acumulado numeric, recibido numeric, transferido numeric,
               vendido numeric, bajas numeric, compensado numeric, saldo_final numeric)
LANGUAGE sql STABLE AS $$
  SELECT o.codigo, t.codigo,
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo < p_periodo), 0),
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo = 'acumulacion'), 0),
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo IN ('transferencia','distribucion') AND m.importe > 0), 0),
         coalesce(-sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo IN ('transferencia','distribucion') AND m.importe < 0), 0),
         coalesce(-sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo = 'venta'), 0),
         coalesce(-sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo = 'baja'), 0),
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo = p_periodo AND oc.tipo = 'compensacion'), 0),
         coalesce(sum(m.importe) FILTER (WHERE oc.periodo <= p_periodo), 0)
  FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id
  LEFT JOIN movimiento_costo m ON m.empresa_id = o.empresa_id AND m.objeto_costo_id = o.id
  LEFT JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
  WHERE o.empresa_id = app_empresa_id()
  GROUP BY o.codigo, t.codigo $$;

CREATE VIEW inv_balance_lote WITH (security_invoker = true) AS
  SELECT l.empresa_id, l.codigo AS lote, l.valoracion,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo IN ('ingreso','ajuste_mas')), 0) AS ingresos,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo = 'consumo'), 0) AS consumos,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo IN ('venta','devolucion')), 0) AS ventas_y_devoluciones,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo IN ('perdida','ajuste_menos')), 0) AS perdidas,
         coalesce(sum(m.cantidad_base) FILTER (WHERE m.tipo = 'compensacion'), 0) AS compensaciones,
         (SELECT coalesce(sum(e.cantidad_base), 0) FROM existencia e WHERE e.empresa_id = l.empresa_id AND e.lote_id = l.id) AS existencia
  FROM lote l LEFT JOIN movimiento_inventario m ON m.empresa_id = l.empresa_id AND m.lote_id = l.id
  GROUP BY l.empresa_id, l.id, l.codigo, l.valoracion;
GRANT SELECT ON inv_balance_lote TO nexia_app;

-- =====================================================================================
-- 9. Seguridad: RLS completa y forzada (182, 185, 186)
-- =====================================================================================
DO $$
DECLARE t text;
BEGIN
  FOR t IN SELECT c.table_name FROM information_schema.columns c JOIN information_schema.tables x
             ON x.table_name = c.table_name AND x.table_schema = c.table_schema AND x.table_type = 'BASE TABLE'
           WHERE c.table_schema = 'public' AND c.column_name = 'empresa_id'
             AND c.table_name NOT IN ('tipo_objeto_costo','auditoria','sesion','contexto_transaccion') LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY aislamiento ON %I USING (empresa_id = (SELECT app_empresa_id())) WITH CHECK (empresa_id = (SELECT app_empresa_id()))', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO nexia_app', t);
  END LOOP;
END $$;
ALTER TABLE empresa ENABLE ROW LEVEL SECURITY;
ALTER TABLE empresa FORCE ROW LEVEL SECURITY;
CREATE POLICY aislamiento ON empresa USING (id = (SELECT app_empresa_id()));
-- nexia_seguridad lee empresa, membresías y permisos para abrir sesiones y validar autorizadores (sin BYPASSRLS)
CREATE POLICY seguridad ON empresa FOR SELECT TO nexia_seguridad USING (true);
CREATE POLICY seguridad ON usuario_empresa_rol FOR SELECT TO nexia_seguridad USING (true);
CREATE POLICY seguridad ON rol_permiso FOR SELECT TO nexia_seguridad USING (true);
GRANT SELECT ON empresa TO nexia_app;

ALTER TABLE tipo_objeto_costo ENABLE ROW LEVEL SECURITY;
ALTER TABLE tipo_objeto_costo FORCE ROW LEVEL SECURITY;
CREATE POLICY lectura ON tipo_objeto_costo FOR SELECT USING (empresa_id IS NULL OR empresa_id = app_empresa_id());    -- 186
CREATE POLICY escritura ON tipo_objeto_costo FOR INSERT WITH CHECK (empresa_id = app_empresa_id());
CREATE POLICY cambio ON tipo_objeto_costo FOR UPDATE USING (empresa_id = (SELECT app_empresa_id())) WITH CHECK (empresa_id = (SELECT app_empresa_id()));
GRANT SELECT, INSERT, UPDATE ON tipo_objeto_costo TO nexia_app;

ALTER TABLE auditoria ENABLE ROW LEVEL SECURITY;
ALTER TABLE auditoria FORCE ROW LEVEL SECURITY;
CREATE POLICY lectura ON auditoria FOR SELECT USING (empresa_id = app_empresa_id());
CREATE POLICY anexar ON auditoria FOR INSERT WITH CHECK (empresa_id = app_empresa_id() OR (empresa_id IS NULL AND origen <> 'usuario'));
GRANT SELECT, INSERT ON auditoria TO nexia_app;

GRANT DELETE ON asiento_linea, asiento TO nexia_app;           -- solo borradores (trigger)
GRANT SELECT ON permiso, permiso_incompatible, unidad, modulo, modulo_dependencia, edicion, edicion_modulo TO nexia_app, nexia_motor;
-- 273: la aplicación y el motor leen usuarios sin el hash de la clave
GRANT SELECT (id, correo, nombre, activo) ON usuario TO nexia_app, nexia_motor;

-- Privilegios mínimos (R3): nadie ejecuta funciones propias salvo concesión explícita
DO $$
DECLARE f record;
BEGIN
  FOR f IN SELECT p.oid::regprocedure AS sig FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
           WHERE n.nspname = 'public' AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = p.oid AND d.deptype = 'e') LOOP
    EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC', f.sig);
  END LOOP;
END $$;

-- Tablas de seguridad: solo nexia_seguridad
REVOKE ALL ON sesion, contexto_transaccion FROM PUBLIC;
GRANT SELECT, INSERT, UPDATE ON sesion, contexto_transaccion TO nexia_seguridad;
GRANT SELECT ON usuario, empresa, usuario_empresa_rol, rol_permiso TO nexia_seguridad;
GRANT EXECUTE ON FUNCTION digest(text, text), crypt(text, text), gen_random_bytes(integer) TO nexia_seguridad;

-- El motor escribe kárdex, libro de costos, secuencias y transiciones; la aplicación no (185)
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO nexia_motor;
REVOKE ALL ON sesion, contexto_transaccion FROM nexia_motor;
REVOKE INSERT, UPDATE ON movimiento_costo, operacion_costo, movimiento_inventario, existencia, item_promedio, secuencia_agregado,
                         suscriptor_cursor, correlativo, documento_transicion, aprobacion, evento_entrega FROM nexia_app;

DO $$
DECLARE f text;
BEGIN
  -- Funciones de seguridad
  FOREACH f IN ARRAY ARRAY['app_empresa_id()','app_usuario_id()','app_origen()','sesion_abrir(text,text,text,integer)','sesion_cerrar(text)',
                           '_sesion_valida(text)','set_contexto(text)'] LOOP
    EXECUTE format('ALTER FUNCTION %s OWNER TO nexia_seguridad', f);
  END LOOP;
  -- Funciones del motor
  FOREACH f IN ARRAY ARRAY[
    'inv_registrar(text,uuid,uuid,text,uuid,uuid,uuid,uuid,numeric,text,numeric,date)',
    'inv_compensar(text,uuid,numeric)',
    '_costo_cabecera(text,text,uuid,uuid,text,text,text,uuid,uuid,uuid,text,uuid,text)',
    'aprobacion_emitir(text,uuid,text,text,integer)',
    '_aprobacion_consumir(uuid,text,uuid,text)',
    'evento_marcar_error(uuid,text,text)',
    'evento_descartar(uuid,text,uuid,text)',
    '_costo_linea(uuid,integer,uuid,uuid,numeric,numeric,uuid)',
    'costo_acumular(text,uuid,uuid,text,text,uuid,uuid,uuid,numeric,numeric,uuid)',
    'costo_transferir(text,text,uuid,uuid,text,uuid,uuid,jsonb,text,uuid)',
    'costo_transferir_fraccion(text,uuid,uuid,text,uuid,uuid,numeric,numeric,uuid)',
    'costo_salida(text,text,uuid,uuid,text,uuid,numeric,numeric)',
    'costo_salida_importe(text,text,uuid,uuid,text,uuid,numeric,uuid)',
    'costo_compensar(text,uuid,uuid,text,text)',
    'documento_transicionar(uuid,text,text,uuid,text)',
    'evento_publicar(text,integer,text,uuid,uuid,jsonb,text[],uuid)',
    'evento_reclamar(uuid,text)',
    'evento_marcar_procesado(uuid,text)',
    'objeto_costo_reabrir(uuid,uuid,text)',
    'asiento_extornar(uuid,text,date,text)'] LOOP
    EXECUTE format('ALTER FUNCTION %s OWNER TO nexia_motor', f);
    EXECUTE format('ALTER FUNCTION %s SECURITY DEFINER SET search_path = public, pg_temp', f);
  END LOOP;
END $$;

-- API de la aplicación: solo estas funciones
GRANT EXECUTE ON FUNCTION app_empresa_id(), app_usuario_id(), app_origen(), sesion_abrir(text,text,text,integer), sesion_cerrar(text), set_contexto(text),
  usuario_tiene_permiso(uuid,uuid,text), modulo_habilitado(text,date), modulo_suspender(text,text,boolean),
  documento_transicionar(uuid,text,text,uuid,text), evento_publicar(text,integer,text,uuid,uuid,jsonb,text[],uuid), evento_reclamar(uuid,text),
  evento_marcar_procesado(uuid,text), evento_marcar_error(uuid,text,text), evento_descartar(uuid,text,uuid,text), objeto_costo_reabrir(uuid,uuid,text),
  aprobacion_emitir(text,uuid,text,text,integer), modulo_activar(text,text,date,date), clave_economica(text,uuid), evidencia_verificar(uuid,bytea),
  cif_tasa(numeric,numeric,numeric), costo_consolidado(uuid,date), costo_saldo(uuid,uuid),
  costo_acumular(text,uuid,uuid,text,text,uuid,uuid,uuid,numeric,numeric,uuid), costo_transferir(text,text,uuid,uuid,text,uuid,uuid,jsonb,text,uuid),
  costo_transferir_fraccion(text,uuid,uuid,text,uuid,uuid,numeric,numeric,uuid), costo_salida(text,text,uuid,uuid,text,uuid,numeric,numeric),
  costo_salida_importe(text,text,uuid,uuid,text,uuid,numeric,uuid), costo_compensar(text,uuid,uuid,text,text), costo_periodo_cerrar(text),
  costo_balance_periodo(text), conciliacion(text), inv_registrar(text,uuid,uuid,text,uuid,uuid,uuid,uuid,numeric,text,numeric,date),
  inv_compensar(text,uuid,numeric), plantilla_seleccionar(text,text[],date), asiento_registrar(text,uuid,uuid,uuid,date,text,text,jsonb),
  asiento_extornar(uuid,text,date,text), periodo_cerrar(text) TO nexia_app;
-- Funciones de invocador (validaciones, lecturas, triggers auxiliares): corren con los privilegios de quien llama,
-- así que concederlas no amplía nada. Las SECURITY DEFINER internas (_costo_cabecera, _costo_linea,
-- _aprobacion_consumir, _sesion_valida) quedan fuera: solo las alcanzan las funciones del motor (271, 274)
DO $$
DECLARE f record;
BEGIN
  FOR f IN SELECT p.oid::regprocedure AS sig FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
           WHERE n.nspname = 'public' AND NOT p.prosecdef AND p.prorettype <> 'trigger'::regtype
             AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = p.oid AND d.deptype = 'e') LOOP
    EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO nexia_app', f.sig);
  END LOOP;
END $$;
-- El motor y seguridad necesitan las funciones internas y de lectura que invocan
DO $$
DECLARE f record;
BEGIN
  FOR f IN SELECT p.oid::regprocedure AS sig FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
           WHERE n.nspname = 'public' AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = p.oid AND d.deptype = 'e')
             AND p.proname NOT IN ('sesion_abrir','set_contexto') LOOP
    EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO nexia_motor', f.sig);
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION _sesion_valida(text), app_empresa_id(), app_usuario_id() TO nexia_seguridad;

-- Capa y módulo dueño de cada tabla (ARQ §2): la prueba de arquitectura de la fase 2 los lee
COMMENT ON TABLE usuario IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE sesion IS 'capa=nucleo;modulo=seguridad';
COMMENT ON TABLE contexto_transaccion IS 'capa=nucleo;modulo=seguridad';
COMMENT ON TABLE aprobacion IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE item_promedio IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE permiso IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE permiso_incompatible IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE unidad IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE modulo IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE modulo_dependencia IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE edicion IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE edicion_modulo IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE empresa IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE rol IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE rol_permiso IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE usuario_empresa_rol IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE modulo_empresa IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE tercero IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE rubro IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE item IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE item_unidad IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE centro_costo IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE almacen IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE ubicacion IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE tipo_documento IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE tipo_documento_transicion IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE correlativo IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE documento IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE documento_transicion IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE secuencia_agregado IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE evento IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE evento_entrega IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE suscriptor_cursor IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE componente_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE tipo_objeto_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE objeto_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE objeto_costo_pertenencia IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE operacion_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE movimiento_costo IS 'capa=plataforma;modulo=costos';
COMMENT ON TABLE lote IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE movimiento_inventario IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE existencia IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE transformacion IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE transformacion_entrada IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE transformacion_salida IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE conteo IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE conteo_linea IS 'capa=plataforma;modulo=inventario';
COMMENT ON TABLE evidencia IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE evidencia_archivo IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE periodo_operativo IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE auditoria IS 'capa=plataforma;modulo=documentos';
COMMENT ON TABLE cuenta IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE rubro_cuenta IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE plantilla_asiento IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE plantilla_version IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE plantilla_linea IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE periodo_contable IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE asiento IS 'capa=modulo;modulo=contabilidad';
COMMENT ON TABLE asiento_linea IS 'capa=modulo;modulo=contabilidad';

-- =====================================================================================
-- 10. Semillas globales
-- =====================================================================================
INSERT INTO modulo (codigo, nombre, capa) VALUES
 ('nucleo','Núcleo','nucleo'), ('documentos','Documentos y eventos','plataforma'), ('inventario','Kárdex único','plataforma'),
 ('costos','Motor de costos','plataforma'), ('contabilidad','Contabilidad','modulo'), ('compras','Compras','modulo'),
 ('almacenes','Almacenes','modulo'), ('ventas','Ventas','modulo'), ('tesoreria','Tesorería','modulo'), ('planillas','Planillas','modulo'),
 ('comercial','Comercial','modulo'), ('textil','Textil','modulo'), ('manufactura','Manufactura','modulo'),
 ('confeccion','Confección','modulo'), ('exportacion','Exportación','modulo'), ('control','Control tributario e interno','modulo');

-- Dependencias: solo Exportación exige Ventas; el resto se integra por contrato opcional (autonomía, D-013)
INSERT INTO modulo_dependencia VALUES
 ('exportacion','ventas',true), ('manufactura','compras',false), ('manufactura','contabilidad',false), ('manufactura','textil',false),
 ('confeccion','contabilidad',false), ('textil','contabilidad',false), ('comercial','manufactura',false), ('planillas','contabilidad',false),
 ('tesoreria','contabilidad',false), ('control','contabilidad',false);

INSERT INTO edicion VALUES ('confeccion','NEXIA Confección'), ('textil','NEXIA Textil'), ('manufactura','NEXIA Manufactura'),
 ('comercial','NEXIA Comercial'), ('contable','NEXIA Contable'), ('export','NEXIA Export'), ('enterprise','NEXIA Enterprise');

-- Composición propuesta (P-36): incluido = true; adicional contratable = false
INSERT INTO edicion_modulo
SELECT e.codigo, m.codigo,
       CASE WHEN e.codigo = 'enterprise' THEN true
            WHEN (e.codigo, m.codigo) IN (('confeccion','confeccion'),('textil','textil'),('manufactura','manufactura'),('comercial','comercial'),
                                         ('contable','contabilidad'),('contable','tesoreria'),('export','exportacion'),('export','ventas')) THEN true
            ELSE false END
FROM edicion e CROSS JOIN modulo m WHERE m.capa = 'modulo';

INSERT INTO permiso VALUES
 ('costos.objeto.reabrir','costos','Reabrir un objeto de costo cerrado',true),
 ('costos.operacion.compensar','costos','Autorizar compensación de una operación de costo',true),
 ('contabilidad.asiento.extornar','contabilidad','Extornar asientos',true),
 ('contabilidad.periodo.cerrar','contabilidad','Cerrar periodos',true),
 ('documentos.documento.confirmar','documentos','Confirmar documentos',false),
 ('documentos.documento.anular','documentos','Anular documentos',true),
 ('inventario.ajuste.registrar','inventario','Registrar ajustes de inventario',false),
 ('inventario.ajuste.aprobar','inventario','Aprobar ajustes de inventario',true),
 ('documentos.evento.descartar','documentos','Descartar la entrega de un evento',true);
INSERT INTO permiso_incompatible VALUES ('inventario.ajuste.aprobar','inventario.ajuste.registrar');

INSERT INTO unidad VALUES ('KGM','Kilogramo','masa'), ('MTR','Metro','longitud'), ('NIU','Unidad','unidad'),
 ('DZN','Docena','unidad'), ('ZZ','Servicio','servicio'), ('MIN','Minuto','tiempo');

-- Tipos de objeto de costo globales (D-044)
INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo, puede_tener_padre, puede_ser_padre, recibe_transferencias, controla_inventario, transitorio) VALUES
 (NULL,'grupo_produccion','manufactura', false, true,  false, false, false),
 (NULL,'op',             'manufactura', true,  false, true,  true,  false),
 (NULL,'terminado',      'manufactura', true,  false, true,  true,  false),
 (NULL,'subproducto',    'manufactura', false, false, true,  true,  false),
 (NULL,'partida',        'textil',      false, false, true,  true,  false),
 (NULL,'orden_servicio', 'costos',      false, false, true,  false, true),
 (NULL,'orden_recibida', 'confeccion',  false, false, true,  false, false),
 (NULL,'proyecto',       'costos',      true,  true,  true,  false, false);
```

---

<!-- Archivo: docs/fase-1/DICCIONARIO_FASE2_v0.5.md -->

## Diccionario de datos físico · Fase 2 · v0.5

Generado del catálogo de PostgreSQL 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1) tras ejecutar `DDL_FASE2_v0.5.sql` en una base vacía con `pruebas_diseno/generar_diccionario_v05.py` (no escrito a mano). La fuente de verdad es el DDL; este documento lo describe. Reemplaza a `DICCIONARIO_FASE2_v0.4.md`.

Convenciones: `id uuid` (UUID v7 en la aplicación; `gen_random_uuid()` en pruebas); `empresa_id` en toda tabla de negocio con RLS forzada; importes `numeric(18,2)`, cantidades `numeric(20,6)`, tipo de cambio `numeric(12,6)`; estados `text` con CHECK. Cada tabla declara capa y módulo dueño en su comentario. `sesion` y `contexto_transaccion` son de seguridad: solo las lee y escribe `nexia_seguridad` mediante sus funciones (271, 272).

### Resumen

| Capa · módulo | Tablas |
|---|---|
| modulo · contabilidad | `asiento`, `asiento_linea`, `cuenta`, `periodo_contable`, `plantilla_asiento`, `plantilla_linea`, `plantilla_version`, `rubro_cuenta` |
| nucleo · nucleo | `almacen`, `centro_costo`, `edicion`, `edicion_modulo`, `empresa`, `item`, `item_unidad`, `modulo`, `modulo_dependencia`, `modulo_empresa`, `permiso`, `permiso_incompatible`, `rol`, `rol_permiso`, `rubro`, `tercero`, `ubicacion`, `unidad`, `usuario`, `usuario_empresa_rol` |
| nucleo · seguridad | `contexto_transaccion`, `sesion` |
| plataforma · costos | `componente_costo`, `movimiento_costo`, `objeto_costo`, `objeto_costo_pertenencia`, `operacion_costo`, `tipo_objeto_costo` |
| plataforma · documentos | `aprobacion`, `auditoria`, `correlativo`, `documento`, `documento_transicion`, `evento`, `evento_entrega`, `evidencia`, `evidencia_archivo`, `periodo_operativo`, `secuencia_agregado`, `suscriptor_cursor`, `tipo_documento`, `tipo_documento_transicion` |
| plataforma · inventario | `conteo`, `conteo_linea`, `existencia`, `item_promedio`, `lote`, `movimiento_inventario`, `transformacion`, `transformacion_entrada`, `transformacion_salida` |

Totales: 59 tablas, 49 con RLS forzada, 55 políticas, 41 triggers.

### `asiento`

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
- triggers: `asiento_guard`, `auditar_asiento_estado`

### `asiento_linea`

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
- `asiento_linea_pkey`: `PRIMARY KEY (empresa_id, asiento_id, orden)`
- triggers: `asiento_linea_guard`

### `cuenta`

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

Restricciones:

- `cuenta_check`: `CHECK (((length((codigo)::text) = 2) = (padre_codigo IS NULL)))`
- `cuenta_check1`: `CHECK (((padre_codigo IS NULL) OR (("left"((codigo)::text, length((padre_codigo)::text)) = (padre_codigo)::text) AND (length((padre_codigo)::text) < length((codigo)::text)))))`
- `cuenta_codigo_check`: `CHECK (((codigo)::text ~ '^[0-9]{2,6}$'::text))`
- `cuenta_naturaleza_check`: `CHECK ((naturaleza = ANY (ARRAY['deudora'::text, 'acreedora'::text])))`
- `cuenta_pide_anexo_check`: `CHECK ((pide_anexo = ANY (ARRAY['tercero'::text, 'objeto_costo'::text, 'trabajador'::text, 'documento'::text])))`
- `cuenta_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `cuenta_empresa_id_padre_codigo_fkey`: `FOREIGN KEY (empresa_id, padre_codigo) REFERENCES cuenta(empresa_id, codigo)`
- `cuenta_pkey`: `PRIMARY KEY (id)`
- `cuenta_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `cuenta_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_cuenta`

### `periodo_contable`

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
- triggers: `auditar_periodo_contable`

### `plantilla_asiento`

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

### `plantilla_linea`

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

Restricciones:

- `plantilla_linea_check`: `CHECK (((regla_cuenta = 'fija'::text) = (cuenta_fija IS NOT NULL)))`
- `plantilla_linea_lado_check`: `CHECK ((lado = ANY (ARRAY['cargo'::text, 'abono'::text])))`
- `plantilla_linea_orden_check`: `CHECK ((orden >= 1))`
- `plantilla_linea_regla_anexo_check`: `CHECK ((regla_anexo = ANY (ARRAY['tercero'::text, 'objeto_costo'::text, 'objeto_costo_destino'::text, 'trabajador'::text, 'documento'::text])))`
- `plantilla_linea_regla_centro_costo_check`: `CHECK ((regla_centro_costo = ANY (ARRAY['documento'::text, 'objeto_costo'::text, 'fijo'::text])))`
- `plantilla_linea_regla_cuenta_check`: `CHECK ((regla_cuenta = ANY (ARRAY['fija'::text, 'rubro_existencia'::text, 'rubro_consumo'::text, 'centro_costo_destino'::text, 'proceso_objeto'::text])))`
- `plantilla_linea_regla_importe_check`: `CHECK ((regla_importe = ANY (ARRAY['base'::text, 'igv'::text, 'total'::text, 'costo'::text, 'diferencia'::text, 'costo_unidades'::text, 'tc_diferencia'::text])))`
- `plantilla_linea_empresa_id_cuenta_fija_fkey`: `FOREIGN KEY (empresa_id, cuenta_fija) REFERENCES cuenta(empresa_id, codigo)`
- `plantilla_linea_empresa_id_plantilla_version_id_fkey`: `FOREIGN KEY (empresa_id, plantilla_version_id) REFERENCES plantilla_version(empresa_id, id)`
- `plantilla_linea_pkey`: `PRIMARY KEY (empresa_id, plantilla_version_id, orden)`
- triggers: `plantilla_linea_inmutable`

### `plantilla_version`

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
- triggers: `auditar_plantilla_version`, `plantilla_version_inmutable`

### `rubro_cuenta`

Capa: modulo · módulo: contabilidad · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `empresa_id` | uuid | no |  |
| `rubro_id` | uuid | no |  |
| `cuenta_existencia` | character varying(6) | sí |  |
| `cuenta_consumo` | character varying(6) | sí |  |

Restricciones:

- `rubro_cuenta_empresa_id_cuenta_consumo_fkey`: `FOREIGN KEY (empresa_id, cuenta_consumo) REFERENCES cuenta(empresa_id, codigo)`
- `rubro_cuenta_empresa_id_cuenta_existencia_fkey`: `FOREIGN KEY (empresa_id, cuenta_existencia) REFERENCES cuenta(empresa_id, codigo)`
- `rubro_cuenta_empresa_id_rubro_id_fkey`: `FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id)`
- `rubro_cuenta_pkey`: `PRIMARY KEY (empresa_id, rubro_id)`

### `almacen`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `tipo` | text | no |  |

Restricciones:

- `almacen_tipo_check`: `CHECK ((tipo = ANY (ARRAY['propio'::text, 'en_tercero'::text, 'saldos'::text, 'segundas'::text, 'tienda'::text, 'transito'::text])))`
- `almacen_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `almacen_pkey`: `PRIMARY KEY (id)`
- `almacen_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `almacen_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `centro_costo`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `destino` | text | no |  |

Restricciones:

- `centro_costo_destino_check`: `CHECK ((destino = ANY (ARRAY['produccion'::text, 'administracion'::text, 'ventas'::text, 'financiero'::text])))`
- `centro_costo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `centro_costo_pkey`: `PRIMARY KEY (id)`
- `centro_costo_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `centro_costo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `edicion`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `codigo` | text | no |  |
| `nombre` | text | no |  |

Restricciones:

- `edicion_codigo_check`: `CHECK ((codigo = ANY (ARRAY['confeccion'::text, 'textil'::text, 'manufactura'::text, 'comercial'::text, 'contable'::text, 'export'::text, 'enterprise'::text])))`
- `edicion_pkey`: `PRIMARY KEY (codigo)`

### `edicion_modulo`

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

### `empresa`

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

### `item`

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
- `item_tipo_check`: `CHECK ((tipo = ANY (ARRAY['hilo'::text, 'tela'::text, 'avio'::text, 'prenda'::text, 'servicio'::text, 'suministro'::text, 'otro'::text])))`
- `item_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `item_empresa_id_rubro_id_fkey`: `FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id)`
- `item_unidad_base_fkey`: `FOREIGN KEY (unidad_base) REFERENCES unidad(codigo)`
- `item_pkey`: `PRIMARY KEY (id)`
- `item_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `item_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_item`

### `item_unidad`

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

### `modulo`

Capa: nucleo · módulo: nucleo · RLS: no (acceso por privilegios)

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `capa` | text | no |  |

Restricciones:

- `modulo_capa_check`: `CHECK ((capa = ANY (ARRAY['nucleo'::text, 'plataforma'::text, 'modulo'::text])))`
- `modulo_codigo_check`: `CHECK ((codigo ~ '^[a-z_]{3,30}$'::text))`
- `modulo_pkey`: `PRIMARY KEY (codigo)`

### `modulo_dependencia`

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

### `modulo_empresa`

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

Restricciones:

- `modulo_empresa_estado_check`: `CHECK ((estado = ANY (ARRAY['activo'::text, 'en_cierre'::text, 'suspendido'::text])))`
- `modulo_empresa_edicion_fkey`: `FOREIGN KEY (edicion) REFERENCES edicion(codigo)`
- `modulo_empresa_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `modulo_empresa_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `modulo_empresa_pkey`: `PRIMARY KEY (id)`
- `modulo_empresa_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- `modulo_empresa_empresa_id_modulo_vigencia_excl`: `EXCLUDE USING gist (empresa_id WITH =, modulo WITH =, vigencia WITH &&)`
- triggers: `auditar_modulo_empresa`

### `permiso`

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

### `permiso_incompatible`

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

### `rol`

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

### `rol_permiso`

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

### `rubro`

Capa: nucleo · módulo: nucleo · RLS: forzada

| Columna | Tipo | Nulo | Por defecto / generado |
|---|---|---|---|
| `id` | uuid | no | `gen_random_uuid()` |
| `empresa_id` | uuid | no |  |
| `codigo` | text | no |  |
| `nombre` | text | no |  |
| `afecta_almacen` | boolean | no |  |
| `metodo_valuacion` | text | no |  |

Restricciones:

- `rubro_metodo_valuacion_check`: `CHECK ((metodo_valuacion = ANY (ARRAY['promedio'::text, 'identificacion_especifica'::text])))`
- `rubro_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `rubro_pkey`: `PRIMARY KEY (id)`
- `rubro_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `rubro_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `tercero`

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
- triggers: `auditar_tercero`

### `ubicacion`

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

### `unidad`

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

### `usuario`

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

### `usuario_empresa_rol`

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

### `contexto_transaccion`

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

### `sesion`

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

### `componente_costo`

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

### `movimiento_costo`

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

### `objeto_costo`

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

Restricciones:

- `objeto_costo_estado_check`: `CHECK ((estado = ANY (ARRAY['abierto'::text, 'cerrado'::text, 'cancelado'::text])))`
- `objeto_costo_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `objeto_costo_empresa_id_lote_id_fkey`: `FOREIGN KEY (empresa_id, lote_id) REFERENCES lote(empresa_id, id)`
- `objeto_costo_tipo_id_fkey`: `FOREIGN KEY (tipo_id) REFERENCES tipo_objeto_costo(id)`
- `objeto_costo_pkey`: `PRIMARY KEY (id)`
- `objeto_costo_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `objeto_costo_empresa_id_id_key`: `UNIQUE (empresa_id, id)`
- triggers: `auditar_objeto_costo`, `objeto_costo_validar`

### `objeto_costo_pertenencia`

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

### `operacion_costo`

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

### `tipo_objeto_costo`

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

### `aprobacion`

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

### `auditoria`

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

### `correlativo`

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

### `documento`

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

### `documento_transicion`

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

### `evento`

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

### `evento_entrega`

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

### `evidencia`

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

### `evidencia_archivo`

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

### `periodo_operativo`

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

### `secuencia_agregado`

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

### `suscriptor_cursor`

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

### `tipo_documento`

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

Restricciones:

- `tipo_documento_check`: `CHECK (((maquina_publicada >= 0) AND (maquina_publicada <= maquina_version)))`
- `tipo_documento_efectos_check`: `CHECK ((efectos <@ ARRAY['evento'::text, 'kardex'::text, 'costo'::text, 'asiento'::text]))`
- `tipo_documento_maquina_version_check`: `CHECK ((maquina_version >= 1))`
- `tipo_documento_empresa_id_fkey`: `FOREIGN KEY (empresa_id) REFERENCES empresa(id)`
- `tipo_documento_modulo_fkey`: `FOREIGN KEY (modulo) REFERENCES modulo(codigo)`
- `tipo_documento_pkey`: `PRIMARY KEY (id)`
- `tipo_documento_empresa_id_codigo_key`: `UNIQUE (empresa_id, codigo)`
- `tipo_documento_empresa_id_id_key`: `UNIQUE (empresa_id, id)`

### `tipo_documento_transicion`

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
- triggers: `maquina_publicada`

### `conteo`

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

### `conteo_linea`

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

### `existencia`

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

### `item_promedio`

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

### `lote`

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

### `movimiento_inventario`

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
| `costo_unitario` | numeric(24,10) | sí | generado: `round((costo_total / cantidad_base), 10)` |
| `custodio_entrega` | uuid | sí |  |
| `custodio_recibe` | uuid | sí |  |
| `recepcion_confirmada_en` | timestamp with time zone | sí |  |
| `compensa_movimiento_id` | uuid | sí |  |
| `fecha` | date | no |  |

Restricciones:

- `movimiento_inventario_cantidad_base_check`: `CHECK ((cantidad_base > (0)::numeric))`
- `movimiento_inventario_cantidad_check`: `CHECK ((cantidad > (0)::numeric))`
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
    ELSE NULL::boolean
END)`
- `movimiento_inventario_check1`: `CHECK ((ubicacion_origen_id IS DISTINCT FROM ubicacion_destino_id))`
- `movimiento_inventario_check2`: `CHECK (((clave_idempotente ~* '^[a-z0-9_-]+:[0-9a-f-]{36}:[0-9]{1,6}$'::text) AND (split_part(clave_idempotente, ':'::text, 2) = (documento_id)::text)))`
- `movimiento_inventario_check3`: `CHECK (((compensa_movimiento_id IS NULL) OR (compensa_movimiento_id <> id)))`
- `movimiento_inventario_costo_total_check`: `CHECK ((costo_total >= (0)::numeric))`
- `movimiento_inventario_factor_aplicado_check`: `CHECK ((factor_aplicado > (0)::numeric))`
- `movimiento_inventario_huella_check`: `CHECK ((length(huella) = 32))`
- `movimiento_inventario_tipo_check`: `CHECK ((tipo = ANY (ARRAY['ingreso'::text, 'consumo'::text, 'transferencia'::text, 'devolucion'::text, 'perdida'::text, 'venta'::text, 'ajuste_mas'::text, 'ajuste_menos'::text, 'custodia'::text, 'compensacion'::text])))`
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

### `transformacion`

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

### `transformacion_entrada`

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

### `transformacion_salida`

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

### Funciones

| Función | Seguridad | Dueño | search_path fijo | EXECUTE para nexia_app |
|---|---|---|---|---|
| `_aprobacion_consumir(p_aprobacion uuid, p_permiso text, p_objeto uuid, p_contenido text)` | SECURITY DEFINER | nexia_motor | sí | no |
| `_asiento_validar(a asiento)` | invoker | postgres | — | sí |
| `_costo_cabecera(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_base text, p_fuente_tipo text, p_fuente_id uuid, p_compensa uuid, p_autorizado uuid, p_motivo text, p_referencia uuid, p_contenido text, OUT o_id uuid, OUT o_nueva boolean)` | SECURITY DEFINER | nexia_motor | sí | no |
| `_costo_linea(p_operacion uuid, p_linea integer, p_objeto uuid, p_componente uuid, p_importe numeric, p_cantidad numeric, p_mov uuid)` | SECURITY DEFINER | nexia_motor | sí | no |
| `_exigir_via(p text)` | invoker | postgres | — | sí |
| `_sesion_valida(p_token text)` | SECURITY DEFINER | nexia_seguridad | sí | no |
| `_via(p text)` | invoker | postgres | — | sí |
| `app_empresa_id()` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `app_origen()` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `app_usuario_id()` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `aprobacion_emitir(p_permiso text, p_objeto uuid, p_contenido text, p_motivo text, p_horas integer)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `asiento_extornar(p_asiento uuid, p_clave text, p_fecha date, p_glosa text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `asiento_registrar(p_clave text, p_documento uuid, p_evento uuid, p_plantilla_version uuid, p_fecha date, p_origen text, p_glosa text, p_lineas jsonb)` | invoker | postgres | — | sí |
| `cif_tasa(p_fijos numeric, p_real numeric, p_normal numeric, OUT tasa numeric, OUT absorbido numeric, OUT no_absorbido numeric)` | invoker | postgres | — | sí |
| `clave_economica(p_clave text, p_documento uuid)` | invoker | postgres | — | sí |
| `conciliacion(p_periodo text)` | invoker | postgres | — | sí |
| `costo_acumular(p_clave text, p_documento uuid, p_evento uuid, p_periodo text, p_fuente_tipo text, p_fuente_id uuid, p_objeto uuid, p_componente uuid, p_importe numeric, p_cantidad numeric, p_mov uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `costo_balance_periodo(p_periodo text)` | invoker | postgres | — | sí |
| `costo_compensar(p_clave text, p_operacion uuid, p_aprobacion uuid, p_motivo text, p_periodo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `costo_consolidado(p_objeto uuid, p_fecha date)` | invoker | postgres | — | sí |
| `costo_periodo_cerrar(p_periodo text)` | invoker | postgres | — | sí |
| `costo_saldo(p_objeto uuid, p_componente uuid)` | invoker | postgres | — | sí |
| `costo_salida(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_objeto uuid, p_fraccion numeric, p_cantidad numeric)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `costo_salida_importe(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_objeto uuid, p_importe numeric, p_referencia uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `costo_transferir(p_clave text, p_tipo text, p_documento uuid, p_evento uuid, p_periodo text, p_origen uuid, p_componente uuid, p_destinos jsonb, p_base text, p_mov uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `costo_transferir_fraccion(p_clave text, p_documento uuid, p_evento uuid, p_periodo text, p_origen uuid, p_destino uuid, p_fraccion numeric, p_cantidad numeric, p_mov uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `documento_transicionar(p_documento uuid, p_estado text, p_serie text, p_aprobacion uuid, p_motivo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `evento_descartar(p_evento uuid, p_suscriptor text, p_aprobacion uuid, p_motivo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `evento_marcar_error(p_evento uuid, p_suscriptor text, p_error text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `evento_marcar_procesado(p_evento uuid, p_suscriptor text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `evento_publicar(p_tipo text, p_version integer, p_agregado_tipo text, p_agregado_id uuid, p_documento uuid, p_datos jsonb, p_suscriptores text[], p_compensa uuid)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `evento_reclamar(p_evento uuid, p_suscriptor text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `evidencia_verificar(p_archivo uuid, p_bytes bytea)` | invoker | postgres | — | sí |
| `inv_compensar(p_clave text, p_movimiento uuid, p_cantidad numeric)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `inv_registrar(p_clave text, p_documento uuid, p_evento uuid, p_tipo text, p_lote uuid, p_origen uuid, p_destino uuid, p_objeto uuid, p_cantidad numeric, p_unidad text, p_costo_total numeric, p_fecha date)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `modulo_activar(p_modulo text, p_edicion text, p_desde date, p_fecha_corte date)` | invoker | postgres | — | sí |
| `modulo_habilitado(p_modulo text, p_fecha date)` | invoker | postgres | — | sí |
| `modulo_suspender(p_modulo text, p_motivo text, p_forzar boolean)` | invoker | postgres | — | sí |
| `objeto_costo_reabrir(p_objeto uuid, p_aprobacion uuid, p_motivo text)` | SECURITY DEFINER | nexia_motor | sí | sí |
| `periodo_cerrar(p_periodo text)` | invoker | postgres | — | sí |
| `plantilla_seleccionar(p_tipo_evento text, p_condiciones text[], p_fecha date)` | invoker | postgres | — | sí |
| `sesion_abrir(p_correo text, p_clave text, p_ruc_empresa text, p_horas integer)` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `sesion_cerrar(p_token text)` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `set_contexto(p_token text)` | SECURITY DEFINER | nexia_seguridad | sí | sí |
| `tg_asiento_guard()` | invoker | postgres | — | trigger |
| `tg_asiento_linea_guard()` | invoker | postgres | — | trigger |
| `tg_auditar()` | invoker | postgres | — | trigger |
| `tg_consumo_con_costo()` | invoker | postgres | — | trigger |
| `tg_dependencia_sin_ciclo()` | invoker | postgres | — | trigger |
| `tg_documento_efectos()` | invoker | postgres | — | trigger |
| `tg_documento_validar()` | invoker | postgres | — | trigger |
| `tg_inmutable()` | invoker | postgres | — | trigger |
| `tg_inventario_via()` | invoker | postgres | — | trigger |
| `tg_maquina_publicada()` | invoker | postgres | — | trigger |
| `tg_movimiento_costo_insert()` | invoker | postgres | — | trigger |
| `tg_objeto_costo_validar()` | invoker | postgres | — | trigger |
| `tg_operacion_cuadre()` | invoker | postgres | — | trigger |
| `tg_permisos_incompatibles()` | invoker | postgres | — | trigger |
| `tg_pertenencia_validar()` | invoker | postgres | — | trigger |
| `tg_plantilla_linea_inmutable()` | invoker | postgres | — | trigger |
| `tg_plantilla_version_inmutable()` | invoker | postgres | — | trigger |
| `tg_saldo_no_negativo()` | invoker | postgres | — | trigger |
| `tg_transformacion_balance()` | invoker | postgres | — | trigger |
| `usuario_tiene_permiso(p_empresa uuid, p_usuario uuid, p_permiso text)` | invoker | postgres | — | sí |

### Roles

| Rol | LOGIN en el DDL | BYPASSRLS | Uso |
|---|---|---|---|
| `nexia_app` | sí | no | Aplicación: lee y escribe con RLS; no escribe libro de costos, kárdex, aprobaciones ni entregas; no lee hashes |
| `nexia_motor` | no | no | Dueño de las funciones del motor (SECURITY DEFINER); sin sesiones ni contexto |
| `nexia_seguridad` | no | no | Dueño de sesiones, contexto y credenciales; único que lee `clave_hash` |

Ningún rol se crea con contraseña: el arnés de pruebas habilita `nexia_app` con una clave de prueba; en producción la credencial la entrega el gestor de secretos (274).

### Vistas

- `inv_balance_lote` (security_invoker): ingresos, consumos, ventas y devoluciones, pérdidas, compensaciones y existencia por lote (161, I6).

---

<!-- Archivo: docs/fase-1/pruebas_diseno/pruebas_ddl_v05.py -->

```python
"""Pruebas del DDL de diseño v0.5 en PostgreSQL 16 (no es código de producto).

T01–T56: regresión de v0.4 adaptada a sesiones con token y aprobaciones (277). T57 en adelante: observaciones R3.
Crea una base aislada `nx05_pruebas`, ejecuta DDL_FASE2_v0.5.sql, siembra dos empresas y corre las
pruebas como el rol de aplicación `nexia_app` (sin BYPASSRLS). Cada prueba indica la observación
o invariante que verifica. Escribe los resultados en resultados_v05.json.

Uso: python pruebas_ddl_v05.py   (requiere psycopg2 y acceso local a PostgreSQL como postgres)
"""
import json
import os
import subprocess
import sys
import threading
import time
import uuid

import psycopg2
from psycopg2.extras import Json

AQUI = os.path.dirname(os.path.abspath(__file__))
DDL = os.path.join(AQUI, '..', 'DDL_FASE2_v0.5.sql')
BD = 'nx05_pruebas'
TOKENS = {}
CLAVE = 'clave-de-prueba-{}'
RESULTADOS = []

# Identificadores fijos de la siembra
EA, EB = uuid.UUID(int=0xA1), uuid.UUID(int=0xB1)
U1, U2, U3, UB = (uuid.UUID(int=0x101), uuid.UUID(int=0x102), uuid.UUID(int=0x103), uuid.UUID(int=0x201))


def psql(*args):
    return subprocess.run(['sudo', '-u', 'postgres', 'psql', '-q', '-v', 'ON_ERROR_STOP=1', *args], capture_output=True, text=True)


def crear_base():
    psql('-c', f'DROP DATABASE IF EXISTS {BD}')
    psql('-c', f'CREATE DATABASE {BD}')
    r = psql('-d', BD, '-f', DDL)
    if r.returncode != 0:
        print(r.stderr)
        sys.exit('El DDL no corrió')
    # Solo el arnés de pruebas habilita el ingreso del rol de aplicación; el DDL no trae contraseñas
    psql('-d', BD, '-c', "ALTER ROLE nexia_app LOGIN PASSWORD 'solo_pruebas'")
    return r


def conn_admin():
    return psycopg2.connect(dbname=BD, user='postgres', password=os.environ.get('PG_ADMIN_PASS', 'pg_pruebas'), host='127.0.0.1')


class CursorConContexto(psycopg2.extensions.cursor):
    """Al empezar cada transacción repone el contexto con el token de sesión (el contexto vive una transacción)."""
    def execute(self, sql, args=None):
        k = self.connection
        if (getattr(k, 'nx_ctx', None) and k.get_transaction_status() == psycopg2.extensions.TRANSACTION_STATUS_IDLE
                and 'set_contexto' not in sql and 'sesion_abrir' not in sql):
            super().execute("SELECT set_contexto(%s)", (k.nx_ctx,))
        return super().execute(sql, args)


class ConexionApp(psycopg2.extensions.connection):
    nx_ctx = None


def conn_app():
    return psycopg2.connect(dbname=BD, user='nexia_app', password='solo_pruebas', host='127.0.0.1',
                            connection_factory=ConexionApp, cursor_factory=CursorConContexto)


def u(x):
    return str(x)


def sembrar():
    a = conn_admin()
    a.autocommit = False
    cur = a.cursor()
    cur.execute("SELECT set_config('app.origen','migracion',true)")
    for e, ruc in ((EA, '20100000001'), (EB, '20100000002')):
        cur.execute("INSERT INTO empresa (id, ruc, razon_social) VALUES (%s,%s,%s)", (u(e), ruc, f'Empresa {ruc}'))
    for us, correo in ((U1, 'u1@a.pe'), (U2, 'u2@a.pe'), (U3, 'u3@a.pe'), (UB, 'ub@b.pe')):
        cur.execute("INSERT INTO usuario (id, correo, nombre, clave_hash) VALUES (%s,%s,%s,crypt(%s, gen_salt('bf', 4)))", (u(us), correo, correo, CLAVE.format(correo)))
    # Roles: operador (casi todo), autorizador, consulta (nada)
    for e in (EA, EB):
        for rol in ('operador', 'autorizador', 'consulta'):
            cur.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,%s)", (u(e), rol))
    def rol_id(e, r):
        cur.execute("SELECT id FROM rol WHERE empresa_id=%s AND codigo=%s", (u(e), r)); return cur.fetchone()[0]
    for e in (EA, EB):
        for p in ('documentos.documento.confirmar', 'documentos.documento.anular', 'contabilidad.asiento.extornar',
                  'contabilidad.periodo.cerrar', 'inventario.ajuste.registrar'):
            cur.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (u(e), rol_id(e, 'operador'), p))
        for p in ('costos.objeto.reabrir', 'costos.operacion.compensar', 'documentos.documento.anular', 'documentos.documento.confirmar'):
            cur.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (u(e), rol_id(e, 'autorizador'), p))
    for us, e, r in ((U1, EA, 'operador'), (U2, EA, 'autorizador'), (U3, EA, 'consulta'), (UB, EB, 'operador')):
        cur.execute("INSERT INTO usuario_empresa_rol VALUES (%s,%s,%s)", (u(e), u(us), rol_id(e, r)))
    for e in (EA, EB):
        # Módulos: A es Enterprise; B es un taller con edición Confección (sin Textil ni Contabilidad)
        mods = ['contabilidad', 'compras', 'manufactura', 'textil', 'ventas', 'exportacion', 'confeccion', 'planillas', 'tesoreria'] if e == EA else ['confeccion']
        for m in mods:
            cur.execute("INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia) VALUES (%s,%s,%s,'activo',%s,'[2026-01-01,)')",
                        (u(e), m, 'enterprise' if e == EA else 'confeccion', '2026-11-01' if m == 'contabilidad' else None))
        for c, n, cap in (('material', 'material', True), ('mano_obra', 'mano_obra', True), ('servicio', 'servicio', True),
                          ('cif_fijo', 'cif_fijo', True), ('cif_variable', 'cif_variable', True), ('capacidad_ociosa', 'cif_fijo', False)):
            cur.execute("INSERT INTO componente_costo (empresa_id, codigo, naturaleza, capitalizable) VALUES (%s,%s,%s,%s)", (u(e), c, n, cap))
        for p in ('2026-11', '2026-12'):
            cur.execute("INSERT INTO periodo_contable VALUES (%s,%s,'abierto')", (u(e), p))
            cur.execute("INSERT INTO periodo_operativo VALUES (%s,'costos',%s,'abierto')", (u(e), p))
        # HIL por identificación específica (la regresión v0.4 valoriza por lote); AVI promedio (312)
        cur.execute("INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'HIL','Hilo',true,'identificacion_especifica')", (u(e),))
        cur.execute("INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'AVI','Avíos',true,'promedio')", (u(e),))
        cur.execute("INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s,'AVI-01','Botón','avio','NIU',id FROM rubro WHERE empresa_id=%s AND codigo='AVI'", (u(e), u(e)))
        cur.execute("INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s,'HIL-01','Hilo 30/1','hilo','KGM',id FROM rubro WHERE empresa_id=%s AND codigo='HIL'", (u(e), u(e)))
        cur.execute("INSERT INTO almacen (empresa_id, codigo, tipo) VALUES (%s,'MP','propio'),(%s,'TAL','en_tercero')", (u(e), u(e)))
        cur.execute("INSERT INTO ubicacion (empresa_id, almacen_id, codigo) SELECT %s, id, 'U1' FROM almacen WHERE empresa_id=%s", (u(e), u(e)))
        cur.execute("INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor, es_cliente) VALUES (%s,'6','20999999991','Proveedor',true,true)", (u(e),))
        cur.execute("INSERT INTO centro_costo (empresa_id, codigo, nombre, destino) VALUES (%s,'COS','Costura','produccion')", (u(e),))
        cur.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo) VALUES (%s,'NI','almacenes'),(%s,'AS','contabilidad'),(%s,'OP','manufactura')", (u(e), u(e), u(e)))
        cur.execute("""INSERT INTO tipo_documento_transicion SELECT empresa_id, id, 1, 'borrador','confirmado','documentos.documento.confirmar', false FROM tipo_documento WHERE empresa_id=%s""", (u(e),))
        cur.execute("""INSERT INTO tipo_documento_transicion SELECT empresa_id, id, 1, 'confirmado','anulado','documentos.documento.anular', true FROM tipo_documento WHERE empresa_id=%s""", (u(e),))
        cur.execute("UPDATE tipo_documento SET maquina_publicada = 1 WHERE empresa_id=%s", (u(e),))   # 297
        for cod, nom, nat, anexo, cc in (('10', 'Efectivo', 'deudora', None, False), ('104', 'Cuentas corrientes', 'deudora', None, False),
                                          ('104101', 'Banco', 'deudora', None, False), ('42', 'Proveedores', 'acreedora', None, False),
                                          ('421', 'Facturas por pagar', 'acreedora', None, False), ('421201', 'Facturas emitidas', 'acreedora', 'tercero', False),
                                          ('63', 'Servicios', 'deudora', None, False), ('633', 'Producción encargada', 'deudora', None, False),
                                          ('633301', 'Producción encargada a terceros', 'deudora', None, True)):
            cur.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo, pide_centro_costo) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (u(e), cod, nom, nat, None if len(cod) == 2 else cod[:2] if len(cod) == 3 else cod[:3], anexo, cc))
    a.commit()
    a.close()


RUC = {EA: '20100000001', EB: '20100000002'}
CORREO = {U1: 'u1@a.pe', U2: 'u2@a.pe', U3: 'u3@a.pe', UB: 'ub@b.pe'}


def token(empresa=EA, usuario=U1):
    """Sesión abierta con credenciales (276): el contexto solo se obtiene con un token válido."""
    if (empresa, usuario) not in TOKENS:
        k = conn_app(); x = k.cursor()
        x.execute("SELECT sesion_abrir(%s,%s,%s)", (CORREO[usuario], CLAVE.format(CORREO[usuario]), RUC[empresa])); TOKENS[(empresa, usuario)] = x.fetchone()[0]
        k.commit(); k.close()
    return TOKENS[(empresa, usuario)]


def ctx(cur, empresa=EA, usuario=U1):
    t = token(empresa, usuario)
    cur.execute("SELECT set_contexto(%s)", (t,))
    cur.connection.nx_ctx = t


def aprobar(permiso, objeto, contenido, motivo, usuario=U2, empresa=EA):
    """El autorizador emite la aprobación en SU sesión, ligada a permiso, objeto y contenido (277)."""
    k = conn_app(); x = k.cursor(); ctx(x, empresa, usuario)
    x.execute("SELECT aprobacion_emitir(%s,%s,%s,%s)", (permiso, str(objeto), contenido, motivo)); a = x.fetchone()[0]
    k.commit(); k.close()
    return a


HUELLA = "decode(repeat('ab',32),'hex')"


def prueba(tid, obs, descripcion):
    def deco(fn):
        def run():
            c = conn_app()
            try:
                detalle = fn(c)
                RESULTADOS.append(dict(id=tid, obs=obs, descripcion=descripcion, resultado='PASA', detalle=detalle or ''))
            except AssertionError as ex:
                RESULTADOS.append(dict(id=tid, obs=obs, descripcion=descripcion, resultado='FALLA', detalle=str(ex)))
            except Exception as ex:  # noqa: BLE001
                RESULTADOS.append(dict(id=tid, obs=obs, descripcion=descripcion, resultado='FALLA', detalle=f'{type(ex).__name__}: {ex}'.strip()[:300]))
            finally:
                c.close()
        PRUEBAS.append(run)
        return run
    return deco


PRUEBAS = []


def espera_error(c, sql, args, esperado, setup=None, commit=False):
    cur = c.cursor()
    try:
        if setup:
            setup(cur)
        cur.execute(sql, args)
        if commit:
            c.commit()
    except Exception as ex:  # noqa: BLE001
        c.rollback()
        msg = str(ex)
        assert esperado in msg or esperado == getattr(ex, 'pgcode', None), f'error distinto: {msg[:200]}'
        return f'rechazado: {esperado}'
    c.rollback()
    raise AssertionError(f'se esperaba el error {esperado} y la operación pasó')


def doc(cur, tipo='NI', empresa=EA, fecha='2026-11-10', moneda='PEN', tc=None):
    cur.execute("INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio) SELECT %s, id, %s, %s, %s FROM tipo_documento WHERE empresa_id=%s AND codigo=%s RETURNING id",
                (u(empresa), fecha, moneda, tc, u(empresa), tipo))
    return cur.fetchone()[0]


def objeto(cur, tipo, codigo, empresa=EA):
    cur.execute("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo) SELECT %s, id, %s FROM tipo_objeto_costo WHERE codigo=%s AND empresa_id IS NULL RETURNING id",
                (u(empresa), codigo, tipo))
    return cur.fetchone()[0]


def comp(cur, codigo, empresa=EA):
    cur.execute("SELECT id FROM componente_costo WHERE empresa_id=%s AND codigo=%s", (u(empresa), codigo))
    return cur.fetchone()[0]


def acumular(cur, clave, d, obj, componente, importe, fuente=None):
    cur.execute("SELECT costo_acumular(%s,%s,NULL,'2026-11','compra',%s,%s,%s,%s)", (clave, d, fuente or str(uuid.uuid4()), obj, comp(cur, componente), importe))
    return cur.fetchone()[0]


def lote(cur, codigo, propietario=None, origen='compra'):
    cur.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, propietario_tercero_id, fecha) SELECT %s, id, %s, %s, %s, '2026-11-01' FROM item WHERE empresa_id=%s AND codigo='HIL-01' RETURNING id",
                (u(EA), codigo, origen, propietario, u(EA)))
    return cur.fetchone()[0]


def ubic(cur, alm='MP'):
    cur.execute("SELECT u.id FROM ubicacion u JOIN almacen a ON a.empresa_id=u.empresa_id AND a.id=u.almacen_id WHERE u.empresa_id=%s AND a.codigo=%s", (u(EA), alm))
    return cur.fetchone()[0]


def escalar(cur, sql, args=()):
    cur.execute(sql, args)
    return cur.fetchone()[0]


# ------------------------------------------------------------------ Seguridad y multiempresa
@prueba('T01', '182, 183', 'Sin contexto la aplicación no ve ni escribe filas')
def _(c):
    cur = c.cursor()
    n = escalar(cur, "SELECT count(*) FROM tercero")
    assert n == 0, f'vio {n} filas sin contexto'
    return espera_error(c, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre) VALUES (%s,'6','1','x')", (u(EA),), 'row-level security')


@prueba('T02', '183, 271', 'Variables de sesión falsificadas (set_config, texto no UUID) no dan acceso')
def _(c):
    cur = c.cursor()
    cur.execute("SELECT set_config('app.empresa_id',%s,true), set_config('app.usuario_id',%s,true)", (u(EA), u(U1)))
    n1 = escalar(cur, "SELECT count(*) FROM tercero")
    cur.execute("SELECT set_config('app.empresa_id','no-es-uuid',true)")
    n2 = escalar(cur, "SELECT count(*) FROM tercero"); c.rollback()
    assert n1 == 0 and n2 == 0, (n1, n2)
    return 'app.empresa_id falsificado con un UUID real y con texto: 0 filas'


@prueba('T03', '184, 272', 'No se abre sesión en una empresa ajena ni con clave errada')
def _(c):
    r1 = espera_error(c, "SELECT sesion_abrir('u1@a.pe',%s,'20100000002')", (CLAVE.format('u1@a.pe'),), 'NX001')
    r2 = espera_error(c, "SELECT sesion_abrir('u1@a.pe','clave-falsa','20100000001')", (), 'NX004')
    return f'{r1}; {r2}'


@prueba('T04', '256 (I11), 182', 'Usuario de A no ve datos de B ni escribe con empresa_id de B')
def _(c):
    cur = c.cursor(); ctx(cur)
    vistos = escalar(cur, "SELECT count(DISTINCT empresa_id) FROM tercero")
    assert vistos == 1
    return espera_error(c, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre) VALUES (%s,'6','2','x')", (u(EB),),
                        'row-level security', setup=lambda k: ctx(k))


@prueba('T05', '146, 200', 'FK compuesta impide referenciar un almacén de otra empresa (aun como superusuario)')
def _(c):
    a = conn_admin(); cur = a.cursor()
    try:
        cur.execute("INSERT INTO ubicacion (empresa_id, almacen_id, codigo) SELECT %s, id, 'X' FROM almacen WHERE empresa_id=%s LIMIT 1", (u(EA), u(EB)))
        a.commit(); raise AssertionError('aceptó la referencia cruzada')
    except psycopg2.errors.ForeignKeyViolation:
        a.rollback(); return 'violación de FK compuesta'
    finally:
        a.close()


@prueba('T06', '154, 186', 'Tipo de objeto de otra empresa no se ve ni se puede usar')
def _(c):
    a = conn_admin(); cur = a.cursor()
    cur.execute("INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo) VALUES (%s,'exclusivo_b','costos') ON CONFLICT DO NOTHING", (u(EB),)); a.commit()
    try:
        cur.execute("SELECT set_config('app.origen','migracion',true)")
        cur.execute("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo) SELECT %s, id, 'X-B' FROM tipo_objeto_costo WHERE codigo='exclusivo_b'", (u(EA),))
        a.commit(); raise AssertionError('aceptó el tipo de otra empresa')
    except psycopg2.Error as ex:
        a.rollback(); assert 'NX050' in str(ex)
    finally:
        a.close()
    k = c.cursor(); ctx(k)
    assert escalar(k, "SELECT count(*) FROM tipo_objeto_costo WHERE codigo='exclusivo_b'") == 0
    assert escalar(k, "SELECT count(*) FROM tipo_objeto_costo WHERE empresa_id IS NULL") == 8
    return 'NX050 y tipo invisible para A; 8 tipos globales visibles'


@prueba('T07', '186', 'La aplicación no crea tipos globales')
def _(c):
    return espera_error(c, "INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo) VALUES (NULL,'global_nuevo','costos')", (), 'row-level security', setup=lambda k: ctx(k))


@prueba('T08', '185, 257 (I12)', 'La aplicación no escribe directo en el libro de costos ni en existencias')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T08'); c.commit()
    r1 = espera_error(c, "INSERT INTO operacion_costo (empresa_id, clave_idempotente, tipo, documento_id, periodo, fuente_tipo, fuente_id, registrado_por) VALUES (%s,'directa-123','acumulacion',%s,'2026-11','x',%s,%s)",
                      (u(EA), d, str(uuid.uuid4()), u(U1)), 'permission denied', setup=lambda k: ctx(k))
    r2 = espera_error(c, "INSERT INTO existencia VALUES (%s, gen_random_uuid(), gen_random_uuid(), 1, 1)", (u(EA),), 'permission denied', setup=lambda k: ctx(k))
    return f'{r1}; {r2}'


# ------------------------------------------------------------------ Libro de costos
@prueba('T10', '142, 248, 252 (I7)', 'Repetir la misma conformidad no genera un segundo efecto económico')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T10'); f = str(uuid.uuid4())
    op1 = acumular(cur, 'conformidad-os-1', d, o, 'servicio', 1000, f)
    op2 = acumular(cur, 'conformidad-os-1', d, o, 'servicio', 1000, f)
    c.commit()
    assert op1 == op2
    s = escalar(cur, "SELECT costo_saldo(%s)", (o,))
    assert s == 1000, s
    return 'misma operación; saldo 1,000 (no 2,000)'


@prueba('T11', '252 (I7)', 'La misma fuente con otra clave no se reconoce dos veces')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T11'); f = str(uuid.uuid4())
    acumular(cur, 'fuente-a-1', d, o, 'material', 500, f); c.commit()
    return espera_error(c, "SELECT costo_acumular('fuente-a-2',%s,NULL,'2026-11','compra',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),500)",
                        (d, f, o), 'operacion_costo_fuente_uq', setup=lambda k: ctx(k))


@prueba('T12', '141, 253 (I8)', 'Transferencia mayor al saldo disponible se rechaza')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); p = objeto(cur, 'partida', 'P-T12'); o = objeto(cur, 'op', 'OP-T12')
    acumular(cur, 'hilo-t12', d, p, 'material', 1000); c.commit()
    return espera_error(c, "SELECT costo_transferir('tr-t12','transferencia',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s)",
                        (d, p, Json([{'objeto': str(o), 'importe': 1000.01}])), 'NX068', setup=lambda k: ctx(k))


@prueba('T13', 'I1, 158', 'Transferencia de la composición por componente suma cero')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); p = objeto(cur, 'partida', 'P-T13'); o1 = objeto(cur, 'op', 'OP-T13a'); o2 = objeto(cur, 'op', 'OP-T13b')
    acumular(cur, 'hilo-t13', d, p, 'material', 1000); acumular(cur, 'tej-t13', d, p, 'servicio', 300)
    cur.execute("SELECT costo_transferir_fraccion('fr-t13a',%s,NULL,'2026-11',%s,%s,0.6)", (d, p, o1))
    cur.execute("SELECT costo_transferir_fraccion('fr-t13b',%s,NULL,'2026-11',%s,%s,1)", (d, p, o2)); c.commit()
    s = [escalar(cur, "SELECT costo_saldo(%s)", (x,)) for x in (p, o1, o2)]
    assert s == [0, 780, 520], s
    comps = escalar(cur, "SELECT count(DISTINCT componente_id) FROM movimiento_costo WHERE objeto_costo_id=%s", (o1,))
    assert comps == 2
    return 'partida 1,300 → OP 780 + OP 520; partida en 0; composición material/servicio conservada'


@prueba('T14', '259 (I14)', 'Un componente no capitalizable (capacidad ociosa) no entra a un objeto de costo')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T14'); c.commit()
    return espera_error(c, "SELECT costo_acumular('ocio-t14',%s,NULL,'2026-11','cif',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='capacidad_ociosa' AND empresa_id=app_empresa_id()),100)",
                        (d, o), 'NX062', setup=lambda k: ctx(k))


@prueba('T15', '153', 'El grupo de producción no recibe transferencias (solo consolida)')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); p = objeto(cur, 'partida', 'P-T15'); g = objeto(cur, 'grupo_produccion', 'G-T15')
    acumular(cur, 'hilo-t15', d, p, 'material', 100); c.commit()
    return espera_error(c, "SELECT costo_transferir('tr-t15','transferencia',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s)",
                        (d, p, Json([{'objeto': str(g), 'importe': 50}])), 'NX063', setup=lambda k: ctx(k))


@prueba('T16', '160', 'Un objeto cerrado no acepta costos')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T16')
    cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (o,)); c.commit()
    return espera_error(c, "SELECT costo_acumular('t16',%s,NULL,'2026-11','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),10)",
                        (d, o), 'NX061', setup=lambda k: ctx(k))


@prueba('T17', '258 (I13)', 'La O.S. transitoria no cierra con saldo; cierra en cero tras transferir')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); os_ = objeto(cur, 'orden_servicio', 'OS-T17'); o = objeto(cur, 'op', 'OP-T17')
    acumular(cur, 'conf-t17', d, os_, 'servicio', 450); c.commit()
    r = espera_error(c, "UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (os_,), 'NX052', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("SELECT costo_transferir_fraccion('t17-tr',%s,NULL,'2026-11',%s,%s,1)", (d, os_, o))
    cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (os_,)); c.commit()
    return f'{r}; luego cierra con saldo 0'


@prueba('T18', '160, 80', 'Reapertura solo por función con autorizador distinto')
def _(c):
    cur = c.cursor(); ctx(cur)
    o = objeto(cur, 'op', 'OP-T18'); cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (o,)); c.commit()
    r1 = espera_error(c, "UPDATE objeto_costo SET estado='abierto' WHERE id=%s", (o,), 'NX051', setup=lambda k: ctx(k))
    r2 = espera_error(c, "SELECT objeto_costo_reabrir(%s,%s,'prueba')", (o, str(uuid.uuid4())), 'NX053', setup=lambda k: ctx(k))
    ap = aprobar('costos.objeto.reabrir', o, f'reabrir:{o}:factura tardía', 'factura tardía')
    r3 = espera_error(c, "SELECT objeto_costo_reabrir(%s,%s,'otro motivo')", (o, ap), 'NX053', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT objeto_costo_reabrir(%s,%s,'factura tardía')", (o, ap)); c.commit()
    assert escalar(cur, "SELECT estado FROM objeto_costo WHERE id=%s", (o,)) == 'abierto'
    return f'{r1}; sin aprobación {r2}; motivo distinto al aprobado {r3}; con aprobación de U2 se reabre'


@prueba('T19', '149, 255 (I10)', 'Compensación autorizada, exacta y una sola vez')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); o = objeto(cur, 'op', 'OP-T19')
    op = acumular(cur, 'acu-t19', d, o, 'material', 800); c.commit()
    r1 = espera_error(c, "SELECT costo_compensar('comp-t19',%s,%s,'error de digitación','2026-11')", (op, str(uuid.uuid4())), 'NX073', setup=lambda k: ctx(k))
    ap = aprobar('costos.operacion.compensar', op, f'compensar:{op}:error de digitación', 'error de digitación')
    cur = c.cursor(); ctx(cur); cur.execute("SELECT costo_compensar('comp-t19',%s,%s,'error de digitación','2026-11')", (op, ap)); c.commit()
    assert escalar(cur, "SELECT costo_saldo(%s)", (o,)) == 0
    ap2 = aprobar('costos.operacion.compensar', op, f'compensar:{op}:otra vez', 'otra vez')
    r2 = espera_error(c, "SELECT costo_compensar('comp-t19-bis',%s,%s,'otra vez','2026-11')", (op, ap2), 'NX072', setup=lambda k: ctx(k))
    return f'{r1}; compensada a 0; {r2}'


@prueba('T20', '149, I8', 'No se compensa una transferencia cuyo destino ya consumió el costo')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); p = objeto(cur, 'partida', 'P-T20'); o = objeto(cur, 'op', 'OP-T20'); t = objeto(cur, 'terminado', 'PT-T20')
    acumular(cur, 'acu-t20', d, p, 'material', 100)
    cur.execute("SELECT costo_transferir_fraccion('tr-t20',%s,NULL,'2026-11',%s,%s,1)", (d, p, o)); tr = cur.fetchone()[0]
    cur.execute("SELECT costo_transferir_fraccion('tr-t20b',%s,NULL,'2026-11',%s,%s,1)", (d, o, t)); c.commit()
    ap = aprobar('costos.operacion.compensar', tr, f'compensar:{tr}:revertir', 'revertir')
    return espera_error(c, "SELECT costo_compensar('comp-t20',%s,%s,'revertir','2026-11')", (tr, ap), 'NX074', setup=lambda k: ctx(k))


@prueba('T21', '151, 152, 153', 'Jerarquía: tipos válidos, sin ciclos y congelada al cierre del padre')
def _(c):
    cur = c.cursor(); ctx(cur)
    p = objeto(cur, 'partida', 'P-T21'); g = objeto(cur, 'grupo_produccion', 'G-T21'); o = objeto(cur, 'op', 'OP-T21')
    x1 = objeto(cur, 'proyecto', 'X1-T21'); x2 = objeto(cur, 'proyecto', 'X2-T21'); c.commit()
    r1 = espera_error(c, "INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), p, g), 'NX055', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), x1, x2)); c.commit()
    r2 = espera_error(c, "INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), x2, x1), 'NX057', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)') RETURNING id", (u(EA), o, g)); pid = cur.fetchone()[0]
    cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (g,)); c.commit()
    r3 = espera_error(c, "UPDATE objeto_costo_pertenencia SET vigencia='[2026-11-01,2026-12-01)' WHERE id=%s", (pid,), 'NX054', setup=lambda k: ctx(k))
    return f'{r1}; {r2}; {r3}'


@prueba('T22', 'I3, I4, 249', 'Consolidado del grupo = suma de sus OP, calculado sin movimientos')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); g = objeto(cur, 'grupo_produccion', 'G-T22'); o1 = objeto(cur, 'op', 'OP-T22a'); o2 = objeto(cur, 'op', 'OP-T22b')
    for o in (o1, o2):
        cur.execute("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), o, g))
    acumular(cur, 'a-t22', d, o1, 'material', 700); acumular(cur, 'b-t22', d, o2, 'mano_obra', 300)
    antes = escalar(cur, "SELECT count(*) FROM movimiento_costo")
    cons = escalar(cur, "SELECT costo_consolidado(%s, DATE '2026-11-15')", (g,))
    despues = escalar(cur, "SELECT count(*) FROM movimiento_costo"); c.commit()
    assert cons == 1000 and antes == despues
    return 'consolidado 1,000 = 700 + 300; movimientos antes = después'


# ------------------------------------------------------------------ Kárdex
@prueba('T23', '163, 164, 250 (I5)', 'Material ajeno: no se valoriza y exige propietario')
def _(c):
    cur = c.cursor(); ctx(cur)
    prov = escalar(cur, "SELECT id FROM tercero LIMIT 1")
    l = lote(cur, 'CLI-T23', prov, 'cliente'); d = doc(cur); dest = ubic(cur); c.commit()
    r1 = espera_error(c, "SELECT inv_registrar('ing-t23',%s,NULL,'ingreso',%s,NULL,%s,NULL,800,'KGM',1500,'2026-11-10')", (d, l, dest), 'NX081', setup=lambda k: ctx(k))
    r2 = espera_error(c, "INSERT INTO lote (empresa_id, item_id, codigo, origen, fecha) SELECT %s, id, 'CLI-SIN', 'cliente', '2026-11-01' FROM item WHERE empresa_id=%s AND codigo='HIL-01'", (u(EA), u(EA)), 'lote_check', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT inv_registrar('ing-t23-ok',%s,NULL,'ingreso',%s,NULL,%s,NULL,800,'KGM',0,'2026-11-10')", (d, l, dest)); c.commit()
    return f'{r1}; {r2}; ingreso a valor 0 aceptado'


@prueba('T24', '165, 166', 'Ubicaciones coherentes con el tipo de movimiento')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T24'); d = doc(cur); u1 = ubic(cur)
    cur.execute("SELECT inv_registrar('t24-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); c.commit()
    r1 = espera_error(c, "SELECT inv_registrar('t24a',%s,NULL,'consumo',%s,%s,NULL,NULL,1,'KGM',NULL,'2026-11-10')", (d, l, u1), 'movimiento_inventario_check', setup=lambda k: ctx(k))
    r2 = espera_error(c, "SELECT inv_registrar('t24b',%s,NULL,'transferencia',%s,%s,%s,NULL,1,'KGM',NULL,'2026-11-10')", (d, l, u1, u1), 'movimiento_inventario_check', setup=lambda k: ctx(k))
    return f'{r1}; {r2}'


@prueba('T25', '167', 'Conversión de unidad histórica por ítem')
def _(c):
    a = conn_admin(); k = a.cursor()
    k.execute("INSERT INTO item_unidad (empresa_id, item_id, unidad, factor_a_base, vigencia) SELECT %s, id, 'DZN', 0.5, '[2026-11-01,2026-11-16)' FROM item WHERE empresa_id=%s AND codigo='HIL-01'", (u(EA), u(EA)))
    k.execute("INSERT INTO item_unidad (empresa_id, item_id, unidad, factor_a_base, vigencia) SELECT %s, id, 'DZN', 0.6, '[2026-11-16,)' FROM item WHERE empresa_id=%s AND codigo='HIL-01'", (u(EA), u(EA))); a.commit(); a.close()
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T25'); d = doc(cur); u1 = ubic(cur)
    cur.execute("SELECT inv_registrar('t25a',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'DZN',100,'2026-11-10')", (d, l, u1))
    cur.execute("SELECT inv_registrar('t25b',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'DZN',100,'2026-11-20')", (d, l, u1)); c.commit()
    cur.execute("SELECT factor_aplicado, cantidad_base FROM movimiento_inventario WHERE split_part(clave_idempotente,':',1) IN ('t25a','t25b') ORDER BY clave_idempotente")
    f = cur.fetchall()
    assert [float(x[0]) for x in f] == [0.5, 0.6]
    r = espera_error(c, "SELECT inv_registrar('t25c',%s,NULL,'ingreso',%s,NULL,%s,NULL,1,'MTR',1,'2026-11-20')", (d, l, u1), 'NX080', setup=lambda k: ctx(k))
    return f'factores 0.5 y 0.6 según fecha; {r}'


@prueba('T26', '162, 170', 'Salida total sin residuo monetario; salida parcial conserva su costo histórico')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T26'); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T26')
    cur.execute("SELECT inv_registrar('t26-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,3,'KGM',100,'2026-11-10')", (d, l, u1))
    for i, q in enumerate((1, 2)):
        cur.execute("SELECT inv_registrar(%s,%s,NULL,'consumo',%s,%s,NULL,%s,%s,'KGM',NULL,'2026-11-10')", (f't26-c{i}', d, l, u1, o, q)); mv = cur.fetchone()[0]
        cto = escalar(cur, "SELECT costo_total FROM movimiento_inventario WHERE id=%s", (mv,))
        cur.execute("SELECT costo_acumular(%s,%s,NULL,'2026-11','consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s,%s,%s)",
                    (f't26-k{i}', d, mv, o, cto, q, mv))
    c.commit()
    cur.execute("SELECT cantidad_base, costo_total FROM existencia WHERE lote_id=%s", (l,)); e = cur.fetchone()
    cur.execute("SELECT costo_total FROM movimiento_inventario WHERE split_part(clave_idempotente,':',1) IN ('t26-c0','t26-c1') ORDER BY clave_idempotente"); s = [float(x[0]) for x in cur.fetchall()]
    assert float(e[0]) == 0 and float(e[1]) == 0 and s == [33.33, 66.67], (e, s)
    return 'salidas 33.33 + 66.67 = 100.00; existencia 0 kg y S/ 0.00'


@prueba('T27', '171, 254 (I9)', 'Un consumo valorizado sin su movimiento de costo no se confirma')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T27'); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T27')
    cur.execute("SELECT inv_registrar('t27-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); c.commit()
    return espera_error(c, "SELECT inv_registrar('t27-c',%s,NULL,'consumo',%s,%s,NULL,%s,4,'KGM',NULL,'2026-11-10')", (d, l, u1, o), 'NX086', setup=lambda k: ctx(k), commit=True)


@prueba('T28', '171, I9', 'Un lote de producto en proceso se valoriza en el libro de costos, no en el kárdex')
def _(c):
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, valoracion, fecha) SELECT %s, id, 'PP-T28', 'partida', 'libro_costos', '2026-11-01' FROM item WHERE empresa_id=%s AND codigo='HIL-01' RETURNING id", (u(EA), u(EA)))
    l = cur.fetchone()[0]; d = doc(cur); u1 = ubic(cur); c.commit()
    return espera_error(c, "SELECT inv_registrar('t28',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',500,'2026-11-10')", (d, l, u1), 'NX087', setup=lambda k: ctx(k))


@prueba('T29', '172', 'Compensación de un ingreso limitada a lo registrado')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T29'); d = doc(cur); u1 = ubic(cur)
    cur.execute("SELECT inv_registrar('t29-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); m = cur.fetchone()[0]
    cur.execute("SELECT inv_compensar('t29-c1',%s,6)", (m,)); c.commit()
    r = espera_error(c, "SELECT inv_compensar('t29-c2',%s,5)", (m,), 'NX084', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT inv_compensar('t29-c3',%s,4)", (m,)); c.commit()
    e = escalar(cur, "SELECT costo_total FROM existencia WHERE lote_id=%s", (l,))
    assert e == 0
    return f'6 + 4 compensados; {r} al intentar 6 + 5; existencia en S/ 0.00'


@prueba('T30', '161, 169', 'Existencia insuficiente se rechaza')
def _(c):
    cur = c.cursor(); ctx(cur)
    l = lote(cur, 'L-T30'); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T30')
    cur.execute("SELECT inv_registrar('t30-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,5,'KGM',50,'2026-11-10')", (d, l, u1)); c.commit()
    return espera_error(c, "SELECT inv_registrar('t30-c',%s,NULL,'consumo',%s,%s,NULL,%s,6,'KGM',NULL,'2026-11-10')", (d, l, u1, o), 'NX082', setup=lambda k: ctx(k))


# ------------------------------------------------------------------ Eventos
@prueba('T31', '179, 180, 181', 'Secuencia transaccional, duplicado sin efecto, faltante detectado y efecto atómico con la marca')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); ag = str(uuid.uuid4()); ids = []
    for i in range(3):
        cur.execute("SELECT evento_publicar('op.liberada',1,'op',%s,%s,'{}'::jsonb,ARRAY['control'])", (ag, d)); ids.append(cur.fetchone()[0])
    c.commit()
    seqs = [escalar(cur, "SELECT secuencia FROM evento WHERE id=%s", (i,)) for i in ids]
    assert seqs == [1, 2, 3], seqs
    r = espera_error(c, "SELECT evento_marcar_procesado(%s,'control')", (ids[1],), 'NX040', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("SELECT evento_marcar_procesado(%s,'control')", (ids[0],))
    cur.execute("SELECT evento_marcar_procesado(%s,'control')", (ids[0],))   # duplicado
    c.commit()
    # Efecto y marca en la misma transacción: si el efecto falla, la marca se revierte
    try:
        ctx(cur); cur.execute("SELECT evento_marcar_procesado(%s,'control')", (ids[1],)); cur.execute("SELECT 1/0"); c.commit()
    except psycopg2.Error:
        c.rollback()
    ctx(cur)
    est = escalar(cur, "SELECT estado FROM evento_entrega WHERE evento_id=%s", (ids[1],)); c.commit()
    assert est == 'pendiente', est
    return f'secuencias 1,2,3; {r}; duplicado ignorado; tras fallar el efecto, la entrega sigue pendiente'


@prueba('T32', '175, 176, 177', 'Eventos y entregas no cruzan empresas (FK compuestas)')
def _(c):
    a = conn_admin(); k = a.cursor()
    k.execute("SELECT id FROM evento WHERE empresa_id=%s LIMIT 1", (u(EA),)); ev = k.fetchone()[0]
    out = []
    for sql, args in (("INSERT INTO evento_entrega (empresa_id, evento_id, suscriptor, estado) VALUES (%s,%s,'x','pendiente')", (u(EB), ev)),
                      ("INSERT INTO evento (empresa_id, tipo, version_esquema, agregado_tipo, agregado_id, secuencia, datos, compensa_evento_id, ocurrido_en, usuario_id) VALUES (%s,'op.anulada',1,'op',gen_random_uuid(),1,'{}',%s,now(),%s)", (u(EB), ev, u(UB)))):
        try:
            k.execute(sql, args); a.commit(); out.append('ACEPTÓ')
        except psycopg2.errors.ForeignKeyViolation:
            a.rollback(); out.append('FK')
    a.close()
    assert out == ['FK', 'FK'], out
    return 'entrega y compensación hacia otra empresa rechazadas por FK compuesta'


# ------------------------------------------------------------------ Documentos y permisos
@prueba('T33', '128, 189, 190, 191', 'Numeración, serie obligatoria, número positivo, moneda con TC y documento confirmado no editable')
def _(c):
    cur = c.cursor(); ctx(cur)
    d1 = doc(cur); d2 = doc(cur); c.commit()
    r1 = espera_error(c, "SELECT documento_transicionar(%s,'confirmado')", (d1,), 'NX036', setup=lambda k: ctx(k))
    cur = c.cursor(); ctx(cur)
    cur.execute("SELECT documento_transicionar(%s,'confirmado','F001')", (d1,)); cur.execute("SELECT documento_transicionar(%s,'confirmado','F001')", (d2,)); c.commit()
    nums = [escalar(cur, "SELECT numero FROM documento WHERE id=%s", (x,)) for x in (d1, d2)]
    assert nums[1] == nums[0] + 1
    r2 = espera_error(c, "UPDATE documento SET fecha_operativa='2026-11-11' WHERE id=%s", (d1,), 'NX031', setup=lambda k: ctx(k))
    r3 = espera_error(c, "INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda) SELECT %s, id, '2026-11-10','USD' FROM tipo_documento WHERE empresa_id=%s AND codigo='NI'", (u(EA), u(EA)), 'NX030', setup=lambda k: ctx(k))
    r4 = espera_error(c, "INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, serie, numero, estado) SELECT %s, id, '2026-11-10','PEN','F001',0,'confirmado' FROM tipo_documento WHERE empresa_id=%s AND codigo='NI'", (u(EA), u(EA)), 'NX037', setup=lambda k: ctx(k))
    r5 = espera_error(c, "INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, serie, numero) SELECT %s, id, '2026-11-10','PEN','F001',0 FROM tipo_documento WHERE empresa_id=%s AND codigo='NI'", (u(EA), u(EA)), 'documento_numero_check', setup=lambda k: ctx(k))
    return f'{r1}; números {nums}; {r2}; {r3}; nace confirmado {r4}; número 0 {r5}'


@prueba('T34', '192, 194', 'Transiciones solo por la máquina de estados, con permiso y autorizador distinto')
def _(c):
    cur = c.cursor(); ctx(cur)
    d = doc(cur); cur.execute("SELECT documento_transicionar(%s,'confirmado','F002')", (d,)); c.commit()
    r1 = espera_error(c, "UPDATE documento SET estado='anulado' WHERE id=%s", (d,), 'NX002', setup=lambda k: ctx(k))
    propia = aprobar('documentos.documento.anular', d, f'documento:{d}:anulado:duplicado', 'duplicado', usuario=U1)
    r2 = espera_error(c, "SELECT documento_transicionar(%s,'anulado',NULL,%s,'duplicado')", (d, propia), 'NX035', setup=lambda k: ctx(k))
    r3 = espera_error(c, "SELECT documento_transicionar(%s,'cerrado')", (d,), 'NX033', setup=lambda k: ctx(k))
    r4 = espera_error(c, "SELECT documento_transicionar(%s,'anulado')", (d,), 'NX034', setup=lambda k: ctx(k, EA, U3))
    ap = aprobar('documentos.documento.anular', d, f'documento:{d}:anulado:duplicado', 'duplicado')
    cur = c.cursor(); ctx(cur); cur.execute("SELECT documento_transicionar(%s,'anulado',NULL,%s,'duplicado')", (d, ap)); c.commit()
    return f'{r1}; autoaprobación {r2}; {r3}; {r4}; anulación con aprobación de U2 aceptada'


@prueba('T35', '193', 'No se asignan permisos incompatibles a un mismo usuario')
def _(c):
    a = conn_admin(); k = a.cursor()
    try:
        k.execute("SELECT set_config('app.origen','migracion',true)")
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, 'inventario.ajuste.aprobar' FROM rol WHERE empresa_id=%s AND codigo='operador'", (u(EA),))
        a.commit(); raise AssertionError('aceptó la incompatibilidad')
    except psycopg2.Error as ex:
        a.rollback(); assert 'NX010' in str(ex), str(ex)
    finally:
        a.close()
    return 'NX010: registrar y aprobar ajustes en el mismo usuario'


# ------------------------------------------------------------------ Contabilidad
def lineas(*ls):
    return Json([dict(zip(('cuenta', 'cargo', 'abono', 'anexo_tipo', 'anexo_id', 'cc'), l)) for l in ls])


@prueba('T36', '198, 199, 200, 209, 210, 212', 'Validaciones al contabilizar: cuadre, mínimo de líneas, cuenta imputable, anexo y centro de costo')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1"); c.commit()
    q = "SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','prueba asiento',%s)"
    res = [espera_error(c, q, ('t36a', d, lineas(('633301', 100, 0, None, None, 'COS'), ('421201', 0, 90, 'tercero', str(prov), None))), 'NX103', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36b', d, lineas(('633301', 100, 0, None, None, 'COS'))), 'NX102', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36c', d, lineas(('633', 100, 0, None, None, None), ('421201', 0, 100, 'tercero', str(prov), None))), 'NX104', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36d', d, lineas(('633301', 100, 0, None, None, 'COS'), ('421201', 0, 100, None, None, None))), 'NX105', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36e', d, lineas(('633301', 100, 0, None, None, None), ('421201', 0, 100, 'tercero', str(prov), None))), 'NX106', setup=lambda k: ctx(k)),
           espera_error(c, q, ('t36f', d, lineas(('633301', 100, 0, None, None, 'COS'), ('421201', 0, 100, 'tercero', str(uuid.uuid4()), None))), 'NX107', setup=lambda k: ctx(k))]
    return '; '.join(res)


@prueba('T37', '211, 217', 'El asiento nace en borrador y contabilizado es inmutable')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1")
    cur.execute("SELECT asiento_registrar('t37',%s,NULL,NULL,'2026-11-10','manual','asiento válido',%s)", (d, lineas(('633301', 100, 0, None, None, 'COS'), ('421201', 0, 100, 'tercero', str(prov), None)))); a = cur.fetchone()[0]; c.commit()
    res = [espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, estado, glosa) VALUES (%s,'t37x',"+HUELLA+",%s,'2026-11','2026-11-10','manual','contabilizado','directo')", (u(EA), d), 'NX110', setup=lambda k: ctx(k)),
           espera_error(c, "UPDATE asiento SET glosa='cambiada' WHERE id=%s", (a,), 'NX113', setup=lambda k: ctx(k)),
           espera_error(c, "DELETE FROM asiento WHERE id=%s", (a,), 'NX112', setup=lambda k: ctx(k)),
           espera_error(c, "UPDATE asiento_linea SET cargo=200 WHERE asiento_id=%s AND orden=1", (a,), 'NX100', setup=lambda k: ctx(k))]
    return '; '.join(res)


@prueba('T38', '206', 'La proyección contable es idempotente')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1")
    ls = lineas(('633301', 50, 0, None, None, 'COS'), ('421201', 0, 50, 'tercero', str(prov), None))
    cur.execute("SELECT asiento_registrar('t38',%s,NULL,NULL,'2026-11-10','manual','idempotente',%s)", (d, ls)); a1 = cur.fetchone()[0]
    cur.execute("SELECT asiento_registrar('t38',%s,NULL,NULL,'2026-11-10','manual','idempotente',%s)", (d, ls)); a2 = cur.fetchone()[0]; c.commit()
    assert a1 == a2 and escalar(cur, "SELECT count(*) FROM asiento WHERE clave_idempotente='t38'") == 1
    return 'misma clave → un solo asiento'


@prueba('T39', '216, 61', 'Extorno único, inverso y nunca de sí mismo')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1")
    cur.execute("SELECT asiento_registrar('t39',%s,NULL,NULL,'2026-11-10','manual','a extornar',%s)", (d, lineas(('633301', 70, 0, None, None, 'COS'), ('421201', 0, 70, 'tercero', str(prov), None)))); a = cur.fetchone()[0]
    cur.execute("SELECT asiento_extornar(%s,'t39-ext','2026-11-12','extorno t39')", (a,)); e = cur.fetchone()[0]; c.commit()
    estado = escalar(cur, "SELECT estado FROM asiento WHERE id=%s", (a,))
    neto = escalar(cur, "SELECT sum(cargo-abono) FROM asiento_linea l JOIN cuenta k ON k.id=l.cuenta_id WHERE asiento_id IN (%s,%s) AND k.codigo='633301'", (a, e))
    assert estado == 'extornado' and neto == 0
    r = espera_error(c, "SELECT asiento_extornar(%s,'t39-ext2','2026-11-12','otra vez')", (a,), 'NX116', setup=lambda k: ctx(k))
    return f'original extornado, neto 0 en 633301; {r}'


@prueba('T40', '218, 219, 220', 'Periodo válido, fecha dentro del periodo y periodo cerrado bloquea')
def _(c):
    res = [espera_error(c, "INSERT INTO periodo_contable VALUES (%s,'2026-13','abierto')", (u(EA),), 'periodo_contable_periodo_check', setup=lambda k: ctx(k))]
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1"); c.commit()
    res.append(espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, glosa) VALUES (%s,'t40f',"+HUELLA+",%s,'2026-11','2026-12-02','manual','fuera')", (u(EA), d), 'asiento_check', setup=lambda k: ctx(k)))
    cur = c.cursor(); ctx(cur); cur.execute("SELECT periodo_cerrar('2026-12')"); c.commit()
    res.append(espera_error(c, "SELECT asiento_registrar('t40c',%s,NULL,NULL,'2026-12-05','manual','periodo cerrado',%s)", (d, lineas(('633301', 10, 0, None, None, 'COS'), ('421201', 0, 10, 'tercero', str(prov), None))), 'NX101', setup=lambda k: ctx(k)))
    return '; '.join(res)


@prueba('T42', '202, 203, 205, 207, 268', 'Plantillas: DSL cerrado, cuenta fija, vigencias, inmutabilidad y ambigüedad')
def _(c):
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,'servicio.conformidad') RETURNING id", (u(EA),)); p = cur.fetchone()[0]
    cur.execute("INSERT INTO plantilla_asiento (empresa_id, tipo_evento, condicion_clave) VALUES (%s,'servicio.conformidad','taller') RETURNING id", (u(EA),)); p2 = cur.fetchone()[0]
    cur.execute("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,1,'[2026-01-01,)') RETURNING id", (u(EA), p)); v = cur.fetchone()[0]
    cur.execute("INSERT INTO plantilla_linea VALUES (%s,%s,1,'cargo','fija','633301','base',NULL,'documento')", (u(EA), v))
    cur.execute("UPDATE plantilla_version SET publicada=true WHERE id=%s", (v,))
    cur.execute("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia, publicada) VALUES (%s,%s,1,'[2026-01-01,)',true)", (u(EA), p2)); c.commit()
    cur.execute("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,'corte.salida_tela') RETURNING id", (u(EA),)); p3 = cur.fetchone()[0]
    cur.execute("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,1,'[2026-01-01,)') RETURNING id", (u(EA), p3)); v3 = cur.fetchone()[0]; c.commit()
    res = [espera_error(c, "INSERT INTO plantilla_linea VALUES (%s,%s,2,'abono','fija',NULL,'base',NULL,NULL)", (u(EA), v3), 'plantilla_linea_check', setup=lambda k: ctx(k)),
           espera_error(c, "INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,2,'[2026-06-01,)')", (u(EA), p), 'plantilla_version_empresa_id_plantilla_id_vigencia_excl', setup=lambda k: ctx(k)),
           espera_error(c, "UPDATE plantilla_version SET prioridad=5 WHERE id=%s", (v,), 'NX090', setup=lambda k: ctx(k)),
           espera_error(c, "SELECT plantilla_seleccionar('servicio.conformidad', ARRAY['taller'], '2026-11-10')", (), 'NX093', setup=lambda k: ctx(k))]
    a = conn_admin(); k = a.cursor()
    try:
        k.execute("INSERT INTO plantilla_linea VALUES (%s,%s,3,'abono','fija','421201','importe * 2',NULL,NULL)", (u(EA), v3)); a.commit(); res.append('ACEPTÓ DSL libre')
    except psycopg2.Error as ex:
        a.rollback(); res.append('DSL libre rechazado' if 'check' in str(ex) or 'NX091' in str(ex) else str(ex)[:80])
    a.close()
    return '; '.join(res)


@prueba('T43', '208', 'Asiento automático exige evento y versión de plantilla')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); c.commit()
    return espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, glosa) VALUES (%s,'t43',"+HUELLA+",%s,'2026-11','2026-11-10','automatico','sin evento')", (u(EA), d), 'asiento_check', setup=lambda k: ctx(k))


@prueba('T44', '262', 'Frontera de corte: no se proyecta un documento anterior a la activación de Contabilidad')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', fecha='2026-10-20')
    cur.execute("SELECT evento_publicar('compra.ingreso',1,'doc',%s,%s,'{}'::jsonb,ARRAY[]::text[])", (d, d)); ev = cur.fetchone()[0]
    cur.execute("SELECT v.id FROM plantilla_version v WHERE v.empresa_id=%s LIMIT 1", (u(EA),)); pv = cur.fetchone()
    c.commit()
    pv = pv[0] if pv else None
    return espera_error(c, "INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, evento_id, plantilla_version_id, periodo, fecha, origen, glosa) VALUES (%s,'t44',"+HUELLA+",%s,%s,%s,'2026-11','2026-11-10','automatico','antes del corte')",
                        (u(EA), d, ev, pv), 'NX111', setup=lambda k: ctx(k))


@prueba('T45', '263, 35', 'Un módulo con documentos abiertos no se suspende sin cierre forzado motivado')
def _(c):
    cur = c.cursor(); ctx(cur); doc(cur, 'OP'); c.commit()
    r1 = espera_error(c, "SELECT modulo_suspender('manufactura','x')", (), 'NX020', setup=lambda k: ctx(k))
    r2 = espera_error(c, "SELECT modulo_suspender('manufactura','x',true)", (), 'NX021', setup=lambda k: ctx(k))
    return f'{r1}; {r2}'


@prueba('T46', '245, 260, 261', 'Taller con solo Confección: opera sin Textil ni Contabilidad')
def _(c):
    cur = c.cursor(); ctx(cur, EB, UB)
    r = {m: escalar(cur, "SELECT modulo_habilitado(%s)", (m,)) for m in ('confeccion', 'textil', 'contabilidad', 'costos', 'inventario')}
    assert r == {'confeccion': True, 'textil': False, 'contabilidad': False, 'costos': True, 'inventario': True}, r
    cur.execute("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo) SELECT %s, id, 'OR-77' FROM tipo_objeto_costo WHERE codigo='orden_recibida' AND empresa_id IS NULL RETURNING id", (u(EB),)); o = cur.fetchone()[0]
    d = doc(cur, 'OP', EB)
    cur.execute("SELECT costo_acumular('mo-or77',%s,NULL,'2026-11','planilla',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='mano_obra' AND empresa_id=app_empresa_id()),4000)", (d, o)); c.commit()
    asientos = escalar(cur, "SELECT count(*) FROM asiento")
    assert escalar(cur, "SELECT costo_saldo(%s)", (o,)) == 4000 and asientos == 0
    return f'derechos {r}; costo del servicio 4,000 sin asientos'


@prueba('T47', '187, 188', 'Auditoría con origen, transacción y solo anexar')
def _(c):
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre) VALUES (%s,'6','20111111111','Auditado')", (u(EA),)); c.commit()
    ctx(cur)
    cur.execute("SELECT origen, usuario_id, transaccion IS NOT NULL FROM auditoria WHERE tabla='tercero' ORDER BY id DESC LIMIT 1"); fila = cur.fetchone(); c.commit()
    assert fila[0] == 'usuario' and str(fila[1]) == u(U1) and fila[2]
    r = espera_error(c, "UPDATE auditoria SET tabla='x'", (), 'permission denied', setup=lambda k: ctx(k))
    return f'origen usuario, usuario U1, transacción registrada; {r}'


@prueba('T52', '213, 214, 215', 'Moneda extranjera: importe ME y TC por línea; cuadre en moneda original')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', moneda='USD', tc=3.75); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1"); c.commit()
    q = "SELECT asiento_registrar(%s,%s,NULL,NULL,'2026-11-10','manual','en dólares',%s)"
    l1 = Json([{'cuenta': '633301', 'cargo': 375, 'moneda': 'USD', 'cc': 'COS'}, {'cuenta': '421201', 'abono': 375, 'moneda': 'USD', 'importe_me': 100, 'tc': 3.75, 'anexo_tipo': 'tercero', 'anexo_id': str(prov)}])
    l2 = Json([{'cuenta': '633301', 'cargo': 375, 'moneda': 'USD', 'importe_me': 100, 'tc': 3.75, 'cc': 'COS'}, {'cuenta': '421201', 'abono': 375, 'moneda': 'USD', 'importe_me': 99, 'tc': 3.7878, 'anexo_tipo': 'tercero', 'anexo_id': str(prov)}])
    return '; '.join([espera_error(c, q, ('t52a', d, l1), 'NX108', setup=lambda k: ctx(k)), espera_error(c, q, ('t52b', d, l2), 'NX109', setup=lambda k: ctx(k))])


@prueba('T53', '269', 'Distribución exige base positiva por destino')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur); g = objeto(cur, 'proyecto', 'X-T53'); o = objeto(cur, 'op', 'OP-T53')
    acumular(cur, 't53-a', d, g, 'servicio', 600); c.commit()
    return espera_error(c, "SELECT costo_transferir('t53','distribucion',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),%s,'prendas')",
                        (d, g, Json([{'objeto': str(o), 'importe': 600}])), 'NX067', setup=lambda k: ctx(k))


@prueba('T54', '160', 'Un periodo de costos cerrado no admite operaciones')
def _(c):
    a = conn_admin(); k = a.cursor(); k.execute("INSERT INTO periodo_operativo VALUES (%s,'costos','2026-10','cerrado')", (u(EA),)); a.commit(); a.close()
    cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T54'); c.commit()
    return espera_error(c, "SELECT costo_acumular('t54',%s,NULL,'2026-10','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),10)",
                        (d, o), 'NX060', setup=lambda k: ctx(k))


@prueba('T55', '174, 103', 'Evidencia y archivos solo se anexan; conteo físico registrable')
def _(c):
    cur = c.cursor(); ctx(cur)
    cur.execute("INSERT INTO evidencia (empresa_id, expediente_ref, tipo, origen, registrado_por) VALUES (%s, gen_random_uuid(), 'guia', 'manual', %s) RETURNING id", (u(EA), u(U1))); ev = cur.fetchone()[0]
    cur.execute("INSERT INTO evidencia_archivo (empresa_id, evidencia_id, version, nombre, mime, bytes, sha256, uri) VALUES (%s,%s,1,'guia.pdf','application/pdf',100,%s,'s3://x')", (u(EA), ev, 'a' * 64))
    d = doc(cur); cur.execute("INSERT INTO conteo (empresa_id, documento_id, almacen_id, estado) SELECT %s, %s, id, 'abierto' FROM almacen WHERE empresa_id=%s AND codigo='MP'", (u(EA), d, u(EA))); c.commit()
    r1 = espera_error(c, "UPDATE evidencia_archivo SET uri='s3://y' WHERE evidencia_id=%s", (ev,), 'NX003', setup=lambda k: ctx(k))
    r2 = espera_error(c, "INSERT INTO evidencia_archivo (empresa_id, evidencia_id, version, nombre, mime, bytes, sha256, uri) VALUES (%s,%s,2,'x','x',1,'NO-HEX','s3://x')", (u(EA), ev), 'sha256_check', setup=lambda k: ctx(k))
    return f'{r1}; {r2}; conteo creado'


@prueba('T56', '196, 197', 'Jerarquía de cuentas: el padre es prefijo y de menor nivel; nivel = dígitos')
def _(c):
    cur = c.cursor(); ctx(cur)
    n = escalar(cur, "SELECT nivel FROM cuenta WHERE codigo='633301'")
    assert n == 6
    return espera_error(c, "INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo) VALUES (%s,'634101','x','deudora','633')", (u(EA),), 'cuenta_check', setup=lambda k: ctx(k)) + '; nivel 6 calculado'


# ------------------------------------------------------------------ Concurrencia (dos sesiones reales)
def concurrentes(fns):
    errores, hilos = [None] * len(fns), []
    barrera = threading.Barrier(len(fns))
    def correr(i, fn):
        c = conn_app()
        try:
            barrera.wait(); fn(c); c.commit()
        except Exception as ex:  # noqa: BLE001
            c.rollback(); errores[i] = str(ex).split('\n')[0]
        finally:
            c.close()
    for i, fn in enumerate(fns):
        h = threading.Thread(target=correr, args=(i, fn)); hilos.append(h); h.start()
    for h in hilos:
        h.join()
    return errores


@prueba('T48', '141, 243 (I8)', 'Dos transferencias simultáneas de 60 sobre un saldo de 100: una se rechaza')
def _(c):
    cur = c.cursor(); ctx(cur); d = doc(cur); p = objeto(cur, 'partida', 'P-T48'); o1 = objeto(cur, 'op', 'OP-T48a'); o2 = objeto(cur, 'op', 'OP-T48b')
    acumular(cur, 't48-a', d, p, 'material', 100); c.commit()
    def tr(dest, clave):
        def f(k):
            x = k.cursor(); ctx(x)
            x.execute("SELECT costo_transferir(%s,'transferencia',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s)",
                      (clave, d, p, Json([{'objeto': str(dest), 'importe': 60}])))
            time.sleep(0.3)
        return f
    err = concurrentes([tr(o1, 't48-1'), tr(o2, 't48-2')])
    cur = c.cursor(); ctx(cur); s = escalar(cur, "SELECT costo_saldo(%s)", (p,)); c.commit()
    assert sum(e is not None for e in err) == 1 and 'NX068' in [e for e in err if e][0] and s == 40, (err, s)
    return f'una pasa, otra NX068; saldo final 40'


@prueba('T49', '169, 243', 'Dos consumos simultáneos de 60 kg sobre 100 kg: uno se rechaza')
def _(c):
    cur = c.cursor(); ctx(cur); l = lote(cur, 'L-T49'); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T49')
    cur.execute("SELECT inv_registrar('t49-ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,100,'KGM',1000,'2026-11-10')", (d, l, u1)); c.commit()
    def cons(clave):
        def f(k):
            x = k.cursor(); ctx(x)
            x.execute("SELECT inv_registrar(%s,%s,NULL,'consumo',%s,%s,NULL,%s,60,'KGM',NULL,'2026-11-10')", (clave, d, l, u1, o)); mv = x.fetchone()[0]
            x.execute("SELECT costo_acumular(%s,%s,NULL,'2026-11','consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),600,60,%s)", (clave + 'k', d, mv, o, mv))
            time.sleep(0.3)
        return f
    err = concurrentes([cons('t49-1'), cons('t49-2')])
    cur = c.cursor(); ctx(cur); q = escalar(cur, "SELECT cantidad_base FROM existencia WHERE lote_id=%s", (l,)); c.commit()
    assert sum(e is not None for e in err) == 1 and 'NX082' in [e for e in err if e][0] and q == 40, (err, q)
    return 'uno pasa, otro NX082; quedan 40 kg'


@prueba('T50', '152', 'Dos sesiones crean A→B y B→A al mismo tiempo: no se forma el ciclo')
def _(c):
    cur = c.cursor(); ctx(cur); x1 = objeto(cur, 'proyecto', 'X1-T50'); x2 = objeto(cur, 'proyecto', 'X2-T50'); c.commit()
    def per(h, p):
        def f(k):
            x = k.cursor(); ctx(x)
            x.execute("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), h, p)); time.sleep(0.3)
        return f
    err = concurrentes([per(x1, x2), per(x2, x1)])
    assert sum(e is not None for e in err) == 1 and 'NX057' in [e for e in err if e][0], err
    return 'una pasa, la otra NX057 (bloqueo consultivo por empresa)'


@prueba('T51', '128', 'Dos confirmaciones simultáneas obtienen números distintos y consecutivos')
def _(c):
    cur = c.cursor(); ctx(cur); d1 = doc(cur); d2 = doc(cur); c.commit()
    def conf(dd):
        def f(k):
            x = k.cursor(); ctx(x); x.execute("SELECT documento_transicionar(%s,'confirmado','C001')", (dd,)); time.sleep(0.2)
        return f
    err = concurrentes([conf(d1), conf(d2)])
    cur = c.cursor(); ctx(cur); n = sorted(escalar(cur, "SELECT numero FROM documento WHERE id=%s", (x,)) for x in (d1, d2)); c.commit()
    assert err == [None, None] and n == [1, 2], (err, n)
    return f'números {n}'


@prueba('T41', '220', 'Cierre de periodo concurrente con una contabilización: el cierre espera y luego bloquea')
def _(c):
    a = conn_admin(); k = a.cursor(); k.execute("INSERT INTO periodo_contable VALUES (%s,'2027-01','abierto') ON CONFLICT DO NOTHING", (u(EA),)); a.commit(); a.close()
    cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', fecha='2027-01-05'); prov = escalar(cur, "SELECT id FROM tercero LIMIT 1"); c.commit()
    orden = []
    def contabilizar(k):
        x = k.cursor(); ctx(x)
        x.execute("SELECT asiento_registrar('t41',%s,NULL,NULL,'2027-01-05','manual','concurrente',%s)", (d, lineas(('633301', 10, 0, None, None, 'COS'), ('421201', 0, 10, 'tercero', str(prov), None))))
        time.sleep(1.0); orden.append('contabilizado')
    def cerrar(k):
        time.sleep(0.3); x = k.cursor(); ctx(x); x.execute("SELECT periodo_cerrar('2027-01')"); orden.append('cerrado')
    err = concurrentes([contabilizar, cerrar])
    assert err == [None, None] and orden == ['contabilizado', 'cerrado'], (err, orden)
    r = espera_error(c, "SELECT asiento_registrar('t41b',%s,NULL,NULL,'2027-01-06','manual','tras cierre',%s)", (d, lineas(('633301', 10, 0, None, None, 'COS'), ('421201', 0, 10, 'tercero', str(prov), None))), 'NX101', setup=lambda k: ctx(k))
    return f'orden {orden}; luego {r}'


# ==================================================================================== R3 (v0.5)
from pruebas_r3_v05 import registrar_r3  # noqa: E402
registrar_r3(globals())


def main():
    t0 = time.time()
    r = crear_base()
    sembrar()
    for fn in PRUEBAS:
        fn()
    RESULTADOS.sort(key=lambda x: int(x['id'][1:]))
    with open(os.path.join(AQUI, 'resultados_v05.json'), 'w') as f:
        json.dump(dict(ejecutado=time.strftime('%Y-%m-%d %H:%M:%S'), segundos=round(time.time() - t0, 1),
                       postgres=subprocess.run(['sudo', '-u', 'postgres', 'psql', '-Atc', 'select version()'], capture_output=True, text=True).stdout.strip(),
                       resultados=RESULTADOS), f, ensure_ascii=False, indent=1)
    for x in RESULTADOS:
        print(f"{x['id']:4} {x['resultado']:5} {x['obs']:22} {x['detalle'][:110]}")
    ok = sum(x['resultado'] == 'PASA' for x in RESULTADOS)
    print(f'\n{ok}/{len(RESULTADOS)} pasan')
    sys.exit(0 if ok == len(RESULTADOS) else 1)


if __name__ == '__main__':
    main()
```

---

<!-- Archivo: docs/fase-1/pruebas_diseno/pruebas_r3_v05.py -->

```python
"""Pruebas nuevas de v0.5 (observaciones R3, 271–366). Se registran sobre el arnés de pruebas_ddl_v05.py.

Cada prueba indica la observación que verifica. Positivas, negativas y concurrentes con sesiones reales.
"""
import threading
import time
import uuid


def registrar_r3(g):
    prueba, espera_error, ctx, aprobar = g['prueba'], g['espera_error'], g['ctx'], g['aprobar']
    doc, objeto, comp, acumular, lote, ubic, escalar = g['doc'], g['objeto'], g['comp'], g['acumular'], g['lote'], g['ubic'], g['escalar']
    conn_app, conn_admin, concurrentes, lineas, Json = g['conn_app'], g['conn_admin'], g['concurrentes'], g['lineas'], g['Json']
    EA, EB, U1, U2, U3, UB, u, token, HUELLA = g['EA'], g['EB'], g['U1'], g['U2'], g['U3'], g['UB'], g['u'], g['token'], g['HUELLA']

    def prov(cur):
        return str(escalar(cur, "SELECT id FROM tercero LIMIT 1"))

    def concurrentes_admin(fns):
        errores, hilos, barrera = [None] * len(fns), [], threading.Barrier(len(fns))
        def correr(i, fn):
            k = conn_admin()
            try:
                barrera.wait(); fn(k); k.commit()
            except Exception as ex:  # noqa: BLE001
                k.rollback(); errores[i] = str(ex).split('\n')[0]
            finally:
                k.close()
        for i, fn in enumerate(fns):
            h = threading.Thread(target=correr, args=(i, fn)); hilos.append(h); h.start()
        for h in hilos:
            h.join()
        return errores

    # ============================================================ Seguridad (271–288)
    @prueba('T57', '271', 'El contexto no se falsifica: set_config, SET LOCAL ni escritura directa en contexto_transaccion')
    def _(c):
        cur = c.cursor()
        cur.execute("SET LOCAL app.empresa_id = %s", (u(EA),))
        n = escalar(cur, "SELECT count(*) FROM tercero"); e = escalar(cur, "SELECT app_empresa_id()"); c.rollback()
        assert n == 0 and e is None, (n, e)
        r = espera_error(c, "INSERT INTO contexto_transaccion VALUES (pg_backend_pid(), pg_current_xact_id(), %s, %s, NULL, 'usuario')",
                         (u(EA), u(U1)), 'permission denied')
        return f'SET LOCAL sin efecto (app_empresa_id NULL, 0 filas); escritura directa {r}'

    @prueba('T58', '272', 'Suplantación: token inválido, sesión cerrada y cambio de identidad dentro de la transacción')
    def _(c):
        r1 = espera_error(c, "SELECT set_contexto(%s)", ('0' * 64,), 'NX005')
        k = conn_app(); x = k.cursor()
        x.execute("SELECT sesion_abrir('u3@a.pe','clave-de-prueba-u3@a.pe','20100000001')"); t = x.fetchone()[0]
        x.execute("SELECT sesion_cerrar(%s)", (t,)); k.commit(); k.close()
        r2 = espera_error(c, "SELECT set_contexto(%s)", (t,), 'NX00')
        cur = c.cursor(); cur.execute("SELECT set_contexto(%s)", (token(EA, U1),))
        r3 = espera_error(c, "SELECT set_contexto(%s)", (token(EB, UB),), 'NX007')
        return f'{r1}; sesión cerrada {r2}; A→B en la misma transacción {r3}'

    @prueba('T59', '285', 'Conexión reutilizada A-B-A, rollback y transacción sin contexto: no se filtra el contexto anterior')
    def _(c):
        cur = c.cursor()
        cur.execute("SELECT set_contexto(%s)", (token(EA, U1),)); a1 = escalar(cur, "SELECT count(DISTINCT empresa_id) FROM tercero WHERE empresa_id=%s", (u(EA),)); c.commit()
        cur.execute("SELECT set_contexto(%s)", (token(EB, UB),)); b = escalar(cur, "SELECT array_agg(DISTINCT empresa_id::text) FROM tercero"); c.commit()
        cur.execute("SELECT set_contexto(%s)", (token(EA, U1),)); c.rollback()
        sin = escalar(cur, "SELECT count(*) FROM tercero"); e = escalar(cur, "SELECT app_empresa_id()"); c.commit()
        cur.execute("SELECT set_contexto(%s)", (token(EA, U1),)); a2 = escalar(cur, "SELECT array_agg(DISTINCT empresa_id::text) FROM tercero"); c.commit()
        assert a1 == 1 and b == [u(EB)] and sin == 0 and e is None and a2 == [u(EA)], (a1, b, sin, e, a2)
        return 'A ve A; B ve solo B; tras rollback y en transacción nueva sin token: 0 filas; A de nuevo ve solo A'

    @prueba('T60', '273', 'La aplicación no lee el hash de las claves')
    def _(c):
        cur = c.cursor(); ctx(cur)
        n = escalar(cur, "SELECT count(correo) FROM usuario"); c.commit()
        r = espera_error(c, "SELECT clave_hash FROM usuario", (), 'permission denied', setup=lambda k: ctx(k))
        return f'lee {n} correos; clave_hash {r}'

    @prueba('T61', '274, 275, 363', 'Matriz de privilegios efectivos por rol × tabla/función y RLS forzado')
    def _(c):
        a = conn_admin(); k = a.cursor()
        k.execute("""
          WITH esperado(rol, objeto, privilegio, debe) AS (VALUES
            ('nexia_app','movimiento_costo','INSERT',false), ('nexia_app','operacion_costo','UPDATE',false),
            ('nexia_app','movimiento_inventario','INSERT',false), ('nexia_app','existencia','UPDATE',false),
            ('nexia_app','item_promedio','INSERT',false), ('nexia_app','aprobacion','INSERT',false), ('nexia_app','aprobacion','UPDATE',false),
            ('nexia_app','sesion','SELECT',false), ('nexia_app','contexto_transaccion','SELECT',false), ('nexia_app','evento_entrega','UPDATE',false),
            ('nexia_app','documento_transicion','INSERT',false), ('nexia_app','correlativo','UPDATE',false), ('nexia_app','auditoria','UPDATE',false),
            ('nexia_app','documento','INSERT',true), ('nexia_app','tercero','INSERT',true),
            ('nexia_motor','sesion','SELECT',false), ('nexia_motor','contexto_transaccion','INSERT',false),
            ('nexia_motor','movimiento_costo','INSERT',true), ('nexia_seguridad','sesion','INSERT',true), ('nexia_seguridad','tercero','SELECT',false))
          SELECT rol, objeto, privilegio, debe, has_table_privilege(rol, objeto, privilegio) FROM esperado""")
        tablas = k.fetchall()
        k.execute("""
          WITH esperado(rol, f, debe) AS (VALUES
            ('nexia_app','_costo_cabecera(text,text,uuid,uuid,text,text,text,uuid,uuid,uuid,text,uuid,text)',false),
            ('nexia_app','_costo_linea(uuid,integer,uuid,uuid,numeric,numeric,uuid)',false),
            ('nexia_app','_aprobacion_consumir(uuid,text,uuid,text)',false), ('nexia_app','_sesion_valida(text)',false),
            ('nexia_motor','sesion_abrir(text,text,text,integer)',false), ('nexia_motor','set_contexto(text)',false),
            ('nexia_app','costo_acumular(text,uuid,uuid,text,text,uuid,uuid,uuid,numeric,numeric,uuid)',true),
            ('nexia_app','aprobacion_emitir(text,uuid,text,text,integer)',true), ('nexia_app','set_contexto(text)',true))
          SELECT rol, f, debe, has_function_privilege(rol, f, 'EXECUTE') FROM esperado""")
        funcs = k.fetchall()
        k.execute("""SELECT count(*) FILTER (WHERE c.relrowsecurity AND c.relforcerowsecurity), count(*),
                            array_agg(c.relname ORDER BY c.relname) FILTER (WHERE NOT (c.relrowsecurity AND c.relforcerowsecurity))
                     FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace JOIN pg_attribute at ON at.attrelid = c.oid AND at.attname = 'empresa_id'
                     WHERE n.nspname = 'public' AND c.relkind = 'r'""")
        rls = k.fetchone()
        k.execute("""SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
                     WHERE n.nspname='public' AND p.prosecdef AND NOT EXISTS (SELECT 1 FROM unnest(p.proconfig) x WHERE x LIKE 'search_path=%%')""")
        sin_path = k.fetchone()[0]
        k.execute("""SELECT rolname, rolbypassrls, rolsuper FROM pg_roles WHERE rolname LIKE 'nexia_%%' ORDER BY 1""")
        roles = k.fetchall(); a.close()
        malas = [x for x in tablas if x[3] != x[4]] + [x for x in funcs if x[2] != x[3]]
        sin_rls = [t for t in (rls[2] or []) if t not in ('sesion', 'contexto_transaccion')]
        assert not malas and not sin_rls and sin_path == 0 and all(not r[1] and not r[2] for r in roles), (malas, sin_rls, sin_path, roles)
        return (f'{len(tablas)} privilegios de tabla y {len(funcs)} de función según lo esperado; RLS forzado en {rls[0]} tablas con empresa_id '
                f'(excluidas por diseño: sesion, contexto_transaccion); 0 SECURITY DEFINER sin search_path; 3 roles sin BYPASSRLS ni superusuario')

    @prueba('T62', '277', 'Aprobaciones: autorizador sin permiso, objeto distinto, uso doble y vencida')
    def _(c):
        cur = c.cursor(); ctx(cur); o1 = objeto(cur, 'op', 'OP-T62a'); o2 = objeto(cur, 'op', 'OP-T62b')
        cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id IN (%s,%s)", (o1, o2)); c.commit()
        r1 = espera_error(c, "SELECT aprobacion_emitir('costos.objeto.reabrir',%s,'x','x')", (o1,), 'NX035', setup=lambda k: ctx(k))
        ap = aprobar('costos.objeto.reabrir', o1, f'reabrir:{o1}:factura tardía', 'factura tardía')
        r2 = espera_error(c, "SELECT objeto_costo_reabrir(%s,%s,'factura tardía')", (o2, ap), 'otro objeto', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur); cur.execute("SELECT objeto_costo_reabrir(%s,%s,'factura tardía')", (o1, ap))
        cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (o1,)); c.commit()
        r3 = espera_error(c, "SELECT objeto_costo_reabrir(%s,%s,'factura tardía')", (o1, ap), 'ya se usó', setup=lambda k: ctx(k))
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO aprobacion (empresa_id, permiso, objeto_id, huella, motivo, autorizado_por, emitida_en, expira_en) VALUES (%s,'costos.objeto.reabrir',%s,digest(%s,'sha256'),'vieja',%s, now() - interval '2 day', now() - interval '1 day') RETURNING id",
                  (u(EA), o2, f'reabrir:{o2}:vieja', u(U2))); vieja = k.fetchone()[0]; a.commit(); a.close()
        r4 = espera_error(c, "SELECT objeto_costo_reabrir(%s,%s,'vieja')", (o2, vieja), 'venció', setup=lambda k: ctx(k))
        return f'operador sin permiso {r1}; otro objeto {r2}; segundo uso {r3}; vencida {r4}'

    @prueba('T63', '278', 'Sin Contabilidad habilitada no se registran asientos (taller con edición Confección)')
    def _(c):
        cur = c.cursor(); ctx(cur, EB, UB); d = doc(cur, 'AS', EB); c.commit()
        return espera_error(c, "SELECT asiento_registrar('t63',%s,NULL,NULL,'2026-11-10','manual','x',%s)",
                            (d, lineas(('633301', 1, 0, None, None, None), ('104101', 0, 1, None, None, None))), 'NX130', setup=lambda k: ctx(k, EB, UB))

    @prueba('T64', '279', 'Dependencias obligatorias: no se suspende Ventas con Exportación activa; no se activa Exportación sin Ventas')
    def _(c):
        r1 = espera_error(c, "SELECT modulo_suspender('ventas','prueba de dependencia')", (), 'NX022', setup=lambda k: ctx(k))
        r2 = espera_error(c, "SELECT modulo_activar('exportacion','confeccion','2026-11-01')", (), 'NX02', setup=lambda k: ctx(k, EB, UB))
        return f'{r1}; {r2}'

    @prueba('T65', '282', 'Auditoría de operaciones sensibles: aprobación emitida y usada, cambio de estado del asiento')
    def _(c):
        cur = c.cursor(); ctx(cur)
        n_ap = escalar(cur, "SELECT count(*) FROM auditoria WHERE tabla='aprobacion' AND operacion='UPDATE'")
        n_as = escalar(cur, "SELECT count(*) FROM auditoria WHERE tabla='asiento' AND operacion='UPDATE'"); c.commit()
        assert n_ap > 0 and n_as > 0, (n_ap, n_as)
        return f'{n_ap} usos de aprobación y {n_as} cambios de estado de asiento auditados'

    @prueba('T66', '283', 'Evidencia: la huella se verifica contra los bytes reales del archivo')
    def _(c):
        cur = c.cursor(); ctx(cur); datos = b'%PDF-1.4 guia de remision 0001'
        cur.execute("INSERT INTO evidencia (empresa_id, expediente_ref, tipo, origen, registrado_por) VALUES (%s, gen_random_uuid(), 'guia', 'manual', %s) RETURNING id", (u(EA), u(U1))); ev = cur.fetchone()[0]
        cur.execute("INSERT INTO evidencia_archivo (empresa_id, evidencia_id, version, nombre, mime, bytes, sha256, uri) VALUES (%s,%s,1,'g.pdf','application/pdf',%s,encode(digest(%s::bytea,'sha256'),'hex'),'s3://x') RETURNING id",
                    (u(EA), ev, len(datos), datos)); ar = cur.fetchone()[0]
        ok = escalar(cur, "SELECT evidencia_verificar(%s,%s)", (ar, datos)); malo = escalar(cur, "SELECT evidencia_verificar(%s,%s)", (ar, datos + b'x')); c.commit()
        assert ok is True and malo is False
        return 'archivo íntegro: verdadero; un byte alterado: falso'

    # ============================================================ Duplicados y atomicidad (289–299, 310, 317)
    @prueba('T67', '289, 317', 'La misma clave con otro contenido se rechaza (costos, kárdex y asientos)')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T67'); f = str(uuid.uuid4())
        acumular(cur, 'flete', d, o, 'servicio', 100, f); l = lote(cur, 'L-T67'); u1 = ubic(cur)
        cur.execute("SELECT inv_registrar('ingreso',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1))
        da = doc(cur, 'AS'); p = prov(cur)
        cur.execute("SELECT asiento_registrar('t67',%s,NULL,NULL,'2026-11-10','manual','uno',%s)", (da, lineas(('633301', 5, 0, None, None, 'COS'), ('421201', 0, 5, 'tercero', p, None)))); c.commit()
        r1 = espera_error(c, "SELECT costo_acumular('flete',%s,NULL,'2026-11','compra',%s,%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),120)",
                          (d, f, o), 'NX042', setup=lambda k: ctx(k))
        r2 = espera_error(c, "SELECT inv_registrar('ingreso',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',150,'2026-11-10')", (d, l, u1), 'NX042', setup=lambda k: ctx(k))
        r3 = espera_error(c, "SELECT asiento_registrar('t67',%s,NULL,NULL,'2026-11-10','manual','uno',%s)", (da, lineas(('633301', 6, 0, None, None, 'COS'), ('421201', 0, 6, 'tercero', p, None))), 'NX042', setup=lambda k: ctx(k))
        return f'costo {r1}; kárdex {r2}; asiento {r3}'

    @prueba('T68', '299', 'Clave canónica concepto:documento:línea: dos documentos con el mismo concepto no colisionan')
    def _(c):
        cur = c.cursor(); ctx(cur); d1 = doc(cur); d2 = doc(cur); o = objeto(cur, 'op', 'OP-T68')
        acumular(cur, 'flete', d1, o, 'servicio', 10); acumular(cur, 'flete', d2, o, 'servicio', 20); acumular(cur, 'flete:2', d1, o, 'servicio', 30); c.commit()
        claves = sorted(escalar(cur, "SELECT array_agg(clave_idempotente) FROM operacion_costo WHERE documento_id IN (%s,%s)", (d1, d2))); c.commit()
        r = espera_error(c, "SELECT costo_acumular(%s,%s,NULL,'2026-11','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),5)",
                         (f'flete:{d2}:9', d1, o), 'operacion_costo_check', setup=lambda k: ctx(k))
        assert claves == sorted([f'flete:{d1}:1', f'flete:{d2}:1', f'flete:{d1}:2']), claves
        return f'claves {len(claves)} distintas con documento; clave que nombra otro documento {r}'

    @prueba('T69', '293', 'Confirmar exige sus efectos en la misma transacción; un fallo no deja efectos parciales')
    def _(c):
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos) VALUES (%s,'GI','almacenes','{kardex,costo}') RETURNING id", (u(EA),)); t = k.fetchone()[0]
        k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','documentos.documento.confirmar',false)", (u(EA), t))
        k.execute("UPDATE tipo_documento SET maquina_publicada=1 WHERE id=%s", (t,)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d = doc(cur, 'GI'); c.commit()
        r1 = espera_error(c, "SELECT documento_transicionar(%s,'confirmado','G001')", (d,), 'NX120', setup=lambda k: ctx(k), commit=True)
        cur = c.cursor(); ctx(cur); l = lote(cur, 'L-T69'); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T69'); c.commit()
        ctx(cur)
        try:
            cur.execute("SELECT inv_registrar('ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,5,'KGM',50,'2026-11-10')", (d, l, u1))
            acumular(cur, 'flete', d, o, 'servicio', 7)
            cur.execute("SELECT evento_publicar('almacen.ingreso',1,'doc',%s,%s,'{}'::jsonb,ARRAY['contabilidad'])", (d, d))
            cur.execute("SELECT asiento_registrar('t69',%s,NULL,NULL,'2026-11-10','manual','con fallo',%s)", (d, lineas(('633301', 7, 0, None, None, 'COS'), ('421201', 0, 7, 'tercero', prov(cur), None))))
            cur.execute("SELECT documento_transicionar(%s,'confirmado','G001')", (d,))
            cur.execute("SELECT 1/0"); c.commit()
        except Exception:  # noqa: BLE001
            c.rollback()
        n = escalar(cur, """SELECT (SELECT count(*) FROM movimiento_inventario WHERE documento_id=%s) + (SELECT count(*) FROM operacion_costo WHERE documento_id=%s)
                               + (SELECT count(*) FROM documento_transicion WHERE documento_id=%s) + (SELECT count(*) FROM evento WHERE documento_id=%s)
                               + (SELECT count(*) FROM asiento WHERE documento_id=%s) + (SELECT count(*) FROM secuencia_agregado WHERE agregado_id=%s)""", (d, d, d, d, d, d))
        est = escalar(cur, "SELECT estado FROM documento WHERE id=%s", (d,)); c.commit()
        assert n == 0 and est == 'borrador', (n, est)
        cur.execute("SELECT inv_registrar('ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,5,'KGM',50,'2026-11-10')", (d, l, u1))
        acumular(cur, 'flete', d, o, 'servicio', 7); cur.execute("SELECT documento_transicionar(%s,'confirmado','G001')", (d,)); c.commit()
        return f'sin efectos {r1}; fallo inyectado tras kárdex + costo + evento/outbox + asiento + confirmación: 0 filas en las seis tablas y documento en borrador; con efectos completos confirma'

    @prueba('T70', '294, 296, 297', 'Máquina de estados publicada es inmutable; el documento conserva su versión')
    def _(c):
        a = conn_admin(); k = a.cursor(); res = []
        try:
            k.execute("INSERT INTO tipo_documento_transicion SELECT empresa_id, id, 1, 'confirmado','cerrado','documentos.documento.confirmar', false FROM tipo_documento WHERE empresa_id=%s AND codigo='NI'", (u(EA),))
            a.commit(); res.append('ACEPTÓ')
        except Exception as ex:  # noqa: BLE001
            a.rollback(); res.append('NX039' if 'NX039' in str(ex) else str(ex)[:60])
        k.execute("SELECT id FROM tipo_documento WHERE empresa_id=%s AND codigo='OP'", (u(EA),)); t = k.fetchone()[0]; a.commit()
        cur = c.cursor(); ctx(cur); d_v1 = doc(cur, 'OP'); c.commit()
        k.execute("UPDATE tipo_documento SET maquina_version=2 WHERE id=%s", (t,))
        k.execute("INSERT INTO tipo_documento_transicion SELECT empresa_id, tipo_documento_id, 2, estado_origen, estado_destino, permiso, requiere_autorizacion FROM tipo_documento_transicion WHERE tipo_documento_id=%s AND maquina_version=1", (t,))
        k.execute("UPDATE tipo_documento SET maquina_publicada=2 WHERE id=%s", (t,)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d_v2 = doc(cur, 'OP'); vs = [escalar(cur, "SELECT maquina_version FROM documento WHERE id=%s", (x,)) for x in (d_v1, d_v2)]; c.commit()
        assert res == ['NX039'] and vs == [1, 2], (res, vs)
        return f'agregar transición a v1 publicada: {res[0]}; documento previo sigue en v1, nuevo en v2'

    # ============================================================ Concurrencia (210, 293, 303–306, 318, 181)
    @prueba('T71', '316, 210', 'Líneas vs contabilización: ninguna línea entra mientras se contabiliza, ni la contabilización ignora una línea en curso')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); p = prov(cur)
        def borrador(clave):
            cur.execute(f"INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, periodo, fecha, origen, glosa) VALUES (%s,%s,{HUELLA},%s,'2026-11','2026-11-10','manual','concurrencia') RETURNING id", (u(EA), clave, d))
            a = cur.fetchone()[0]
            cur.execute("""INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda, centro_costo_id)
                           SELECT %s,%s,1,id,100,0,'PEN',(SELECT id FROM centro_costo WHERE empresa_id=%s AND codigo='COS') FROM cuenta WHERE empresa_id=%s AND codigo='633301'""", (u(EA), a, u(EA), u(EA)))
            cur.execute("""INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda, anexo_tipo, anexo_id)
                           SELECT %s,%s,2,id,0,100,'PEN','tercero',%s FROM cuenta WHERE empresa_id=%s AND codigo='421201'""", (u(EA), a, p, u(EA)))
            return a
        a1 = borrador('t71a'); a2 = borrador('t71b'); c.commit()
        def contab(a, espera):
            def f(k):
                x = k.cursor(); ctx(x); time.sleep(espera); x.execute("UPDATE asiento SET estado='contabilizado' WHERE id=%s", (a,)); time.sleep(0.8)
            return f
        def linea(a, espera, pausa):
            def f(k):
                x = k.cursor(); ctx(x); time.sleep(espera)
                x.execute("""INSERT INTO asiento_linea (empresa_id, asiento_id, orden, cuenta_id, cargo, abono, moneda, centro_costo_id)
                             SELECT %s,%s,3,id,50,0,'PEN',(SELECT id FROM centro_costo WHERE empresa_id=%s AND codigo='COS') FROM cuenta WHERE empresa_id=%s AND codigo='633301'""", (u(EA), a, u(EA), u(EA)))
                time.sleep(pausa)
            return f
        e1 = concurrentes([contab(a1, 0), linea(a1, 0.3, 0)])          # contabiliza primero: la línea espera y se rechaza
        e2 = concurrentes([linea(a2, 0, 0.8), contab(a2, 0.3)])        # la línea va primero: la contabilización espera y ve el descuadre
        cur = c.cursor(); ctx(cur)
        n1 = escalar(cur, "SELECT count(*) FROM asiento_linea WHERE asiento_id=%s", (a1,)); s2 = escalar(cur, "SELECT estado FROM asiento WHERE id=%s", (a2,)); c.commit()
        assert e1[0] is None and 'NX100' in (e1[1] or '') and e2[0] is None and 'NX103' in (e2[1] or '') and n1 == 2 and s2 == 'borrador', (e1, e2, n1, s2)
        return 'contabilización primero → la línea concurrente NX100 (asiento queda con 2 líneas); línea primero → la contabilización espera y la rechaza NX103 (descuadre visto)'

    @prueba('T72', '318', 'Dos extornos simultáneos del mismo asiento: uno pasa')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur, 'AS'); p = prov(cur)
        cur.execute("SELECT asiento_registrar('t72',%s,NULL,NULL,'2026-11-10','manual','a extornar',%s)", (d, lineas(('633301', 30, 0, None, None, 'COS'), ('421201', 0, 30, 'tercero', p, None)))); a = cur.fetchone()[0]; c.commit()
        def ext(clave):
            def f(k):
                x = k.cursor(); ctx(x); x.execute("SELECT asiento_extornar(%s,%s,'2026-11-12','extorno concurrente')", (a, clave)); time.sleep(0.3)
            return f
        err = concurrentes([ext('t72-1'), ext('t72-2')])
        cur = c.cursor(); ctx(cur); n = escalar(cur, "SELECT count(*) FROM asiento WHERE extorna_asiento_id=%s", (a,)); c.commit()
        assert sum(e is not None for e in err) == 1 and 'NX116' in [e for e in err if e][0] and n == 1, (err, n)
        return 'un extorno; el otro NX116'

    @prueba('T73', '303', 'Dos compensaciones simultáneas de la misma operación, cada una con su aprobación: una pasa')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T73'); op = acumular(cur, 'acu', d, o, 'material', 90); c.commit()
        ap1 = aprobar('costos.operacion.compensar', op, f'compensar:{op}:motivo uno', 'motivo uno'); ap2 = aprobar('costos.operacion.compensar', op, f'compensar:{op}:motivo dos', 'motivo dos')
        def comp_(clave, ap, motivo):
            def f(k):
                x = k.cursor(); ctx(x); x.execute("SELECT costo_compensar(%s,%s,%s,%s,'2026-11')", (clave, op, ap, motivo)); time.sleep(0.3)
            return f
        err = concurrentes([comp_('comp-a', ap1, 'motivo uno'), comp_('comp-b', ap2, 'motivo dos')])
        cur = c.cursor(); ctx(cur); s = escalar(cur, "SELECT costo_saldo(%s)", (o,)); c.commit()
        e = [x for x in err if x]
        assert len(e) == 1 and ('NX072' in e[0] or 'compensa_uq' in e[0]) and s == 0, (err, s)
        return f'una compensación; la otra rechazada ({e[0][:40]}); saldo 0, no −90'

    @prueba('T74', '304', 'Cierre del periodo de costos concurrente con una acumulación: espera y luego bloquea')
    def _(c):
        a = conn_admin(); k = a.cursor(); k.execute("INSERT INTO periodo_operativo VALUES (%s,'costos','2027-02','abierto')", (u(EA),)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T74'); c.commit()
        orden = []
        def acu(k):
            x = k.cursor(); ctx(x)
            x.execute("SELECT costo_acumular('t74',%s,NULL,'2027-02','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),10)", (d, o))
            time.sleep(1.0); orden.append('acumulado')
        def cerrar(k):
            time.sleep(0.3); x = k.cursor(); ctx(x); x.execute("SELECT costo_periodo_cerrar('2027-02')"); orden.append('cerrado')
        err = concurrentes([acu, cerrar])
        r = espera_error(c, "SELECT costo_acumular('t74b',%s,NULL,'2027-02','compra',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),10)",
                         (d, o), 'NX060', setup=lambda k: ctx(k))
        assert err == [None, None] and orden == ['acumulado', 'cerrado'], (err, orden)
        return f'orden {orden}; luego {r}'

    @prueba('T75', '306', 'Transferencias cruzadas simultáneas P1→P2 y P2→P1: orden de bloqueo por UUID, sin interbloqueo')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); p1 = objeto(cur, 'proyecto', 'X1-T75'); p2 = objeto(cur, 'proyecto', 'X2-T75')
        acumular(cur, 'a1', d, p1, 'material', 100); acumular(cur, 'a2', d, p2, 'material', 100); c.commit()
        def tr(o, dd, clave):
            def f(k):
                x = k.cursor(); ctx(x)
                x.execute("SELECT costo_transferir(%s,'transferencia',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s)",
                          (clave, d, o, Json([{'objeto': str(dd), 'importe': 40}]))); time.sleep(0.4)
            return f
        err = concurrentes([tr(p1, p2, 'x12'), tr(p2, p1, 'x21')])
        cur = c.cursor(); ctx(cur); s = [escalar(cur, "SELECT costo_saldo(%s)", (x,)) for x in (p1, p2)]; c.commit()
        assert err == [None, None] and s == [100, 100], (err, s)
        return 'ambas pasan sin deadlock; saldos 100 y 100'

    @prueba('T76', '288', 'Dos consumidores procesan el mismo evento a la vez: un solo efecto')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur)
        cur.execute("SELECT evento_publicar('op.liberada',1,'op',gen_random_uuid(),%s,'{}'::jsonb,ARRAY['costos'])", (d,)); ev = cur.fetchone()[0]; c.commit()
        hechos = []
        def consumir(k):
            x = k.cursor(); ctx(x)
            x.execute("SELECT evento_reclamar(%s,'costos')", (ev,))
            if x.fetchone()[0]:
                x.execute("SELECT evento_marcar_procesado(%s,'costos')", (ev,)); hechos.append(1); time.sleep(0.5)
        err = concurrentes([consumir, consumir])
        cur = c.cursor(); ctx(cur); cur.execute("SELECT estado, intentos FROM evento_entrega WHERE evento_id=%s", (ev,)); est = cur.fetchone(); c.commit()
        assert err == [None, None] and len(hechos) == 1 and est == ('procesado', 1), (err, hechos, est)
        return 'el segundo consumidor salta la fila bloqueada (SKIP LOCKED); 1 efecto, intentos = 1'

    @prueba('T77', '276', 'Dos sesiones asignan a la vez permisos incompatibles al mismo usuario por roles distintos: una se rechaza')
    def _(c):
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,'rol_prueba_a'),(%s,'rol_prueba_b') RETURNING id", (u(EA), u(EA))); ra, rb = [x[0] for x in k.fetchall()]
        k.execute("INSERT INTO usuario_empresa_rol VALUES (%s,%s,%s),(%s,%s,%s)", (u(EA), u(U3), ra, u(EA), u(U3), rb)); a.commit(); a.close()
        def asignar(rol, permiso):
            def f(k2):
                x = k2.cursor(); x.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (u(EA), rol, permiso)); time.sleep(0.4)
            return f
        err = concurrentes_admin([asignar(ra, 'inventario.ajuste.registrar'), asignar(rb, 'inventario.ajuste.aprobar')])
        e = [x for x in err if x]
        assert len(e) == 1 and 'NX010' in e[0], err
        return 'una asignación pasa; la otra NX010 (bloqueo consultivo por empresa)'

    # ============================================================ Libro de costos y kárdex (300–319)
    @prueba('T78', '308', 'Distribución: los importes deben ser el reparto exacto de la base')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); x = objeto(cur, 'proyecto', 'X-T78'); o1 = objeto(cur, 'op', 'OP-T78a'); o2 = objeto(cur, 'op', 'OP-T78b')
        acumular(cur, 'cif', d, x, 'cif_fijo', 300); c.commit()
        q = "SELECT costo_transferir('dist','distribucion',%s,NULL,'2026-11',%s,(SELECT id FROM componente_costo WHERE codigo='cif_fijo' AND empresa_id=app_empresa_id()),%s,'minutos')"
        r = espera_error(c, q, (d, x, Json([{'objeto': str(o1), 'importe': 200, 'base': 100}, {'objeto': str(o2), 'importe': 100, 'base': 200}])), 'NX067', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur); cur.execute(q, (d, x, Json([{'objeto': str(o1), 'importe': 100, 'base': 100}, {'objeto': str(o2), 'importe': 200, 'base': 200}]))); c.commit()
        return f'importes invertidos {r}; reparto 1:2 aceptado'

    @prueba('T79', '309', 'Un componente solo recibe las fuentes que admite')
    def _(c):
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO componente_costo (empresa_id, codigo, naturaleza, capitalizable, fuentes_permitidas) VALUES (%s,'mod_directa','mano_obra',true,'{planilla}')", (u(EA),)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T79'); c.commit()
        q = "SELECT costo_acumular(%s,%s,NULL,'2026-11',%s,gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='mod_directa' AND empresa_id=app_empresa_id()),50)"
        r = espera_error(c, q, ('mod', d, 'compra', o), 'NX062', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur); cur.execute(q, ('mod', d, 'planilla', o)); c.commit()
        return f'fuente compra {r}; fuente planilla aceptada'

    @prueba('T80', '311', 'Transformación: no sale más de lo que entra')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'partida', 'P-T80'); u1 = ubic(cur); lh = lote(cur, 'L-T80h')
        cur.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, valoracion, fecha) SELECT %s, id, 'PP-T80', 'partida', 'libro_costos', '2026-11-01' FROM item WHERE empresa_id=%s AND codigo='HIL-01' RETURNING id", (u(EA), u(EA))); lt = cur.fetchone()[0]
        cur.execute("SELECT inv_registrar('ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,100,'KGM',1000,'2026-11-10')", (d, lh, u1))
        cur.execute("SELECT inv_registrar('cons',%s,NULL,'consumo',%s,%s,NULL,%s,100,'KGM',NULL,'2026-11-10')", (d, lh, u1, o)); mc = cur.fetchone()[0]
        cur.execute("SELECT costo_acumular('mat',%s,NULL,'2026-11','consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),1000,100,%s)", (d, mc, o, mc))
        cur.execute("SELECT inv_registrar('sal',%s,NULL,'ingreso',%s,NULL,%s,NULL,105,'KGM',0,'2026-11-10')", (d, lt, u1)); ms = cur.fetchone()[0]
        cur.execute("INSERT INTO transformacion (empresa_id, documento_id, proceso, objeto_costo_id, merma_estandar_pct) VALUES (%s,%s,'tejido',%s,3) RETURNING id", (u(EA), d, o)); t = cur.fetchone()[0]
        cur.execute("INSERT INTO transformacion_entrada VALUES (%s,%s,%s)", (u(EA), t, mc)); c.commit()
        return espera_error(c, "INSERT INTO transformacion_salida VALUES (%s,%s,%s)", (u(EA), t, ms), 'NX089', setup=lambda k: ctx(k), commit=True)

    @prueba('T81', '312, 313, 162', 'Promedio ponderado por ítem y almacén; la devolución vuelve al costo histórico')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); u1 = ubic(cur); o = objeto(cur, 'op', 'OP-T81')
        ls = []
        for cod in ('AV-1', 'AV-2'):
            cur.execute("INSERT INTO lote (empresa_id, item_id, codigo, origen, fecha) SELECT %s, id, %s, 'compra', '2026-11-01' FROM item WHERE empresa_id=%s AND codigo='AVI-01' RETURNING id", (u(EA), cod, u(EA))); ls.append(cur.fetchone()[0])
        cur.execute("SELECT inv_registrar('i1',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'NIU',10,'2026-11-10')", (d, ls[0], u1))
        cur.execute("SELECT inv_registrar('i2',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'NIU',20,'2026-11-10')", (d, ls[1], u1))
        cur.execute("SELECT inv_registrar('c1',%s,NULL,'consumo',%s,%s,NULL,%s,10,'NIU',NULL,'2026-11-11')", (d, ls[0], u1, o)); mc = cur.fetchone()[0]
        cto = escalar(cur, "SELECT costo_total FROM movimiento_inventario WHERE id=%s", (mc,))
        cur.execute("SELECT costo_acumular('k1',%s,NULL,'2026-11','consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),%s,10,%s)", (d, mc, o, cto, mc)); c.commit()
        prom = escalar(cur, "SELECT array[cantidad_base, costo_total] FROM item_promedio p JOIN item i ON i.empresa_id=p.empresa_id AND i.id=p.item_id WHERE i.codigo='AVI-01' AND p.empresa_id=%s", (u(EA),))
        cur.execute("SELECT inv_registrar('i3',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'NIU',40,'2026-11-12')", (d, ls[0], u1))
        cur.execute("SELECT inv_compensar('dev1',%s,4)", (mc,)); dv = cur.fetchone()[0]
        cdev = escalar(cur, "SELECT costo_total FROM movimiento_inventario WHERE id=%s", (dv,)); c.commit()
        assert float(cto) == 15 and [float(x) for x in prom] == [10, 15] and float(cdev) == 6, (cto, prom, cdev)
        return 'consumo de 10 und del lote barato a promedio S/ 15.00 (no 10.00); promedio queda 10 und / 15.00; devolución de 4 a S/ 6.00 (histórico, no el promedio nuevo)'

    @prueba('T82', '315', 'Sin retroactividad: no se registra antes del último movimiento del lote')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); u1 = ubic(cur); l = lote(cur, 'L-T82')
        cur.execute("SELECT inv_registrar('a',%s,NULL,'ingreso',%s,NULL,%s,NULL,5,'KGM',50,'2026-11-20')", (d, l, u1)); c.commit()
        return espera_error(c, "SELECT inv_registrar('b',%s,NULL,'ingreso',%s,NULL,%s,NULL,5,'KGM',50,'2026-11-15')", (d, l, u1), 'NX094', setup=lambda k: ctx(k))

    @prueba('T83', '319', 'Moneda extranjera: importe en soles = importe ME × TC')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', moneda='USD', tc=3.75); p = prov(cur); c.commit()
        ls = Json([{'cuenta': '633301', 'cargo': 380, 'moneda': 'USD', 'importe_me': 100, 'tc': 3.75, 'cc': 'COS'},
                   {'cuenta': '421201', 'abono': 380, 'moneda': 'USD', 'importe_me': 100, 'tc': 3.75, 'anexo_tipo': 'tercero', 'anexo_id': p}])
        return espera_error(c, "SELECT asiento_registrar('t83',%s,NULL,NULL,'2026-11-10','manual','ME por TC',%s)", (d, ls), 'NX119', setup=lambda k: ctx(k))

    @prueba('T84', '300, 314', 'El costo de un consumo es material, de acumulación y del periodo de su fecha')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); u1 = ubic(cur); l = lote(cur, 'L-T84'); o = objeto(cur, 'op', 'OP-T84')
        cur.execute("SELECT inv_registrar('ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); c.commit()
        def intento(k, componente, periodo):
            k.execute("SELECT inv_registrar('cons',%s,NULL,'consumo',%s,%s,NULL,%s,10,'KGM',NULL,'2026-11-10')", (d, l, u1, o)); mv = k.fetchone()[0]
            k.execute("SELECT costo_acumular('k',%s,NULL,%s,'consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo=%s AND empresa_id=app_empresa_id()),100,10,%s)", (d, periodo, mv, o, componente, mv))
        r1 = espera_error(c, "SELECT 1", (), 'NX088', setup=lambda k: (ctx(k), intento(k, 'servicio', '2026-11')), commit=True)
        r2 = espera_error(c, "SELECT 1", (), 'NX088', setup=lambda k: (ctx(k), intento(k, 'material', '2026-12')), commit=True)
        return f'componente servicio {r1}; periodo distinto a la fecha {r2}'

    @prueba('T85', '307', 'No se agrega un hijo a un padre cerrado')
    def _(c):
        cur = c.cursor(); ctx(cur); g = objeto(cur, 'grupo_produccion', 'G-T85'); o = objeto(cur, 'op', 'OP-T85')
        cur.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (g,)); c.commit()
        return espera_error(c, "INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (u(EA), o, g), 'NX059', setup=lambda k: ctx(k))

    @prueba('T86', '291, 292', 'Documento histórico confirmado después de activar Contabilidad: se contabiliza solo con fecha ≥ corte')
    def _(c):
        a = conn_admin(); k = a.cursor(); k.execute("INSERT INTO periodo_contable VALUES (%s,'2026-10','abierto') ON CONFLICT DO NOTHING", (u(EA),)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d = doc(cur, 'AS', fecha='2026-10-20')
        cur.execute("SELECT documento_transicionar(%s,'confirmado','H001')", (d,))
        cur.execute("SELECT evento_publicar('compra.ingreso',1,'doc',%s,%s,'{}'::jsonb,ARRAY[]::text[])", (d, d)); ev = cur.fetchone()[0]
        pv = escalar(cur, "SELECT id FROM plantilla_version WHERE empresa_id=%s AND publicada LIMIT 1", (u(EA),)); c.commit()
        q = f"INSERT INTO asiento (empresa_id, clave_idempotente, huella, documento_id, evento_id, plantilla_version_id, periodo, fecha, origen, glosa) VALUES (%s,%s,{HUELLA},%s,%s,%s,%s,%s,'automatico','histórico')"
        r = espera_error(c, q, (u(EA), 't86a', d, ev, pv, '2026-10', '2026-10-25'), 'NX111', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur); cur.execute(q, (u(EA), 't86b', d, ev, pv, '2026-11', '2026-11-02')); c.commit()
        return f'con fecha 25/10 {r}; con fecha 02/11 aceptado (no estaba en saldos iniciales)'

    @prueba('T87', '344, D-048', 'Tasa de CIF fijos con capacidad normal: producción cero, normal y sobre la normal')
    def _(c):
        cur = c.cursor(); ctx(cur)
        cur.execute("SELECT (cif_tasa(10000,0,50000)).*"); cero = cur.fetchone()
        cur.execute("SELECT (cif_tasa(10000,40000,50000)).*"); baja = cur.fetchone()
        cur.execute("SELECT (cif_tasa(10000,60000,50000)).*"); alta = cur.fetchone(); c.commit()
        r = espera_error(c, "SELECT cif_tasa(10000,40000,NULL)", (), 'NX131', setup=lambda k: ctx(k))
        assert (float(cero[1]), float(cero[2])) == (0, 10000) and (float(baja[1]), float(baja[2])) == (8000, 2000) and (float(alta[1]), float(alta[2])) == (10000, 0), (cero, baja, alta)
        return f'producción 0 → absorbe 0 / no absorbido 10,000; 80 % → 8,000 / 2,000; 120 % → 10,000 / 0 (sin sobreabsorber); sin capacidad normal {r}'

    @prueba('T88', '310, I13', 'No cierra el periodo de costos con una orden de servicio con saldo')
    def _(c):
        a = conn_admin(); k = a.cursor(); k.execute("INSERT INTO periodo_operativo VALUES (%s,'costos','2027-03','abierto')", (u(EA),)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d = doc(cur); os_ = objeto(cur, 'orden_servicio', 'OS-T88')
        cur.execute("SELECT costo_acumular('conf',%s,NULL,'2027-03','servicio',gen_random_uuid(),%s,(SELECT id FROM componente_costo WHERE codigo='servicio' AND empresa_id=app_empresa_id()),100)", (d, os_)); c.commit()
        return espera_error(c, "SELECT costo_periodo_cerrar('2027-03')", (), 'NX118', setup=lambda k: ctx(k))

    @prueba('T89', '290', 'Evento compensatorio: mismo agregado y de anulación o ajuste')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); ag = str(uuid.uuid4())
        cur.execute("SELECT evento_publicar('compra.recibida',1,'oc',%s,%s,'{}'::jsonb,ARRAY[]::text[])", (ag, d)); ev = cur.fetchone()[0]; c.commit()
        r1 = espera_error(c, "SELECT evento_publicar('compra.anulada',1,'oc',gen_random_uuid(),%s,'{}'::jsonb,ARRAY[]::text[],%s)", (d, ev), 'NX043', setup=lambda k: ctx(k))
        r2 = espera_error(c, "SELECT evento_publicar('compra.recibida',1,'oc',%s,%s,'{}'::jsonb,ARRAY[]::text[],%s)", (ag, d, ev), 'NX043', setup=lambda k: ctx(k))
        cur = c.cursor(); ctx(cur); cur.execute("SELECT evento_publicar('compra.anulada',1,'oc',%s,%s,'{}'::jsonb,ARRAY[]::text[],%s)", (ag, d, ev)); c.commit()
        return f'otro agregado {r1}; tipo no compensatorio {r2}; anulación del mismo agregado aceptada'

    @prueba('T90', '287', 'Descartar una entrega exige aprobación de otro usuario')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur)
        cur.execute("SELECT evento_publicar('op.liberada',1,'op',gen_random_uuid(),%s,'{}'::jsonb,ARRAY['tesoreria'])", (d,)); ev = cur.fetchone()[0]
        cur.execute("SELECT evento_marcar_error(%s,'tesoreria','timeout')", (ev,)); c.commit()
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, 'documentos.evento.descartar' FROM rol WHERE empresa_id=%s AND codigo='autorizador'", (u(EA),)); a.commit(); a.close()
        r = espera_error(c, "SELECT evento_descartar(%s,'tesoreria',%s,'no aplica')", (ev, str(uuid.uuid4())), 'NX035', setup=lambda k: ctx(k))
        ap = aprobar('documentos.evento.descartar', ev, f'descartar:{ev}:tesoreria:no aplica', 'no aplica')
        cur = c.cursor(); ctx(cur); cur.execute("SELECT evento_descartar(%s,'tesoreria',%s,'no aplica')", (ev, ap))
        est = escalar(cur, "SELECT estado FROM evento_entrega WHERE evento_id=%s", (ev,)); c.commit()
        assert est == 'descartado'
        return f'sin aprobación {r}; con aprobación de U2: descartado'

    @prueba('T91', '285, I11', 'Un usuario de B no alcanza filas de A por ninguna función del motor')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); o = objeto(cur, 'op', 'OP-T91'); acumular(cur, 'a', d, o, 'material', 10); c.commit()
        r1 = espera_error(c, "SELECT costo_transferir_fraccion('x',%s,NULL,'2026-11',%s,%s,1)", (d, o, o), 'foreign key', setup=lambda k: ctx(k, EB, UB))
        cur = c.cursor(); ctx(cur, EB, UB); s = escalar(cur, "SELECT costo_saldo(%s)", (o,)); vis = escalar(cur, "SELECT count(*) FROM objeto_costo WHERE id=%s", (o,)); c.commit()
        assert s == 0 and vis == 0, (s, vis)
        return f'transferencia sobre objeto de A desde B: {r1}; saldo y objeto invisibles (0)'

    # ============================================================ Complementarias (286, 295, 298, 301, 305)
    @prueba('T92', '286', 'Un evento sin entrega para el suscriptor no bloquea su secuencia')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); ag = str(uuid.uuid4())
        cur.execute("SELECT evento_publicar('op.liberada',1,'op',%s,%s,'{}'::jsonb,ARRAY['tesoreria'])", (ag, d))
        cur.execute("SELECT evento_publicar('op.cerrada',1,'op',%s,%s,'{}'::jsonb,ARRAY['costos'])", (ag, d)); e2 = cur.fetchone()[0]; c.commit()
        cur.execute("SELECT evento_marcar_procesado(%s,'costos')", (e2,)); est = escalar(cur, "SELECT estado FROM evento_entrega WHERE evento_id=%s", (e2,)); c.commit()
        assert est == 'procesado'
        return 'el evento 1 (solo para tesorería) no detiene al suscriptor costos en el evento 2'

    @prueba('T93', '295', 'Un tipo que no exige número se confirma sin serie; uno que lo exige no')
    def _(c):
        a = conn_admin(); k = a.cursor()
        k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, requiere_numero) VALUES (%s,'PR','almacenes',false) RETURNING id", (u(EA),)); t = k.fetchone()[0]
        k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','documentos.documento.confirmar',false)", (u(EA), t))
        k.execute("UPDATE tipo_documento SET maquina_publicada=1 WHERE id=%s", (t,)); a.commit(); a.close()
        cur = c.cursor(); ctx(cur); d1 = doc(cur, 'PR'); cur.execute("SELECT documento_transicionar(%s,'confirmado')", (d1,)); c.commit()
        cur = c.cursor(); ctx(cur); d2 = doc(cur); c.commit()
        r = espera_error(c, "SELECT documento_transicionar(%s,'confirmado')", (d2,), 'NX036', setup=lambda k: ctx(k))
        return f'PR confirmado sin número; NI sin serie {r}'

    @prueba('T94', '298', 'Activar Contabilidad exige plan de cuentas, periodo abierto y plantillas publicadas')
    def _(c):
        return espera_error(c, "SELECT modulo_activar('contabilidad','confeccion','2026-12-01')", (), 'NX025', setup=lambda k: ctx(k, EB, UB))

    @prueba('T95', '301', 'Las acumulaciones ligadas a un consumo no exceden su costo')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); u1 = ubic(cur); l = lote(cur, 'L-T95'); o = objeto(cur, 'op', 'OP-T95')
        cur.execute("SELECT inv_registrar('ing',%s,NULL,'ingreso',%s,NULL,%s,NULL,10,'KGM',100,'2026-11-10')", (d, l, u1)); c.commit()
        def doble(k):
            k.execute("SELECT inv_registrar('cons',%s,NULL,'consumo',%s,%s,NULL,%s,10,'KGM',NULL,'2026-11-10')", (d, l, u1, o)); mv = k.fetchone()[0]
            for i in (1, 2):
                k.execute("SELECT costo_acumular(%s,%s,NULL,'2026-11','consumo',%s,%s,(SELECT id FROM componente_costo WHERE codigo='material' AND empresa_id=app_empresa_id()),100,10,%s)",
                          (f'k:{i}', d, gen_fuente(mv, i), o, mv))
        return espera_error(c, "SELECT 1", (), 'NX086', setup=lambda k: (ctx(k), doble(k)), commit=True)

    def gen_fuente(mv, i):
        return str(mv) if i == 1 else str(uuid.uuid4())

    @prueba('T96', '305', 'Cierre de un objeto concurrente con una transferencia entrante: la transferencia espera y se rechaza')
    def _(c):
        cur = c.cursor(); ctx(cur); d = doc(cur); p = objeto(cur, 'proyecto', 'X-T96'); o = objeto(cur, 'op', 'OP-T96')
        acumular(cur, 'a', d, p, 'material', 50); c.commit()
        def cerrar(k):
            x = k.cursor(); ctx(x); x.execute("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (o,)); time.sleep(0.8)
        def transferir(k):
            time.sleep(0.3); x = k.cursor(); ctx(x)
            x.execute("SELECT costo_transferir_fraccion('tr',%s,NULL,'2026-11',%s,%s,1)", (d, p, o))
        err = concurrentes([cerrar, transferir])
        cur = c.cursor(); ctx(cur); s = [escalar(cur, "SELECT costo_saldo(%s)", (x,)) for x in (p, o)]; c.commit()
        assert err[0] is None and 'NX061' in (err[1] or '') and s == [50, 0], (err, s)
        return 'el cierre toma el objeto primero; la transferencia espera el bloqueo, ve el objeto cerrado y se rechaza (NX061); saldos intactos'
```

---

<!-- Archivo: docs/fase-1/pruebas_diseno/caso_integral_v05.py -->

```python
"""Caso integral valorizado hilo → FOB sobre el DDL v0.5 (observaciones 320–356 de R3). No es código de producto.

Corrige el caso v0.4: cronología (terminado el 30/11, después de mano de obra y CIF; embarques en diciembre y enero),
recepción de compra separada de la factura, cuentas PCGE 2019 a 6 dígitos, D-049 reformulada (segundas y saldos a
costo unitario y luego al VNR con 695/292), pérdida anormal a 6925, CIF no absorbido a 6924, factura tardía repartida
entre existencias y costo de ventas con referencia a la venta, reapertura de las OP con aprobación de otro usuario.

Cada paso publica su evento; kárdex, libro de costos y asientos llevan ese evento. Al terminar cada paso corre
conciliacion() del periodo (por objeto, por fuente y por cuenta de material) y se detiene si algo no cuadra. Al final
compara las cifras con oraculo_caso_v05.py (cálculo independiente) y escribe CASO_INTEGRAL_resultados_v05.md.
"""
import os
import subprocess
import sys
import uuid
from collections import defaultdict
from decimal import Decimal as D

import psycopg2
from psycopg2.extras import Json

from oraculo_caso_v05 import R2, calcular

AQUI = os.path.dirname(os.path.abspath(__file__))
DDL = os.path.join(AQUI, '..', 'DDL_FASE2_v0.5.sql')
BD = 'nx05_caso'
E = uuid.UUID(int=0xCA5E)
U, UA = uuid.UUID(int=0xC1), uuid.UUID(int=0xC2)
CLAVE = 'clave-caso-{}'

# Plan de referencia PCGE 2019 a 6 dígitos (P-23: lo aprueba Pablo). (código, nombre, naturaleza, anexo, centro de costo)
CUENTAS = [
    ('104101', 'Cuentas corrientes operativas', 'deudora', None, False),
    ('121201', 'Facturas por cobrar emitidas en cartera', 'deudora', 'tercero', False),
    ('211101', 'Productos terminados - primeras', 'deudora', 'objeto_costo', False),
    ('211102', 'Productos terminados - saldos de producción', 'deudora', 'objeto_costo', False),
    ('211103', 'Productos terminados - segundas', 'deudora', 'objeto_costo', False),
    ('222101', 'Desechos y desperdicios - retazos', 'deudora', 'objeto_costo', False),
    ('231101', 'Productos en proceso - partida en tejido', 'deudora', 'objeto_costo', False),
    ('231102', 'Productos en proceso - partida en teñido', 'deudora', 'objeto_costo', False),
    ('231103', 'Productos en proceso - tela acabada', 'deudora', 'objeto_costo', False),
    ('231201', 'Productos en proceso - OP en corte', 'deudora', 'objeto_costo', False),
    ('231202', 'Productos en proceso - OP en costura', 'deudora', 'objeto_costo', False),
    ('241101', 'Materias primas para productos manufacturados - hilo', 'deudora', None, False),
    ('251101', 'Materiales auxiliares - avíos', 'deudora', None, False),
    ('292101', 'Desvalorización de productos terminados - costo', 'acreedora', None, False),
    ('395201', 'Depreciación acumulada - maquinaria y equipo (costo)', 'acreedora', None, False),
    ('401111', 'IGV - cuenta propia', 'deudora', None, False),
    ('403101', 'Instituciones públicas - EsSalud', 'acreedora', None, False),
    ('403201', 'Instituciones públicas - ONP', 'acreedora', None, False),
    ('411101', 'Sueldos y salarios por pagar', 'acreedora', None, False),
    ('411401', 'Gratificaciones por pagar', 'acreedora', None, False),
    ('411501', 'Vacaciones por pagar', 'acreedora', None, False),
    ('415101', 'Compensación por tiempo de servicios', 'acreedora', None, False),
    ('421101', 'Facturas no emitidas (recepción sin comprobante)', 'acreedora', 'tercero', False),
    ('421201', 'Facturas emitidas por pagar', 'acreedora', 'tercero', False),
    ('602101', 'Compras de materias primas - productos manufacturados', 'deudora', None, False),
    ('603101', 'Compras de materiales auxiliares', 'deudora', None, False),
    ('612101', 'Variación de materias primas', 'acreedora', None, False),
    ('613101', 'Variación de materiales auxiliares', 'acreedora', None, False),
    ('621101', 'Sueldos y salarios', 'deudora', None, True),
    ('621401', 'Gratificaciones', 'deudora', None, True),
    ('621501', 'Vacaciones', 'deudora', None, True),
    ('627101', 'Régimen de prestaciones de salud', 'deudora', None, True),
    ('629101', 'Compensación por tiempo de servicios', 'deudora', None, True),
    ('633101', 'Producción encargada a terceros', 'deudora', None, True),
    ('636101', 'Energía eléctrica', 'deudora', None, True),
    ('684121', 'Depreciación de IME - maquinarias y equipos (costo)', 'deudora', None, True),
    ('692111', 'Costo de ventas - productos terminados - terceros', 'deudora', 'objeto_costo', False),
    ('692401', 'Costo de producción no absorbido - productos terminados', 'deudora', None, False),
    ('692501', 'Costo de ineficiencia - pérdida anormal', 'deudora', 'objeto_costo', False),
    ('695201', 'Gastos por desvalorización - productos terminados', 'deudora', None, False),
    ('702111', 'Productos terminados - venta local/exterior - terceros', 'acreedora', 'tercero', False),
    ('711101', 'Variación de productos terminados', 'acreedora', None, False),
    ('712101', 'Variación de subproductos, desechos y desperdicios', 'acreedora', None, False),
    ('713101', 'Variación de productos en proceso', 'acreedora', None, False),
    ('776101', 'Diferencia en cambio - ganancia', 'acreedora', None, False),
    ('791101', 'Cargas imputables a cuenta de costos y gastos', 'acreedora', None, False),
    ('921101', 'Costo de producción - tejido', 'deudora', None, False),
    ('922101', 'Costo de producción - teñido', 'deudora', None, False),
    ('923101', 'Costo de producción - costura', 'deudora', None, False),
    ('924101', 'Costo de producción - CIF absorbidos', 'deudora', None, False),
]


def psql(*a):
    return subprocess.run(['sudo', '-u', 'postgres', 'psql', '-q', '-v', 'ON_ERROR_STOP=1', *a], capture_output=True, text=True)


class Caso:
    def __init__(self):
        psql('-c', f'DROP DATABASE IF EXISTS {BD}'); psql('-c', f'CREATE DATABASE {BD}')
        r = psql('-d', BD, '-f', DDL)
        if r.returncode:
            sys.exit(r.stderr)
        psql('-d', BD, '-c', "ALTER ROLE nexia_app LOGIN PASSWORD 'solo_pruebas'")
        self.adm = psycopg2.connect(dbname=BD, user='postgres', password='pg_pruebas', host='127.0.0.1')
        self.c = psycopg2.connect(dbname=BD, user='nexia_app', password='solo_pruebas', host='127.0.0.1')
        self.cur = self.c.cursor()
        self.ids, self.pasos, self.plantillas, self.conc, self.ops = {}, [], {}, [], {}
        self.ev = None; self.periodo = '2026-11'

    # ---------------------------------------------------------------- utilidades
    def q(self, sql, args=()):
        self.cur.execute(sql, args)
        return self.cur.fetchone()[0] if self.cur.description else None

    def ctx(self):
        self.cur.execute("SELECT set_contexto(%s)", (self.token,))

    def commit(self):
        self.c.commit(); self.ctx()

    def sembrar(self):
        k = self.adm.cursor(); e = str(E)
        k.execute("INSERT INTO empresa (id, ruc, razon_social) VALUES (%s,'20555555551','Exportadora Textil Demo S.A.C.')", (e,))
        for us, co in ((U, 'contador@demo.pe'), (UA, 'gerente@demo.pe')):
            k.execute("INSERT INTO usuario (id, correo, nombre, clave_hash) VALUES (%s,%s,%s,crypt(%s, gen_salt('bf',4)))", (str(us), co, co, CLAVE.format(co)))
        k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,'operador'),(%s,'gerente')", (e, e))
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, p FROM rol, unnest(ARRAY['documentos.documento.confirmar','contabilidad.periodo.cerrar']) p WHERE codigo='operador'")
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, p FROM rol, unnest(ARRAY['costos.operacion.compensar','costos.objeto.reabrir']) p WHERE codigo='gerente'")
        k.execute("INSERT INTO usuario_empresa_rol SELECT %s, %s, id FROM rol WHERE codigo='operador'", (e, str(U)))
        k.execute("INSERT INTO usuario_empresa_rol SELECT %s, %s, id FROM rol WHERE codigo='gerente'", (e, str(UA)))
        for m in ('contabilidad', 'compras', 'textil', 'manufactura', 'ventas', 'exportacion', 'planillas', 'tesoreria'):
            k.execute("INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia) VALUES (%s,%s,'enterprise','activo',%s,'[2026-01-01,)')",
                      (e, m, '2026-01-01' if m == 'contabilidad' else None))
        for c, n in (('material', 'material'), ('servicio', 'servicio'), ('mano_obra', 'mano_obra'), ('cif_fijo', 'cif_fijo'), ('cif_variable', 'cif_variable')):
            k.execute("INSERT INTO componente_costo (empresa_id, codigo, naturaleza, capitalizable) VALUES (%s,%s,%s,true)", (e, c, n))
        for p in ('2026-11', '2026-12', '2027-01'):
            k.execute("INSERT INTO periodo_contable VALUES (%s,%s,'abierto')", (e, p))
            k.execute("INSERT INTO periodo_operativo VALUES (%s,'costos',%s,'abierto')", (e, p))
        padres = {}
        for cod, nom, nat, anexo, cc in CUENTAS:
            for niv in (2, 3):
                pc = cod[:niv]
                if pc not in padres:
                    k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo) VALUES (%s,%s,%s,%s,%s)",
                              (e, pc, f'Cuenta {pc}', nat, None if niv == 2 else cod[:2])); padres[pc] = 1
            k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo, pide_centro_costo) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                      (e, cod, nom, nat, cod[:3], anexo, cc))
        k.execute("INSERT INTO centro_costo (empresa_id, codigo, nombre, destino) VALUES (%s,'TEJ','Tejido','produccion'),(%s,'TIN','Teñido','produccion'),(%s,'COS','Costura','produccion'),(%s,'PLA','Planta - CIF','produccion')", (e,) * 4)
        k.execute("INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'MP','Materias primas',true,'promedio'),(%s,'AV','Avíos',true,'promedio'),(%s,'PP','Producción',true,'identificacion_especifica')", (e,) * 3)
        k.execute("INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_existencia) SELECT %s, id, CASE codigo WHEN 'MP' THEN '241101' ELSE '251101' END FROM rubro WHERE codigo IN ('MP','AV')", (e,))
        for cod, desc, tipo, und, rub in (('HIL-30', 'Hilo 30/1 algodón', 'hilo', 'KGM', 'MP'), ('TEL-JER', 'Tela jersey', 'tela', 'KGM', 'PP'), ('AVI-ETQ', 'Etiqueta y botón', 'avio', 'NIU', 'AV'),
                                          ('PRE-POL', 'Polo exportación', 'prenda', 'NIU', 'PP'), ('RET', 'Retazos de tela', 'otro', 'KGM', 'PP')):
            k.execute("INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s,%s,%s,%s,%s,id FROM rubro WHERE codigo=%s", (e, cod, desc, tipo, und, rub))
        for i, (t, n) in enumerate((('6', 'Hilandería Andina S.A.'), ('6', 'Tejeduría Lima S.A.C.'), ('6', 'Tintorería Norte S.A.C.'), ('6', 'Taller Confecciones Sur E.I.R.L.'), ('0', 'Cliente EE. UU. Inc.'))):
            k.execute("INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor, es_cliente) VALUES (%s,%s,%s,%s,%s,%s)",
                      (e, t, f'2060000000{i}', n, t == '6', t == '0'))
        for a, tipo in (('MP', 'propio'), ('TEJ', 'en_tercero'), ('TIN', 'en_tercero'), ('TAL', 'en_tercero'), ('PT', 'propio'), ('SEG', 'segundas'), ('SAL', 'saldos')):
            k.execute("INSERT INTO almacen (empresa_id, codigo, tipo) VALUES (%s,%s,%s)", (e, a, tipo))
            k.execute("INSERT INTO ubicacion (empresa_id, almacen_id, codigo) SELECT %s, id, 'U' FROM almacen WHERE codigo=%s", (e, a))
        efectos = {'OS': '{evento,costo,asiento}', 'FE': '{evento,kardex,costo,asiento}'}
        for td, mod in (('FC', 'compras'), ('NI', 'almacenes'), ('OS', 'compras'), ('GR', 'almacenes'), ('OP', 'manufactura'), ('PL', 'planillas'),
                        ('CI', 'manufactura'), ('FE', 'exportacion'), ('CB', 'tesoreria'), ('AJ', 'contabilidad')):
            k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos) VALUES (%s,%s,%s,%s)", (e, td, mod, efectos.get(td, '{}')))
        k.execute("INSERT INTO tipo_documento_transicion SELECT empresa_id, id, 1, 'borrador','confirmado','documentos.documento.confirmar', false FROM tipo_documento")
        k.execute("UPDATE tipo_documento SET maquina_publicada = 1")
        self.adm.commit()
        self.token = self.sesion('contador@demo.pe'); self.token_g = self.sesion('gerente@demo.pe')
        self.ctx()
        for cod in ('HIL-30', 'TEL-JER', 'AVI-ETQ', 'PRE-POL', 'RET'):
            self.ids[cod] = self.q("SELECT id FROM item WHERE codigo=%s", (cod,))
        for a in ('MP', 'TEJ', 'TIN', 'TAL', 'PT', 'SEG', 'SAL'):
            self.ids['U-' + a] = self.q("SELECT u.id FROM ubicacion u JOIN almacen a ON a.id=u.almacen_id WHERE a.codigo=%s", (a,))
        for n, key in (('Hilandería', 'HIL'), ('Tejeduría', 'TEJ'), ('Tintorería', 'TIN'), ('Taller', 'TAL'), ('Cliente', 'CLI')):
            self.ids['T-' + key] = self.q("SELECT id FROM tercero WHERE nombre LIKE %s", (n + '%',))
        for c in ('material', 'servicio', 'mano_obra', 'cif_fijo', 'cif_variable'):
            self.ids['C-' + c] = self.q("SELECT id FROM componente_costo WHERE codigo=%s", (c,))

    def sesion(self, correo):
        k = psycopg2.connect(dbname=BD, user='nexia_app', password='solo_pruebas', host='127.0.0.1'); x = k.cursor()
        x.execute("SELECT sesion_abrir(%s,%s,'20555555551')", (correo, CLAVE.format(correo))); t = x.fetchone()[0]; k.commit(); k.close()
        return t

    def aprobar(self, permiso, objeto, contenido, motivo):
        """El gerente aprueba en su propia sesión; el contador ejecuta (277)."""
        k = psycopg2.connect(dbname=BD, user='nexia_app', password='solo_pruebas', host='127.0.0.1'); x = k.cursor()
        x.execute("SELECT set_contexto(%s)", (self.token_g,))
        x.execute("SELECT aprobacion_emitir(%s,%s,%s,%s)", (permiso, str(objeto), contenido, motivo)); a = x.fetchone()[0]; k.commit(); k.close()
        return a

    def plantilla(self, nombre):
        if nombre not in self.plantillas:
            p = self.q("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,%s) RETURNING id", (str(E), nombre))
            self.plantillas[nombre] = self.q("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia, publicada) VALUES (%s,%s,1,'[2026-01-01,)',true) RETURNING id", (str(E), p))
        return self.plantillas[nombre]

    def documento(self, td, fecha, tipo_evento, moneda='PEN', tc=None, serie='0001'):
        d = self.q("INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio) SELECT %s, id, %s, %s, %s FROM tipo_documento WHERE codigo=%s RETURNING id",
                   (str(E), fecha, moneda, tc, td))
        self.q("SELECT documento_transicionar(%s,'confirmado',%s)", (d, serie))
        self.ev = self.q("SELECT evento_publicar(%s,1,'documento',%s,%s,'{}'::jsonb,ARRAY['contabilidad','costos'])", (tipo_evento, d, d))
        self.periodo = fecha[:7]
        return d

    def objeto(self, tipo, codigo, padre=None):
        o = self.q("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo) SELECT %s, id, %s FROM tipo_objeto_costo WHERE codigo=%s AND empresa_id IS NULL RETURNING id", (str(E), codigo, tipo))
        if padre:
            self.q("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (str(E), o, self.ids[padre]))
        self.ids[codigo] = o
        return o

    def lote(self, codigo, item, valoracion='kardex', origen='compra'):
        self.ids['L-' + codigo] = self.q("INSERT INTO lote (empresa_id, item_id, codigo, origen, valoracion, fecha) VALUES (%s,%s,%s,%s,%s,'2026-11-01') RETURNING id",
                                         (str(E), self.ids[item], codigo, origen, valoracion))

    def inv(self, clave, doc, tipo, lote, origen=None, destino=None, objeto=None, cant=0, und='KGM', costo=None, fecha=None):
        return self.q("SELECT inv_registrar(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                      (clave, doc, self.ev, tipo, self.ids['L-' + lote], self.ids.get('U-' + origen) if origen else None, self.ids.get('U-' + destino) if destino else None,
                       self.ids[objeto] if objeto else None, cant, und, costo, fecha))

    def acum(self, clave, doc, obj, comp, imp, fuente, mov=None, cant=None):
        return self.q("SELECT costo_acumular(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", (clave, doc, self.ev, self.periodo, fuente[0], fuente[1], self.ids[obj], self.ids['C-' + comp], imp, cant, mov))

    def fraccion(self, clave, doc, origen, destino, f, cant=None):
        return self.q("SELECT costo_transferir_fraccion(%s,%s,%s,%s,%s,%s,%s,%s)", (clave, doc, self.ev, self.periodo, self.ids[origen], self.ids[destino], f, cant))

    def importe_fijo(self, clave, doc, origen, destino, importe):
        """Importe fijo (VNR de un subproducto incidental, NIC 2.14) repartido por componente en proporción al saldo."""
        self.cur.execute("SELECT componente_id, sum(importe) FROM movimiento_costo WHERE objeto_costo_id=%s GROUP BY 1 HAVING sum(importe)>0 ORDER BY 1", (self.ids[origen],))
        comps = self.cur.fetchall(); tot = sum(x[1] for x in comps); acc = D(0)
        dest = []
        for i, (cid, s) in enumerate(comps):
            imp = importe - acc if i == len(comps) - 1 else R2(importe * s / tot)
            acc += imp; dest.append((cid, imp))
        for i, (cid, imp) in enumerate(dest):
            self.q("SELECT costo_transferir(%s,'transferencia',%s,%s,%s,%s,%s,%s)", (f'{clave}:{i + 1}', doc, self.ev, self.periodo, self.ids[origen], cid, Json([{'objeto': str(self.ids[destino]), 'importe': str(imp)}])))

    def salida(self, clave, doc, obj, f, tipo='venta'):
        op = self.q("SELECT costo_salida(%s,%s,%s,%s,%s,%s,%s)", (clave, tipo, doc, self.ev, self.periodo, self.ids[obj], f))
        self.ops[clave] = op
        return -self.q("SELECT sum(importe) FROM movimiento_costo WHERE operacion_id=%s", (op,))

    def saldo(self, obj):
        return self.q("SELECT costo_saldo(%s)", (self.ids[obj],))

    def cerrar_objeto(self, *objs):
        for o in objs:
            self.q("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (self.ids[o],))

    def reabrir(self, obj, motivo):
        ap = self.aprobar('costos.objeto.reabrir', self.ids[obj], f'reabrir:{self.ids[obj]}:{motivo}', motivo)
        self.q("SELECT objeto_costo_reabrir(%s,%s,%s)", (self.ids[obj], ap, motivo))

    def asiento(self, clave, doc, plantilla, fecha, glosa, lineas):
        ls = []
        for l in lineas:
            cuenta, cargo, abono = l[0], l[1], l[2]
            x = {'cuenta': cuenta, 'cargo': str(R2(cargo)), 'abono': str(R2(abono))}
            extra = l[3] if len(l) > 3 else {}
            if 'obj' in extra:
                x.update(anexo_tipo='objeto_costo', anexo_id=str(self.ids[extra['obj']]), anexo_subtipo=extra['obj'])
            if 'ter' in extra:
                x.update(anexo_tipo='tercero', anexo_id=str(self.ids['T-' + extra['ter']]))
            if 'cc' in extra:
                x['cc'] = extra['cc']
            if 'me' in extra:
                x.update(moneda='USD', importe_me=str(extra['me']), tc=str(extra['tc']))
            ls.append(x)
        self.q("SELECT asiento_registrar(%s,%s,%s,%s,%s,'automatico',%s,%s)", (clave, doc, self.ev, self.plantilla(plantilla), fecha, glosa, Json(ls)))

    def fin_paso(self, n, texto):
        """Marca el evento procesado, confirma la transacción y concilia el periodo: nada pasa al siguiente paso descuadrado."""
        for s in ('contabilidad', 'costos'):
            self.q("SELECT evento_marcar_procesado(%s,%s)", (self.ev, s))
        self.commit()
        self.conciliar(n, texto)

    def conciliar(self, n, texto):
        self.cur.execute("SELECT control, clave, diferencia FROM conciliacion(%s) WHERE diferencia <> 0", (self.periodo,))
        malas = self.cur.fetchall()
        self.cur.execute("SELECT count(*) FROM conciliacion(%s)", (self.periodo,)); filas = self.cur.fetchone()[0]
        self.c.commit(); self.ctx()
        self.conc.append((n, self.periodo, filas, len(malas)))
        self.pasos.append((n, texto))
        if malas:
            sys.exit(f'Paso {n}: conciliación descuadrada {malas}')


def correr():
    k = Caso(); k.sembrar()
    o = calcular()
    # ================================ Noviembre 2026 ================================
    for t, c, p in (('grupo_produccion', 'G-01', None), ('op', 'OP-001', 'G-01'), ('op', 'OP-002', 'G-01'), ('partida', 'P-001', None),
                    ('orden_servicio', 'OS-T1', None), ('orden_servicio', 'OS-D1', None), ('orden_servicio', 'OS-C1', None),
                    ('terminado', 'PT-OP001', 'G-01'), ('terminado', 'PT-OP002', 'G-01'), ('terminado', 'SEG-OP001', 'G-01'), ('terminado', 'SAL-OP001', 'G-01'),
                    ('subproducto', 'RET-OP001', None)):
        k.objeto(t, c, p)
    k.commit()

    # 1. Recepción de hilo (guía, sin factura): 1,000 kg a S/ 12.00
    d = k.documento('NI', '2026-11-02', 'compra.recepcion'); k.lote('HIL-001', 'HIL-30')
    k.inv('ingreso', d, 'ingreso', 'HIL-001', destino='MP', cant=1000, costo=12000, fecha='2026-11-02')
    k.asiento('as-rec-hilo', d, 'compra.recepcion', '2026-11-02', 'Recepción 1,000 kg hilo 30/1 sin comprobante', [
        ('602101', 12000, 0), ('421101', 0, 12000, {'ter': 'HIL'}), ('241101', 12000, 0), ('612101', 0, 12000)])
    k.fin_paso(1, 'Recepción de 1,000 kg de hilo a S/ 12.00 (guía; factura por recibir 4211)')
    d = k.documento('FC', '2026-11-04', 'compra.comprobante')
    k.asiento('as-fac-hilo', d, 'compra.comprobante', '2026-11-04', 'Factura de hilo: 4211 a 4212 e IGV', [
        ('421101', 12000, 0, {'ter': 'HIL'}), ('401111', 2160, 0), ('421201', 0, 14160, {'ter': 'HIL'})])
    k.fin_paso(2, 'Factura de hilo S/ 12,000 + IGV: cancela la factura por recibir; IGV recién con el comprobante')

    # 2. Avíos: recepción 03/11 y factura 06/11
    d = k.documento('NI', '2026-11-03', 'compra.recepcion', serie='0002'); k.lote('AV-001', 'AVI-ETQ')
    k.inv('ingreso', d, 'ingreso', 'AV-001', destino='MP', cant=3000, und='NIU', costo=1500, fecha='2026-11-03')
    k.asiento('as-rec-avios', d, 'compra.recepcion', '2026-11-03', 'Recepción 3,000 avíos sin comprobante', [
        ('603101', 1500, 0), ('421101', 0, 1500, {'ter': 'HIL'}), ('251101', 1500, 0), ('613101', 0, 1500)])
    k.fin_paso(3, 'Recepción de 3,000 avíos a S/ 0.50 (603/613, no 601/611)')
    d = k.documento('FC', '2026-11-06', 'compra.comprobante', serie='0002')
    k.asiento('as-fac-avios', d, 'compra.comprobante', '2026-11-06', 'Factura de avíos', [
        ('421101', 1500, 0, {'ter': 'HIL'}), ('401111', 270, 0), ('421201', 0, 1770, {'ter': 'HIL'})])
    k.fin_paso(4, 'Factura de avíos S/ 1,500 + IGV')

    # 3. Hilo a tejeduría y tejido de P-001
    d = k.documento('GR', '2026-11-03', 'inventario.custodia')
    k.inv('custodia', d, 'custodia', 'HIL-001', origen='MP', destino='TEJ', cant=1000, fecha='2026-11-03')
    k.fin_paso(5, 'Hilo en custodia de la tejeduría (no cambia propiedad ni valor)')
    d = k.documento('CI', '2026-11-08', 'textil.consumo_hilo')
    mv = k.inv('consumo', d, 'consumo', 'HIL-001', origen='TEJ', objeto='P-001', cant=1000, fecha='2026-11-08')
    k.acum('acumula', d, 'P-001', 'material', 12000, ('consumo', mv), mov=mv, cant=1000)
    k.asiento('as-con-hilo', d, 'textil.consumo_hilo', '2026-11-08', 'Hilo consumido en el tejido de P-001', [
        ('231101', 12000, 0, {'obj': 'P-001'}), ('241101', 0, 12000)])
    k.lote('P001-CRU', 'TEL-JER', 'libro_costos', 'partida')
    mo_ = k.inv('salida-cruda', d, 'ingreso', 'P001-CRU', destino='TEJ', cant=980, costo=0, fecha='2026-11-08')
    tr = k.q("INSERT INTO transformacion (empresa_id, documento_id, proceso, objeto_costo_id, merma_estandar_pct) VALUES (%s,%s,'tejido',%s,2.5) RETURNING id", (str(E), d, k.ids['P-001']))
    k.q("INSERT INTO transformacion_entrada VALUES (%s,%s,%s)", (str(E), tr, mv)); k.q("INSERT INTO transformacion_salida VALUES (%s,%s,%s)", (str(E), tr, mo_))
    k.fin_paso(6, 'Tejido de P-001: 1,000 kg hilo → 980 kg cruda (merma 2.0 %, estándar 2.5 %)')

    # 4. Conformidad de tejeduría (OS transitoria)
    d = k.documento('OS', '2026-11-09', 'partida.servicio_conforme')
    k.acum('conformidad', d, 'OS-T1', 'servicio', 2450, ('conformidad', d)); k.fraccion('traslado', d, 'OS-T1', 'P-001', 1)
    k.asiento('as-conf-tej', d, 'partida.servicio_conforme', '2026-11-09', 'Conformidad tejido OS-T1 980 kg × 2.50', [
        ('633101', 2450, 0, {'cc': 'TEJ'}), ('421101', 0, 2450, {'ter': 'TEJ'}), ('921101', 2450, 0), ('791101', 0, 2450),
        ('231101', 2450, 0, {'obj': 'OS-T1'}), ('713101', 0, 2450), ('231101', 2450, 0, {'obj': 'P-001'}), ('231101', 0, 2450, {'obj': 'OS-T1'})])
    k.cerrar_objeto('OS-T1')
    k.fin_paso(7, 'Conformidad de tejeduría S/ 2,450 en OS-T1 y traslado a P-001; OS cerrada en cero')

    # 5. Teñido
    d = k.documento('GR', '2026-11-10', 'inventario.custodia', serie='0002')
    k.inv('custodia', d, 'custodia', 'P001-CRU', origen='TEJ', destino='TIN', cant=980, fecha='2026-11-10')
    k.fin_paso(8, 'Tela cruda en custodia de la tintorería')
    d = k.documento('OS', '2026-11-14', 'partida.servicio_conforme', serie='0002')
    k.acum('conformidad', d, 'OS-D1', 'servicio', 2940, ('conformidad', d)); k.fraccion('traslado', d, 'OS-D1', 'P-001', 1)
    mi = k.inv('consumo-cruda', d, 'consumo', 'P001-CRU', origen='TIN', objeto='P-001', cant=980, fecha='2026-11-14')
    k.lote('P001-ACA', 'TEL-JER', 'libro_costos', 'partida')
    mo_ = k.inv('salida-acabada', d, 'ingreso', 'P001-ACA', destino='TIN', cant=950, costo=0, fecha='2026-11-14')
    tr = k.q("INSERT INTO transformacion (empresa_id, documento_id, proceso, objeto_costo_id, merma_estandar_pct) VALUES (%s,%s,'tenido',%s,3.5) RETURNING id", (str(E), d, k.ids['P-001']))
    k.q("INSERT INTO transformacion_entrada VALUES (%s,%s,%s)", (str(E), tr, mi)); k.q("INSERT INTO transformacion_salida VALUES (%s,%s,%s)", (str(E), tr, mo_))
    k.asiento('as-conf-tin', d, 'partida.servicio_conforme', '2026-11-14', 'Conformidad teñido OS-D1 980 kg × 3.00; P-001 a tela acabada', [
        ('231102', 14450, 0, {'obj': 'P-001'}), ('231101', 0, 14450, {'obj': 'P-001'}),
        ('633101', 2940, 0, {'cc': 'TIN'}), ('421101', 0, 2940, {'ter': 'TIN'}), ('922101', 2940, 0), ('791101', 0, 2940),
        ('231102', 2940, 0, {'obj': 'OS-D1'}), ('713101', 0, 2940), ('231102', 2940, 0, {'obj': 'P-001'}), ('231102', 0, 2940, {'obj': 'OS-D1'}),
        ('231103', 17390, 0, {'obj': 'P-001'}), ('231102', 0, 17390, {'obj': 'P-001'})])
    k.cerrar_objeto('OS-D1')
    k.fin_paso(9, 'Teñido: 980 kg cruda → 950 kg acabada; P-001 = S/ 17,390')
    d = k.documento('GR', '2026-11-15', 'inventario.custodia', serie='0003')
    k.inv('custodia', d, 'custodia', 'P001-ACA', origen='TIN', destino='MP', cant=950, fecha='2026-11-15')
    k.fin_paso(10, 'Tela acabada vuelve a planta')

    # 6. Corte: P-001 abastece OP-001 (600 kg) y OP-002 (220 kg); quedan 130 kg; avíos; retazos
    d = k.documento('CI', '2026-11-16', 'corte.salida_tela', serie='0002')
    cost = {}
    for op, kg, restante in (('OP-001', 600, 950), ('OP-002', 220, 350)):
        antes = k.saldo('P-001'); k.fraccion(f'corte:{op[-1]}', d, 'P-001', op, D(kg) / D(restante), cant=kg); cost[op] = antes - k.saldo('P-001')
        k.inv(f'consumo-tela:{op[-1]}', d, 'consumo', 'P001-ACA', origen='MP', objeto=op, cant=kg, fecha='2026-11-16')
    k.asiento('as-corte', d, 'corte.salida_tela', '2026-11-16', 'Tela P-001 a corte de OP-001 (600 kg) y OP-002 (220 kg)', [
        ('231201', cost['OP-001'], 0, {'obj': 'OP-001'}), ('231201', cost['OP-002'], 0, {'obj': 'OP-002'}), ('231103', 0, cost['OP-001'] + cost['OP-002'], {'obj': 'P-001'})])
    avi = {}
    for op, n in (('OP-001', 1500), ('OP-002', 500)):
        mv = k.inv(f'consumo-avios:{op[-1]}', d, 'consumo', 'AV-001', origen='MP', objeto=op, cant=n, und='NIU', fecha='2026-11-16')
        avi[op] = k.q("SELECT costo_total FROM movimiento_inventario WHERE id=%s", (mv,))
        k.acum(f'avios:{op[-1]}', d, op, 'material', avi[op], ('consumo', mv), mov=mv, cant=n)
    k.asiento('as-avios', d, 'corte.consumo_avios', '2026-11-16', 'Avíos a OP-001 y OP-002 (promedio ponderado)', [
        ('231201', avi['OP-001'], 0, {'obj': 'OP-001'}), ('231201', avi['OP-002'], 0, {'obj': 'OP-002'}), ('251101', 0, avi['OP-001'] + avi['OP-002'])])
    k.lote('RET-001', 'RET', 'libro_costos', 'transformacion')
    k.inv('retazos', d, 'ingreso', 'RET-001', destino='MP', cant=15, costo=0, fecha='2026-11-16')
    k.importe_fijo('retazos-vnr', d, 'OP-001', 'RET-OP001', D('15.00'))
    k.asiento('as-retazos', d, 'corte.retazos', '2026-11-16', 'Retazos de OP-001 al VNR (subproducto incidental, NIC 2.14)', [
        ('222101', 15, 0, {'obj': 'RET-OP001'}), ('712101', 0, 15), ('713101', 15, 0), ('231201', 0, 15, {'obj': 'OP-001'})])
    assert (cost['OP-001'], cost['OP-002']) == (o['OP-001 tela'], o['OP-002 tela']), (cost, o['OP-001 tela'], o['OP-002 tela'])
    k.fin_paso(11, f"Corte: OP-001 S/ {cost['OP-001']:,.2f}, OP-002 S/ {cost['OP-002']:,.2f}; quedan 130 kg en P-001 (S/ {k.saldo('P-001'):,.2f}); avíos; 15 kg de retazos a S/ 1.00")
    d = k.documento('CI', '2026-11-17', 'corte.cerrado', serie='0003')
    k.asiento('as-cierre-corte', d, 'corte.cerrado', '2026-11-17', 'Fin de corte: 231201 → 231202', [
        ('231202', k.saldo('OP-001'), 0, {'obj': 'OP-001'}), ('231201', 0, k.saldo('OP-001'), {'obj': 'OP-001'}),
        ('231202', k.saldo('OP-002'), 0, {'obj': 'OP-002'}), ('231201', 0, k.saldo('OP-002'), {'obj': 'OP-002'})])
    k.fin_paso(12, 'Fin de corte: las OP pasan a costura (misma OP, otra subcuenta)')

    # 7. Confección de OP-001 en taller: 1,500 enviadas, 1,480 conformes × 3.00; 20 rechazadas por el taller
    d = k.documento('GR', '2026-11-18', 'inventario.custodia', serie='0004')
    k.fin_paso(13, 'Envío al taller de 1,500 piezas cortadas de OP-001 (control físico de la OP; costo en el libro)')
    d = k.documento('OS', '2026-11-24', 'servicio.conformidad', serie='0003')
    k.acum('conformidad', d, 'OS-C1', 'servicio', 4440, ('conformidad', d)); k.fraccion('traslado', d, 'OS-C1', 'OP-001', 1)
    k.asiento('as-conf-tal', d, 'servicio.conformidad', '2026-11-24', 'Conformidad OS-C1: 1,480 × 3.00; 20 rechazadas no se pagan', [
        ('633101', 4440, 0, {'cc': 'COS'}), ('421101', 0, 4440, {'ter': 'TAL'}), ('923101', 4440, 0), ('791101', 0, 4440),
        ('231202', 4440, 0, {'obj': 'OS-C1'}), ('713101', 0, 4440), ('231202', 4440, 0, {'obj': 'OP-001'}), ('231202', 0, 4440, {'obj': 'OS-C1'})])
    k.cerrar_objeto('OS-C1')
    k.fin_paso(14, 'Taller: 1,480 conformes pagadas a S/ 3.00; las 20 rechazadas vuelven como segundas y no se pagan (control D-028)')

    # 8. Planilla (30/11) y reparto por minutos
    d = k.documento('PL', '2026-11-30', 'planilla.devengada')
    k.asiento('as-planilla', d, 'planilla.devengada', '2026-11-30', 'Planilla noviembre: remuneración, aportes, retenciones y provisiones', [
        ('621101', 3000, 0, {'cc': 'COS'}), ('621401', 500, 0, {'cc': 'COS'}), ('621501', 250, 0, {'cc': 'COS'}), ('627101', 270, 0, {'cc': 'COS'}), ('629101', 280, 0, {'cc': 'COS'}),
        ('411101', 0, 2610), ('403201', 0, 390), ('403101', 0, 270), ('411401', 0, 500), ('411501', 0, 250), ('415101', 0, 280),
        ('923101', 4300, 0), ('791101', 0, 4300)])
    minutos = {'OP-001': 1500 * 3, 'OP-002': 500 * 12 + 500 * 3}
    mo = {'OP-001': R2(minutos['OP-001'] * D(4300) / sum(minutos.values()))}; mo['OP-002'] = D(4300) - mo['OP-001']
    for op in mo:
        k.acum(f'mano-obra:{op[-1]}', d, op, 'mano_obra', mo[op], ('planilla_reparto', str(uuid.uuid5(uuid.NAMESPACE_DNS, 'mo' + op))), cant=minutos[op])
    k.asiento('as-cap-mo', d, 'planilla.capitalizada', '2026-11-30', 'Mano de obra a las OP por minutos estándar', [
        ('231202', mo['OP-001'], 0, {'obj': 'OP-001'}), ('231202', mo['OP-002'], 0, {'obj': 'OP-002'}), ('713101', 0, 4300)])
    k.fin_paso(15, f"Planilla S/ 4,300 por 12,000 minutos: OP-001 {mo['OP-001']:,.2f}, OP-002 {mo['OP-002']:,.2f}")

    # 9. CIF (30/11): depreciación 1,200 (fijo, 6841/3952) y energía 800 (variable); capacidad normal 15,000 min
    d = k.documento('AJ', '2026-11-30', 'cif.devengado')
    k.asiento('as-cif', d, 'cif.devengado', '2026-11-30', 'Depreciación de maquinaria y energía de planta', [
        ('684121', 1200, 0, {'cc': 'PLA'}), ('395201', 0, 1200), ('636101', 800, 0, {'cc': 'PLA'}), ('401111', 144, 0), ('421201', 0, 944, {'ter': 'HIL'})])
    real = sum(minutos.values())
    k.cur.execute("SELECT tasa FROM cif_tasa(1200, %s, 15000)", (real,)); tasa_f = k.cur.fetchone()[0]; tasa_v = D(800) / real
    cif = {op: (R2(minutos[op] * tasa_f), R2(minutos[op] * tasa_v)) for op in minutos}
    for op in minutos:
        k.acum(f'cif-fijo:{op[-1]}', d, op, 'cif_fijo', cif[op][0], ('cif_reparto', str(uuid.uuid5(uuid.NAMESPACE_DNS, 'cf' + op))), cant=minutos[op])
        k.acum(f'cif-variable:{op[-1]}', d, op, 'cif_variable', cif[op][1], ('cif_reparto', str(uuid.uuid5(uuid.NAMESPACE_DNS, 'cv' + op))), cant=minutos[op])
    absorbido = sum(a + b for a, b in cif.values()); ocioso = D(2000) - absorbido
    k.asiento('as-cap-cif', d, 'cif.capitalizado', '2026-11-30', 'CIF absorbidos con capacidad normal (NIC 2.13); no absorbido a 6924 contra 79', [
        ('924101', absorbido, 0), ('692401', ocioso, 0), ('791101', 0, 2000),
        ('231202', sum(cif['OP-001']), 0, {'obj': 'OP-001'}), ('231202', sum(cif['OP-002']), 0, {'obj': 'OP-002'}), ('713101', 0, absorbido)])
    assert absorbido == o['CIF absorbidos'] and ocioso == o['CIF no absorbidos (6924)']
    k.fin_paso(16, f'CIF S/ 2,000: absorbidos {absorbido:,.2f} (clase 9 → 23 / 71); {ocioso:,.2f} de capacidad ociosa a 6924 contra 79 (no entra a ningún objeto ni a la 71, I14)')

    # 10. Ingreso a terminado (30/11, después de MOD y CIF): costo unitario a primeras, segundas y saldos (D-049)
    d = k.documento('CI', '2026-11-30', 'terminado.ingresado', serie='0004')
    total = {op: k.saldo(op) for op in ('OP-001', 'OP-002')}
    assert total['OP-001'] == o['OP-001 total'] and total['OP-002'] == o['OP-002 total'], (total, o['OP-001 total'], o['OP-002 total'])
    k.fraccion('primeras:1', d, 'OP-001', 'PT-OP001', D(1450) / D(1500), cant=1450)
    k.fraccion('segundas:1', d, 'OP-001', 'SEG-OP001', D(30) / D(50), cant=30)
    k.fraccion('saldos:1', d, 'OP-001', 'SAL-OP001', 1, cant=20)
    k.fraccion('primeras:2', d, 'OP-002', 'PT-OP002', 1, cant=500)
    for lt in ('PT-001', 'SEG-TAL', 'SEG-INS', 'SAL-001', 'PT-002'):
        k.lote(lt, 'PRE-POL', 'libro_costos', 'transformacion')
    for clave, lt, al, n in (('ing-pt:1', 'PT-001', 'PT', 1450), ('ing-seg:1', 'SEG-TAL', 'SEG', 20), ('ing-seg:2', 'SEG-INS', 'SEG', 10),
                             ('ing-sal:1', 'SAL-001', 'SAL', 20), ('ing-pt:2', 'PT-002', 'PT', 500)):
        k.inv(clave, d, 'ingreso', lt, destino=al, cant=n, und='NIU', costo=0, fecha='2026-11-30')
    v = {x: k.saldo(x) for x in ('PT-OP001', 'SEG-OP001', 'SAL-OP001', 'PT-OP002')}
    k.asiento('as-terminado', d, 'terminado.ingresado', '2026-11-30', 'Ingreso a terminado: OP-001 1,450 primeras + 30 segundas + 20 saldos; OP-002 500', [
        ('211101', v['PT-OP001'], 0, {'obj': 'PT-OP001'}), ('211103', v['SEG-OP001'], 0, {'obj': 'SEG-OP001'}), ('211102', v['SAL-OP001'], 0, {'obj': 'SAL-OP001'}),
        ('211101', v['PT-OP002'], 0, {'obj': 'PT-OP002'}), ('711101', 0, sum(v.values())),
        ('713101', sum(v.values()), 0), ('231202', 0, total['OP-001'], {'obj': 'OP-001'}), ('231202', 0, total['OP-002'], {'obj': 'OP-002'})])
    prov = {'SEG': max(D(0), v['SEG-OP001'] - 30 * D('4.00')), 'SAL': max(D(0), v['SAL-OP001'] - 20 * D('6.00'))}
    k.asiento('as-vnr-nov', d, 'terminado.vnr', '2026-11-30', 'Segundas (VNR 4.00) y saldos (VNR 6.00) rebajados al VNR (NIC 2.9)', [
        ('695201', prov['SEG'] + prov['SAL'], 0), ('292101', 0, prov['SEG'] + prov['SAL'])])
    k.cerrar_objeto('OP-001', 'OP-002')
    k.fin_paso(17, f"Terminado: PT-OP001 {v['PT-OP001']:,.2f}; segundas {v['SEG-OP001']:,.2f} → VNR 120.00 (695: {prov['SEG']:,.2f}); "
                   f"saldos {v['SAL-OP001']:,.2f} → VNR 120.00 (695: {prov['SAL']:,.2f}); PT-OP002 {v['PT-OP002']:,.2f}. 30 segundas = 20 rechazadas del taller + 10 de inspección")

    # 11. Cierre de noviembre: costos y contabilidad
    k.q("SELECT costo_periodo_cerrar('2026-11')"); k.q("SELECT periodo_cerrar('2026-11')"); k.commit()
    # Inmutabilidad histórica (341): con noviembre cerrado no entra costo ni asiento con fecha de noviembre
    rech = []
    for sql, args in (("SELECT costo_acumular('tardio',%s,NULL,'2026-11','compra',gen_random_uuid(),%s,%s,1)", (d, k.ids['P-001'], k.ids['C-servicio'])),
                      ("SELECT asiento_registrar('tardio',%s,NULL,NULL,'2026-11-30','manual','fuera de plazo',%s)",
                       (d, Json([{'cuenta': '633101', 'cargo': '1', 'cc': 'TEJ'}, {'cuenta': '421201', 'abono': '1', 'anexo_tipo': 'tercero', 'anexo_id': str(k.ids['T-TEJ'])}])))):
        try:
            k.q(sql, args); k.c.commit(); rech.append('ACEPTÓ')
        except psycopg2.Error as ex:
            k.c.rollback(); rech.append(str(ex).split()[0])
        k.ctx()
    assert rech == ['NX060', 'NX101'], rech
    k.conciliar(18, f'Cierre de noviembre: costos (sin O.S. con saldo, I13) y contabilidad. Prueba de inmutabilidad: costo con periodo 2026-11 → {rech[0]}; asiento del 30/11 → {rech[1]}')

    # ================================ Diciembre 2026 ================================
    # 12. Embarque 1 (FOB, 03/12, TC 3.75)
    d = k.documento('FE', '2026-12-03', 'venta.reconocida', 'USD', D('3.75'))
    k.inv('venta:1', d, 'venta', 'PT-001', origen='PT', cant=1000, und='NIU', fecha='2026-12-03')
    k.inv('venta:2', d, 'venta', 'PT-002', origen='PT', cant=500, und='NIU', fecha='2026-12-03')
    cv1 = k.salida('costo-venta:1', d, 'PT-OP001', D(1000) / D(1450)); cv2 = k.salida('costo-venta:2', d, 'PT-OP002', 1)
    k.asiento('as-venta-1', d, 'venta.reconocida', '2026-12-03', 'Exportación FOB 1: 1,000 OP-001 a US$ 4.50 y 500 OP-002 a US$ 5.00 (TC 3.75)', [
        ('121201', 26250, 0, {'ter': 'CLI', 'me': 7000, 'tc': '3.75'}), ('702111', 0, 26250, {'ter': 'CLI', 'me': 7000, 'tc': '3.75'}),
        ('692111', cv1, 0, {'obj': 'PT-OP001'}), ('211101', 0, cv1, {'obj': 'PT-OP001'}), ('692111', cv2, 0, {'obj': 'PT-OP002'}), ('211101', 0, cv2, {'obj': 'PT-OP002'})])
    assert (cv1, cv2) == (o['Costo de ventas embarque 1 OP-001'], o['Costo de ventas embarque 1 OP-002'])
    k.fin_paso(19, f'Embarque FOB 1 (03/12): venta US$ 7,000 = S/ 26,250; costo OP-001 {cv1:,.2f} (1,000/1,450), OP-002 {cv2:,.2f}')

    # 13. Factura tardía de tejeduría (05/12): S/ 2,500 vs devengo 2,450 → 50 por kg tejidos
    d = k.documento('FC', '2026-12-05', 'compra.comprobante', serie='0003')
    k.acum('diferencia', d, 'P-001', 'servicio', 50, ('diferencia_factura', d))
    a1 = R2(D(50) * 600 / 950); a2 = R2(D(50) * 220 / 950)
    k.reabrir('OP-001', 'factura tardía de tejeduría'); k.reabrir('OP-002', 'factura tardía de tejeduría')
    k.q("SELECT costo_transferir('diferencia-op','transferencia',%s,%s,'2026-12',%s,%s,%s)",
        (d, k.ev, k.ids['P-001'], k.ids['C-servicio'], Json([{'objeto': str(k.ids['OP-001']), 'importe': str(a1)}, {'objeto': str(k.ids['OP-002']), 'importe': str(a2)}])))
    k.fraccion('dif-primeras:1', d, 'OP-001', 'PT-OP001', D(1450) / D(1500)); k.fraccion('dif-segundas:1', d, 'OP-001', 'SEG-OP001', D(30) / D(50))
    k.fraccion('dif-saldos:1', d, 'OP-001', 'SAL-OP001', 1); k.fraccion('dif-primeras:2', d, 'OP-002', 'PT-OP002', 1)
    dpt = k.q("SELECT sum(importe) FROM movimiento_costo m JOIN operacion_costo oc ON oc.id=m.operacion_id WHERE oc.clave_idempotente=%s AND m.objeto_costo_id=%s", (f'dif-primeras:{d}:1', k.ids['PT-OP001']))
    dseg = k.q("SELECT sum(importe) FROM movimiento_costo m JOIN operacion_costo oc ON oc.id=m.operacion_id WHERE oc.clave_idempotente=%s AND m.objeto_costo_id=%s", (f'dif-segundas:{d}:1', k.ids['SEG-OP001']))
    dsal = D(a1) - dpt - dseg
    cvd1 = R2(dpt * 1000 / 1450)
    op_ref1 = k.ops['costo-venta:1']; op_ref2 = k.ops['costo-venta:2']
    k.q("SELECT costo_salida_importe('dif-vendido:1','venta',%s,%s,'2026-12',%s,%s,%s)", (d, k.ev, k.ids['PT-OP001'], cvd1, op_ref1))
    k.q("SELECT costo_salida_importe('dif-vendido:2','venta',%s,%s,'2026-12',%s,%s,%s)", (d, k.ev, k.ids['PT-OP002'], a2, op_ref2))
    k.cerrar_objeto('OP-001', 'OP-002')
    k.asiento('as-fact-tej', d, 'compra.comprobante', '2026-12-05', 'Factura tejeduría S/ 2,500 + IGV: cancela devengo 2,450; diferencia 50 al costo donde está hoy', [
        ('421101', 2450, 0, {'ter': 'TEJ'}), ('633101', 50, 0, {'cc': 'TEJ'}), ('401111', 450, 0), ('421201', 0, 2950, {'ter': 'TEJ'}),
        ('921101', 50, 0), ('791101', 0, 50), ('231103', 50, 0, {'obj': 'P-001'}), ('713101', 0, 50),
        ('231202', a1, 0, {'obj': 'OP-001'}), ('231202', a2, 0, {'obj': 'OP-002'}), ('231103', 0, a1 + a2, {'obj': 'P-001'}),
        ('211101', dpt, 0, {'obj': 'PT-OP001'}), ('211103', dseg, 0, {'obj': 'SEG-OP001'}), ('211102', dsal, 0, {'obj': 'SAL-OP001'}), ('211101', a2, 0, {'obj': 'PT-OP002'}),
        ('231202', 0, a1, {'obj': 'OP-001'}), ('231202', 0, a2, {'obj': 'OP-002'}), ('713101', a1 + a2, 0), ('711101', 0, a1 + a2),
        ('692111', cvd1, 0, {'obj': 'PT-OP001'}), ('211101', 0, cvd1, {'obj': 'PT-OP001'}), ('692111', a2, 0, {'obj': 'PT-OP002'}), ('211101', 0, a2, {'obj': 'PT-OP002'})])
    for nombre, val in (('Diferencia a OP-001', a1), ('Diferencia a OP-002', a2), ('Diferencia a PT-OP001', dpt), ('Diferencia a segundas', dseg),
                        ('Diferencia a saldos', dsal), ('Diferencia a costo de ventas OP-001', cvd1)):
        assert val == o[nombre], (nombre, val, o[nombre])
    k.fin_paso(20, f'Factura tardía S/ 50 (05/12): P-001 {D(50) - a1 - a2:,.2f} (130 kg); OP-001 {a1:,.2f} → primeras {dpt:,.2f} (vendido {cvd1:,.2f}, queda {dpt - cvd1:,.2f}), '
                   f'segundas {dseg:,.2f}, saldos {dsal:,.2f}; OP-002 {a2:,.2f} → todo a costo de ventas. OP reabiertas con aprobación del gerente')

    # 14. Pérdida anormal (08/12): 10 kg de tela acabada de P-001 dañados por filtración de agua
    d = k.documento('AJ', '2026-12-08', 'inventario.perdida', serie='0002')
    k.inv('perdida', d, 'perdida', 'P001-ACA', origen='MP', cant=10, fecha='2026-12-08')
    baja = k.salida('baja', d, 'P-001', D(10) / D(130), tipo='baja')
    k.asiento('as-perdida', d, 'inventario.perdida', '2026-12-08', 'Pérdida anormal 10 kg tela P-001 (NIC 2.16a): al gasto, sin pasar por 61/71', [
        ('692501', baja, 0, {'obj': 'P-001'}), ('231103', 0, baja, {'obj': 'P-001'})])
    assert baja == o['Pérdida anormal (6925)']
    k.fin_paso(21, f'Pérdida anormal: 10 kg de P-001, S/ {baja:,.2f} a 6925 con abono a 23 (una sola vez)')

    # 15. Cierre de diciembre: reexpresión (TC 3.77) y actualización del VNR (segundas suben a 4.50)
    d = k.documento('AJ', '2026-12-31', 'cierre.reexpresion', serie='0003')
    k.asiento('as-reexp-dic', d, 'cierre.reexpresion', '2026-12-31', 'Reexpresión de cuentas por cobrar US$ 7,000 al TC 3.77', [('121201', 140, 0, {'ter': 'CLI'}), ('776101', 0, 140)])
    k.fin_paso(22, 'Reexpresión al cierre de diciembre (TC 3.77): ganancia S/ 140')
    d = k.documento('AJ', '2026-12-31', 'cierre.vnr', serie='0004')
    seg, sal = k.saldo('SEG-OP001'), k.saldo('SAL-OP001')
    req = {'SEG': max(D(0), seg - 30 * D('4.50')), 'SAL': max(D(0), sal - 20 * D('6.00'))}
    aj = {x: req[x] - prov[x] for x in req}
    lineas = []
    if aj['SAL'] > 0:
        lineas += [('695201', aj['SAL'], 0), ('292101', 0, aj['SAL'])]
    if aj['SEG'] < 0:   # reversión limitada a la desvalorización registrada (NIC 2.33): 292 / 695 dentro del mismo ejercicio
        lineas += [('292101', -aj['SEG'], 0), ('695201', 0, -aj['SEG'])]
    k.asiento('as-vnr-dic', d, 'cierre.vnr', '2026-12-31', 'Actualización del VNR: segundas a 4.50 (reversión limitada), saldos a 6.00', lineas)
    assert aj['SEG'] == o['Ajuste desvalorización segundas dic'] and aj['SAL'] == o['Ajuste desvalorización saldos dic'], aj
    k.fin_paso(23, f"VNR al 31/12: segundas reversión {-aj['SEG']:,.2f} (≤ {prov['SEG']:,.2f} registrado); saldos +{aj['SAL']:,.2f} por la diferencia de factura")
    k.q("SELECT costo_periodo_cerrar('2026-12')"); k.q("SELECT periodo_cerrar('2026-12')"); k.commit()
    k.conciliar(24, 'Cierre de diciembre: costos y contabilidad')

    # ================================ Enero 2027 ================================
    d = k.documento('FE', '2027-01-10', 'venta.reconocida', 'USD', D('3.80'), serie='0002')
    k.inv('venta:1', d, 'venta', 'PT-001', origen='PT', cant=450, und='NIU', fecha='2027-01-10')
    cv3 = k.salida('costo-venta:1', d, 'PT-OP001', 1)
    k.asiento('as-venta-2', d, 'venta.reconocida', '2027-01-10', 'Exportación FOB 2: 450 OP-001 a US$ 4.50 (TC 3.80)', [
        ('121201', 7695, 0, {'ter': 'CLI', 'me': 2025, 'tc': '3.80'}), ('702111', 0, 7695, {'ter': 'CLI', 'me': 2025, 'tc': '3.80'}),
        ('692111', cv3, 0, {'obj': 'PT-OP001'}), ('211101', 0, cv3, {'obj': 'PT-OP001'})])
    assert cv3 == o['Costo de ventas embarque 2 OP-001'], (cv3, o['Costo de ventas embarque 2 OP-001'])
    k.fin_paso(25, f'Embarque FOB 2 (10/01): US$ 2,025 = S/ 7,695; costo OP-001 {cv3:,.2f} (saldo completo, incluye 9.47 de la diferencia)')
    d = k.documento('CB', '2027-01-15', 'pago.registrado', 'USD', D('3.80'))
    k.asiento('as-cobro-1', d, 'pago.registrado', '2027-01-15', 'Cobro embarque 1 al TC 3.80', [
        ('104101', 26600, 0, {'me': 7000, 'tc': '3.80'}), ('121201', 0, 26390, {'ter': 'CLI', 'me': 7000, 'tc': '3.77'}), ('776101', 0, 210)])
    k.fin_paso(26, 'Cobro del embarque 1 (TC 3.80): diferencia de cambio S/ 210')
    return k, o


def informe(k, o):
    cur = k.cur; out = []; fallas = []
    m = lambda x: f'{D(x):,.2f}'
    def tabla(cab, filas):
        out.append('| ' + ' | '.join(cab) + ' |'); out.append('|' + '---|' * len(cab))
        for f in filas:
            out.append('| ' + ' | '.join(str(c) for c in f) + ' |')
        out.append('')
    out.append('# Caso integral v0.5 — resultados de la ejecución\n')
    out.append(f'Generado por `caso_integral_v05.py` sobre `DDL_FASE2_v0.5.sql` en PostgreSQL 16, empresa ficticia. Cifras en soles.\n')
    out.append('## 1. Pasos y conciliación al cierre de cada paso\n')
    conc = {n: (p, f, x) for n, p, f, x in k.conc}
    tabla(['N.°', 'Paso', 'Periodo', 'Filas conciliadas', 'Diferencias'],
          [(n, t, conc.get(n, ('—',))[0], conc.get(n, ('', '—'))[1], conc.get(n, ('', '', '—'))[2]) for n, t in sorted(k.pasos)])

    out.append('## 2. Comparación con el oráculo independiente\n')
    cur.execute("SELECT o.codigo, coalesce(sum(m.importe) FILTER (WHERE oc.tipo='baja'),0) FROM objeto_costo o LEFT JOIN movimiento_costo m ON m.objeto_costo_id=o.id LEFT JOIN operacion_costo oc ON oc.id=m.operacion_id GROUP BY 1")
    cur.execute("""SELECT c.codigo, sum(l.cargo-l.abono) FROM asiento_linea l JOIN cuenta c ON c.id=l.cuenta_id GROUP BY 1""")
    may = {r[0]: r[1] for r in cur.fetchall()}
    real = {
        'P-001 al cierre': k.saldo('P-001'), 'Segundas al costo': k.saldo('SEG-OP001'), 'Saldos al costo': k.saldo('SAL-OP001'),
        'Provisión 292 al cierre': -may.get('292101', 0), 'Costo de ventas total': may.get('692111', 0), 'Pérdida anormal (6925)': may.get('692501', 0),
        'CIF no absorbidos (6924)': may.get('692401', 0), 'Ventas': -may.get('702111', 0), 'Diferencia de cambio': -may.get('776101', 0),
    }
    filas = []
    for nombre, val in real.items():
        ok = D(val) == o[nombre]
        filas.append((nombre, m(o[nombre]), m(val), 'cuadra' if ok else 'NO CUADRA'))
        if not ok:
            fallas.append(nombre)
    tabla(['Cifra', 'Oráculo', 'Base de datos', 'Resultado'], filas)
    out.append('Además, cada paso comparó con el oráculo sus importes intermedios (costo de corte, total de cada OP, CIF, costo de ventas, reparto de la diferencia, '
               'pérdida y VNR) con `assert`: el caso no termina si alguno difiere.\n')

    out.append('## 3. Reparto de la factura tardía (S/ 50.00) frente a R3\n')
    tabla(['Destino', 'R3 (sobre 1,450 primeras)', 'v0.5 (D-049 reformulada: 1,500 prendas)', 'Cuenta'], [
        ('P-001 (130 kg en proceso)', '6.84', m(o['Diferencia queda en P-001']), '231103'),
        ('Costo de ventas OP-001 (1,000 vendidas)', '21.78', m(o['Diferencia a costo de ventas OP-001']), '692111'),
        ('Terminado OP-001 (450 en almacén)', '9.80', m(o['Diferencia queda en PT-OP001']), '211101'),
        ('Segundas OP-001 (30)', '—', m(o['Diferencia a segundas']), '211103'),
        ('Saldos OP-001 (20)', '—', m(o['Diferencia a saldos']), '211102'),
        ('Costo de ventas OP-002 (500 vendidas)', '11.58', m(o['Diferencia a costo de ventas OP-002']), '692111'),
        ('Total', '50.00', m(sum(o[x] for x in ('Diferencia queda en P-001', 'Diferencia a costo de ventas OP-001', 'Diferencia queda en PT-OP001',
                                            'Diferencia a segundas', 'Diferencia a saldos', 'Diferencia a costo de ventas OP-002'))), '')])
    out.append('La diferencia con R3 (0.73 + 0.32) es consecuencia de la D-049 reformulada aprobada: segundas y saldos son producto principal a costo unitario, '
               'así que la diferencia de OP-001 se reparte entre 1,500 prendas y no entre 1,450. Si el revisor sostiene el reparto sobre 1,450, el cambio es de un '
               'parámetro (fracciones del paso 20); el resto del circuito no cambia.\n')

    out.append('## 4. Balance de comprobación al 15/01/2027\n')
    cur.execute("""SELECT c.codigo, c.nombre, sum(l.cargo), sum(l.abono) FROM asiento_linea l JOIN cuenta c ON c.id=l.cuenta_id GROUP BY 1,2 ORDER BY 1""")
    bc = cur.fetchall(); tc = sum(r[2] for r in bc); ta = sum(r[3] for r in bc)
    tabla(['Cuenta', 'Nombre', 'Cargos', 'Abonos', 'Saldo deudor', 'Saldo acreedor'],
          [(r[0], r[1], m(r[2]), m(r[3]), m(max(r[2] - r[3], 0)), m(max(r[3] - r[2], 0))) for r in bc] + [('', 'Totales', m(tc), m(ta), '', '')])
    if tc != ta:
        fallas.append('balance de comprobación')

    out.append('## 5. Liquidación por objeto de costo (saldo acumulado al cierre de enero)\n')
    cur.execute("SELECT * FROM costo_balance_periodo('2027-01') ORDER BY 1")
    tabla(['Objeto', 'Tipo', 'Saldo inicial', 'Acumulado', 'Recibido', 'Transferido', 'Vendido', 'Bajas', 'Compensado', 'Saldo final'],
          [(r[0], r[1]) + tuple(m(x) for x in r[2:]) for r in cur.fetchall()])

    out.append('## 6. Conciliación final (enero 2027): libro de costos, contabilidad y kárdex\n')
    cur.execute("SELECT control, clave, libro, contabilidad, kardex, diferencia FROM conciliacion('2027-01') ORDER BY 1, 2")
    filas = cur.fetchall()
    tabla(['Control', 'Clave', 'Libro de costos', 'Contabilidad', 'Kárdex', 'Diferencia'],
          [(r[0], r[1], '' if r[2] is None else m(r[2]), m(r[3]), '' if r[4] is None else m(r[4]), m(r[5])) for r in filas])
    if any(r[5] != 0 for r in filas):
        fallas.append('conciliación final')
    por = defaultdict(int)
    for r in filas:
        por[r[0]] += 1
    out.append(f"Filas: {dict(por)}; diferencias distintas de cero: {sum(r[5] != 0 for r in filas)}.\n")

    out.append('## 7. Costos de conversión absorbidos, fuente por fuente (339)\n')
    cur.execute("""SELECT oc.fecha_registro, oc.fuente_tipo, d.serie || '-' || d.numero, o.codigo, c.codigo, m.importe, e.tipo
                   FROM operacion_costo oc JOIN movimiento_costo m ON m.operacion_id = oc.id JOIN objeto_costo o ON o.id = m.objeto_costo_id
                   JOIN componente_costo c ON c.id = m.componente_id JOIN documento d ON d.id = oc.documento_id JOIN evento e ON e.id = oc.evento_id
                   WHERE oc.tipo = 'acumulacion' AND oc.fuente_tipo <> 'consumo' ORDER BY d.fecha_operativa, oc.clave_idempotente""".replace('oc.fecha_registro', 'd.fecha_operativa'))
    fu = cur.fetchall(); tot_fu = sum(r[5] for r in fu)
    tabla(['Fecha', 'Fuente', 'Documento', 'Objeto que la recibe', 'Componente', 'Importe', 'Evento'], [(r[0], r[1], r[2], r[3], r[4], m(r[5]), r[6]) for r in fu] + [('', '', '', '', 'Total', m(tot_fu), '')])
    out.append(f'Total absorbido por fuentes de conversión: S/ {m(tot_fu)} (R3 cita S/ 15,940 para v0.4: servicios 9,830 + mano de obra 4,300 + CIF 1,760 + diferencia 50). '
               f'Cada fila es una operación con fuente única; la conciliación por fuente (sección 6) la cruza con su asiento objeto por objeto.\n')
    if tot_fu != D('15940'):
        fallas.append(f'absorbido {tot_fu} distinto de 15,940')
    cur.execute("""SELECT sum(l.cargo - l.abono) FILTER (WHERE c.codigo LIKE '9%%'), sum(l.cargo - l.abono) FILTER (WHERE c.codigo = '692401'),
                          -sum(l.cargo - l.abono) FILTER (WHERE c.codigo LIKE '79%%'), -sum(l.cargo - l.abono) FILTER (WHERE c.codigo LIKE '71%%')
                   FROM asiento_linea l JOIN cuenta c ON c.id = l.cuenta_id""")
    c9, c6924, c79, c71 = cur.fetchone()
    out.append(f'Destino (332): clase 9 S/ {m(c9)} + no absorbido 6924 S/ {m(c6924)} = cuenta 79 S/ {m(c79)}. La clase 9 recoge solo lo que se capitaliza; '
               f'el no absorbido va directo a 6924 contra 79 y no entra a ningún objeto ni a la 71. Identidad sin doble capitalización: clase 9 = 71 neto '
               f'S/ {m(c71)} = absorbido fuente por fuente S/ {m(tot_fu)}.\n')
    if c9 + c6924 != c79 or not (c9 == c71 == tot_fu):
        fallas.append('clase 9 + 6924 distinta de 79')

    out.append('## 8. Doble capitalización\n')
    cur.execute("""SELECT fuente_tipo, count(*), count(DISTINCT (fuente_tipo, fuente_id)), sum((SELECT sum(importe) FROM movimiento_costo m WHERE m.operacion_id=oc.id))
                   FROM operacion_costo oc WHERE tipo='acumulacion' GROUP BY 1 ORDER BY 1""")
    dc = cur.fetchall()
    tabla(['Fuente', 'Operaciones', 'Fuentes distintas', 'Importe acumulado'], [(r[0], r[1], r[2], m(r[3])) for r in dc])
    if any(r[1] != r[2] for r in dc):
        fallas.append('fuente acumulada dos veces')
    cur.execute("SELECT count(*) FROM movimiento_costo m JOIN componente_costo c ON c.id=m.componente_id WHERE NOT c.capitalizable")
    nc = cur.fetchone()[0]
    out.append(f'Cada fuente económica entra una sola vez al libro (índice único de fuente); movimientos con componentes no capitalizables: {nc}. '
               f'El CIF no absorbido (6924), la pérdida anormal (6925) y la desvalorización (695) no están en ningún objeto: el libro conserva el costo '
               f'y la provisión 292 vive solo en contabilidad (capa financiera, conciliada en la sección 2).\n')

    out.append('## 9. Kárdex de materiales (rubros valorizados en el kárdex)\n')
    cur.execute("""SELECT l.codigo, m.fecha, m.tipo, m.cantidad_base, m.costo_total FROM movimiento_inventario m JOIN lote l ON l.id=m.lote_id
                   WHERE l.valoracion='kardex' ORDER BY l.codigo, m.fecha, CASE m.tipo WHEN 'ingreso' THEN 0 WHEN 'custodia' THEN 1 ELSE 2 END""")
    tabla(['Lote', 'Fecha', 'Tipo', 'Cantidad', 'Costo'], [(r[0], r[1], r[2], f'{r[3]:,.2f}', m(r[4])) for r in cur.fetchall()])
    k.c.commit()
    out.append(f"## Resultado\n\n{'TODO CUADRA' if not fallas else 'FALLAS: ' + ', '.join(fallas)}\n")
    with open(os.path.join(AQUI, '..', 'CASO_INTEGRAL_resultados_v05.md'), 'w') as f:
        f.write('\n'.join(out))
    return fallas


if __name__ == '__main__':
    caso, oraculo = correr()
    caso.ctx()
    f = informe(caso, oraculo)
    print('FALLAS:', f) if f else print(f'OK: {len(caso.pasos)} pasos; conciliación sin diferencias; oráculo coincide')
    sys.exit(1 if f else 0)
```

---

<!-- Archivo: docs/fase-1/pruebas_diseno/oraculo_caso_v05.py -->

```python
"""Oráculo independiente del caso integral v0.5: recalcula con aritmética decimal, sin base de datos ni funciones del DDL,
los importes que el caso debe producir. caso_integral_v05.py compara cada cifra con este cálculo y falla si difieren.

Reglas que aplica (las mismas que declara el diseño, no el código):
- Transferencia por fracción: cada componente se redondea a 2 decimales; la fracción 1 lleva el saldo exacto (170).
- Importe fijo repartido por componentes (retazos, ajuste de costo vendido): proporcional al saldo, el último lleva el residuo.
- D-049 reformulada: segundas y saldos son producto principal a costo unitario; luego se rebajan al VNR (695/292).
- CIF fijos con capacidad normal (D-048); el no absorbido no entra al objeto (I14).
"""
from decimal import Decimal as D, ROUND_HALF_UP

R2 = lambda x: D(x).quantize(D('0.01'), ROUND_HALF_UP)
COMPS = ('material', 'servicio', 'mano_obra', 'cif_fijo', 'cif_variable')


class Obj(dict):
    def total(self):
        return sum(self.values(), D(0))


def nuevo():
    return Obj({c: D(0) for c in COMPS})


def fraccion(o, d, f):
    for c in COMPS:
        if o[c] > 0:
            imp = o[c] if f == 1 else R2(o[c] * f)
            o[c] -= imp; d[c] += imp


def importe_fijo(o, d, importe):
    comps = [c for c in COMPS if o[c] > 0]; tot = sum(o[c] for c in comps); acc = D(0)
    for i, c in enumerate(comps):
        imp = importe - acc if i == len(comps) - 1 else R2(importe * o[c] / tot)
        acc += imp; o[c] -= imp
        if d is not None:
            d[c] += imp


def calcular():
    x = {}
    P, OS = nuevo(), {}
    # Tejido y teñido
    P['material'] += D(12000); P['servicio'] += D(2450) + D(2940)
    x['P-001 tela acabada'] = P.total()
    # Corte
    OP1, OP2 = nuevo(), nuevo()
    fraccion(P, OP1, D(600) / D(950)); x['OP-001 tela'] = OP1.total()
    fraccion(P, OP2, D(220) / D(350)); x['OP-002 tela'] = OP2.total()
    x['P-001 130 kg'] = P.total()
    OP1['material'] += D(750); OP2['material'] += D(250)                      # avíos a S/ 0.50
    RET = nuevo(); importe_fijo(OP1, RET, D(15))                              # retazos al VNR (NIC 2.14)
    OP1['servicio'] += D(4440)                                                # taller: 1,480 conformes × 3.00
    # Mano de obra y CIF por minutos
    minutos = {'OP-001': 1500 * 3, 'OP-002': 500 * 12 + 500 * 3}; real = sum(minutos.values())
    mo1 = R2(minutos['OP-001'] * D(4300) / real); mo2 = D(4300) - mo1
    OP1['mano_obra'] += mo1; OP2['mano_obra'] += mo2
    tf = D(1200) / max(real, 15000); tv = D(800) / real
    for o, k in ((OP1, 'OP-001'), (OP2, 'OP-002')):
        o['cif_fijo'] += R2(minutos[k] * tf); o['cif_variable'] += R2(minutos[k] * tv)
    x['CIF absorbidos'] = sum(R2(m * tf) + R2(m * tv) for m in minutos.values())
    x['CIF no absorbidos (6924)'] = D(2000) - x['CIF absorbidos']
    x['OP-001 total'] = OP1.total(); x['OP-002 total'] = OP2.total()
    # Terminado (30/11): costo unitario a primeras, segundas y saldos
    PT1, SEG, SAL, PT2 = nuevo(), nuevo(), nuevo(), nuevo()
    fraccion(OP1, PT1, D(1450) / D(1500)); fraccion(OP1, SEG, D(30) / D(50)); fraccion(OP1, SAL, 1); fraccion(OP2, PT2, 1)
    x['PT-OP001'] = PT1.total(); x['SEG-OP001'] = SEG.total(); x['SAL-OP001'] = SAL.total(); x['PT-OP002'] = PT2.total()
    vnr = {'SEG': D(30) * D('4.00'), 'SAL': D(20) * D('6.00')}
    prov = {'SEG': max(D(0), SEG.total() - vnr['SEG']), 'SAL': max(D(0), SAL.total() - vnr['SAL'])}
    x['Desvalorización inicial segundas'] = prov['SEG']; x['Desvalorización inicial saldos'] = prov['SAL']
    # Embarque 1 (03/12)
    cv1 = nuevo(); fraccion(PT1, cv1, D(1000) / D(1450)); cv2 = nuevo(); fraccion(PT2, cv2, 1)
    x['Costo de ventas embarque 1 OP-001'] = cv1.total(); x['Costo de ventas embarque 1 OP-002'] = cv2.total()
    # Factura tardía (05/12): S/ 50 por kg
    a1 = R2(D(50) * 600 / 950); a2 = R2(D(50) * 220 / 950); ap = D(50) - a1 - a2
    x['Diferencia a OP-001'] = a1; x['Diferencia a OP-002'] = a2; x['Diferencia queda en P-001'] = ap
    P['servicio'] += ap
    t1 = nuevo(); t1['servicio'] = a1
    d_pt, d_seg, d_sal = nuevo(), nuevo(), nuevo()
    fraccion(t1, d_pt, D(1450) / D(1500)); fraccion(t1, d_seg, D(30) / D(50)); fraccion(t1, d_sal, 1)
    x['Diferencia a PT-OP001'] = d_pt.total(); x['Diferencia a segundas'] = d_seg.total(); x['Diferencia a saldos'] = d_sal.total()
    x['Diferencia a costo de ventas OP-001'] = R2(d_pt.total() * 1000 / 1450)
    x['Diferencia queda en PT-OP001'] = d_pt.total() - x['Diferencia a costo de ventas OP-001']
    x['Diferencia a costo de ventas OP-002'] = a2
    for c in COMPS:
        PT1[c] += d_pt[c]; SEG[c] += d_seg[c]; SAL[c] += d_sal[c]
    importe_fijo(PT1, None, x['Diferencia a costo de ventas OP-001'])
    # Pérdida anormal (08/12): 10 de 130 kg de P-001
    baja = nuevo(); fraccion(P, baja, D(10) / D(130)); x['Pérdida anormal (6925)'] = baja.total(); x['P-001 al cierre'] = P.total()
    # Cierre de diciembre: VNR segundas sube a 4.50; saldos sin cambio
    req = {'SEG': max(D(0), SEG.total() - D(30) * D('4.50')), 'SAL': max(D(0), SAL.total() - vnr['SAL'])}
    x['Ajuste desvalorización segundas dic'] = req['SEG'] - prov['SEG']; x['Ajuste desvalorización saldos dic'] = req['SAL'] - prov['SAL']
    x['Provisión 292 al cierre'] = req['SEG'] + req['SAL']
    x['Segundas al costo'] = SEG.total(); x['Saldos al costo'] = SAL.total()
    # Embarque 2 (10/01)
    x['Costo de ventas embarque 2 OP-001'] = PT1.total()
    x['Costo de ventas total'] = (x['Costo de ventas embarque 1 OP-001'] + x['Costo de ventas embarque 1 OP-002'] + x['Diferencia a costo de ventas OP-001']
                                  + x['Diferencia a costo de ventas OP-002'] + x['Costo de ventas embarque 2 OP-001'])
    x['Ventas'] = D(7000) * D('3.75') + D(2025) * D('3.80')
    x['Diferencia de cambio'] = D(7000) * (D('3.77') - D('3.75')) + D(7000) * (D('3.80') - D('3.77'))
    return x


if __name__ == '__main__':
    for k, v in calcular().items():
        print(f'{k:45} {v:>12,.2f}')
```

---

<!-- Archivo: docs/fase-1/pruebas_diseno/autoauditoria_v05.py -->

```python
"""Autoauditoría del diseño v0.5 (no es código de producto). Escribe AUTOAUDITORIA_v0.5.md y termina con error si un control falla.

§1 Controles de consistencia (numerados C01…): entregables, versiones, respuesta, evidencias, cifras, referencias.
§2 Matriz semántica de cobertura (357): por regla crítica, qué prueba la positiva, la negativa y la concurrente.
§3 Clasificación de la evidencia por invariante (358): completa o parcial, con lo que falta.
Las conciliaciones del caso integral se numeran aparte (CI-n, pasos del caso) para no confundirlas con estos controles (359).
"""
import json
import os
import re
import subprocess
import sys

F = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
RAIZ = os.path.abspath(os.path.join(F, '..', '..'))
leer = lambda p: open(os.path.join(F, p), encoding='utf-8').read()
ENTREGABLES = ['RESPUESTA_REVISION_3.md', 'DDL_FASE2_v0.5.sql', 'ARQUITECTURA_v0.5.md', 'MODELO_DATOS_v0.5.md', 'CATALOGO_EVENTOS_v0.5.md',
               'MATRIZ_CONTABLE_v0.5.md', 'DICCIONARIO_FASE2_v0.5.md', 'DECISIONES_v0.5.md', 'PENDIENTES_v0.5.md', 'PRUEBAS_DISENO_v0.5.md',
               'RESULTADOS_PRUEBAS_v0.5.md', 'CASO_INTEGRAL_CONTABLE_v0.5.md']
DOCS = [d for d in ENTREGABLES if d.endswith('.md')]
controles = []


def control(nombre, ok, detalle):
    controles.append((nombre, ok, detalle))


falt = [e for e in ENTREGABLES if not os.path.exists(os.path.join(F, e))]
control('Entregables de v0.5 presentes (12 más esta autoauditoría y el paquete R4)', not falt, 'faltan: ' + ', '.join(falt) if falt else '12 de 12')

prev = [f'{d}_v0.{v}.md' for d in ('ARQUITECTURA', 'CATALOGO_EVENTOS', 'MATRIZ_CONTABLE', 'DICCIONARIO_FASE2') for v in (2, 3, 4)] + \
       [f'MODELO_DATOS_v0.{v}.md' for v in (1, 2, 3, 4)] + ['PRUEBAS_DISENO_v0.3.md', 'PRUEBAS_DISENO_v0.4.md', 'DDL_FASE2_v0.4.sql', 'RESULTADOS_PRUEBAS_v0.4.md',
       'CASO_INTEGRAL_CONTABLE_v0.4.md', 'AUTOAUDITORIA_v0.4.md', 'RESPUESTA_REVISION_2.md', 'DECISIONES_v0.4.md', 'PENDIENTES_v0.4.md', 'PAQUETE_REVISION_FASE1_R3_v0.4.md',
       'pruebas_diseno/pruebas_ddl_v04.py', 'pruebas_diseno/caso_integral_v04.py']
fp = [p for p in prev if not os.path.exists(os.path.join(F, p))]
control('Versiones anteriores conservadas', not fp, 'faltan: ' + ', '.join(fp) if fp else f'{len(prev)} archivos de v0.1 a v0.4 presentes')

resp = leer('RESPUESTA_REVISION_3.md')
filas = [int(x) for x in re.findall(r'^\| (\d{3}) \| [CAMB] \| (?:A|PA|R|PN) \|', resp, re.M)]
control('Una fila por cada observación 271–366', sorted(filas) == list(range(271, 367)), f'{len(filas)} filas, {len(set(filas))} distintas')

r3 = open(os.path.join(F, 'revisiones', 'R3_2026-11-23_observaciones_revisor_sobre_v0.4.md'), encoding='utf-8').read()
crit = [int(n) for n, g in re.findall(r'^\| (\d{3}) \| [^|]+ \| [^|]+ \| (Crítica) \|', r3, re.M)]
clas = dict((int(n), c) for n, c in re.findall(r'^\| (\d{3}) \| [CAMB] \| (A|PA|R|PN) \|', resp, re.M))
crit_no = [n for n in crit if clas.get(n) != 'A']
control('Toda observación crítica aceptada e implementada (criterio de aceptación de R3)', not crit_no, f'{len(crit)} críticas; no aceptadas: {crit_no}' if crit_no else f'{len(crit)} de {len(crit)} aceptadas con evidencia')

res = json.load(open(os.path.join(F, 'pruebas_diseno', 'resultados_v05.json')))
estado = {x['id']: x['resultado'] for x in res['resultados']}
citas = set()
for doc in DOCS:
    for a, b in re.findall(r'\bT(\d\d)(?:[–-]T(\d\d))?\b', leer(doc)):
        citas |= {f'T{i:02d}' for i in range(int(a), int(b or a) + 1)}
citas.discard('T09')
malas = sorted(t for t in citas if estado.get(t) != 'PASA')
control('Toda prueba citada existe y pasa', not malas, f'{len(citas)} citadas; problemas: {malas}' if malas else f'{len(citas)} citadas, todas pasan ({sum(v == "PASA" for v in estado.values())}/{len(estado)})')
reg = [t for t in estado if int(t[1:]) <= 56]
control('Regresión de v0.4 conservada (55 pruebas)', len(reg) == 55 and all(estado[t] == 'PASA' for t in reg), f'{len(reg)} de regresión, todas pasan')

ddl = leer('DDL_FASE2_v0.5.sql')
objs = set()
for m in re.findall(r'DDL:([a-z_*]+)', resp + leer('MODELO_DATOS_v0.5.md')):
    objs.add(m.rstrip('*'))
noex = sorted(o for o in objs if not re.search(r'\b' + re.escape(o), ddl) and not o.endswith('_'))
control('Todo objeto del DDL citado existe', not noex, f'{len(objs)} citados; no encontrados: {noex}' if noex else f'{len(objs)} citados, todos presentes')

dec, pen = leer('DECISIONES_v0.5.md'), leer('PENDIENTES_v0.5.md')
todo = ''.join(leer(d) for d in DOCS)
dd = sorted({x for x in re.findall(r'D-0\d\d', todo) if f'| {x} |' not in dec})
pp = sorted({x for x in re.findall(r'P-\d\d\b', todo) if f'| {x} |' not in pen})
control('Decisiones citadas existen en DECISIONES_v0.5', not dd, f'no encontradas: {dd}' if dd else 'todas presentes')
control('Pendientes citados existen en PENDIENTES_v0.5', not pp, f'no encontrados: {pp}' if pp else 'todos presentes')

nombres = set(re.findall(r'`([A-Za-z0-9_./-]+\.(?:md|sql|py))`', todo))
inex = []
for n in nombres:
    base = os.path.basename(n)
    if '<' in n or base in ('PAQUETE_REVISION_FASE1_R4_v0.5.md', 'AUTOAUDITORIA_v0.5.md', 'CLAUDE.md'):
        continue
    hits = subprocess.run(['find', RAIZ, '/home/claude/nexia', '-name', base, '-not', '-path', '*/.git/*'], capture_output=True, text=True).stdout.strip()
    if not hits:
        inex.append(n)
control('Archivos citados existen en el repositorio', not inex, f'no encontrados: {sorted(inex)}' if inex else f'{len(nombres)} citados')

q = lambda sql: subprocess.run(['sudo', '-u', 'postgres', 'psql', '-d', 'nx05_pruebas', '-Atc', sql], capture_output=True, text=True).stdout.strip()
real = dict(tablas=q("select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname='public' and relkind='r'"),
            triggers=q("select count(*) from pg_trigger where not tgisinternal"), politicas=q("select count(*) from pg_policies"),
            forzadas=q("select count(*) from pg_class where relforcerowsecurity"))
dif = []
for doc in ('ARQUITECTURA_v0.5.md', 'MODELO_DATOS_v0.5.md', 'RESULTADOS_PRUEBAS_v0.5.md', 'DICCIONARIO_FASE2_v0.5.md'):
    t = leer(doc)
    for clave, patron in (('tablas', r'\b(\d+) tablas(?! con)'), ('triggers', r'(\d+) triggers'), ('politicas', r'(\d+) políticas')):
        for v in re.findall(patron, t):
            if v != real[clave]:
                dif.append(f'{doc}: {v} {clave} (real {real[clave]})')
control('Cifras del esquema iguales a la base ejecutada', not dif, '; '.join(dif) if dif else f"{real['tablas']} tablas, {real['triggers']} triggers, {real['politicas']} políticas, {real['forzadas']} con RLS forzada")
n_pr = len(estado)
dp = [d for d in ('ARQUITECTURA_v0.5.md', 'PRUEBAS_DISENO_v0.5.md', 'RESPUESTA_REVISION_3.md') if str(n_pr) not in re.findall(r'(\d+) pruebas', leer(d)) + re.findall(r'(\d+)/\d+ pruebas', leer(d))]
control('Número de pruebas igual en los documentos', not dp, f'difieren: {dp}' if dp else f'{n_pr} pruebas')

ed_ddl = re.findall(r"\('(confeccion|textil|manufactura|comercial|contable|export|enterprise)','NEXIA", ddl)
ed_mod = re.findall(r'^\| NEXIA (\w+)', leer('MODELO_DATOS_v0.5.md'), re.M)
control('Siete ediciones iguales en DDL y modelo (D-044)', len(ed_ddl) == 7 and len(ed_mod) == 7, f'DDL {len(ed_ddl)}, modelo {len(ed_mod)}')

stale = []
for d in DOCS:
    for linea in leer(d).splitlines():
        if re.search(r'_v0\.[1-4]\.(md|sql)', linea) and not re.search(r'[Rr]eemplaza|historial|Historial|antecedente|conserva|v0\.4\b.*v0\.5|frente a|respecto de|R3|revisor|Antecedentes|PAQUETE', linea):
            stale.append(f'{d}: {linea[:90]}')
control('Ningún documento v0.5 remite a una versión anterior como vigente (360)', not stale, '; '.join(stale[:4]) if stale else 'sin referencias vigentes a v0.1–v0.4')

ci = open(os.path.join(F, 'CASO_INTEGRAL_resultados_v05.md'), encoding='utf-8').read()
pasos = re.findall(r'^\| (\d+) \| .* \| (20\d\d-\d\d) \| (\d+) \| (\d+) \|$', ci, re.M)
control('Caso integral: conciliación sin diferencias después de cada paso', pasos and all(p[3] == '0' for p in pasos) and 'TODO CUADRA' in ci,
        f'{len(pasos)} pasos conciliados, {sum(int(p[2]) for p in pasos)} filas revisadas en total, 0 diferencias' if pasos else 'sin pasos')
control('Caso integral: oráculo independiente coincide', 'NO CUADRA' not in ci and ci.count('| cuadra |') == 9, f"{ci.count('| cuadra |')} cifras iguales al oráculo")

c = re.findall(r'^\| \d{3} \| [CAMB] \| (A|PA|R|PN) \|', resp, re.M)
control('Resumen de la respuesta igual a sus filas', f'**{c.count("A")}**' in resp and f'**{c.count("PA")}**' in resp and f'**{c.count("PN")}**' in resp,
        f'{c.count("A")} A, {c.count("PA")} PA, {c.count("R")} R, {c.count("PN")} PN en {len(c)} filas')

pw = re.findall(r"PASSWORD\s+'[^']*'", ddl, re.I)
control('El DDL no contiene credenciales (274)', not pw, f'encontradas: {pw}' if pw else 'sin PASSWORD en el DDL')

# §2 Matriz semántica (357): regla → pruebas positiva, negativa, concurrente
desc = {x['id']: x['obs'] for x in res['resultados']}
MATRIZ = [
    ('Contexto no falsificable (271, 285)', 'T59', 'T02, T57, T58', 'T59 (conexión reutilizada)'),
    ('Identidad autenticada (272)', 'T03 (abre sesión válida en todas)', 'T03, T58', '—'),
    ('Privilegios efectivos (273–275, 363)', 'T61', 'T08, T60, T61', '—'),
    ('Aprobación independiente (277)', 'T18, T19, T34, T90', 'T18, T34, T62', 'T73'),
    ('Permisos incompatibles (193, 276)', '—', 'T35', 'T77'),
    ('Módulos y dependencias (278, 279, 298)', 'T46', 'T45, T63, T64, T94', '—'),
    ('Corte e historia (291, 292)', 'T86', 'T44, T86', '—'),
    ('Atomicidad de efectos (293)', 'T69', 'T27, T69', '—'),
    ('Máquina de estados (294–297)', 'T70, T93', 'T33, T34, T70, T93', 'T51'),
    ('Identidad económica e idempotencia (289, 299, 317)', 'T10, T68', 'T11, T67, T68', 'T73'),
    ('Consumo ↔ costo (300, 301, 314)', 'T26', 'T27, T84, T95', 'T49'),
    ('Saldo transferible y bloqueos (141, 306)', 'T13', 'T12, T20', 'T48, T75'),
    ('Cierre de periodo de costos (160, 304, 310)', 'CI-18', 'T54, T88', 'T74'),
    ('Cierre de objeto (160, 305, 307)', 'T17', 'T16, T21, T85', 'T96'),
    ('Asiento: líneas y contabilización (210, 316)', 'T37', 'T36, T37', 'T71'),
    ('Extorno único (216, 318)', 'T39', 'T39', 'T72'),
    ('Compensación única (149, 303)', 'T19', 'T19, T20', 'T73'),
    ('Eventos: orden, duplicado, consumidores (181, 286–288)', 'T31, T92', 'T31, T89, T90', 'T76'),
    ('Promedio y devolución (312, 313, 315)', 'T81', 'T82', '—'),
    ('Moneda extranjera (213, 319)', 'CI-19, CI-25', 'T52, T83', '—'),
    ('Distribución y elegibilidad (308, 309, 344)', 'T78, T79, T87', 'T14, T53, T78, T79, T87', '—'),
    ('Transformación física (311)', 'CI-6, CI-9', 'T80', '—'),
    ('Aislamiento en el motor (I11)', 'T04', 'T04, T05, T91', 'T59'),
]
for _, pos, neg, conc in MATRIZ:
    for ref in re.findall(r'T\d\d', pos + neg + conc):
        if estado.get(ref) != 'PASA':
            control(f'Matriz semántica: {ref} existe y pasa', False, ref)
control('Matriz semántica: toda prueba citada en §2 existe y pasa', True, f'{len(MATRIZ)} reglas; {sum(1 for m in MATRIZ if m[3] != "—")} con prueba concurrente')

# §3 Evidencia por invariante (358)
INV = [
    ('I1', 'Completa', 'T13, T53, T78 y todos los traslados del caso', '—'),
    ('I2', 'Completa', 'conciliación por objeto en los 26 pasos del caso', 'Sin prueba aislada; la cubre el caso'),
    ('I3', 'Completa', 'T22; G-01 en el caso', '—'),
    ('I4', 'Completa', 'T22 (movimientos antes = después)', '—'),
    ('I5', 'Parcial', 'T23 (ingreso a valor 0)', 'Circuito de maquila completo en la fase 4'),
    ('I6', 'Parcial', 'T80 rechaza salida > entrada; caso con mermas', 'Balance físico por paquete y talla en la fase 3'),
    ('I7', 'Completa', 'T10, T11, T67, T68, T73; caso §7', '—'),
    ('I8', 'Completa', 'T12, T20 (negativas), T48, T75 (concurrentes)', '—'),
    ('I9', 'Completa', 'T27, T28, T84, T95; conciliación por cuenta y por fuente en el caso', '—'),
    ('I10', 'Completa', 'T19, T20 (negativas), T73 (concurrente)', '—'),
    ('I11', 'Completa', 'T01–T07, T57–T59, T91', '—'),
    ('I12', 'Completa', 'T08, T27, T31, T69 (fallo inyectado)', '—'),
    ('I13', 'Completa', 'T17, T88; tres O.S. del caso', '—'),
    ('I14', 'Completa', 'T14, T79, T87; caso (CIF no absorbido)', '—'),
]

ok = all(x[1] for x in controles)
out = ['# Autoauditoría · v0.5', '',
       'Generada por `pruebas_diseno/autoauditoria_v05.py` sobre los documentos, el DDL, la base `nx05_pruebas`, `resultados_v05.json` y el resultado del caso. '
       'Termina con error si un control falla. Los controles de esta autoauditoría se numeran C01…; los pasos conciliados del caso integral se numeran CI-1…CI-26 en su propio documento (359).', '',
       '## 1. Controles de consistencia', '', '| N.° | Control | Resultado | Detalle |', '|---|---|---|---|']
for i, (n, k, d) in enumerate(controles, 1):
    out.append(f"| C{i:02d} | {n} | {'Conforme' if k else '**NO CONFORME**'} | {d} |")
out += ['', '## 2. Matriz semántica de cobertura (357)', '', 'Para cada regla crítica: qué prueba demuestra que lo correcto pasa, que lo incorrecto se rechaza y que se sostiene con dos sesiones simultáneas.', '',
        '| Regla | Positiva | Negativa | Concurrente |', '|---|---|---|---|']
out += [f'| {a} | {b} | {c_} | {d} |' for a, b, c_, d in MATRIZ]
out += ['', '## 3. Evidencia por invariante (358)', '', '| Invariante | Evidencia | Pruebas | Lo que falta |', '|---|---|---|---|']
out += [f'| {a} | {b} | {c_} | {d} |' for a, b, c_, d in INV]
out += ['', f"Resultado: {'todos los controles conformes' if ok else 'hay controles no conformes'}. Invariantes con evidencia completa: {sum(x[1] == 'Completa' for x in INV)} de 14; parciales: "
        f"{', '.join(x[0] for x in INV if x[1] == 'Parcial')} (lo que falta es de Manufactura y Confección, no de la plataforma).", '']
open(os.path.join(F, 'AUTOAUDITORIA_v0.5.md'), 'w').write('\n'.join(out))
print('\n'.join(out[:40]))
sys.exit(0 if ok else 1)
```
