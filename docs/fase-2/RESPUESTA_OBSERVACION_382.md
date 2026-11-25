# Respuesta a la observación 382 · Motor de plantillas

Rama `fase2-culminacion`, commits a516f1f, bb4a051 y a533236. DDL v0.10 = DDL v0.9 + migración Alembic 0002 (primera migración posterior a la fusión con `main`; D-069).

## Lo pedido y lo hecho

| Exigencia (§4 de la autorización del 24/11) | Hecho | Evidencia |
|---|---|---|
| El motor genera los 26 pasos desde operaciones y eventos reales | `asiento_proyectar(evento)` genera el asiento con la plantilla vigente del tipo de evento a partir de los hechos que dejó el evento: datos del documento publicados por el módulo, kárdex valorizado, libro de costos, reclasificaciones de cuenta del objeto y saldos en ME | `0002_motor_plantillas.sql` §4; `caso_integral_v10.py` |
| Sin asientos programados para simular el motor | El caso v10 no llama a `asiento_registrar` en el circuito: las líneas que antes registraba quedan solo como oráculo. Única excepción: la prueba de inmutabilidad del paso 18, que intenta un asiento manual en un periodo cerrado y debe ser rechazado | `caso_integral_v10.py` (búsqueda de `asiento_registrar`: 1 aparición, paso 18) |
| Comparación automática con el oráculo: cuentas, cargos y abonos, anexos, centros, importes | Paso por paso, por llave (cuenta, lado, anexo, centro de costo, moneda) con suma de importe e importe ME; el caso se detiene en la primera diferencia | `CASO_INTEGRAL_resultados_v10.md` §0 |
| Saldos, costos acumulados, valorización de existencias, costo de ventas, resultados | Siguen las comprobaciones de la v0.9: conciliación por objeto, fuente y cuenta en cada paso; cifras contra el oráculo independiente; balance; liquidación por objeto | `CASO_INTEGRAL_resultados_v10.md` §1–9 |
| Resultado esperado: 0 diferencias | 26 pasos, 21 asientos generados por el motor, 0 diferencias. Prueba de mutación: cambiar una cuenta de una plantilla detiene el caso en el paso 7 | §0 del informe; bitácora 25/11 |

## Diseño

| Pieza | Qué es |
|---|---|
| Hechos | `dato` (evento.datos), `kardex`, `costo`, `reclasificacion`, `reexpresion`, `calculo` (gastos de la clase 6 sin la 69; diferencia de cuadre) |
| DSL cerrado (205) | `plantilla_linea` gana hecho, dato, filtros (tipo, naturaleza, fuente, signo, entre clases) y centro de costo fijo; las listas de reglas de cuenta, importe y anexo solo crecen; CHECK de coherencia entre hecho y regla |
| Cuenta del objeto | `objeto_costo_cuenta`: historia inmutable; el cambio de etapa es una reclasificación del saldo ligada a un evento; cada hecho usa la cuenta vigente cuando ocurrió |
| Configuración | Cuenta de compra y de variación por rubro; destino 9x por centro de costo; variación de la producción por cuenta (21 → 711, 22 → 712, 23 → 713); centro de costo del objeto |
| Moneda extranjera | Reexpresión solo de cuentas monetarias, por anexo y documento, a TC de compra (saldo deudor) o de venta (acreedor); la cancelación va al documento que señala el voucher, a su valor reexpresado (proporcional si es parcial); criterios validados por Pablo (D-091) |
| Seguridad | `objeto_costo_cuenta` con RLS forzada; la aplicación solo la lee; se escribe por `objeto_costo_cuenta_asignar` (SECURITY DEFINER del motor, search_path fijo) |

## Pruebas

| Suite | Resultado |
|---|---|
| `pruebas_ddl_v10.py` | 127 de 127 en dos corridas: regresión T01–T122 sin adaptar ninguna prueba, y T123–T128 del motor |
| Suites v0.9, v0.8, v0.7, v0.6 sobre su DDL | 121, 119, 117 y 105 |
| Caso integral v0.9 (regresión) | Sin diferencias |
| Backend (Alembic 0001 + 0002, equivalencia con el DDL v0.10) | 146 de 146; CI en verde |

T123 cuenta del objeto (asignación, reclasificación solo con evento, idempotencia, inmutabilidad, sin escritura directa, aislamiento); T124 proyección (sin plantilla y sin hechos no hay asiento, anexo y centro según la cuenta, idempotencia); T125 cuenta vigente por hecho dentro del mismo evento; T126 DSL cerrado y regla sin cuenta resoluble; T127 ME (reexpresión por documento a TC compra y venta, solo cuentas monetarias; cancelación del documento del voucher, parcial y excesiva; sin documento); T128 aislamiento entre empresas.

## Lo que falta y se dice

| Punto | Estado |
|---|---|
| Que la API de documentos invoque el motor al confirmar | Pendiente: la API de registro y confirmación de documentos es de la etapa 2.3; hoy invoca el motor el caso integral |
| API y pantalla de plantillas | Pendiente (2.4) |
| Criterios contables del motor | P-48 resuelto el 25/11: validados por Pablo (D-091): cuentas monetarias de activo y pasivo, TC compra / venta (RLIR art. 34 inc. d; cierre SBS), cancelación por documento, costo adicional de factura tardía al costo o inventario |
| Control NX122 de total declarado con asientos compuestos | P-49: en el caso el total lo declara el oráculo; se rediseña con los contratos de fase 3 |
