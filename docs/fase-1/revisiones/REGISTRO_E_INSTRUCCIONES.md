# Revisión externa · Fase 1 (diseño del núcleo y de Manufactura)

Paquete para que otra IA (ChatGPT, Gemini o Cursor) revise el diseño antes de programar (D-010). Se entrega este archivo junto con el paquete `R1_2026-11-23_paquete_v0.1.md`, que reúne: reglas del proyecto, plan, decisiones, levantamiento y modelo de datos v0.1.

Cada observación que vuelva se verifica antes de aplicarse; se anota en la bitácora si se acepta o se descarta, con el motivo.

## Instrucción para la IA revisora

Copiar tal cual:

> Eres revisor senior de arquitectura de software y de contabilidad de costos para la industria textil peruana (PCGE, SUNAT). Adjunto el diseño de un ERP modular (Python, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL) para empresas de confección y textil exportadoras. Aún no hay código: revisa solo el diseño.
>
> Responde en español, en una tabla con columnas: N.°, sección del documento, observación, gravedad (crítica / alta / media / baja), propuesta concreta. Después de la tabla, máximo 5 líneas de conclusión. No repitas el contenido del documento ni hagas elogios. Si algo no puedes juzgar por falta de información, dilo como pregunta, no como supuesto.
>
> Revisa en especial:
>
> 1. **Modelo de datos.** Tablas faltantes, duplicadas o mal ubicadas; relaciones que no cierran; campos que impiden la trazabilidad caja → OP → paquete → orden de corte → lote de tela → lote de hilado → certificado.
> 2. **Desmontaje por módulos (D-013).** ¿Algún módulo necesita leer o escribir tablas de otro? ¿Los eventos alcanzan para que Manufactura funcione con Contabilidad apagada y viceversa? ¿Qué pasa con los eventos emitidos mientras un módulo estaba apagado y luego se activa?
> 3. **Asientos contables.** ¿Las plantillas de la sección "Eventos y asientos de Manufactura" son correctas en PCGE (cuentas de 6 dígitos, cargo y abono, destino 9x/79, variación de producción 71)? ¿Falta algún evento con impacto contable (mermas, desmedros, devoluciones a proveedor, notas de débito a talleres, ajustes de inventario)?
> 4. **Costeo.** Costo por OP con unidad de control partida → orden de corte → paquete; indirectos por minuto producido; costo de ventas por embarque proporcional a prendas de primera; segundas y saldos a costo cero. ¿Hay casos en que el costo no cuadre con la cuenta 23 al liquidar la OP? ¿Embarques parciales, costos tardíos, OP reabiertas?
> 5. **Control tributario e interno.** ¿Las alertas cubren los reparos comunes de SUNAT en el sector (mermas, desmedros, retiro de bienes, detracciones, guías, operaciones no reales con talleres)? ¿Los balances de masa de las alertas de control interno se pueden calcular con los datos que el modelo registra?
> 6. **Riesgos de implementación.** Lo que más probablemente fallará al programarlo y cómo evitarlo.

## Qué no se pide revisar

- Infraestructura y despliegue (fase 7).
- Textil (partidas de hilado, tejido y teñido), comercial y exportación: su diseño detallado es de la fase 6; solo se revisan sus puntos de contacto con el modelo.
- Pendientes ya listados como abiertos en las decisiones (tasa del minuto propio, umbrales, costos tardíos).

## Registro de la revisión

| Fecha | Revisor | Observaciones | Aceptadas | Descartadas | Bitácora |
|---|---|---|---|---|---|
| 23/11/2026 | Revisión 1 (informe `NEXIA_V2_Observaciones_Fase1.md`) | 140 | 108 A · 16 PA | 2 R · 14 PN | Ver `R1_2026-11-23_respuesta_y_v0.2.md` |
| 23/11/2026 | Revisión 2 (informe `NEXIA_V2_Revision_R2_Orden_v04.md`) | 49 parciales de R1 + 130 nuevas | 147 A · 32 PA | 0 R · 0 PN | Ver `R2_2026-11-23_respuesta.md` |

