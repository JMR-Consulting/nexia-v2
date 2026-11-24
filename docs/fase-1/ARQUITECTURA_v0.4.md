# Arquitectura NEX.IA v2 · v0.4

Responde a la revisión externa 1 (22–37, 120–140), a la decisión D-044 y a la revisión externa 2 (175–194, 251, 256–269). Las reglas de esta versión están implementadas en `DDL_FASE2_v0.4.sql` y probadas en `RESULTADOS_PRUEBAS_v0.4.md`; cada regla cita la prueba que la verifica. Complementa `MODELO_DATOS_v0.2.md`, `CATALOGO_EVENTOS_v0.4.md`, `MATRIZ_CONTABLE_v0.4.md` y `DICCIONARIO_FASE2_v0.4.md`.

## 1. Capas y forma de despliegue (D-030, D-031, D-032)

Monolito modular: un solo proceso FastAPI y una sola base PostgreSQL. Los módulos son paquetes de Python con fronteras verificadas por pruebas, no servicios separados. Se pasa a servicios solo si un volumen medido lo exige.

| Capa | Contenido | Se licencia | Puede apagarse |
|---|---|---|---|
| Núcleo (maestros) | Empresa, usuario, rol, permiso, tercero, contrato del cliente, ítem y unidades, centro de costo, almacén y ubicación | No | No |
| Plataforma (servicios compartidos) | Documento y numeración, outbox de eventos, kárdex único (lote, movimiento, existencia, conteo), motor de costos genérico (tipos y objetos de costo; acumulación, transferencia, distribución y consolidación), transformación, periodos operativos, auditoría, evidencia, motor de alertas | No | No |
| Módulos | Contabilidad, Compras, Almacenes, Ventas, Tesorería, Planillas, Comercial, Textil, Manufactura, Confección, Exportación, Control (catálogo de reglas tributarias y de control interno) | Sí | Sí |
| Ediciones | Paquetes comerciales de módulos: Confección, Textil, Manufactura, Comercial, Contable, Export y Enterprise (D-044; composición en `MODELO_DATOS_v0.4.md` §11) | Sí | — |

Roles de base de datos (D-045, obs. 182–185):

| Rol | Atributos | Qué hace |
|---|---|---|
| `nexia_app` | LOGIN, sin SUPERUSER ni BYPASSRLS | La aplicación. Lee y escribe tablas de negocio bajo RLS; no tiene INSERT ni UPDATE sobre kárdex, existencias, libro de costos, secuencias, correlativos ni transiciones (T08) |
| `nexia_motor` | NOLOGIN, sin BYPASSRLS | Dueño de las funciones `SECURITY DEFINER` del motor (`inv_registrar`, `costo_*`, `documento_transicionar`, `evento_*`, `asiento_extornar`, `objeto_costo_reabrir`) con `search_path` fijo. También está sujeto a RLS |
| Migraciones | Dueño del esquema | Solo crea objetos y siembra; nunca usado por la aplicación |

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
- RLS en PostgreSQL como segunda barrera, **habilitada y forzada** (`FORCE ROW LEVEL SECURITY`) en todas las tablas con `empresa_id` y en `empresa`: 47 en total (182). La primera barrera es el filtro obligatorio en el repositorio.
- El contexto se fija por transacción con `set_contexto(empresa, usuario)`, que usa `set_config(..., true)` (equivale a `SET LOCAL`) y verifica que el usuario pertenezca a la empresa (184, T03). Al terminar la transacción el contexto desaparece: sin contexto la aplicación no ve ni escribe nada (T01).
- `app_empresa_id()` lee con `missing_ok` y solo convierte a UUID un texto con forma de UUID; un valor inválido da NULL, no un error (183, T02).
- Tipos de objeto de costo globales: visibles para todos, solo creables por migración; los de una empresa, solo para ella (186, T06, T07).
- Las llaves foráneas compuestas impiden referencias entre empresas incluso para el superusuario (146, 200, T05, T32).

## 4. Confirmación de documentos y contabilidad (D-032, D-034, D-051)

