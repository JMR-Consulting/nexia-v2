# Resultados de pruebas · v0.4

Ejecución real, no simulada: 2026-11-23 21:59:13 · PostgreSQL 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1) on x86_64-pc-linux-gnu, compiled by gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, 64-bit · duración 3.8 s.

Procedimiento: `pruebas_diseno/pruebas_ddl_v04.py` borra y crea la base aislada `nx04_pruebas`, ejecuta `DDL_FASE2_v0.4.sql` completo con `ON_ERROR_STOP`, siembra dos empresas (A: Enterprise; B: taller con solo Confección) y corre cada prueba conectado como `nexia_app` (sin BYPASSRLS). Las pruebas de concurrencia abren dos conexiones reales en hilos sincronizados con una barrera. Una prueba "pasa" cuando la base acepta lo válido y rechaza lo inválido con el código de error esperado (NXnnn propios o la restricción de PostgreSQL nombrada).

## Ejecución del DDL

| Control | Resultado |
|---|---|
| DDL completo sobre base vacía de PostgreSQL 16 | Ejecuta sin errores |
| Objetos creados | 55 tablas, 30 triggers, 50 políticas RLS, 47 tablas con RLS forzada, 1 vista, funciones del motor con dueño `nexia_motor` |
| Tablas con comentario de capa y módulo | 55 de 55 |

## Pruebas

**55 de 55 pasan.**

