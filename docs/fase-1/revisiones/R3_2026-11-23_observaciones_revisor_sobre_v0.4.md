# NEXIA-V2 — Informe R3 y autorización condicionada

Diseño v0.4. Consolidación de las observaciones nuevas de la tercera revisión externa. Los resultados PostgreSQL son los reportados por el desarrollador, no una ejecución independiente del revisor.

| N.° | Área | Observación y corrección requerida | Gravedad |
|---:|---|---|---|
| 271 | RLS | Probar SET LOCAL y set_config directos; impedir falsificación del contexto. | Crítica |
| 272 | Identidad | Vincular contexto a identidad autenticada; probar suplantación. | Crítica |
| 273 | Usuarios | Restringir lectura de hashes de contraseñas. | Alta |
| 274 | Roles | Separar credenciales de prueba de migraciones productivas. | Media |
| 275 | Funciones | Revocar PUBLIC en SECURITY DEFINER y probar privilegios efectivos. | Crítica |
| 276 | Permisos | Serializar asignaciones incompatibles concurrentes. | Alta |
| 277 | Autorización | Exigir aprobación independiente autenticada y vinculada al contenido. | Crítica |
| 278 | Módulos | Probar denegación directa de funciones y endpoints desactivados. | Alta |
| 279 | Dependencias | Validar dependencias y ciclos al activar o suspender módulos. | Alta |
| 280 | Suspensión | Definir cierre excepcional con conciliación y regularización. | Alta |
| 281 | Auditoría | No confundir xid8 con orden de commit. | Media |
| 282 | Auditoría | Probar cobertura de operaciones sensibles. | Alta |
| 283 | Evidencia | Verificar SHA-256 sobre bytes reales. | Alta |
| 284 | Alembic | Comparar catálogo migrado con DDL aprobado. | Media |
| 285 | Pool | Probar conexiones A-B-A, rollback y ausencia de contexto. | Crítica |
| 286 | Eventos | Resolver secuencias de eventos irrelevantes para suscriptor. | Alta |
| 287 | Eventos | Definir descarte autorizado y recuperación del cursor. | Alta |
| 288 | Eventos | Probar dos consumidores concurrentes con efecto único. | Crítica |
| 289 | Idempotencia | Comparar huella canónica de solicitudes repetidas. | Alta |
| 290 | Compensación | Validar equivalencia y referencias por tipo de evento. | Alta |
| 291 | Activación | Definir corte, saldos iniciales y documentos abiertos históricos. | Crítica |
| 292 | Reproceso | Evitar duplicar saldos iniciales al reproyectar historia. | Crítica |
| 293 | Atomicidad | Inducir fallos en documento, inventario, costo, asiento y outbox; comprobar rollback. | Crítica |
| 294 | Documentos | Rechazar inserción directa en estados finales. | Alta |
| 295 | Numeración | Alinear requisitos con tipos que no requieren número. | Media |
| 296 | Estados | Capturar versión vigente al crear documento. | Alta |
| 297 | Estados | Publicar máquinas de estados inmutables. | Alta |
| 298 | Contabilidad | Validar configuración antes de activar contabilización síncrona. | Alta |
| 299 | I7 | Definir identidad económica canónica por documento, línea y concepto. | Crítica |
| 300 | I9 | Conciliar importe, componente y empresa entre consumo y costo. | Crítica |
| 301 | I9 | Limitar acumulaciones vinculadas a un consumo. | Crítica |
| 302 | I2 | Conciliar por fuente, objeto, periodo y componente. | Alta |
| 303 | Compensación | Probar dos compensaciones simultáneas. | Alta |
| 304 | Costos | Probar cierre de periodo concurrente con acumulación. | Crítica |
| 305 | Objetos | Probar cierre concurrente con transferencia entrante. | Alta |
| 306 | Bloqueos | Ordenar bloqueos por UUID y controlar reintentos. | Alta |
| 307 | Jerarquía | Proteger vigencias históricas de liquidaciones cerradas. | Alta |
| 308 | Distribución | Validar proporciones e importes y redondeo. | Alta |
| 309 | NIC 2 | Validar elegibilidad por naturaleza, finalidad y fuente. | Alta |
| 310 | OS | Alertar saldos transitorios al cierre mensual. | Alta |
| 311 | Transformación | Rechazar balances físicos imposibles. | Alta |
| 312 | Valoración | Definir unidad del promedio y separar lote físico. | Alta |
| 313 | Inventario | Probar devolución tras consumo y cambio de promedio. | Alta |
| 314 | Corte | Conciliar fechas efectivas de inventario y costo. | Crítica |
| 315 | Histórico | Impedir saldos negativos históricos por retroactividad. | Alta |
| 316 | Asientos | Bloquear cabecera al editar líneas y contabilizar; prueba concurrente. | Crítica |
| 317 | Asientos | Comparar huella de cabecera y líneas ante clave repetida. | Alta |
| 318 | Extornos | Probar dos extornos concurrentes. | Alta |
| 319 | Moneda | Validar equivalencia importe original por TC e importe funcional. | Alta |
| 320 | Compras | Separar recepción física, devengo y factura con IGV. | Alta |
| 321 | Compras | Completar reversión de 60/61 en devolución según situación documental. | Alta |
| 322 | Ventas | Usar familia 702 para productos terminados, no 701211. | Alta |
| 323 | Depreciación | Verificar familia 684 y depreciación acumulada PCGE. | Alta |
| 324 | Segundas | No clasificarlas automáticamente como subproductos 221. | Alta |
| 325 | Merma | Completar plantilla de pérdida anormal y variación de producción. | Alta |
| 326 | Deterioro | Reversión como reducción del gasto según NIC 2.34. | Media |
| 327 | Devolución venta | Considerar deterioro y costos de recuperación. | Alta |
| 328 | FOB | Determinar transferencia efectiva de control según NIIF 15. | Alta |
| 329 | Anticipos | Aplicar NIC 21 y CINIIF 22 a anticipos no monetarios. | Alta |
| 330 | Maquila | Completar cuentas de servicios antes de Confección. | Media |
| 331 | Plantillas | Repetir caso integral mediante eventos y plantillas, no asientos manuales. | Alta |
| 332 | Destino | Conciliar naturaleza, destino, centro y elegibilidad. | Alta |
| 333 | P-23 | Aprobar plan PCGE de referencia antes de sembrar plantillas. | Alta |
| 334 | CI-8 a CI-10 | Corregir terminado del 28/11 con MOD y CIF registrados el 30/11. | Crítica |
| 335 | CI-10 y CI-11 | Corregir venta del 25/11 anterior al ingreso terminado del 28/11. | Crítica |
| 336 | CI-13 | Distribuir S/31.58 de OP-001 entre 1000 vendidas y 450 existentes. | Crítica |
| 337 | CI-14 | Separar ajuste de venta anterior del costo del segundo embarque. | Alta |
| 338 | Conciliaciones | Conciliar después de cada paso y fecha, no solo al final. | Crítica |
| 339 | Capitalización | Conciliar individualmente cada fuente de los S/15,940 absorbidos. | Alta |
| 340 | CI-13 | Demostrar incorporación y salida de diferencia sin saldo artificial en 21. | Alta |
| 341 | Periodos | Cerrar noviembre antes de factura tardía y probar inmutabilidad histórica. | Alta |
| 342 | NIC 8 | Distinguir error anterior de cambio de estimación. | Alta |
| 343 | Mermas | Ejecutar pérdida anormal valorizada. | Alta |
| 344 | CIF | Probar producción cero y superior a capacidad normal. | Alta |
| 345 | CI-10 | Trazar disposición de 20 prendas rechazadas. | Media |
| 346 | Pruebas | Introducir duplicidades e inconsistencias y exigir rechazo. | Alta |
| 347 | D-049 | Mantener menor entre costo y VNR, separado de asignación inicial. | Baja |
| 348 | D-049 | Limitar VNR como asignación inicial a subproductos incidentales de poca importancia. | Media |
| 349 | D-049 | Asignar costo racional a segundas que sean productos principales. | Alta |
| 350 | D-049 | Asignar costo a saldos de primera antes de deterioro. | Alta |
| 351 | D-049 | Deducir costos de terminación y venta del precio esperado. | Alta |
| 352 | D-049 | Sustentar costo y VNR de valores S/4 y S/6. | Alta |
| 353 | D-049 | Evaluar propiedad, control y restricciones de saldos retenidos. | Alta |
| 354 | D-049 | Actualizar VNR al cierre y controlar reversión. | Alta |
| 355 | D-049 | Separar deterioro financiero y deducibilidad tributaria. | Alta |
| 356 | D-049 | Separar costo cero gerencial del libro financiero y conciliar. | Alta |
| 357 | Autoauditoría | Matriz semántica de cobertura positiva, negativa y concurrente. | Alta |
| 358 | Autoauditoría | Clasificar invariantes según evidencia completa o parcial. | Alta |
| 359 | Autoauditoría | Aclarar identificación de 16 controles y 15 conciliaciones. | Baja |
| 360 | Autoauditoría | Actualizar referencia obsoleta a modelo v0.2. | Baja |
| 361 | Confección | Probar flujo completo independiente en su fase. | Alta |
| 362 | Pruebas | Agregar carreras de permisos, asientos, extornos, compensaciones, cierre y eventos. | Crítica |
| 363 | Privilegios | Automatizar matriz de acceso por rol, tabla y función. | Crítica |
| 364 | Plantillas | Comparar caso manual corregido con generación automática. | Alta |
| 365 | Contratos | Congelar contratos de integración necesarios para fase 2. | Alta |
| 366 | Autoauditoría | Construir oráculo independiente de importes y fechas. | Alta |