Ciclo del asiento (206–220): nace en **borrador** (un INSERT como contabilizado se rechaza, T37); al pasar a **contabilizado** se valida en un solo punto: periodo abierto tomado con `FOR SHARE` (el cierre toma el bloqueo exclusivo y espera, T41), al menos dos líneas con cargo y abono (209), cuadre en moneda funcional (212) y en moneda original cuando todas las líneas están en la misma (215), cuentas activas e imputables (198), anexo y centro de costo cuando la cuenta los pide (199) y de la misma empresa (200), importe en moneda extranjera y TC en líneas que no están en moneda funcional (213, 214). Contabilizado es inmutable: no se editan la cabecera ni las líneas, no se borra (217); se corrige con un único extorno generado por función (216, T39). La proyección es idempotente por `clave_idempotente` (206, T38).

Se eligió validar en la transición en lugar de un trigger diferido sobre las líneas (210): como las líneas solo cambian en borrador, validar al contabilizar es equivalente y da un error inmediato y legible.


Confirmar un documento es una sola transacción:

1. Validar la máquina de estados y los permisos.
2. Registrar los movimientos de plataforma (kárdex, costo).
3. Si Contabilidad está activa: llamar `contabilidad.contrato.proyectar(documento)` en la misma transacción. Contabilidad elige la plantilla vigente para el tipo de evento, valida periodo abierto, cuentas, anexos y cuadre, y guarda el asiento con su referencia al documento y al evento. Si falla, se revierte todo y el documento no se confirma.
4. Insertar los eventos en el outbox.
5. Commit.

Si Contabilidad no está activa, el paso 3 no ocurre y no queda deuda: al activarse se aplica la regla de fecha de corte (§6).

Solo Contabilidad es síncrona porque un documento confirmado sin asiento rompe el cierre (lección v31). Alertas, expediente, trazabilidad y reportes son asíncronos.

## 5. Eventos (outbox)

| Elemento | Regla |
|---|---|
| Publicación | El evento se inserta en `evento` en la misma transacción que el documento. Sin transacción propia. |
| Identidad | `id` UUID, `tipo`, `version_esquema`, `agregado_tipo`, `agregado_id`, `secuencia` por agregado, `empresa_id`, `ocurrido_en`. |
| Entrega | `evento_entrega` por suscriptor: estado (pendiente, procesado, error, descartado), intentos, último error, siguiente intento. Un despachador en segundo plano entrega con reintento exponencial. |
| Idempotencia | Llave única (`empresa_id`, `suscriptor`, `evento_id`) en `evento_entrega` (176). El suscriptor llama `evento_marcar_procesado` en la misma transacción que su efecto: si el efecto falla, la marca se revierte (179, T31). |
| Secuencia | `evento_publicar` asigna la secuencia por agregado con `INSERT … ON CONFLICT DO UPDATE` en `secuencia_agregado`, dentro de la transacción; siempre positiva (181, T31). |
| Cursor | `suscriptor_cursor` guarda la última secuencia procesada por agregado; un evento duplicado no tiene efecto y uno que salta una secuencia se rechaza con NX040 (180, T31). |
| Orden | Por agregado: un suscriptor no procesa la secuencia n+1 de un agregado si la n está pendiente o en error. Entre agregados no hay orden garantizado ni requerido. |
| Corrección | Nunca se edita un evento. Se emite uno compensatorio que referencia al original. |
| Esquema | Cada evento tiene un DTO Pydantic versionado en `CATALOGO_EVENTOS_v0.4.md`. Un cambio incompatible crea una versión nueva; los suscriptores aceptan las versiones vigentes. |
| Visibilidad | Pantalla de eventos en error por empresa; una alerta de plataforma si un evento pasa 24 h en error. |

## 6. Activación, desactivación y operación aislada (D-033)

