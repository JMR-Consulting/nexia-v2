# Pruebas de diseño · v0.5

Reemplaza a `PRUEBAS_DISENO_v0.4.md` (historial). Todo se prueba contra el DDL ejecutado en PostgreSQL 16, conectado como el rol de la aplicación con sesión autenticada. Las 55 pruebas de v0.4 se conservan como regresión.

## 1. Suites

| Suite | Archivo | Base | Qué prueba | Resultado |
|---|---|---|---|---|
| Restricciones, seguridad, concurrencia | `pruebas_diseno/pruebas_ddl_v05.py` (regresión T01–T56) y `pruebas_diseno/pruebas_r3_v05.py` (T57–T96) | `nx05_pruebas` | 95 pruebas: RLS y contexto, identidad, privilegios, aprobaciones, módulos, documentos, eventos, libro de costos, kárdex, asientos y concurrencia real | 95 de 95 (`RESULTADOS_PRUEBAS_v0.5.md`) |
| Caso integral hilo → FOB | `pruebas_diseno/caso_integral_v05.py` | `nx05_caso` | 26 pasos en tres periodos; conciliación por objeto, fuente y cuenta después de cada paso; inmutabilidad de noviembre cerrado | Sin diferencias (`CASO_INTEGRAL_resultados_v05.md`) |
| Oráculo independiente | `pruebas_diseno/oraculo_caso_v05.py` | — | Recalcula importes del caso con aritmética decimal, sin base de datos | 9 cifras finales e intermedios iguales |
| Diccionario | `pruebas_diseno/generar_diccionario_v05.py` | `nx05_diccionario` | Genera el diccionario del catálogo real | 59 tablas |
| Autoauditoría | `pruebas_diseno/autoauditoria_v05.py` | `nx05_pruebas` | Consistencia de documentos, cobertura semántica y evidencia por invariante | `AUTOAUDITORIA_v0.5.md` |
| Antecedentes | `pruebas_ddl_v04.py`, `caso_integral_v04.py`, `simulacion_costos.py` | — | Se conservan sin cambios | — |

Ejecución, desde `docs/fase-1/pruebas_diseno/`: `python pruebas_ddl_v05.py`, `python caso_integral_v05.py`, `python autoauditoria_v05.py`. Todas terminan con código distinto de cero si algo falla.

## 2. Pruebas nuevas de v0.5

Tipo: P positiva (lo correcto pasa), N negativa (lo incorrecto se rechaza), C concurrente (dos sesiones reales).

| Prueba | Obs. | Tipo | Qué demuestra |
|---|---|---|---|
| T57 | 271 | N | `SET LOCAL`, `set_config` e INSERT directo en el contexto no dan acceso |
| T58 | 272 | N | Token inválido, sesión cerrada y cambio de identidad dentro de la transacción se rechazan |
| T59 | 285 | P/N | Conexión reutilizada A-B-A, rollback y transacción sin token: sin fuga de contexto |
| T60 | 273 | P/N | La aplicación lee correos, no hashes |
| T61 | 274, 275, 363 | P/N | Matriz rol × tabla × función; RLS forzada; `search_path` fijo; roles sin BYPASSRLS |
| T62 | 277 | N/P | Aprobación: autorizador sin permiso, otro objeto, uso doble, vencida |
| T63 | 278 | N | Sin Contabilidad no hay asientos aunque se llame la función |
| T64 | 279 | N | Dependencias obligatorias al suspender y activar |
| T65 | 282 | P | Auditoría de aprobaciones y cambios de estado del asiento |
| T66 | 283 | P/N | SHA-256 sobre bytes reales |
| T67 | 289, 317 | N | Misma clave con otro contenido en costo, kárdex y asiento |
| T68 | 299 | P/N | Clave canónica por documento; clave que nombra otro documento |
| T69 | 293 | N/P | Efectos obligatorios; fallo inyectado tras kárdex, costo, evento, asiento y transición: nada persiste |
| T70 | 294, 296, 297 | N/P | Máquina publicada inmutable; versión capturada por documento |
| T71 | 316, 210 | C | Líneas frente a contabilización en los dos órdenes |
| T72 | 318 | C | Dos extornos simultáneos |
| T73 | 303 | C | Dos compensaciones simultáneas con aprobaciones distintas |
| T74 | 304 | C | Cierre de periodo de costos frente a acumulación |
| T75 | 306 | C | Transferencias cruzadas sin interbloqueo |
| T76 | 288 | C | Dos consumidores del mismo evento: un efecto |
| T77 | 276 | C | Asignación simultánea de permisos incompatibles |
| T78 | 308 | N/P | Distribución exacta por base |
| T79 | 309 | N/P | Fuentes permitidas por componente |
| T80 | 311 | N | Transformación imposible |
| T81 | 312, 313 | P | Promedio ítem × almacén; devolución al costo histórico |
| T82 | 315 | N | Sin retroactividad |
| T83 | 319 | N | ME × TC |
| T84 | 300, 314 | N | Costo de consumo: material, acumulación, mismo periodo |
| T85 | 307 | N | Hijo bajo padre cerrado |
| T86 | 291, 292 | N/P | Documento histórico confirmado después de activar |
| T87 | 344 | P/N | CIF con producción cero, normal, sobre la normal y sin capacidad |
| T88 | 310 | N | O.S. con saldo impide cerrar el periodo |
| T89 | 290 | N/P | Evento compensatorio válido |
| T90 | 287 | N/P | Descarte de entrega con aprobación |
| T91 | 285, I11 | N | Funciones del motor no alcanzan filas de otra empresa |
| T92 | 286 | P | Evento sin entrega para el suscriptor no lo bloquea |
| T93 | 295 | P/N | Número solo si el tipo lo exige |
| T94 | 298 | N | Configuración contable previa a activar |
| T95 | 301 | N | Acumulaciones de un consumo no exceden su costo |
| T96 | 305 | C | Cierre de objeto frente a transferencia entrante |

