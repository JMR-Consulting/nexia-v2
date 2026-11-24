# Respuesta a la verificación del cierre de R4 y a las observaciones 369–382

Rama `fase2-desarrollo`. Responde al informe del 24/11/2026, archivado en `docs/fase-1/revisiones/R4_2026-11-24_verificacion_cierre_y_observaciones_369-382.md`.
La respuesta anterior (`RESPUESTA_REVISION_4.md`, sobre v0.6) se conserva sin cambios.

## Qué se entrega

| Archivo | Contenido |
|---|---|
| `docs/fase-1/DDL_FASE2_v0.6.sql` | El DDL que el revisor verificó documentalmente. Faltó en la entrega anterior. |
| `docs/fase-1/pruebas_diseno/pruebas_r4_v06.py` | Pruebas T97–T106 sobre v0.6. Faltó en la entrega anterior. |
| `docs/fase-1/DDL_FASE2_v0.7.sql` | DDL vigente. Resuelve lo pendiente de la verificación y las observaciones 369–382 que corresponden a la fase 2. |
| `docs/fase-1/DDL_FASE2_v0.6_a_v0.7.diff` | Diferencias exactas entre v0.6 y v0.7 (419 líneas). |
| `docs/fase-1/pruebas_diseno/pruebas_r4_verificacion_v07.py` | Pruebas nuevas T107–T118. |
| `pruebas_ddl_v07.py`, `pruebas_r3_v07.py`, `pruebas_r4_v07.py` | Arnés y copias de regresión sobre v0.7. Los archivos de v0.5 y v0.6 no se tocan: siguen pasando 95 de 95 y 105 de 105 sobre su propio DDL. |
| `docs/fase-1/pruebas_diseno/resultados_v07.json` | Resultados completos sin recortar. El reporte anterior cortaba el detalle a 230 caracteres; por eso T99 «terminaba incompleto». |
| `docs/fase-1/DICCIONARIO_FASE2_v0.7.md` | Diccionario generado del catálogo: 60 tablas, 50 con RLS forzada, 56 políticas, 66 triggers. |
| `docs/fase-1/ARQUITECTURA_v0.6.md` | §4 corregido por la observación 381. |
| `backend/migrations/sql/0001_esquema_fase2.sql` | Copia exacta de v0.7. La prueba de equivalencia la compara byte a byte y por catálogo. |

## Resultados

Todos se ejecutaron en PostgreSQL 16.15 con el rol sin privilegios `nexia_app`.

| Suite | Resultado |
|---|---|
| DDL v0.7, T01–T118 | **117 de 117**, en dos corridas seguidas (32 s cada una) |
| Regresión de v0.6 sobre su DDL | 105 de 105 |
| Caso integral v0.7 (26 pasos; OS y FE declaran sus líneas) | Sin diferencias; coincide con el oráculo |
| Backend (Alembic = v0.7) | 87 de 87 |

**Adaptaciones de regresión** (todas por reglas nuevas, ninguna para que algo pase):
- **T69, T102 y T103:** ahora declaran las líneas económicas del documento antes de registrar sus efectos (370, 374).
- **T44:** probaba que un documento en borrador anterior al corte no se contabiliza. La regla única (371) dice lo contrario: un documento así se confirmará después de activar, así que es exigible, con fecha mínima igual al corte (como en T103). Con la v0.6, T44 pasaba solo porque la regla confundía «sin confirmar» con «confirmado antes de activar». T44 prueba ahora la frontera: si la fecha del asiento es anterior al corte, se rechaza (NX111). El caso de un documento confirmado antes de activar, que queda en saldos iniciales, lo prueba T109.

## 1. Verificación de las críticas: lo que faltaba y la evidencia nueva