| Situación | Regla |
|---|---|
| Activar un módulo con historia previa | Fecha de corte en `modulo_empresa.fecha_corte`: se cargan saldos iniciales a esa fecha. Un asiento automático de un documento anterior a la fecha de corte se rechaza (NX111), así no se duplican saldos y eventos (262, T44). |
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
- **Máquina de estados.** Relacional y versionada en `tipo_documento_transicion`; los cambios de estado solo ocurren por `documento_transicionar`, que verifica la transición, el permiso y, si se exige, un autorizador distinto con el mismo permiso (192, 194, T34). Permisos incompatibles en un mismo usuario se rechazan al asignarlos (193, T35).
- **Anulación y extorno.** Un documento confirmado no se edita ni se borra. Se anula con un evento compensatorio y Contabilidad genera el extorno.
- **Periodos.** Fecha operativa (cuándo ocurrió) y fecha contable (en qué periodo se registra). Si el periodo de la fecha operativa está cerrado, el asiento va al primer periodo abierto y el documento queda marcado.
- **Concurrencia.** Consumir o despachar bloquea la fila de `existencia` (lote, ubicación) con `SELECT ... FOR UPDATE`; el saldo no puede quedar negativo (restricción). Lo mismo con el saldo de un paquete.
- **Moneda.** Moneda funcional de la empresa; el documento guarda moneda, importe original y tipo de cambio de la fecha de la operación. Las diferencias de cambio de cuentas por cobrar y pagar van a resultados; nunca al costo.

## 8. Seguridad, auditoría y evidencia

- **Secretos.** Ninguna credencial en el repositorio; variables de entorno y gestor de secretos desde la fase 2.
- **Respaldo.** Desde la fase 2 hay respaldo diario y una prueba de restauración automatizada.
- **Auditoría.** `auditoria` registra origen (usuario, sistema, migración, tarea), usuario, empresa, tabla, registro, antes y después, la transacción (`xid8`) y la hora real (`clock_timestamp`). Con origen usuario exige usuario y empresa (187). El identificador da orden de inserción, no de commit; para ordenar por commit se usa la transacción (188). Solo se anexa (T47).
- **Evidencia.** `evidencia` y su archivo se guardan solo para anexar: sin edición ni borrado, con hash SHA-256, origen, usuario y versión. El sello de tiempo de un tercero (TSA) se evalúa en la fase 7.
- **Segregación de funciones.** Matriz de permisos incompatibles (quien registra no aprueba su propio ajuste, cierre de alerta, extorno o reapertura de OP). Las operaciones sensibles piden doble autorización.

## 9. Pruebas obligatorias (además de las de CLAUDE.md)

| Tipo | Qué asegura | Desde |
|---|---|---|
| Arquitectura | Una cabeza Alembic; todo modelo tiene migración; ningún SQL nombra tablas inexistentes; `import-linter` con contratos entre módulos; ningún repositorio escribe tablas de otro dueño | Fase 2 |
| Matriz de ediciones | Cada una de las siete ediciones (Confección, Textil, Manufactura, Comercial, Contable, Export, Enterprise) levanta y pasa su suite con los demás módulos apagados; activación y suspensión | Fase 2 |
| Motor de costos | Invariantes I1–I6 de `MODELO_DATOS_v0.4.md` §3 sobre los escenarios E1–E6 de `PRUEBAS_DISENO_v0.4.md`, más el control negativo (una duplicidad sembrada debe fallar) | Fase 2 |
| Eventos | Duplicados, desorden, caída a mitad de la entrega, reintentos y recuperación | Fase 2 |
| Invariantes | Partida doble; conservación de masa (kg y prendas) por lote, orden, O.S. y OP; costo acumulado en `movimiento_costo` = saldo de la 23 por OP | Fase 2 (partida doble) y 3 |
| Concurrencia | Dos consumos simultáneos del mismo lote; dos numeraciones simultáneas | Fase 2 |
| Restauración | Respaldo y restauración de una empresa | Fase 2 |
| Carga | Volúmenes por edición (P-33) | Fase 3 |

## 10. Migración desde la v31 (detalle en la fase 5)

Mapa de identificadores v31 → UUID por tabla; migración por fecha de corte con saldos (no se migra el detalle histórico de movimientos salvo lo que pida la trazabilidad); conciliación de saldos contables y de inventario antes de liberar; ensayo completo en copia y plan de reversión.

## 11. Base de datos de diseño ejecutada

`DDL_FASE2_v0.4.sql` se ejecuta de punta a punta en una base vacía de PostgreSQL 16.15 (55 tablas, 30 triggers, 50 políticas, 47 tablas con RLS forzada) y `pruebas_diseno/pruebas_ddl_v04.py` corre 55 pruebas como `nexia_app`, incluidas cinco con dos sesiones concurrentes reales (T41, T48–T51) (251, 265). Resultados en `RESULTADOS_PRUEBAS_v0.4.md`.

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
