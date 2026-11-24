# Respuesta al cierre definitivo de R4: observaciones 383 y 384

Rama `fase2-desarrollo`, DDL v0.8. Responde a la instrucción del 24/11/2026, archivada en `docs/fase-1/revisiones/R4_2026-11-24_cierre_definitivo_383_384.md`. Las respuestas anteriores de R4 se conservan sin cambios.

## Resultado

Todo se ejecutó en PostgreSQL 16.15 como `nexia_app`, el rol de la aplicación sin privilegios administrativos.

| Verificación pedida | Resultado |
|---|---|
| T119 y T120 | Pasan las dos |
| Regresión de diseño T01–T118 | 117 de 117. Con T119 y T120, **119 de 119**, en dos corridas seguidas |
| Backend | **113 de 113** (87 de la entrega verificada y 26 agregadas después) |
| Alembic = DDL | `test_migraciones_equivalencia` compara byte a byte y por catálogo contra `DDL_FASE2_v0.8.sql`: pasa |
| Caso integral y oráculo | `caso_integral_v08.py`: 26 pasos, sin diferencias, coincide con el oráculo. Las líneas de OS y FE se declaran por función: ingresos propios declarados, salidas y traslados al motor, lotes del libro de costos sin valor en kárdex y acumulaciones con su fuente. |
| Suites anteriores sobre su propio DDL | v0.7: 117 de 117. v0.6: 105 de 105. No se modificaron. |

## 383 · Integridad de las líneas económicas (crítica)

Nueva columna `documento_linea.valorizacion`, obligatoria. Su valor dice explícitamente cómo se valoriza la línea:

| Valor | Significado | Cantidad | Importe |
|---|---|---|---|
| `declarada` | El documento fija el importe | Obligatoria en kárdex | Obligatorio; **0 es válido** |
| `motor` | El motor de valoración calcula el importe: salidas al costo, transferencias, distribuciones, ventas y bajas | Obligatoria en kárdex | Debe ser NULL; se verifica el valor que calculó el motor |
| `sin_valor` | Kárdex físico de un lote ajeno (material del cliente) o del libro de costos | Obligatoria | Debe ser NULL; el kárdex debe registrar 0 |

**Restricciones al declarar (CHECK):**
- Kárdex con cantidad.
- `declarada` si y solo si hay importe. Así, un importe NULL nunca se confunde con cero.
- Costo solo como `declarada` o `motor`.
- Asiento solo como `declarada`, con importe mayor que 0.

**Verificaciones al confirmar** (`tg_documento_efectos`, NX126):
- Material ajeno o lote del libro de costos solo como `sin_valor`, con kárdex 0. Así no se capitaliza.
- Lote propio valorizado nunca como `sin_valor`.
- Un ingreso no se deja al motor.
- Una acumulación de costo no se deja al motor.

Siguen vigentes las comparaciones de cantidad e importe contra el efecto (NX122) y el rollback completo.

**T119:**
- 7 declaraciones incompletas o incoherentes, todas rechazadas al declarar.
- Cero informado frente a otro valor en kárdex: NX122.
- Cero informado igual al kárdex (muestra sin costo): confirma.
- Material del cliente declarado como valorizado, aun con importe 0: NX126.
- Lote propio declarado sin valor: NX126.
- Ingreso propio dejado al motor: NX126.
- Material del cliente sin valor: confirma con kárdex 0, existencia en 0 y ningún asiento.
- Salida al motor que declara 4 kg y mueve 3: NX122.
- Salida al motor de 4 kg: confirma con el valor que calculó el motor (40.00).
- Acumulación de servicio dejada al motor: NX126.

Cada rechazo al confirmar deja 0 filas (líneas, kárdex, costo, asiento y transición) y el documento en borrador.

## 384 · Autorización de la fuente económica (alta, bloqueante)

**Cambios:**
- Se revoca INSERT, UPDATE y DELETE sobre `documento_linea` a `nexia_app`. Las líneas solo se declaran con `documento_linea_declarar`, una función SECURITY DEFINER del motor.
- Columnas nuevas: `fuente_tipo` (con el formato `módulo.operación`), `fuente_id` y `registrado_por`. Las asigna la función con el usuario real.
- Restricción única `(empresa_id, efecto, fuente_tipo, fuente_id)`: una operación fuente da un solo efecto de cada clase, en un solo documento.