| Obs. | Lo que el revisor pidió | Qué se hizo en v0.7 | Prueba nueva | Resultado |
|---|---|---|---|---|
| 367 | Matriz completa tabla × operación, permisos heredados, ampliación indirecta del propio rol, aprobación sensible y T99 completo | Matriz de privilegios efectivos sobre 19 tablas × INSERT/UPDATE/DELETE/TRUNCATE, consultada con `has_table_privilege`. Se ejecutaron además 24 escrituras reales (8 tablas × INSERT/UPDATE/DELETE). Se verificó que no hay herencia de roles en el modelo ni concesiones a PUBLIC o por columna. Se probaron autoaprobación y ampliación indirecta. | T118 | 0 privilegios de escritura y 24 de 24 escrituras rechazadas por privilegio. `nexia_app` no es miembro de ningún rol y no tiene superusuario, BYPASSRLS ni CREATEROLE. Usar la propia aprobación: NX035. Otorgar a otro rol que el usuario tiene: NX012. Asignarse otro rol: NX012. T99 completo aparece en el reporte nuevo. |
| 368 | Inspeccionar `sesion_abrir` y comprobar que una sesión rechazada no queda creada | Se entrega el DDL. Las vías probadas son `sesion_abrir`, `sesion_abrir_predeterminada`, `sesion_cambiar_empresa`, `sesion_empresas` y `set_contexto`. Se cuentan las sesiones antes y después. | T117 | 17 intentos con datos nulos, vacíos o token inválido, todos rechazados. Sesiones antes: 13; después: 13. Contexto vacío. |
| 370 | Un caso de dos líneas con una omitida en todos los subsistemas; importes que concuerdan entre sí pero no con el documento; rechazo al commit sin efectos persistidos; prueba concurrente real | Tabla nueva `documento_linea`: las líneas económicas que declara el módulo dueño del documento, con efecto, concepto, línea, cantidad e importe. Al confirmar se exige que cada línea tenga su efecto con la cantidad y el importe declarados (NX120, NX122), que ningún efecto quede sin línea (NX123) y que el total contabilizado sea el declarado (NX122). Las líneas no cambian después de confirmar (NX124). | T107, T108 | T107: los cinco casos se rechazan al commit, no a la llamada. Después de cada rechazo hay 0 filas en líneas, kárdex, costo, asiento y transición, y el documento sigue en borrador. T108 prueba la concurrencia en los dos órdenes: si la línea va primero, la confirmación espera y se rechaza con NX120; si la confirmación va primero, la línea espera y se rechaza con NX124. |
| 371 | Regla en SQL, documento confirmado antes del corte e incluido en la apertura, frontera exacta del corte, confirmación concurrente con activación o suspensión | Se agregaron tres cosas. (a) Llave de bloqueo de la obligación contable: la confirmación la toma compartida y activar o suspender, exclusiva. (b) La activación se rechaza si dejaría confirmados sin asiento con fecha ≥ corte (NX028); este hueco apareció al preparar la prueba concurrente. (c) Un documento histórico aún sin confirmar es exigible: su asiento puede registrarse antes de la confirmación. | T109, T110 | T109 recorre fecha = corte, corte − 1, los documentos de saldos iniciales y el asiento previo a la confirmación. T110, en los dos órdenes: si la confirmación va primero, la activación espera y se rechaza (NX028); si la activación va primero, la confirmación espera y exige el asiento (NX120). |
| 377 | Identificar cada escritura e INSERT/UPDATE/DELETE de cabeceras, líneas, plan, plantillas, periodos, extorno y cierre; la prueba de permisos no sustituye la de suspensión | Matriz de 30 escrituras ejecutada dos veces: con Contabilidad activa como control positivo y con Contabilidad suspendida. Además, contabilizar un borrador por UPDATE directo exige ahora el permiso de registrarlo. | T111 | Activa: 22 pasan y 8 no tienen privilegio. Suspendida: las 22 que pasaban se rechazan por NX130 y las 8 por privilegio; ninguna pasa. Contabilizar por UPDATE directo sin permiso: NX011. |

## 2. Respuesta individual a 369–382

Clasificación:
- **A:** aceptada e implementada con prueba.
- **A · fase n:** aceptada; se implementa en la fase funcional que indica R4. La regla queda registrada ahora.

Ninguna observación se rechazó.