## Instrucción para la revisión 2

Se entrega `R2_2026-11-23_paquete_v0.3.md` (diseño v0.3). Copiar tal cual:

> Eres el mismo revisor senior de arquitectura de software y de contabilidad de costos para la industria textil peruana (PCGE, NIC 2, SUNAT). Adjunto la respuesta a tu revisión anterior de 140 observaciones y el diseño actualizado a la versión 0.3 (arquitectura, modelo de datos, catálogo de eventos, matriz contable, diccionario físico de la fase 2 y pruebas de diseño). La v0.3 incorpora además la decisión de negocio D-044: objeto de costo genérico con acumulación, transferencia, distribución y consolidación, y siete ediciones comerciales.
>
> Responde en español, en dos tablas:
> 1. **Verificación**: una fila por cada observación anterior clasificada como A o PA, con columnas N.°, ¿resuelta en v0.2? (sí / parcial / no), dónde lo verificaste, comentario. Para las R y PN, solo si tienes un argumento nuevo que cambie la clasificación.
> 2. **Observaciones nuevas** sobre la v0.3, numeradas desde 141, con columnas N.°, documento y sección, observación, gravedad (crítica / alta / media / baja), propuesta concreta.
>
> Ejecuta mentalmente el DDL del diccionario y señala errores de sintaxis o restricciones que no funcionen en PostgreSQL. Revisa que la matriz contable cuadre y que ningún costo se capitalice dos veces. Verifica los seis escenarios de `PRUEBAS_DISENO_v0.3.md` (grupo con varias OP, partida compartida, OP con varias partidas, taller independiente sin Textil ni Contabilidad, producción propia y tercerizada, consolidación sin duplicidades) y si las invariantes I1–I6 bastan para impedir duplicidades. Al final, máximo 5 líneas: ¿el diseño está apto para programar la fase 2 (núcleo, plataforma y contabilidad), dejando las PN para la fase 3? No repitas el contenido del documento ni hagas elogios.

## Instrucción para la revisión 3

Se entrega `PAQUETE_REVISION_FASE1_R3_v0.4.md`. Copiar tal cual:

> Eres el mismo revisor senior de arquitectura de software, PostgreSQL y contabilidad de costos para la industria textil peruana (PCGE, NIC 2, SUNAT). Adjunto la respuesta a tu revisión R2 (una fila por cada observación parcial de R1 y por cada observación 141–270) y el diseño v0.4: arquitectura, modelo de datos, catálogo de eventos, matriz contable, diccionario, DDL ejecutable, pruebas ejecutadas en PostgreSQL 16 con sus resultados, caso integral hilo → FOB cargado en la base y autoauditoría.
>
> Responde en español, en dos tablas:
> 1. **Verificación**: una fila por cada observación de `RESPUESTA_REVISION_2.md`, con N.°, ¿resuelta? (sí / parcial / no), evidencia que revisaste (prueba, paso del caso u objeto del DDL), comentario. Para las PA, indica si el motivo para dejarlas en su fase es aceptable.
> 2. **Observaciones nuevas**, numeradas desde 271, con documento y sección, observación, gravedad (crítica / alta / media / baja) y propuesta concreta.
>
> Revisa el DDL como código ejecutable (no hace falta ejecutarlo mentalmente: los resultados reales están en `RESULTADOS_PRUEBAS_v0.4.md`, y puedes señalar pruebas que falten o que no prueben lo que dicen). Revisa en el caso integral que ningún costo se capitalice dos veces y que las conciliaciones sean correctas en PCGE y NIC 2. Al final, máximo 5 líneas: ¿el diseño está apto para iniciar la fase 2 (núcleo, plataforma y contabilidad)? No repitas el contenido del documento ni hagas elogios.

## R4 · instrucción para el revisor (diseño v0.5)

