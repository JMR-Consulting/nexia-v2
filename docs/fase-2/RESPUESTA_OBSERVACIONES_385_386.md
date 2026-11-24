# Respuesta a las observaciones 385 y 386 (DDL v0.9)

Rama `fase2-desarrollo`. Responde a la instrucción del 24/11/2026, archivada en `docs/fase-1/revisiones/R4_2026-11-24_continuidad_385_386.md`. El archivo recibido termina cortado en la sección 4.4 («Cost…»), así que no conozco el resto de la instrucción. Lo que figura hasta ese punto está atendido; lo que falta debe reenviarse.

## Resultado

Todo se ejecutó en PostgreSQL 16.15 como `nexia_app`.

| Prueba de aceptación pedida | Resultado |
|---|---|
| Las 119 pruebas de diseño anteriores, con sus exigencias | Pasan, sobre copias `_v09`. La lista de adaptaciones está más abajo. |
| T121 y T122 | Pasan. Diseño completo: **121 de 121**, en dos corridas |
| Backend | **145 de 145**: las 131 anteriores, 1 nueva sobre la fuente del asiento manual y 13 de las pantallas nuevas de usuarios y permisos |
| Concurrencia y aislamiento multiempresa | Cubiertos en T121 (registro concurrente de la misma operación; fuente de EA invisible desde EB) y T120 (declaraciones concurrentes) |
| Alembic = DDL v0.9 | `test_migraciones_equivalencia` pasa, byte a byte y por catálogo |
| Caso integral de 26 pasos contra el oráculo | `caso_integral_v09.py`: sin diferencias. 17 operaciones fuente registradas por los módulos dueños; las 3 acumulaciones coinciden con su fuente en tipo e identificador |
| GitHub Actions | En verde con este commit |
| Frontend | Compila. Prueba funcional `frontend/pruebas_funcionales/recorrido.py`: 21 pantallas sin error, más un rol creado desde la interfaz y el rechazo de un permiso sensible mostrado en pantalla |
| Suites anteriores sobre su propio DDL | v0.8: 119 de 119; v0.7: 117 de 117. No se modificaron |

## 385 · Autenticidad de la fuente económica

**Diseño.** La fuente de una línea es una operación que registra el **módulo dueño, con su propio rol de base de datos**. Ya no es un UUID que envía el cliente.

| Requisito | Cómo se cumple | Prueba |
|---|---|---|
| Existencia real de la operación | `documento_linea.fuente_id` tiene clave foránea a `operacion_fuente`. Un UUID que no esté registrado se rechaza (NX129). La plataforma no lee las tablas de los módulos; cada módulo comprueba su propio registro antes de registrar la fuente. | T121: UUID inventado → NX129; registro inexistente en la tabla del módulo → NX129 |
| Empresa, módulo dueño, tipo e identidad | La función que declara la línea exige cuatro cosas: la fuente es de la empresa (RLS), es de ese mismo documento, su módulo es el dueño del tipo y su tipo es el declarado. El trigger de `operacion_fuente` exige que el documento sea del módulo. | T121: fuente de otro documento, otro tipo declarado, Contabilidad sobre un documento de Almacenes → NX129 |
| Un UUID arbitrario no duplica operaciones | El identificador lo genera la base y descarta cualquier valor enviado. `(empresa, módulo, tipo, referencia)` es único. La misma fuente no se declara dos veces para el mismo efecto (v0.8). | T121: el módulo intenta imponer el identificador y la base genera otro; el mismo registro dos veces → NX128 |
| Registro solo por mecanismos del módulo | Hay un rol sin login por módulo (`nexia_mod_<módulo>`) y solo ese rol tiene INSERT sobre `operacion_fuente`. El trigger exige que `current_user` sea el rol del módulo que figura en la fila, y ese rol solo actúa a través de las funciones del módulo, que se ejecutan como su dueño. La aplicación no puede insertar fuentes. | T121: INSERT directo de la aplicación → privilegio; el rol de Compras intenta registrar una operación de Almacenes → NX129 |
| Independencia de módulos | `operacion_fuente` es una tabla de plataforma, sin claves foráneas hacia tablas de los módulos. Cada módulo escribe solo con su rol, y la referencia es la clave de su propio registro. | Diseño; T61 (privilegios por rol) |
| Trazabilidad y auditoría | Usuario y fecha los pone la base. La tabla es inmutable (UPDATE y DELETE sin privilegio y bloqueados por trigger) y tiene un trigger de auditoría. | T121: usuario real registrado; 1 fila de auditoría por fuente; UPDATE y DELETE rechazados |
| No trasladar el problema a otra tabla | El registro no acepta identificadores del cliente y no puede insertarlo la aplicación, sino solo el rol del módulo dueño desde sus funciones. Cada función verifica su registro operativo y el permiso del usuario. Una tabla de fuentes con INSERT para la aplicación habría trasladado el problema; esta no lo hace. | T121 |
| Concurrencia | Si dos sesiones registran la misma operación, la segunda espera al índice único y se rechaza (NX128); queda una sola fuente. Un documento ya confirmado no admite fuentes nuevas (NX124). | T121 |

