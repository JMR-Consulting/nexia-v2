# Pruebas de diseño · v0.4

Reemplaza a `PRUEBAS_DISENO_v0.3.md`. En la v0.3 los escenarios se probaron con una simulación en Python; en la v0.4 se prueban **contra el DDL ejecutado en PostgreSQL 16**, conectados como el rol de la aplicación. La simulación de la v0.3 se conserva como antecedente.

## Suites

| Suite | Archivo | Base | Qué prueba | Resultado |
|---|---|---|---|---|
| Restricciones, seguridad, concurrencia | `pruebas_diseno/pruebas_ddl_v04.py` | `nx04_pruebas` | 55 pruebas T01–T56 sobre RLS, FK compuestas, libro de costos, kárdex, eventos, documentos, permisos, asientos, plantillas, módulos y concurrencia real | 55 de 55 pasan |
| Caso integral hilo → FOB | `pruebas_diseno/caso_integral_v04.py` | `nx04_caso` | 15 pasos en dos periodos con diario, mayor, balance, kárdex, libro de costos y 15 conciliaciones | Todas cuadran |
| Simulación v0.3 (antecedente) | `pruebas_diseno/simulacion_costos.py` | — | Invariantes I1–I6 sin base de datos | Se mantiene |

Ejecución: `python pruebas_ddl_v04.py` y `python caso_integral_v04.py` desde `docs/fase-1/pruebas_diseno/` (requieren PostgreSQL 16 local y psycopg2). Ambas terminan con código distinto de cero si algo falla. Resultados en `RESULTADOS_PRUEBAS_v0.4.md` y `CASO_INTEGRAL_CONTABLE_v0.4.md`.

## Escenarios de D-044 y lo pedido en R2 (242–251)

| Esc. | Escenario | v0.4 lo prueba con | Queda para la fase 3 |
|---|---|---|---|
| E1 (242) | Grupo con varias OP: cierre, venta, consolidación | Caso integral: G-01 con OP-001, OP-002 y sus terminados; cierre de OP y O.S., dos embarques, consolidado calculado (I3, I4); T21 congela la pertenencia al cerrar el padre; T22 consolida | Reasignación de una OP entre grupos con pertenencia versionada y consolidación de más de dos niveles |
| E2 (243) | Partida compartida: sobreconsumo y concurrencia | Caso integral (P-001 abastece a dos OP por fracción); T12 sobreconsumo; T48 dos transferencias simultáneas; T49 dos consumos simultáneos | — |
| E3 (244) | OP con varias partidas: devolución y revalorización | T13 (una OP recibe de dos orígenes con composición por componente); caso paso 13 revaloriza una partida ya consumida y vendida | Devolución de tela de la OP a la partida |
| E4 (245) | Taller sin Textil ni Contabilidad | T46: empresa B con solo Confección; derechos efectivos; costo del servicio sin asientos; T23 material ajeno a valor cero | Flujo completo de la edición Confección |
| E5 (246) | Propia, tercerizada y mixta sin doble costeo | Caso: OP-001 tercerizada (O.S. transitoria en cero) y OP-002 en planta; MOD y CIF por minutos | Unicidad (paquete, operación) en el DDL de Manufactura (D-054) |
| E6 (247) | Consolidación con ventas, pérdidas, devoluciones y reapertura | Caso: ventas parciales, retazos y segundas; T18 reapertura autorizada; T20 compensación que el destino ya no puede devolver | Devoluciones de venta en el consolidado |
| 248 | Repetir una conformidad sin segundo efecto | T10, T11 | — |
| 249 | Consolidación contra resultado independiente y ciclos | T22 y caso (suma independiente); T21 y T50 ciclos | — |
| 250 | Material ajeno valorizado | T23 | — |
| 251 | Migración limpia en PostgreSQL 16 y pruebas de restricciones y concurrencia | Cada corrida crea la base desde cero; T48–T51 y T41 con dos sesiones | — |

## Invariantes y su evidencia

| Invariante | Pruebas |
|---|---|
| I1 transferencias suman cero | T13; caso |
| I2 incurrido = objetos + vendido | Caso |
| I3 consolidado = Σ hijos | T22; caso |
| I4 consolidación sin movimientos | T22 |
| I5 material ajeno sin valor | T23 |
| I6 balance físico de la partida | Caso (balance físico por lote) |
| I7 un solo reconocimiento económico | T10, T11; caso |
| I8 saldo transferible suficiente | T12, T20, T48 |
| I9 kárdex, libro y contabilidad concilian | T27, T28; caso |
| I10 compensación limitada | T19, T20 |
| I11 aislamiento multiempresa | T01–T07, T32 |
| I12 atomicidad de efectos obligatorios | T08, T27, T31 |
| I13 O.S. en cero al cierre | T17; caso |
| I14 elegibilidad NIC 2 | T14; caso (capacidad ociosa) |