| Prueba | Observaciones | Qué verifica | Resultado | Detalle |
|---|---|---|---|---|
| T01 | 182, 183 | Sin contexto la aplicación no ve ni escribe filas | PASA | rechazado: row-level security |
| T02 | 183 | Contexto con texto no UUID no lanza error de conversión y no da acceso | PASA | app_empresa_id() = NULL, 0 filas |
| T03 | 184 | set_contexto rechaza un usuario que no pertenece a la empresa | PASA | rechazado: NX001 |
| T04 | 256 (I11), 182 | Usuario de A no ve datos de B ni escribe con empresa_id de B | PASA | rechazado: row-level security |
| T05 | 146, 200 | FK compuesta impide referenciar un almacén de otra empresa (aun como superusuario) | PASA | violación de FK compuesta |
| T06 | 154, 186 | Tipo de objeto de otra empresa no se ve ni se puede usar | PASA | NX050 y tipo invisible para A; 8 tipos globales visibles |
| T07 | 186 | La aplicación no crea tipos globales | PASA | rechazado: row-level security |
| T08 | 185, 257 (I12) | La aplicación no escribe directo en el libro de costos ni en existencias | PASA | rechazado: permission denied; rechazado: permission denied |
| T10 | 142, 248, 252 (I7) | Repetir la misma conformidad no genera un segundo efecto económico | PASA | misma operación; saldo 1,000 (no 2,000) |
| T11 | 252 (I7) | La misma fuente con otra clave no se reconoce dos veces | PASA | rechazado: operacion_costo_fuente_uq |
| T12 | 141, 253 (I8) | Transferencia mayor al saldo disponible se rechaza | PASA | rechazado: NX068 |
| T13 | I1, 158 | Transferencia de la composición por componente suma cero | PASA | partida 1,300 → OP 780 + OP 520; partida en 0; composición material/servicio conservada |
| T14 | 259 (I14) | Un componente no capitalizable (capacidad ociosa) no entra a un objeto de costo | PASA | rechazado: NX062 |
| T15 | 153 | El grupo de producción no recibe transferencias (solo consolida) | PASA | rechazado: NX063 |
| T16 | 160 | Un objeto cerrado no acepta costos | PASA | rechazado: NX061 |
| T17 | 258 (I13) | La O.S. transitoria no cierra con saldo; cierra en cero tras transferir | PASA | rechazado: NX052; luego cierra con saldo 0 |
| T18 | 160, 80 | Reapertura solo por función con autorizador distinto | PASA | rechazado: NX051; rechazado: NX053; con autorizador U2 se reabre |
| T19 | 149, 255 (I10) | Compensación autorizada, exacta y una sola vez | PASA | rechazado: NX073; compensada a 0; rechazado: operacion_costo_compensa_uq |
| T20 | 149, I8 | No se compensa una transferencia cuyo destino ya consumió el costo | PASA | rechazado: NX074 |
| T21 | 151, 152, 153 | Jerarquía: tipos válidos, sin ciclos y congelada al cierre del padre | PASA | rechazado: NX055; rechazado: NX057; rechazado: NX054 |
| T22 | I3, I4, 249 | Consolidado del grupo = suma de sus OP, calculado sin movimientos | PASA | consolidado 1,000 = 700 + 300; movimientos antes = después |
| T23 | 163, 164, 250 (I5) | Material ajeno: no se valoriza y exige propietario | PASA | rechazado: NX081; rechazado: lote_check; ingreso a valor 0 aceptado |
| T24 | 165, 166 | Ubicaciones coherentes con el tipo de movimiento | PASA | rechazado: movimiento_inventario_check; rechazado: movimiento_inventario_check |
| T25 | 167 | Conversión de unidad histórica por ítem | PASA | factores 0.5 y 0.6 según fecha; rechazado: NX080 |
| T26 | 162, 170 | Salida total sin residuo monetario; salida parcial conserva su costo histórico | PASA | salidas 33.33 + 66.67 = 100.00; existencia 0 kg y S/ 0.00 |
| T27 | 171, 254 (I9) | Un consumo valorizado sin su movimiento de costo no se confirma | PASA | rechazado: NX086 |
| T28 | 171, I9 | Un lote de producto en proceso se valoriza en el libro de costos, no en el kárdex | PASA | rechazado: NX087 |
| T29 | 172 | Compensación de un ingreso limitada a lo registrado | PASA | 6 + 4 compensados; rechazado: NX084 al intentar 6 + 5; existencia en S/ 0.00 |
| T30 | 161, 169 | Existencia insuficiente se rechaza | PASA | rechazado: NX082 |
| T31 | 179, 180, 181 | Secuencia transaccional, duplicado sin efecto, faltante detectado y efecto atómico con la marca | PASA | secuencias 1,2,3; rechazado: NX040; duplicado ignorado; tras fallar el efecto, la entrega sigue pendiente |
| T32 | 175, 176, 177 | Eventos y entregas no cruzan empresas (FK compuestas) | PASA | entrega y compensación hacia otra empresa rechazadas por FK compuesta |
| T33 | 128, 189, 190, 191 | Numeración, serie obligatoria, número positivo, moneda con TC y documento confirmado no editable | PASA | rechazado: NX036; números [1, 2]; rechazado: NX031; rechazado: NX030; rechazado: documento_numero_check |
| T34 | 192, 194 | Transiciones solo por la máquina de estados, con permiso y autorizador distinto | PASA | rechazado: NX002; rechazado: NX035; rechazado: NX033; rechazado: NX034; anulación con U2 aceptada |
| T35 | 193 | No se asignan permisos incompatibles a un mismo usuario | PASA | NX010: registrar y aprobar ajustes en el mismo usuario |
| T36 | 198, 199, 200, 209, 210, 212 | Validaciones al contabilizar: cuadre, mínimo de líneas, cuenta imputable, anexo y centro de costo | PASA | rechazado: NX103; rechazado: NX102; rechazado: NX104; rechazado: NX105; rechazado: NX106; rechazado: NX107 |
| T37 | 211, 217 | El asiento nace en borrador y contabilizado es inmutable | PASA | rechazado: NX110; rechazado: NX113; rechazado: NX112; rechazado: NX100 |
| T38 | 206 | La proyección contable es idempotente | PASA | misma clave → un solo asiento |
| T39 | 216, 61 | Extorno único, inverso y nunca de sí mismo | PASA | original extornado, neto 0 en 633301; rechazado: NX116 |
| T40 | 218, 219, 220 | Periodo válido, fecha dentro del periodo y periodo cerrado bloquea | PASA | rechazado: periodo_contable_periodo_check; rechazado: asiento_check; rechazado: NX101 |
| T41 | 220 | Cierre de periodo concurrente con una contabilización: el cierre espera y luego bloquea | PASA | orden ['contabilizado', 'cerrado']; luego rechazado: NX101 |
| T42 | 202, 203, 205, 207, 268 | Plantillas: DSL cerrado, cuenta fija, vigencias, inmutabilidad y ambigüedad | PASA | rechazado: plantilla_linea_check; rechazado: plantilla_version_empresa_id_plantilla_id_vigencia_excl; rechazado: NX090; rechazado: NX093; DSL libre rechazado |
| T43 | 208 | Asiento automático exige evento y versión de plantilla | PASA | rechazado: asiento_check |
| T44 | 262 | Frontera de corte: no se proyecta un documento anterior a la activación de Contabilidad | PASA | rechazado: NX111 |
| T45 | 263, 35 | Un módulo con documentos abiertos no se suspende sin cierre forzado motivado | PASA | rechazado: NX020; rechazado: NX021 |
| T46 | 245, 260, 261 | Taller con solo Confección: opera sin Textil ni Contabilidad | PASA | derechos {'confeccion': True, 'textil': False, 'contabilidad': False, 'costos': True, 'inventario': True}; costo del servicio 4,000 sin asientos |
| T47 | 187, 188 | Auditoría con origen, transacción y solo anexar | PASA | origen usuario, usuario U1, transacción registrada; rechazado: permission denied |
| T48 | 141, 243 (I8) | Dos transferencias simultáneas de 60 sobre un saldo de 100: una se rechaza | PASA | una pasa, otra NX068; saldo final 40 |
| T49 | 169, 243 | Dos consumos simultáneos de 60 kg sobre 100 kg: uno se rechaza | PASA | uno pasa, otro NX082; quedan 40 kg |
| T50 | 152 | Dos sesiones crean A→B y B→A al mismo tiempo: no se forma el ciclo | PASA | una pasa, la otra NX057 (bloqueo consultivo por empresa) |
| T51 | 128 | Dos confirmaciones simultáneas obtienen números distintos y consecutivos | PASA | números [1, 2] |
| T52 | 213, 214, 215 | Moneda extranjera: importe ME y TC por línea; cuadre en moneda original | PASA | rechazado: NX108; rechazado: NX109 |
| T53 | 269 | Distribución exige base positiva por destino | PASA | rechazado: NX067 |
| T54 | 160 | Un periodo de costos cerrado no admite operaciones | PASA | rechazado: NX060 |
| T55 | 174, 103 | Evidencia y archivos solo se anexan; conteo físico registrable | PASA | rechazado: NX003; rechazado: sha256_check; conteo creado |
| T56 | 196, 197 | Jerarquía de cuentas: el padre es prefijo y de menor nivel; nivel = dígitos | PASA | rechazado: cuenta_check; nivel 6 calculado |

