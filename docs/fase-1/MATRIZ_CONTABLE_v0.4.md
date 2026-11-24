# Matriz contable · v0.4

Responde a las observaciones 38–63 y 83 (revisión 1) y 195–241 y 270 (revisión 2). Reemplaza a `MATRIZ_CONTABLE_v0.3.md`.

Cada fila marcada **CI-n** está ejecutada en el caso integral (`CASO_INTEGRAL_CONTABLE_v0.4.md`, paso n), cargada en PostgreSQL 16 con `asiento_registrar` y conciliada. Las filas sin esa marca están definidas pero no ejecutadas en el caso; se prueban en la fase en que se programa su módulo.

## Reglas

| # | Regla |
|---|---|
| 1 | Cuentas de 6 dígitos del plan de la empresa (D-004). Las de esta matriz siguen el PCGE y se confirman contra el plan de la empresa antes de cargarse como semilla (P-23). |
| 2 | Las compras siguen el circuito del PCGE: naturaleza 60 / 42 y destino 2x / 61. El consumo de material comprado pasa de 24 o 25 a 23 sin pasar por la clase 9: ya tuvo su naturaleza en la compra. |
| 3 | Los costos de naturaleza 62, 63 y 68 tienen destino en la clase 9 por centro de costo contra 79, y se capitalizan una sola vez en la 23 contra 71, en el momento en que entran al libro de costos (D-040). La parte no elegible (capacidad ociosa) no se capitaliza (D-048). |
| 4 | Entre cuentas de existencias (23 → 21, 23 → 22) el movimiento pasa por 71: cargo 21 o 22 / abono 711 o 712, y cargo 713 / abono 23. El efecto neto en 71 es cero; no hay segunda capitalización. |
| 5 | La 23, 21 y 22 llevan anexo `objeto_costo`: su saldo por anexo es igual al saldo del objeto en el libro de costos (I9). La O.S. es transitoria: su anexo queda en cero en la misma transacción (I13). |
| 6 | Asientos idempotentes, con versión de plantilla, nacen en borrador y se validan al contabilizar (ARQ §4). |
| 7 | Moneda extranjera: el costo se registra al TC de la fecha de la operación; la reexpresión y la diferencia de cambio van a 676 / 776, nunca al costo (83, 241). |

## Compras y materiales

| Evento | Cargo | Abono | Importe | Ref. |
|---|---|---|---|---|
| `compra.ingreso` hilo | 601101; 401111 | 421201 (anexo proveedor) | Base; IGV; total | CI-1 |
| | 241101 | 611101 | Base | CI-1 |
| `compra.ingreso` avíos | 602101; 401111 / 421201 · 251101 / 612101 | | | CI-2 |
| `textil.consumo_hilo` | 231101 (anexo partida) | 241101 | Costo del kárdex (promedio) | CI-3 |
| `corte.consumo_avios` | 231201 (anexo OP) | 251101 | Costo del kárdex | CI-6 |
| `compra.devolucion` (229) | 421201 | 241101 o 251101; 401111 | Costo de la compensación del ingreso (T29) | — |

## Servicios textiles y de confección (O.S. transitoria) (221, 224)

| Evento | Cargo | Abono | Importe | Ref. |
|---|---|---|---|---|
| `partida.servicio_conforme` / `servicio.conformidad` (devengo) | 633301 (CC del proceso) | 421101 (anexo tercero) | Cantidad conforme × tarifa pactada | CI-4, CI-5, CI-7 |
| | 92xxxx del proceso | 791101 | Mismo | |
| | 23xxxx del proceso, anexo O.S. | 713101 | Mismo: **única capitalización** | |
| | 23xxxx anexo receptor (partida u OP) | 23xxxx anexo O.S. | Mismo: transferencia; la O.S. queda en cero | |
| `comprobante.recibido` igual al devengo | 421101; 401111 | 421201 | Devengo; IGV | — |
| `comprobante.recibido` con diferencia positiva (222, 223) | 421101 devengo; 633301 diferencia; 401111 | 421201 | | CI-13 |
| | 92xxxx | 791101 | Diferencia | CI-13 |
| | 23xxxx anexo del objeto que conserva el costo / 713101; 21xxxx anexo terminado / 711101 | | Diferencia en proporción a lo consumido (D-050) | CI-13 |
| | 692101 | 211101 | Parte de la diferencia ya vendida (ajuste de costo vendido referenciado, 237) | CI-13 |
| `comprobante.recibido` con diferencia negativa (223) | 421101 devengo; 401111 | 421201; 633301 diferencia | | — |
| | 791101 | 92xxxx | Diferencia | — |
| | 713101 / 711101; 211101 | 23xxxx; 21xxxx; 692101 | Reverso por ubicación del costo | — |

## Partida por etapas y corte

| Evento | Cargo | Abono | Ref. |
|---|---|---|---|
| Fin de tejido | 231102 anexo partida | 231101 anexo partida | CI-5 |
| Fin de teñido (tela acabada) | 231103 anexo partida | 231102 anexo partida | CI-5 |
| `corte.salida_tela` (partida propia) | 231201 anexo de cada OP | 231103 anexo partida | CI-6 |
| `corte.salida_tela` (tela comprada acabada) | 231201 | 241xxx | — |
| `corte.salida_tela` (tela del cliente) | Sin asiento: kárdex con propietario tercero, valor cero | | T23 |
| `corte.retazos` al VNR (230) | 222101 anexo retazos / 712101 · 713101 / 231201 anexo OP | | CI-6 |
| `corte.cerrado` | 231202 anexo OP | 231201 anexo OP | CI-6 |