**Controles de `documento_linea_declarar`:**

| Control | Rechazo |
|---|---|
| Documento visible solo en la empresa de la sesión | NX127 |
| El módulo que declara es el dueño del tipo de documento | NX125 |
| El módulo está habilitado a la fecha del documento | NX125 |
| El tipo declara ese efecto | NX125 |
| La fuente pertenece al espacio de nombres del módulo | NX125 |
| El usuario tiene el permiso de la transición que confirma el documento | NX011 |
| Línea o fuente duplicada (también entre sesiones concurrentes) | NX128 |

El trigger de la tabla mantiene dos reglas: solo se declara con el documento en borrador o dentro de la transacción que lo confirma, y nada se modifica después (NX124, con FOR SHARE frente a la confirmación concurrente).

**Fuente de los costos:** al confirmar, la operación de costo debe registrar la misma fuente que declaró su línea (NX128). Esto impide atribuir una línea a otra operación.

**Independencia de módulos:** cada módulo declara solo en sus propios documentos y con sus propias fuentes. No lee tablas de otro módulo (D-013).

**T120:**
- Usuario autorizado: declara; quedan registrados su usuario y la fuente.
- Usuario sin el permiso de confirmar: NX011.
- Módulo que no es dueño: NX125.
- Fuente de otro módulo: NX125.
- Documento de otra empresa: NX127.
- Efecto no declarado por el tipo: NX125.
- INSERT, UPDATE y DELETE directos: rechazados por privilegio.
- La misma fuente en otro documento: NX128.
- La misma línea dos veces: NX128.
- Costo acumulado con una fuente distinta de la declarada: NX128 al commit, con 0 filas.
- Módulo dueño suspendido: NX125.
- Concurrencia:
  - La misma fuente en dos documentos a la vez: la segunda sesión espera y se rechaza (NX128); queda una sola línea.
  - Declaración frente a confirmación, línea primero: la confirmación espera y se rechaza (NX120).
  - Declaración frente a confirmación, confirmación primero: la declaración espera y se rechaza (NX124).

## Adaptaciones de pruebas anteriores

Todas se hicieron en copias `_v08`. Las suites v0.6 y v0.7 siguen intactas y pasando. Ninguna adaptación oculta un defecto.

| Prueba | Adaptación | Motivo |
|---|---|---|
| T69, T102, T103, T107–T109 | `declarar` llama a la función, con valorización y fuente | 384: la aplicación ya no escribe la tabla |
| T102 | La acumulación usa la fuente declarada en su línea, en lugar de una aleatoria | 384: costo y línea deben coincidir en su fuente |
| T107 | «Cambiar una línea» se rechaza ahora por privilegio y no por el trigger (NX124) | 384: barrera más estricta |
| Semilla EA | Se habilita Almacenes, que la edición Enterprise incluye (`edicion_modulo`) | 384 exige el módulo dueño habilitado; la semilla lo omitía porque nada lo verificaba |
| Backend, asiento manual | La línea del total se declara después de registrar el asiento, en la misma transacción | Así el rechazo por permiso o por suspensión sigue siendo el del asiento; las pruebas de la API no cambian |

## Entregables

- `docs/fase-1/DDL_FASE2_v0.8.sql`
- `docs/fase-1/DDL_FASE2_v0.7_a_v0.8.diff` (173 líneas)
- `docs/fase-1/pruebas_diseno/pruebas_r4_cierre_v08.py` (T119, T120)
- `pruebas_ddl_v08.py` y las copias `_v08`
- `resultados_v08.json`
- `RESULTADOS_PRUEBAS_FASE2.md`, actualizado y sin recortes
- `backend/migrations/sql/0001_esquema_fase2.sql`, igual a v0.8
- `CHECKLIST_FASE2.md` y `AVANCE_FASE2.md`

También se regeneró el diccionario de datos (`DICCIONARIO_FASE2_v0.8.md`), porque cambió `documento_linea` y la regla «esquema primero» lo exige.

## Condición de fusión

Las observaciones 383 y 384 están implementadas y probadas, sin regresiones. La fusión a `main` queda a la espera de la autorización final; no se fusionó. La observación 382 sigue abierta como condición para cerrar la fase 2.
