# Autoauditoría · v0.5

Generada por `pruebas_diseno/autoauditoria_v05.py` sobre los documentos, el DDL, la base `nx05_pruebas`, `resultados_v05.json` y el resultado del caso. Termina con error si un control falla. Los controles de esta autoauditoría se numeran C01…; los pasos conciliados del caso integral se numeran CI-1…CI-26 en su propio documento (359).

## 1. Controles de consistencia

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

## 2. Matriz semántica de cobertura (357)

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

## 3. Evidencia por invariante (358)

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