| N.° | Gravedad | Clasificación | Respuesta | Evidencia |
|---|---|---|---|---|
| 369 | Alta | A | `sesion_abrir` acepta solo de 1 a 12 horas (NX009). La vía predeterminada hereda el control. La API usa 12. | T116: 13, 0, −1, nulo, 100000 y 24 se rechazan; 12 abre una sesión de 12.00 h |
| 370 | Crítica | A | Ver §1. | T102, T107, T108 |
| 371 | Crítica | A | Ver §1. | T103, T104, T109, T110, T44 |
| 372 | Alta | A | Se revoca INSERT sobre `auditoria` a `nexia_app`. `tg_auditar` pasa a SECURITY DEFINER del motor. La política solo admite filas de la empresa del contexto o, sin contexto (migración), de origen no usuario. | T115: INSERT directo rechazado y `has_table_privilege` falso; un cambio de tercero queda auditado con el usuario real. T118. |
| 373 | Alta | A | `_huella(jsonb)`: objeto con nombre de cada campo, nulos explícitos, tipos JSON y números con `trim_scale`. jsonb ordena las claves. Reemplaza los nueve `concat_ws` (inventario, costos, compensación, asiento). | T114: el intercambio origen/destino que `concat_ws` confundía ahora da NX042; un reintento idéntico con otra escala (3.000, 30.00) devuelve el mismo movimiento |
| 374 | Alta | A | Para los tipos que declaran el efecto, la clave `concepto:documento:línea` debe nombrar una línea persistida en `documento_linea` (NX123 al registrar). Al confirmar no puede quedar ningún efecto sin línea. | T107: un concepto no declarado se rechaza en kárdex y en costo |
| 375 | Alta | A | `inv_registrar` bloquea primero el ámbito de valoración (el ítem, que cubre sus lotes y su promedio) con una llave de transacción. Después lee idempotencia y cronología. | T113: con dos fechas concurrentes, la anterior espera y se rechaza (NX094), en el mismo lote y en otro lote del mismo ítem promedio |
| 376 | Alta | A | `INSERT … ON CONFLICT (empresa_id, clave_idempotente) DO NOTHING`, relectura y comparación de huella en `asiento_registrar`, `_costo_cabecera` (todos los costos) e `inv_registrar`. `inv_compensar` ya se serializaba con FOR UPDATE sobre el movimiento original. | T112: la segunda sesión no ve la fila sin confirmar, espera en el INSERT y recibe el mismo asiento u operación; con otro contenido, NX042 (no 23505) |
| 377 | Crítica | A, con alternativa | La validación vive en triggers que cubren por igual la función y la escritura directa. No hace falta prohibir la escritura directa autorizada para centralizar: la guarda es la misma. | T104, T105, T111 |
| 378 | Alta | A · fase 4/6 | Regla D-080: un error material de un ejercicio anterior se corrige en forma retroactiva contra resultados acumulados y reexpresando la información comparativa, salvo que sea impracticable (NIC 8.42–8.45). No es un cambio de estimación (D-063, que se reconoce en el periodo). Se implementa con los servicios textiles. | Sin prueba aún. Las cuentas de resultados acumulados a 6 dígitos van a P-46. |
| 379 | Media | A · fase 3 | Regla D-081: en la presentación, la reversión de la desvalorización reduce el gasto de existencias del periodo (NIC 2.34). La cuenta de registro se valida en P-23/P-46. | Sin prueba aún |
| 380 | Alta | A · fase 5 | Regla D-082: en la devolución se separan cuatro cosas: (1) la valoración del inventario al costo histórico del ingreso (D-060); (2) el importe comercial de la nota de crédito; (3) el IGV; (4) la diferencia económica. La diferencia ajusta el costo de las existencias que quedan o va a resultados si ya no existen. Se implementa con Compras. | Sin prueba aún |
| 381 | Alta | A | El DDL ya obligaba el orden por FK (el asiento automático referencia el evento). Se corrige el texto: `ARQUITECTURA_v0.6.md` §4 pone el evento antes de los efectos y de la proyección, y un rollback revierte todo. | T69 y T107: 0 filas en las siete tablas tras el fallo |
| 382 | Alta | A, **abierta** | Se mantiene como condición obligatoria de aceptación de la fase 2: regenerar los 26 pasos con el motor de plantillas desde la aplicación, comparando líneas, anexos, importes y saldos. Aún no está hecho; el caso sigue generado por guion. | CHECKLIST_FASE2 #37 (N) |

## 3. Hallazgos propios durante esta verificación

| Hallazgo | Corrección | Prueba |
|---|---|---|
| Una activación de Contabilidad con fecha de inicio en el pasado dejaba confirmados posteriores al corte sin asiento pero exigibles | NX028 en `modulo_activar` | T109, T110 |
| `contabilidad_regla` trataba un documento histórico aún sin confirmar como si estuviera en saldos iniciales. Su asiento, registrado antes de confirmar, se rechazaba aunque después de confirmar fuera exigible. | Solo lo confirmado antes de activar está en saldos iniciales | T109 (asiento antes de confirmar), T44 adaptada |
| Contabilizar un borrador por UPDATE directo no exigía permiso | NX011 en `tg_asiento_guard` | T111 |

## 4. Condición de fusión a `main`

Las cinco críticas tienen ahora evidencia ejecutada para cada punto que la verificación dejó como parcial, y se entregan el DDL y el arnés para inspección independiente. Queda pendiente la verificación técnica definitiva del revisor sobre v0.7. La observación 382 sigue abierta como criterio de aceptación de la fase 2; no condiciona la fusión de las críticas, pero sí el cierre de la fase.