## Dictamen y decisiones

145: aceptada la cabecera inmutable sin estado mutable. 210: aceptada la validación al contabilizar, condicionada a bloqueo compartido de cabecera y prueba concurrente. D-049: mantener menor entre costo y VNR con asignación inicial racional y separación gerencial/financiera.

Caso integral: costo total S/28,940; CIF absorbido S/1,760 y ocioso S/240. Ajuste tardío S/50: costo de ventas S/33.36 (OP-001 S/21.78 y OP-002 S/11.58), terminado S/9.80 y tela en proceso S/6.84, bajo los supuestos del caso revisado. No se identifica doble capitalización agregada, pero falta demostrar unicidad por fuente y corte temporal correcto.

## Autorización

Aprobación condicionada. Se autoriza preparación de repositorio y entorno, corrección del DDL, documentación y pruebas v0.5. No se autoriza implementación funcional definitiva ni merge a main hasta R4. Diferir pendientes específicos de Manufactura, Compras, Ventas y Confección cuando no afecten contratos ni plataforma. Mantener D-044 y siete ediciones comerciales.

Claude Code: responder individualmente las observaciones 271–366 y las pendientes de R3, con clasificación, evidencia y justificación. Conservar versiones anteriores y pruebas de regresión. Entregar RESPUESTA_REVISION_3.md, DDL_FASE2_v0.5.sql, documentos actualizados, resultados reales, caso integral corregido, autoauditoría y PAQUETE_REVISION_FASE1_R4_v0.5.md. R4 se limitará a bloqueantes de fase 2 y regresiones.
