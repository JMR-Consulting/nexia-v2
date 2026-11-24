"""Arma RESPUESTA_REVISION_3.md (una fila por observación 271–366 con clasificación, solución, documento y evidencia)."""
import json, re, os
F=os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
r3=open(f'{F}/revisiones/R3_2026-11-23_observaciones_revisor_sobre_v0.4.md').read()
obs={int(n):(area.strip(),texto.strip(),grav.strip()) for n,area,texto,grav in re.findall(r'^\| (\d{3}) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|',r3,re.M)}
G={'Crítica':'C','Alta':'A','Media':'M','Baja':'B'}
R={
271:('A','La identidad ya no viaja en variables de sesión: `set_contexto(token)` escribe `contexto_transaccion` (sin privilegio para la aplicación) atado a proceso y transacción; `set_config`, `SET LOCAL` e INSERT directo no dan acceso','ARQ §3; DDL:contexto_transaccion, app_empresa_id','T02, T57'),
272:('A','Sesión autenticada con clave (`crypt`) y pertenencia; token de 256 bits guardado como SHA-256, con vencimiento y revocación; no se cambia de identidad dentro de una transacción','ARQ §3; DDL:sesion_abrir, set_contexto; D-056','T03, T58'),
273:('A','`clave_hash` sin SELECT para `nexia_app` y `nexia_motor` (privilegio por columna); solo `nexia_seguridad` la lee','DDL:usuario (GRANT por columna)','T60, T61'),
274:('A','El DDL crea los roles NOLOGIN y sin contraseña; el arnés de pruebas habilita `nexia_app` con clave de prueba; en producción la da el gestor de secretos','ARQ §1; DIC Roles','T61; DDL sin PASSWORD'),
275:('A','`REVOKE EXECUTE … FROM PUBLIC` en todas las funciones propias; la aplicación recibe la API del motor y las de invocador, nunca las SECURITY DEFINER internas; todas las SECURITY DEFINER con `search_path` fijo','ARQ §1; DDL bloque de privilegios','T61'),
276:('A','La verificación de permisos incompatibles toma `pg_advisory_xact_lock` por empresa: dos asignaciones simultáneas por roles distintos se serializan','DDL:tg_permisos_incompatibles','T35, T77'),
277:('A','Tabla `aprobacion`: el autorizador la emite en su sesión, ligada a permiso, objeto y huella del contenido; uso único, vencimiento y verificación de permiso vigente al consumirla','ARQ §7; DDL:aprobacion_emitir, _aprobacion_consumir; D-057','T18, T19, T34, T62, T73, T90'),
278:('A','`asiento_registrar`, `asiento_extornar` y `periodo_cerrar` verifican `modulo_habilitado(\'contabilidad\')` dentro de la función (NX130), además del filtro de la API','DDL:asiento_registrar','T63'),
279:('A','`modulo_activar` exige dependencias obligatorias (NX024); `modulo_suspender` rechaza si un activo depende del módulo (NX022); trigger sin ciclos (NX027)','ARQ §6; DDL:modulo_activar, modulo_suspender, tg_dependencia_sin_ciclo','T64'),
280:('PA','Cierre excepcional: solo forzado con motivo (NX021) y auditado; conciliación previa y lista de documentos abiertos a liquidar o regularizar definidas. El procedimiento con pantalla se programa con el módulo','ARQ §6','T45; fase 2'),
281:('A','Se documenta que ni el id ni el `xid8` dan orden de commit; `xid8` solo agrupa por transacción; el orden de efectos se reconstruye con secuencias de negocio y fecha operativa','ARQ §8','— (aclaración)'),
282:('A','Auditoría en aprobaciones (emisión y uso), compensaciones, cambios de estado del asiento, cierres de periodo y transiciones de documento','DDL:auditar_aprobacion, auditar_compensacion, auditar_asiento_estado, auditar_periodo_*, auditar_transicion','T65'),
283:('A','`evidencia_verificar(archivo, bytes)` recalcula SHA-256 y tamaño sobre los bytes reales','DDL:evidencia_verificar','T66'),
284:('PA','Criterio de aceptación de fase 2: la base creada por Alembic se compara con la del DDL aprobado (tablas, columnas, restricciones, índices, triggers, políticas, funciones, privilegios); el diccionario v0.5 ya se genera del catálogo con un guion reutilizable','ARQ §9; `generar_diccionario_v05.py`','fase 2'),
285:('A','Contexto atado a `pg_backend_pid()` y a `pg_current_xact_id()`: al terminar la transacción deja de valer aunque la conexión se reutilice','ARQ §3','T59 (A-B-A, rollback, sin token)'),
286:('A','El orden se exige solo entre eventos del agregado con entrega para el mismo suscriptor; un evento sin entrega para él no lo bloquea','CE Reglas; DDL:evento_reclamar','T31, T92'),
287:('A','`evento_marcar_error` con espera exponencial (máx. 24 h); `evento_descartar` con aprobación de otro usuario y permiso sensible; descartado cuenta como resuelto; cursor con `greatest()`','ARQ §5; CE','T90'),
288:('A','`evento_reclamar` toma la entrega con `FOR UPDATE SKIP LOCKED`; `evento_marcar_procesado` reclama antes de marcar','ARQ §5; DDL:evento_reclamar','T76'),
289:('A','Huella SHA-256 del contenido en `operacion_costo` y `movimiento_inventario`; misma clave con otro contenido → NX042','DDL:_costo_cabecera, inv_registrar; D-059','T67'),
290:('A','El compensatorio debe referenciar un evento del mismo agregado y módulo y ser de anulación o ajuste (NX043)','CE Reglas; DDL:evento_publicar','T89'),
291:('A','Documento anterior al corte confirmado después de activar: se contabiliza con fecha ≥ corte; si es anterior, NX111','ARQ §6; DDL:tg_asiento_guard','T86'),
292:('A','`modulo_empresa.activado_en`: lo confirmado antes de activar está en saldos iniciales y su asiento se rechaza; el reproceso no los duplica','ARQ §6; DDL:modulo_empresa.activado_en','T44, T86'),
293:('A','Efectos obligatorios por tipo de documento verificados al commit (NX120); inyección de fallo tras kárdex, costo, evento, asiento y transición: cero filas en las seis tablas','ARQ §4; DDL:tg_documento_efectos; D-058','T69'),
294:('A','Un documento nace en borrador (NX037)','DDL:tg_documento_validar','T33'),
295:('A','Serie y número exigidos fuera de borrador solo si el tipo los requiere (`requiere_numero`); CHECK `(serie IS NULL) = (numero IS NULL)`','DDL:tg_documento_validar','T33, T93'),
296:('A','El documento toma al nacer la versión publicada vigente y no la cambia','DDL:tg_documento_validar','T70'),
297:('A','`maquina_publicada`: las transiciones de una versión publicada no se agregan, cambian ni borran (NX039)','DDL:tg_maquina_publicada','T70'),
298:('A','Activar Contabilidad exige plan de cuentas imputable, periodo abierto y plantillas publicadas (NX025); con historia, fecha de corte (NX026)','DDL:modulo_activar','T94'),
299:('A','Clave canónica `concepto:documento:línea` (`clave_economica`); CHECK de formato y de documento','DDL:clave_economica, operacion_costo_check; D-059','T68'),
300:('A','El costo de un consumo debe ser de componente material, de tipo acumulación y del mismo periodo; la empresa la garantizan FK compuestas y RLS','DDL:tg_consumo_con_costo','T84, T26'),
301:('A','La suma del costo ligado a un consumo es exactamente su costo (ni más ni menos)','DDL:tg_consumo_con_costo','T27, T95'),
302:('PA','`conciliacion()` por objeto, fuente (evento × objeto) y periodo; por cuenta de material contra kárdex. El componente vive en el libro; la contabilidad no tiene esa dimensión y no se le agrega','ARQ §13; DDL:conciliacion','Caso: 26 conciliaciones'),
303:('A','La compensación bloquea el original `FOR SHARE`, verifica que no esté compensado (NX072) y el índice único cierra la carrera','DDL:costo_compensar','T73'),
304:('A','El registro toma el periodo con `FOR SHARE`; el cierre `FOR UPDATE` espera y después bloquea (NX060)','DDL:_costo_cabecera, costo_periodo_cerrar','T74'),
305:('A','La transferencia bloquea destinos; si el cierre llega antes, la transferencia espera y ve el objeto cerrado (NX061)','DDL:costo_transferir_fraccion, _costo_linea','T96'),
306:('A','Origen y destinos se bloquean `FOR UPDATE` en orden de UUID; reintento de hasta 3 veces ante deadlock o serialización en la capa de servicio (fase 2)','ARQ §12','T75'),
307:('A','No se agrega un hijo a un padre cerrado (NX059); las vigencias de un padre cerrado no cambian (NX054)','DDL:tg_pertenencia_validar','T21, T85'),
308:('A','Distribución: cada importe = total × base ÷ Σ bases, redondeado; el último lleva el residuo (NX067)','DDL:costo_transferir','T53, T78'),
309:('A','`componente_costo.fuentes_permitidas` (NX062); `capitalizable` (I14)','DDL:componente_costo','T14, T79'),
310:('A','El periodo de costos no cierra con O.S. con saldo (NX118); alerta de plataforma','DDL:costo_periodo_cerrar','T88'),
311:('A','La salida de una transformación no supera su entrada en la misma magnitud (NX089, diferido)','DDL:tg_transformacion_balance','T80'),
312:('A','Unidad del promedio: ítem × almacén (`item_promedio`); el lote conserva cantidades y trazabilidad','DDL:item_promedio, inv_registrar; D-060','T81'),
313:('A','La devolución (compensación) vuelve al costo histórico del movimiento original, no al promedio nuevo','DDL:inv_compensar','T81'),
314:('A','Costo y consumo en el mismo periodo (el de la fecha del consumo)','DDL:tg_consumo_con_costo','T84'),
315:('A','No se registra kárdex con fecha anterior al último movimiento del lote o del ítem promedio (NX094)','DDL:inv_registrar','T82, T25'),
316:('A','Las líneas toman la cabecera `FOR SHARE`; la contabilización la actualiza: probado en los dos órdenes','ARQ §4; DDL:tg_asiento_linea_guard; D-062','T71'),
317:('A','Huella de cabecera y líneas en `asiento`; misma clave con otro contenido → NX042','DDL:asiento_registrar','T67, T38'),
318:('A','`asiento_extornar` bloquea el original `FOR UPDATE`; índice de un solo extorno','DDL:asiento_extornar','T72, T39'),
319:('A','Por línea: |cargo + abono − ME × TC| ≤ 0.01 (NX119)','DDL:_asiento_validar','T83, T52'),
320:('A','Recepción 60 / 4211 y 2x / 61; factura 4211 → 4212 con IGV','MC Compras','CI-1 a CI-4'),
321:('PA','Devolución de compra con y sin factura: reversión de 60/61 y de 2x al costo histórico definida; se ejecuta con el módulo Compras','MC Compras','T29, T81; fase de Compras'),
322:('A','Ventas de productos terminados en 702111 (7021 → 70211)','MC Ventas','CI-19, CI-25'),
323:('A','Depreciación 684121 / 395201 (6841, 3952)','MC Mano de obra y CIF','CI-16'),
324:('A','Segundas en 211103 a costo unitario; no 221','MC Terminado; D-061','CI-17'),
325:('A','Pérdida anormal: 692501 / 23 anexo objeto, una sola vez; CIF no absorbido 692401 / 791101 (fuera de la clase 9 y de la 71)','MC Terminado; D-064','CI-16, CI-21'),
326:('A','Reversión 292 / 695 en el ejercicio, limitada a lo desvalorizado','MC Terminado','CI-23'),
327:('PA','Devolución de venta: costo histórico, desvalorización inmediata si el VNR es menor y costos de recuperación al gasto; se ejecuta con Ventas','MC Ventas','fase de Ventas'),
328:('A','FOB: control al cargar a bordo (NIIF 15.38); la fecha del evento es la del B/L; condiciones contractuales distintas fijan otra fecha','MC Ventas','CI-19 (fecha de embarque)'),
329:('PA','Anticipo en ME no monetario al TC de su fecha, sin reexpresión; la parte anticipada del ingreso usa ese TC (NIC 21, CINIIF 22); se ejecuta con Tesorería y Ventas','MC Ventas','fase 6'),
330:('PA','Maquila con 235 / 215 y costo del servicio; cuenta de ingreso por servicios del plan (no 704)','MC Maquila','P-43; fase 4'),
331:('PA','El motor de plantillas es código funcional de la fase 2 (no autorizado antes de R4). Criterio de aceptación: regenera el caso desde sus eventos con resultado idéntico al manual corregido','MC Plantillas','fase 2'),
332:('A','Centro de costo define destino; componente define elegibilidad; el caso verifica clase 9 = 71 neto = absorbido por fuente (15,940) y clase 9 + 6924 = 79','MC Mano de obra y CIF','Caso §7'),
333:('PN','El plan de referencia de esta matriz lo aprueba Pablo antes de sembrar plantillas','MC Reglas','P-23'),
334:('A','Terminado el 30/11 después de MOD y CIF del 30/11','CASO; caso_integral_v05.py','CI-15, CI-16, CI-17'),
335:('A','Embarque 1 el 03/12, posterior al ingreso a terminado','CASO','CI-19'),
336:('A','Diferencia de OP-001 repartida entre lo vendido y lo existente; con D-061 incluye segundas y saldos (1,500 prendas): costo de ventas 21.06, terminado 9.47, segundas 0.63, saldos 0.42','CASO; D-063','CI-20; P-42'),
337:('A','El ajuste de lo vendido sale con `costo_salida_importe` referenciado a la venta 1; el embarque 2 lleva solo su costo','DDL:costo_salida_importe; CASO','CI-20, CI-25'),
338:('A','`conciliacion()` después de cada paso; el caso se detiene si algo no cuadra','CASO; ARQ §13','CI-1 a CI-26'),
339:('A','Tabla de las acumulaciones de conversión fuente por fuente: 15,940.00, cada una con evento y objeto, cruzada por la conciliación por fuente','CASO §7','Caso §7'),
340:('A','La diferencia entra por P-001 → OP reabiertas → terminados → costo de ventas; el saldo de la 21 queda igual al libro (conciliación por objeto)','CASO','CI-20'),
341:('A','Noviembre se cierra (costos y contabilidad) antes de la factura; un costo y un asiento de noviembre después del cierre se rechazan (NX060, NX101)','CASO','CI-18'),
342:('A','Diferencia de factura = cambio de estimación (prospectivo); error de periodo cerrado = regularización, nunca edición','MC Servicios; D-063','CI-20'),
343:('A','Pérdida anormal de 10 kg de P-001 valorizada (183.58) y registrada','CASO','CI-21'),
344:('A','`cif_tasa(fijos, real, normal)`: producción 0 → todo no absorbido; sobre la normal no sobreabsorbe; sin capacidad normal, error','DDL:cif_tasa','T87; CI-16'),
345:('A','30 segundas = 20 rechazadas del taller (lote SEG-TAL, no pagadas en la O.S.) + 10 de inspección (SEG-INS)','CASO','CI-14, CI-17'),
346:('A','Duplicados y contenidos inconsistentes sembrados deben fallar','PD','T11, T67, T68, T84, T95'),
347:('A','Menor entre costo y VNR como paso separado de la asignación inicial','D-061; MC Terminado','CI-17, CI-23'),
348:('A','VNR como medida inicial solo para retazos (subproducto incidental)','D-061','CI-11'),
349:('A','Segundas a costo unitario como producto principal','D-061','CI-17'),
350:('A','Saldos de primera a costo unitario antes de desvalorizar','D-061','CI-17'),
351:('A','VNR = precio esperado − costos de terminación y venta','MC Terminado','CI-17'),
352:('PN','S/ 4.00 y S/ 6.00 son supuestos del ejemplo (precio − 0.50); los reales salen de la lista de precios aprobada','MC Terminado','P-38, P-40'),
353:('PN','Regla definida: si el cliente controla los saldos retenidos no son existencia; si la empresa los controla con restricción, costo y VNR con la restricción. Falta el contrato real','MC Terminado; PEN','P-39'),
354:('A','VNR actualizado al cierre con reversión limitada','CASO','CI-23'),
355:('PN','Desvalorización = gasto contable; deducción tributaria controlada como diferencia temporaria; criterio exacto a confirmar','MC Terminado','P-41'),
356:('A','Vista gerencial a costo cero conciliada con la financiera por OP','MC Terminado; D-061','— (reporte de fase 3)'),
357:('A','Matriz semántica por invariante y regla: positiva, negativa y concurrente','AUD','AUTOAUDITORIA_v0.5 §2'),
358:('A','Cada invariante clasificada como evidencia completa o parcial','AUD','AUTOAUDITORIA_v0.5 §3'),
359:('A','Controles de autoauditoría y conciliaciones del caso numerados por separado y con nombre','AUD','AUTOAUDITORIA_v0.5 §1'),
360:('A','La arquitectura remite al modelo v0.5; control automático de referencias vigentes','ARQ; AUD','AUTOAUDITORIA_v0.5 control 14'),
361:('PA','Confección aislada probada en el caso extremo (T46, T63, T64, T94); el flujo completo se prueba en su fase como criterio de aceptación','PD','T46; fase 4'),
362:('A','Carreras de permisos, líneas/contabilización, extornos, compensaciones, cierres de periodo y de objeto, transferencias cruzadas y consumidores','PD','T71–T77, T96'),
363:('A','Matriz rol × tabla × función automatizada y comparada con lo esperado','DDL privilegios','T61'),
364:('PA','Igual que 331: criterio de aceptación de la fase 2 (regenerar el caso desde eventos y comparar línea por línea)','MC Plantillas','fase 2'),
365:('A','Contratos congelados: sesión, aprobación, documento, eventos, kárdex, costos, contabilidad, conciliación y errores','ARQ §14','—'),
366:('A','`oraculo_caso_v05.py` recalcula sin base de datos; el caso compara 9 cifras finales y los intermedios con assert','CASO §2','Caso §2'),
}
assert set(R)==set(range(271,367)), set(range(271,367))-set(R)
res=json.load(open(f'{F}/pruebas_diseno/resultados_v05.json'))
est={x['id']:x['resultado'] for x in res['resultados']}
filas=[]
cnt={'A':0,'PA':0,'R':0,'PN':0}
for n in range(271,367):
    c,sol,doc,ev=R[n]; cnt[c]+=1
    area,texto,grav=obs[n]
    filas.append(f'| {n} | {G[grav]} | {c} | {sol} | {doc} | {ev} |')
