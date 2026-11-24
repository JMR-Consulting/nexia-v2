# Arquitectura NEX.IA v2 · v0.6

Copia de `ARQUITECTURA_v0.5.md` (que se conserva) con un solo cambio: la secuencia de confirmación de §4 se corrige por la observación 381 de R4 (el evento va antes de la proyección) y se agregan las líneas económicas del documento y la serialización de la regla contable de DDL v0.7 (370, 371, 374). El resto del documento no cambia y sigue citando v0.5; las reglas nuevas están en `DDL_FASE2_v0.7.sql` y se prueban en `pruebas_diseno/resultados_v07.json` (T01–T118).

## 1. Capas y forma de despliegue (D-030, D-031, D-032)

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

## 2. Migraciones

- Una sola cadena Alembic para toda la base. La prueba de arquitectura falla con más de una cabeza.
- Todas las migraciones se aplican siempre en toda instalación. La licencia habilita el uso de un módulo; nunca crea ni borra tablas.
- Cada tabla declara su capa y módulo dueño en un comentario de la migración (`COMMENT ON TABLE ... IS 'modulo=manufactura'`), y la prueba de arquitectura verifica que ningún repositorio escriba tablas de otro dueño.

## 3. Multiempresa y referencias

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

## 4. Confirmación de documentos y contabilidad (D-032, D-034, D-051)

Ciclo del asiento (206–220): nace en **borrador** (un INSERT como contabilizado se rechaza, T37); al pasar a **contabilizado** se valida en un solo punto: periodo abierto tomado con `FOR SHARE` (el cierre toma el bloqueo exclusivo y espera, T41), al menos dos líneas con cargo y abono (209), cuadre en moneda funcional (212) y en moneda original cuando todas las líneas están en la misma (215), cuentas activas e imputables (198), anexo y centro de costo cuando la cuenta los pide (199) y de la misma empresa (200), importe en moneda extranjera y TC en líneas que no están en moneda funcional (213, 214). Contabilizado es inmutable: no se editan la cabecera ni las líneas, no se borra (217); se corrige con un único extorno generado por función (216, T39). La proyección es idempotente por `clave_idempotente` (206, T38).

Se valida en la transición en lugar de un trigger diferido sobre las líneas (210, aprobado por R3 con condición). La condición está cumplida: el trigger de líneas toma la cabecera con `FOR SHARE` y la contabilización la actualiza (bloqueo exclusivo de fila), así que una línea no entra ni cambia mientras se contabiliza y la contabilización no ignora una línea en curso. T71 lo prueba en los dos órdenes: si contabiliza primero, la línea concurrente espera y se rechaza (NX100); si la línea va primero, la contabilización espera, ve el descuadre y se rechaza (NX103). Los extornos simultáneos se serializan con `FOR UPDATE` sobre el original (318, T72).

Reglas nuevas del asiento (v0.5): la clave idempotente se compara con la huella SHA-256 de cabecera y líneas; la misma clave con otro contenido se rechaza (317, NX042, T67). Una línea en moneda extranjera cumple importe funcional = importe ME × TC con tolerancia de 0.01 (319, NX119, T83). Sin Contabilidad habilitada no se registran, extornan ni cierran asientos aunque se llame la función directamente (278, NX130, T63).


Confirmar un documento es una sola transacción (293; T69). Cada tipo de documento declara en `tipo_documento.efectos` qué efectos son obligatorios (evento, kárdex, costo, asiento); un trigger diferido los verifica al commit y rechaza la confirmación sin ellos (NX120). T69 inyecta un fallo después de registrar kárdex, costo, evento (outbox), asiento y transición: no queda ninguna fila en las seis tablas y el documento sigue en borrador.

Secuencia (v0.6, observación 381: el asiento automático referencia el evento por FK, así que el evento se inserta antes de proyectar):