> Revisa `PAQUETE_REVISION_FASE1_R4_v0.5.md`. El alcance acordado para R4 son los bloqueantes de la fase 2 y las regresiones.
>
> Responde en español, en dos tablas:
> 1. **Verificación**: una fila por cada observación de `RESPUESTA_REVISION_3.md` (271–366), con N.°, ¿resuelta? (sí / parcial / no), evidencia que revisaste (prueba T##, paso CI-n u objeto del DDL), comentario.
> 2. **Observaciones nuevas**, numeradas desde 367, solo si bloquean la fase 2 o son regresiones de v0.4, con documento y sección, observación, gravedad y propuesta concreta.
>
> Los resultados reales están en `RESULTADOS_PRUEBAS_v0.5.md` (95 pruebas) y `CASO_INTEGRAL_CONTABLE_v0.5.md`; los scripts que los producen van al final del paquete. Puntos que piden tu criterio: el reparto de la diferencia tardía sobre 1,500 prendas en lugar de 1,450 (P-42, consecuencia de D-061) y el registro del CIF no absorbido en 6924 contra 79 (D-064).

## Registro R4

| Fecha | Revisor | Observaciones | Resultado | Respuesta |
|---|---|---|---|---|
| 23/11/2026 | Revisión 4 (informe no archivado; resumido en la autorización de la fase 2) | 5 críticas (367, 368, 370, 371, 377) y 369–382 | Diseño aprobado; críticas obligatorias antes de consolidar DDL y Alembic | `fase-2/RESPUESTA_REVISION_4.md` (v0.6, T97–T106) |
| 24/11/2026 | Verificación focalizada del cierre de R4 | 5 críticas parciales; 369–382 transcritas; 0 regresiones nuevas | No autorizar merge hasta inspeccionar DDL y arnés y completar casos | `fase-2/RESPUESTA_VERIFICACION_R4.md` (v0.7, T107–T118) |
| 24/11/2026 | Verificación técnica definitiva (v0.7) | 10 de 12 cerradas; 383 (crítica) y 384 (alta) bloqueantes | Fusión condicionada a 383 y 384 | `fase-2/RESPUESTA_CIERRE_DEFINITIVO_R4.md` (v0.8, T119–T120) |
| 24/11/2026 | Dirección del proyecto sobre v0.8 | 383 cerrada; 384 parcial: 385 (autenticidad de la fuente) y 386 (tipo + id) | Continuar fase 2; fusión tras 385 y 386 | `fase-2/RESPUESTA_OBSERVACIONES_385_386.md` (v0.9, T121–T122) |
| 24/11/2026 | Dirección del proyecto sobre v0.9 | 384, 385 y 386 cerradas; 0 bloqueantes | **R4 cerrada. Fusión a main autorizada** (etiqueta v0.9) | — |

## Verificación técnica definitiva (DDL v0.7) · instrucción para el revisor

> Eres el mismo revisor que verificó el cierre de R4 el 24/11/2026. Adjunto `RESPUESTA_VERIFICACION_R4.md`, `DDL_FASE2_v0.7.sql`, `DDL_FASE2_v0.6_a_v0.7.diff`, `pruebas_r4_verificacion_v07.py`, `pruebas_r4_v07.py`, `pruebas_r3_v07.py`, `pruebas_ddl_v07.py` y `RESULTADOS_PRUEBAS_FASE2.md` (detalle completo de T97–T118). No es una R5: es la verificación técnica definitiva previa a fusionar la rama a main.
>
> Responde en español, en una tabla con N.° (367, 368, 370, 371, 377 y 369, 372–376, 381), ¿cerrada? (sí / parcial / no), evidencia revisada (objeto del DDL o prueba T##), comentario. Para 378–380 indica si es aceptable diferirlas a su fase con la regla registrada (D-080 a D-082); 382 queda abierta como criterio de aceptación de la fase 2.
>
> Luego, solo regresiones o defectos nuevos de v0.7 que bloqueen la fusión, numerados desde 383, con documento y sección, observación, gravedad y propuesta. Si no hay, "ninguno". Al final, máximo 3 líneas: ¿la rama es apta para fusionarse a main? No repitas el contenido ni hagas elogios.