**Contabilidad** ya tiene su función real en el DDL, `contabilidad_fuente_asiento_manual`, propiedad de `nexia_mod_contabilidad`. La API la usa en cada asiento manual, y la prueba de integración `test_la_linea_economica_nace_de_la_operacion_fuente_de_contabilidad` verifica la fuente, el usuario y la línea.

**Los demás módulos** no se implementan en la fase 2. Las pruebas instalan, solo en la base de prueba, un equivalente mínimo por módulo (`fuentes_v09.py`): una tabla operativa y una función propiedad del rol del módulo. Es lo que cada módulo hará en su propia migración. Nada de ese andamiaje está en el DDL.

## 386 · Correspondencia integral de la fuente de costos

**Evidencia directa: la v0.8 comparaba solo el identificador, y además se saltaba el control cuando la operación no tenía fuente:**

```sql
IF x.efecto = 'costo' AND v_fuente IS NOT NULL AND v_fuente <> x.fuente_id THEN
```

Era el defecto señalado: un mismo UUID con otro tipo de fuente pasaba, y una acumulación con fuente NULL no se controlaba.

**Corrección en v0.9.** Para toda acumulación se compara la fila completa, con una comparación segura frente a NULL:

```sql
IF x.efecto = 'costo' AND v_tipo = 'acumulacion' AND (v_fuente_tipo, v_fuente) IS DISTINCT FROM (x.fuente_tipo, x.fuente_id) THEN … NX128
```

Aquí `x.fuente_tipo` es el tipo de la operación fuente registrada. El control solo aplica a las acumulaciones porque las transferencias, distribuciones, ventas y bajas no tienen fuente: las calcula el motor (D-083).

**T122:**
1. La comparación de fila da «distinta» con otro tipo, «distinta» con NULL frente a un tipo e «igual» con el mismo tipo y el mismo id.
2. Una línea que declara la fuente `compra:<id>` con una acumulación registrada como `conformidad:<el mismo id>` se rechaza al commit (NX128). El rollback es completo: 0 filas nuevas en documentos, fuentes, líneas y costos.
3. Con el mismo tipo y el mismo id, el documento confirma.

## Adaptaciones de pruebas anteriores

Todas en copias `_v09`; ninguna rebaja una exigencia.

| Prueba | Adaptación | Motivo |
|---|---|---|
| Todas las que declaran líneas (T69, T102, T103, T107–T109, T119, T120) | `declarar` registra primero la operación fuente por el módulo y usa el identificador que genera la base | 385 |
| T102 y el ayudante `acumular` | La acumulación usa la operación registrada para su línea (tipo e id) | 385, 386 |
| T120 | «La misma operación fuente en otro documento» se rechaza ahora por fuente de otro documento (NX129), antes de llegar al duplicado (NX128). La carrera de duplicados pasa a dos líneas del mismo documento, y la del registro de la operación a T121. | 385: control más temprano y más estricto |
| T61 | El texto del resultado cuenta los roles `nexia_*` (ahora incluye los de módulo). La aserción no cambia: ninguno tiene BYPASSRLS ni superusuario, y la tabla de andamiaje tiene RLS forzada como cualquier otra. | Los roles de módulo son nuevos |

## Desarrollo de la fase 2 (§4.1, núcleo administrativo)

| Funcionalidad | Backend | Pantalla |
|---|---|---|
| Catálogo de permisos funcionales | `GET /api/seguridad/permisos` | Lista desplegable en «Roles y permisos» |
| Usuarios de la empresa con sus roles | `GET /api/seguridad/usuarios` | «Usuarios» (captura 08) |
| Asignación de roles | `POST /api/seguridad/usuarios/{id}/roles`: sin autoasignación y con aprobación para los roles sensibles | «Usuarios» |
| Roles y permisos (24/11) | Listar, crear y otorgar | «Roles y permisos» (captura 07) |

## Pendiente

- Recibir el resto de la instrucción, cortada en §4.4.
- Observación 382: regenerar el caso integral con el motor de plantillas. Es el siguiente frente en Contabilidad.
- P-23: plan contable definitivo, decisión del contador responsable.