1. Validar la máquina de estados y los permisos.
2. Declarar las líneas económicas del documento en `documento_linea` (efecto, concepto, línea, cantidad, importe). Solo se admiten con el documento en borrador o en la transacción que lo confirma; después no cambian (NX124, T107, T108).
3. Insertar el evento en el outbox (`evento_publicar`).
4. Registrar los efectos de plataforma (kárdex, costo) con la clave `concepto:documento:línea` de su línea y con el evento. Un efecto sin línea declarada se rechaza al registrarse (NX123, 374).
5. Si la regla única (`contabilidad_regla`) declara exigible el asiento: proyectarlo en la misma transacción. Contabilidad elige la plantilla vigente para el tipo de evento, valida periodo, cuentas, anexos y cuadre, y guarda el asiento con su referencia al documento y al evento.
6. Transición a confirmado.
7. Commit. El trigger diferido verifica que cada línea tenga su efecto con la cantidad y el importe declarados (NX120, NX122), que no haya efectos sin línea (NX123), que el libro de costos y el kárdex igualen a contabilidad y que el total contabilizado sea el declarado (NX122). Cualquier fallo revierte todo: evento, líneas, efectos, asiento y transición (T69, T107).

Si Contabilidad no está habilitada, el paso 5 no ocurre y no queda deuda: al activarse se aplica la regla de fecha de corte (§6). La confirmación toma una llave compartida de la obligación contable de la empresa y activar o suspender Contabilidad la toma exclusiva, de modo que la regla no cambia entre la verificación y el commit (371, T110); la activación se rechaza si dejaría documentos confirmados sin asiento con fecha igual o posterior al corte (NX028, T109).

Solo Contabilidad es síncrona porque un documento confirmado sin asiento rompe el cierre (lección v31). Alertas, expediente, trazabilidad y reportes son asíncronos.

## 5. Eventos (outbox)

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

## 6. Activación, desactivación y operación aislada (D-033)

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

## 7. Documentos

- **Estados.** Cada tipo de documento declara su máquina de estados (borrador, confirmado, anulado y los propios del proceso), con permiso por transición y el evento que emite cada una.
- **Numeración.** `correlativo` por empresa, tipo y serie, incrementado con `INSERT … ON CONFLICT DO UPDATE` dentro de la confirmación: dos confirmaciones simultáneas obtienen números consecutivos distintos (128, T51). Número siempre positivo; serie y número obligatorios fuera de borrador (189, 190, T33).
- **Máquina de estados.** Relacional y versionada en `tipo_documento_transicion`. Una versión publicada (`tipo_documento.maquina_publicada`) es inmutable: no se agregan, cambian ni borran sus transiciones (297, NX039, T70). El documento captura al nacer la versión publicada vigente y la conserva (296, T70). Un documento nace siempre en borrador (294, NX037, T33). Serie y número se exigen fuera de borrador solo si el tipo los requiere (295, NX038, T93).
- **Cambios de estado.** Solo por `documento_transicionar`, que verifica la transición y el permiso; si la transición es sensible exige una **aprobación** (277, D-057): el autorizador la emite en su propia sesión con `aprobacion_emitir`, ligada al permiso, al objeto y a la huella SHA-256 del contenido (estado destino y motivo); el ejecutor la consume una sola vez. Se rechaza si la aprobación es del mismo usuario, de otro objeto, de otro contenido, ya usada, vencida o de alguien que perdió el permiso (T18, T34, T62). El mismo mecanismo cubre reapertura de objetos, compensaciones y descarte de eventos.
- **Permisos incompatibles.** Se rechazan al asignarlos (193, T35); la verificación toma un bloqueo consultivo por empresa, así dos asignaciones simultáneas por roles distintos no burlan la regla (276, T77).
- **Anulación y extorno.** Un documento confirmado no se edita ni se borra. Se anula con un evento compensatorio y Contabilidad genera el extorno.
- **Periodos.** Fecha operativa (cuándo ocurrió) y fecha contable (en qué periodo se registra). Si el periodo de la fecha operativa está cerrado, el asiento va al primer periodo abierto y el documento queda marcado.
- **Concurrencia.** Consumir o despachar bloquea la fila de `existencia` (lote, ubicación) con `SELECT ... FOR UPDATE`; el saldo no puede quedar negativo (restricción). Lo mismo con el saldo de un paquete.
- **Moneda.** Moneda funcional de la empresa; el documento guarda moneda, importe original y tipo de cambio de la fecha de la operación. Las diferencias de cambio de cuentas por cobrar y pagar van a resultados; nunca al costo.