## Caso integral

`pruebas_diseno/caso_integral_v04.py` sobre la base `nx04_caso`: 15 pasos, dos periodos, 15 conciliaciones. Resultado: **todas las conciliaciones cuadran** (detalle en `CASO_INTEGRAL_CONTABLE_v0.4.md`).

## Lo que no se ejecutó

| Tema | Motivo | Cuándo |
|---|---|---|
| Motor de plantillas que evalúa `plantilla_linea` | Es código de la fase 2; en el caso los asientos se arman según la matriz y la base valida su contenido | Fase 2 |
| Tablas de Manufactura (orden de corte, paquete, segunda, presupuesto, liquidación) y la unicidad (paquete, operación) de D-054 | Su DDL se emite antes de la fase 3 | Fase 3 |
| Pruebas de carga | Faltan los volúmenes de referencia (P-33) | Fase 3 |
| Matriz completa de las siete ediciones en CI | Se arma con los módulos reales; hoy se prueba el caso extremo del taller sin Textil ni Contabilidad (T46) | Fase 2 |
| Plantillas de diferencia negativa, devolución de venta, reversión de deterioro, anticipos y maquila contable | Definidas en la matriz; sus módulos son de fases 3 a 6 | Fases 3–6 |
| Restauración de respaldo | Requisito de infraestructura de la fase 2 | Fase 2 |
