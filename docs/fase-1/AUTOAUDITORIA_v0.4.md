# Autoauditoría de consistencia · v0.4

Generada por `pruebas_diseno/autoauditoria_v04.py` sobre los documentos, el DDL, la base `nx04_pruebas` y los resultados de las pruebas. Termina con error si un control falla.

| N.° | Control | Resultado | Detalle |
|---|---|---|---|
| 1 | Los 12 entregables existen | Conforme | 12 de 12 |
| 2 | Versiones anteriores conservadas | Conforme | 12 archivos de v0.1 a v0.3 presentes |
| 3 | Una fila por cada observación 141–270 | Conforme | 130 filas, 130 distintas |
| 4 | Una fila por cada parcial de R1 (incluye la 78 reconsiderada) | Conforme | 49 de 49 |
| 5 | Toda prueba citada en los documentos existe y pasa | Conforme | 55 citadas, todas pasan (55/55 en total) |
| 6 | Todo objeto del DDL citado existe en el DDL | Conforme | 57 citados, todos presentes |
| 7 | Invariantes I1–I14 definidas en el modelo y con evidencia en pruebas | Conforme | 14 de 14 |
| 8 | Decisiones citadas existen en DECISIONES_v0.4 | Conforme | todas presentes |
| 9 | Pendientes citados existen en PENDIENTES_v0.4 | Conforme | todos presentes |
| 10 | Archivos citados existen en el repositorio | Conforme | 23 citados |
| 11 | Cifras del esquema iguales a la base ejecutada | Conforme | 55 tablas, 30 triggers, 50 políticas, 47 tablas con RLS forzada |
| 12 | Número de pruebas igual en todos los documentos | Conforme | 55 pruebas |
| 13 | Siete ediciones iguales en DDL y modelo (D-044) | Conforme | DDL 7, modelo 7 |
| 14 | Ningún documento v0.4 remite a un v0.3 como vigente | Conforme | sin referencias vigentes a v0.3 |
| 15 | Caso integral: todas las conciliaciones cuadran | Conforme | 16 controles en 'Cuadra' |
| 16 | Resumen de la respuesta igual a sus filas | Conforme | 147 A, 32 PA, 0 R, 0 PN en 179 filas |

Resultado: todos los controles conformes.