crit=[n for n in range(271,367) if obs[n][2]=='Crítica']
crit_pend=[n for n in crit if R[n][0] in ('PN','R')]
crit_pa=[n for n in crit if R[n][0]=='PA']
out=f"""# Respuesta a la revisión externa 3 · diseño v0.5

Responde individualmente las observaciones 271–366 del informe R3 (`revisiones/R3_2026-11-23_observaciones_revisor_sobre_v0.4.md`) y los pendientes que R3 dejó abiertos. Rama `fase1-v0.5`; sin merge a `main` ni desarrollo funcional de la fase 2 hasta la aprobación posterior a R4.

## Resumen

| Clasificación | Cantidad |
|---|---|
| Aceptada (A) | **{cnt['A']}** |
| Parcialmente aceptada (PA) | **{cnt['PA']}** |
| Rechazada (R) | **{cnt['R']}** |
| Pendiente de decisión del negocio (PN) | **{cnt['PN']}** |
| Total | {sum(cnt.values())} |

Críticas: {len(crit)}. Las {len(crit)} están aceptadas, implementadas y con evidencia ejecutada; ninguna queda parcial ni pendiente{'' if not crit_pa else ' (parciales: ' + ', '.join(map(str, crit_pa)) + ')'}. Ninguna PA ni PN afecta el núcleo o la plataforma: son módulos con contrato definido (Compras 321, Ventas 327, Tesorería/Ventas 329, Confección 330 y 361), el motor de plantillas (331, 364), la prueba de Alembic (284), el procedimiento de cierre excepcional (280), la dimensión componente fuera de la contabilidad (302) y datos del negocio (333, 352, 353, 355). Cada una queda como criterio de aceptación de su fase (`PRUEBAS_DISENO_v0.5.md` §4).

Evidencia ejecutada en PostgreSQL 16.15 el 23/11/2026: **95/95 pruebas** (`RESULTADOS_PRUEBAS_v0.5.md`: 55 de regresión de v0.4 y 40 nuevas, 13 concurrentes con sesiones reales); **caso integral** de 26 pasos con conciliación por objeto, fuente y cuenta sin diferencias después de cada paso y comparado con un oráculo independiente (`CASO_INTEGRAL_resultados_v05.md`); **autoauditoría** (`AUTOAUDITORIA_v0.5.md`).

Convenciones: gravedad C crítica, A alta, M media, B baja. Documento: ARQ `ARQUITECTURA_v0.5.md`, MOD `MODELO_DATOS_v0.5.md`, CE `CATALOGO_EVENTOS_v0.5.md`, MC `MATRIZ_CONTABLE_v0.5.md`, PD `PRUEBAS_DISENO_v0.5.md`, CASO `CASO_INTEGRAL_CONTABLE_v0.5.md`, AUD `AUTOAUDITORIA_v0.5.md`, DDL `DDL_FASE2_v0.5.sql`. Evidencia: T = prueba (todas pasan), CI-n = paso del caso integral.

## Decisiones aprobadas por el responsable del negocio tras R3

| Tema | Aplicación en v0.5 |
|---|---|
| 145 · cabecera inmutable sin estado | `operacion_costo` sin columna de estado; se corrige solo con compensación aprobada (D-062; T19, T73) |
| 210 · validación al contabilizar, con prueba concurrente | Condición cumplida: líneas con `FOR SHARE` sobre la cabecera, contabilización con bloqueo exclusivo; T71 en los dos órdenes (D-062) |
| D-049 reformulada | D-061: segundas y saldos a costo unitario y luego al VNR (695/292); retazos al VNR; vista gerencial conciliada. Ejecutada en CI-17 y CI-23 |

## Observaciones 271–366

| N.° | G | Clasif. | Solución | Documento | Evidencia |
|---|---|---|---|---|---|
""" + '\n'.join(filas) + """

## Pendientes que R3 dejó abiertos

| Tema de R3 | Estado en v0.5 | Evidencia |
|---|---|---|
| Unicidad por fuente demostrada | Índice único de fuente, huella y clave canónica; el caso lista las 10 acumulaciones de conversión (S/ 15,940.00) fuente por fuente y la conciliación por fuente las cruza con su asiento | T11, T67, T68; caso §7 |
| Corte temporal correcto | Terminado 30/11 tras MOD y CIF; noviembre cerrado antes de la factura; ventas en diciembre y enero; registros de noviembre rechazados tras el cierre | CI-15 a CI-19; CI-18 |
| Cifras del caso revisado (costo de ventas 33.36, terminado 9.80, proceso 6.84) | 6.84 coincide. El resto cambia por D-061 aprobada: la diferencia de OP-001 (31.58) se reparte por 1,500 prendas: costo de ventas 21.06 + 11.58 = 32.64; terminado 9.47; segundas 0.63; saldos 0.42. Sobre 1,450 primeras daría las cifras de R3; queda a confirmar (P-42) | CI-20; caso §3 |
| Parciales de R2 por fase | 3, 10, 28, 34, 37, 49, 69, 75, 78, 80, 82, 103, 113, 116, 134, 159, 236, 238, 239, 240, 242, 244, 246, 247 siguen PA con su fase. 55 y 234 (desvalorización y reversión) pasan a A: ejecutadas en CI-17 y CI-23. 143 pasa a A: conciliación por fuente ejecutada. 145 y 210 pasan a A con la aprobación de R3. 147 pasa a A: `fuentes_permitidas` (T79). 223: diferencia negativa sigue definida, no ejecutada (PA) | Ver filas citadas |
| D-044 y siete ediciones | Sin cambios; sembradas en `edicion_modulo` | DDL |

## Lo que no se hizo y por qué

- **Motor de plantillas** (331, 364): es código funcional de la fase 2; la instrucción posterior a R3 no lo autoriza antes de R4. El caso sigue cargando asientos por guion.
- **Merge a `main`**: no se hizo. Todo está en la rama `fase1-v0.5`.
- **Cifras de R3 en el reparto de la diferencia**: no se forzaron. Se aplicó la D-061 aprobada y se muestra el reparto alternativo (P-42).
"""
open(f'{F}/RESPUESTA_REVISION_3.md','w').write(out)
print(cnt, 'críticas', len(crit), 'pa crit', crit_pa, 'pend', crit_pend)