## 3. Escenarios de D-044 e invariantes

Los escenarios E1–E6 de v0.4 siguen cubiertos (`PRUEBAS_DISENO_v0.4.md` §2) y el caso v0.5 los recorre con la cronología corregida. Evidencia por invariante:

| Invariante | Pruebas | Caso integral |
|---|---|---|
| I1 transferencias suman cero | T13, T53, T78 | Todos los traslados |
| I2 incurrido = objetos + vendido + bajas | — | Conciliación en 26 pasos; §5 liquidación |
| I3 consolidado = Σ hijos | T22 | G-01 |
| I4 consolidación sin movimientos | T22 | — |
| I5 material ajeno sin valor | T23 | — |
| I6 balance físico | T80 | Transformaciones de tejido y teñido |
| I7 un solo reconocimiento | T10, T11, T67, T68, T73 | §7 fuente por fuente |
| I8 saldo transferible | T12, T20, T48, T75 | — |
| I9 kárdex, libro y contabilidad | T27, T28, T84, T95 | Conciliación por cuenta |
| I10 compensación | T19, T20, T73 | — |
| I11 aislamiento | T01–T07, T57–T59, T91 | — |
| I12 atomicidad | T08, T27, T31, T69 | Efectos obligatorios en OS y FE |
| I13 O.S. en cero | T17, T88 | Tres O.S. cerradas en cero |
| I14 elegibilidad NIC 2 | T14, T79, T87 | CIF no absorbido fuera de objetos |

## 4. Criterios de aceptación diferidos a su fase

Lo que no se prueba en v0.5 porque es código funcional de un módulo o de la fase 2. Cada uno es condición de aceptación de su fase.

| Obs. | Criterio | Fase |
|---|---|---|
| 284 | La base creada por Alembic es idéntica en catálogo y privilegios a la del DDL aprobado | 2 |
| 331, 364 | El motor de plantillas regenera los asientos del caso v0.5 desde sus eventos, línea por línea iguales | 2 |
| 280 | Cierre excepcional de módulo con conciliación previa y regularización de documentos abiertos | 2 |
| 306 | Reintento automático ante interbloqueo o fallo de serialización en la capa de servicio | 2 |
| 321 | Devolución de compra con y sin factura, con reversión de 60/61 | Compras |
| 327 | Devolución de venta con desvalorización y costos de recuperación | Ventas |
| 329 | Anticipo en ME no monetario aplicado a la venta | Tesorería / Ventas |
| 330, 361 | Edición Confección completa y aislada, con maquila contabilizada | 4 |
| 302 | Reporte de conciliación por componente desde el libro | 3 |