## 8. Seguridad, auditoría y evidencia

- **Secretos.** Ninguna credencial en el repositorio; variables de entorno y gestor de secretos desde la fase 2.
- **Respaldo.** Desde la fase 2 hay respaldo diario y una prueba de restauración automatizada.
- **Auditoría.** `auditoria` registra origen (usuario, sistema, migración, tarea, tomado del contexto), usuario, empresa, tabla, registro, antes y después, la transacción (`xid8`) y la hora real (`clock_timestamp`). Solo se anexa (T47). Cubre también las operaciones sensibles: aprobaciones emitidas y usadas, compensaciones, cambios de estado de asientos, cierres de periodo y transiciones de documento (282, T65). **Orden (281):** ni el identificador ni el `xid8` dan el orden de commit (un `xid` menor puede confirmar después); `xid8` solo agrupa lo que ocurrió en una misma transacción. Para reconstruir el orden de efectos se usan las secuencias de negocio (correlativo, secuencia por agregado) y la fecha operativa.
- **Evidencia.** Solo se anexa, con SHA-256, origen, usuario y versión. `evidencia_verificar(archivo, bytes)` recalcula el hash y el tamaño sobre los bytes reales; un byte alterado da falso (283, T66). El sello de tiempo de un tercero (TSA) se evalúa en la fase 7.
- **Segregación de funciones.** Matriz de permisos incompatibles (quien registra no aprueba su propio ajuste, cierre de alerta, extorno o reapertura de OP). Las operaciones sensibles piden doble autorización.

## 9. Pruebas obligatorias (además de las de CLAUDE.md)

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

## 10. Migración desde la v31 (detalle en la fase 5)

Mapa de identificadores v31 → UUID por tabla; migración por fecha de corte con saldos (no se migra el detalle histórico de movimientos salvo lo que pida la trazabilidad); conciliación de saldos contables y de inventario antes de liberar; ensayo completo en copia y plan de reversión.

## 11. Base de datos de diseño ejecutada

`DDL_FASE2_v0.5.sql` se ejecuta de punta a punta en una base vacía de PostgreSQL 16.15 (59 tablas, 41 triggers, 55 políticas, 49 tablas con RLS forzada) y `pruebas_diseno/pruebas_ddl_v05.py` corre 95 pruebas como `nexia_app`: las 55 de v0.4 como regresión y 40 nuevas; 13 usan sesiones concurrentes reales (5 de v0.4 y 8 nuevas). `caso_integral_v05.py` corre el caso hilo → FOB en 26 pasos con conciliación después de cada uno y lo compara con un oráculo independiente. Resultados en `RESULTADOS_PRUEBAS_v0.5.md` y `CASO_INTEGRAL_resultados_v05.md`.

## 12. Bloqueos, idempotencia y costo (v0.5)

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

## 13. Conciliación (302, 338)

`conciliacion(periodo)` devuelve tres controles con la diferencia de cada fila:

| Control | Compara |
|---|---|
| objeto | Saldo de cada objeto en el libro de costos = saldo de las cuentas 2x con anexo de ese objeto |
| fuente | Por evento y objeto: lo que el evento movió en el libro = lo que su asiento movió en las cuentas 2x de ese objeto |
| cuenta | Kárdex valorizado de cada rubro = saldo de su cuenta de existencia (`rubro_cuenta`) |

El caso integral la corre después de cada paso y se detiene ante cualquier diferencia. La conciliación por componente vive en el libro (cada movimiento lleva componente); la contabilidad no tiene esa dimensión y no se le agrega (302: parcial, ver respuesta).

## 14. Contratos congelados para la fase 2 (365)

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

## Anexo · Glosario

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