## Mano de obra y CIF (225–227)

| Evento | Cargo | Abono | Ref. |
|---|---|---|---|
| `planilla.devengada` | 621101 sueldos y salarios, 621401 gratificaciones, 621501 vacaciones, 627101 EsSalud, 629101 CTS (con CC) | 411101 neto a pagar, 403201 ONP retenida, 403101 EsSalud, 411401, 411501, 415101 | CI-8 |
| | 923101 (costura) | 791101 | CI-8 |
| Reparto de MOD por minutos | 231202 anexo OP | 713101 | CI-8 |
| `cif.devengado` | 681401 (fijo), 636101 (variable) con CC; 401111 | 391301; 421201 | CI-9 |
| Reparto de CIF | 924101 absorbido; 929101 capacidad no absorbida | 791101 | CI-9 |
| | 231202 anexo OP | 713101 | Solo lo absorbido; tasa fija = CIF fijos ÷ máx(real, capacidad normal) (D-048) |

MOD y CIF son componentes distintos del libro de costos y se reparten con asientos distintos (225).

## Terminado, segundas, saldos, mermas y deterioro (231–236)

| Evento | Cargo | Abono | Importe | Ref. |
|---|---|---|---|---|
| Segundas (D-049) | 221101 anexo segundas / 712101 · 713101 / 231202 anexo OP | | VNR, nunca mayor que el costo (I8) | CI-10 |
| Saldos de primera (D-049) | 211102 anexo saldos / 711101 · 713101 / 231202 anexo OP | | Menor entre costo y VNR | CI-10 |
| `terminado.ingresado` | 211101 anexo terminado / 711101 · 713101 / 231202 anexo OP | | Saldo de la OP tras segundas, saldos y retazos | CI-10 |
| Merma normal (hasta el estándar) | Sin asiento: queda en el costo | | | CI-3, CI-5 |
| Merma o reproceso anormal (NIC 2.16 a) | Gasto por pérdida anormal (P-23) | 23xxxx anexo objeto | Exceso sobre el estándar (P-37) | — |
| Desvalorización | 695xxx | 29xxxx | Costo − VNR | — |
| Reversión de desvalorización (234) | 29xxxx | 695xxx (o ingreso del periodo) | Limitada al importe desvalorizado | — |
| Baja por destrucción | 29xxxx y gasto por el resto | Cuenta de la existencia | Acta y comunicación a SUNAT | — |
| `op.cancelada` (236) | Existencia recuperable al menor entre costo atribuible y VNR; gasto por el exceso | 231xxx | Con autorización (P-34) | — |

Distinción (233): **subproducto** = segunda calidad vendible (221); **desecho** = retazo con valor de recuperación (222); **desperdicio** = sin valor, no se registra como existencia. Normalidad (235): **técnica** = estándar del proceso (P-37); **contable** = NIC 2.16 a); **tributaria** = deducción con informe técnico (art. 21 c) del Reglamento de la LIR), controlada por alerta.

## Ventas, cobranza y moneda extranjera (237–241)

| Evento | Cargo | Abono | Ref. |
|---|---|---|---|
| `venta.reconocida` FOB (control al embarque) | 121201 (USD, importe ME y TC) | 701211 (USD) | CI-11, CI-14 |
| | 692101 anexo terminado | 211101 anexo terminado | Método acumulado por fracción vendida (D-036) | 
| Ajuste de costo vendido (237) | 692101 o abono a 692101 | 211101 o cargo a 211101 | Referenciado a la venta original | CI-13 |
| Devolución de venta (238) | 709xxx; 401111 si aplica | 121201 | Nota de crédito | — |
| | 211101 | 692101 | Recupera inventario al costo de salida histórico | — |
| Anticipo de cliente (240) | 104101 | 122101 anticipos | Separado del ingreso devengado | — |
| `cierre.reexpresion` (241) | 121201 | 776101 (o 676101 en pérdida) | Saldo en ME × (TC cierre − TC registrado) | CI-12 |
| `pago.registrado` cobro | 104101 (ME) | 121201 (ME al TC reexpresado); 776101 | | CI-15 |

## Maquila: servicio con material ajeno (239)

| Evento | Cargo | Abono | Nota |
|---|---|---|---|
| Ingreso de material del cliente | Sin asiento | | Kárdex en cantidad, propietario tercero, valor cero (T23) |
| Costos propios del servicio | Naturaleza → destino 9 / 79 → servicio en proceso (cuenta del plan, P-23) / 71 | | Libro de costos en la `orden_recibida` (T46) |
| Servicio terminado y facturado | 121xxx / 704xxx prestación de servicios + 401111 | | |
| Costo del servicio vendido | 69xxxx | Servicio en proceso | |

## Cuadres verificados en el caso integral

| Control | Resultado |
|---|---|
| Cargos = abonos del balance de comprobación | Cuadra |
| Clase 9 de producción absorbida = capitalizado neto en 71 = costos de naturaleza que entraron al libro (ningún costo se capitaliza dos veces) | 15,940.00 = 15,940.00 = 15,940.00 |
| 9 = 79 | 16,180.00 = 16,180.00 |
| 23, 21 y 22 por anexo = saldo de cada objeto en el libro de costos | Cuadra para todos los objetos |
| 241101 y 251101 = kárdex valorizado | Cuadra |
| 692101 = salidas por venta del libro de costos | Cuadra |
