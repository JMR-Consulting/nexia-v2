# Matriz contable · v0.5

Responde a las observaciones 320–356 de la revisión 3. Reemplaza a `MATRIZ_CONTABLE_v0.4.md` (que se conserva como historial). Cuentas del PCGE 2019 a 6 dígitos; el plan de referencia completo lo aprueba Pablo antes de sembrar plantillas (P-23, 333).

Cada fila marcada **CI-n** está ejecutada en el caso integral v0.5 (`CASO_INTEGRAL_resultados_v05.md`, paso n), cargada en PostgreSQL 16 con `asiento_registrar` y conciliada al terminar el paso. Las filas sin marca están definidas y se prueban en la fase del módulo que las produce.

## Correcciones respecto de v0.4

| Obs. | v0.4 | v0.5 | Fundamento |
|---|---|---|---|
| 320 | Compra registrada al ingreso con IGV, sin separar recepción y factura | Recepción: 60 / 4211 (factura no emitida) y destino 2x / 61; factura: 4211 → 4212 con IGV 40111 | PCGE: 4211 «no emitidas»; el crédito fiscal nace con el comprobante |
| — | Hilo 601101 / 611101; avíos 602101 / 612101 | Hilo **602101 / 612101**; avíos **603101 / 613101** | PCGE 2019: 601 mercaderías, 602 materias primas, 603 materiales auxiliares |
| 322 | Venta 701211 | **702111** | 701 es mercaderías; 702 productos terminados (7021 → 70211 terceros) |
| 323 | Depreciación 681401 / 391301 | **684121 / 395201** | PCGE 2019: 68 → 684 depreciación de IME (6841 costo, 68412 maquinaria); 395 depreciación acumulada (3952 IME costo) |
| 324 | Segundas a 221101 (subproductos) | **211103** (producto terminado, segundas) | Son producto principal de menor calidad, no subproducto (D-049 reformulada) |
| 325 | Pérdida anormal «a definir» | **692501** / 23 anexo objeto | NIC 2.16 a): gasto del periodo; un solo asiento, sin pasar por 61/71 (sin doble conteo) |
| 326 | Reversión a 695 «o ingreso» | **292101 / 695201** dentro del ejercicio; en ejercicio posterior, ingreso (cuenta 75 del plan, P-23) | NIC 2.33–2.34: la reversión reduce el gasto del periodo en que ocurre |
| — | Costo de ventas 692101 | **692111** (6921 PT → 69211 terceros) | PCGE 2019 |
| — | CIF no absorbido en 929101 (clase 9) | **692401 / 791101**; la clase 9 recoge solo lo capitalizable | NIC 2.13; ver regla 3 |
| — | 704 «prestación de servicios» en maquila | Cuenta de servicios del plan (P-23) | En el PCGE 2019 la 704 es subproductos, desechos y desperdicios |

## Reglas

| # | Regla |
|---|---|
| 1 | Cuentas de 6 dígitos del plan de la empresa (D-004). Esta matriz es la propuesta de referencia; se confirma contra el plan de la empresa antes de sembrar (P-23). |
| 2 | Compras: naturaleza 60 / 4211 al recibir; destino 2x / 61 al recibir; la factura cancela la 4211 contra 4212 con IGV. El consumo de material comprado pasa de 24 o 25 a 23 sin clase 9: su naturaleza ya se registró en la compra. |
| 3 | Costos de naturaleza 62, 63 y 68: destino en la clase 9 por centro de costo contra 79, y se capitalizan una sola vez en la 23 contra 71 al entrar al libro de costos (D-040). La parte de CIF fijos no absorbida por capacidad normal (D-048) no entra a ningún objeto ni a la 71: va a 692401 (costo de producción no absorbido, por función) contra 791101. Identidades que verifica el caso (§7): clase 9 = 71 neto = absorbido fuente por fuente (15,940.00) y clase 9 + 6924 = 79 (16,180.00). En el estado por naturaleza el gasto de la clase 6 menos lo capitalizado en 71 deja exactamente el no absorbido; en el estado por función aparece en 6924. Ninguna cifra se cuenta dos veces. |
| 4 | Entre cuentas de existencias (23 → 21, 23 → 22) se pasa por 71: cargo 21 o 22 / abono 711 o 712 y cargo 713 / abono 23. Efecto neto en 71: cero. |
| 5 | 23, 21 y 22 llevan anexo `objeto_costo`: su saldo por anexo es igual al del objeto en el libro de costos. `conciliacion()` lo verifica por objeto, por evento (fuente) y por cuenta de material, después de cada paso del caso (338). |
| 6 | La provisión 292 no lleva anexo de objeto: es la capa financiera del menor entre costo y VNR. El libro de costos conserva el costo; la diferencia se concilia por objeto en el reporte de valuación (356). |
| 7 | Asientos idempotentes con huella, con versión de plantilla, nacen en borrador y se validan al contabilizar; ME × TC = importe funcional (319). |
| 8 | Moneda extranjera: costo al TC de la operación; reexpresión y diferencia de cambio a 676 / 776, nunca al costo. Anticipos (329): ver § Ventas. |

## Compras y materiales

| Evento | Cargo | Abono | Importe | Ref. |
|---|---|---|---|---|
| `compra.recepcion` hilo | 602101 | 421101 (anexo proveedor) | Valor de la guía × precio de la OC | CI-1 |
| | 241101 | 612101 | Mismo | CI-1 |
| `compra.comprobante` igual a la recepción | 421101; 401111 | 421201 | Base; IGV | CI-2 |
| `compra.recepcion` avíos | 603101 / 421101 · 251101 / 613101 | | | CI-3 |
| `compra.comprobante` avíos | 421101; 401111 / 421201 | | | CI-4 |
| `compra.comprobante` antes de la recepción | 421201 contra 4211 puente o 422 (anticipo) según el plan; la recepción posterior cancela | | | — |
| `textil.consumo_hilo` | 231101 (anexo partida) | 241101 | Costo del kárdex (promedio ítem × almacén) | CI-6 |
| `corte.consumo_avios` | 231201 (anexo OP) | 251101 | Costo del kárdex | CI-11 |
| `compra.devolucion` con factura recibida (321) | 421201 (nota de crédito del proveedor) | 241101 o 251101; 401111 | Costo histórico del ingreso (`inv_compensar`) | — |
| | 612101 o 613101 | 602101 o 603101 | Reversión de naturaleza y variación por el mismo costo | — |
| `compra.devolucion` sin factura (321) | 421101 | 241101 o 251101 | Costo de la recepción | — |
| | 612101 o 613101 | 602101 o 603101 | Mismo | — |

La devolución se valoriza al costo del movimiento original, no al promedio vigente (313, T81); si el promedio ya no contiene ese costo, se rechaza y se regulariza con ajuste aprobado.

## Servicios textiles y de confección (O.S. transitoria)

| Evento | Cargo | Abono | Importe | Ref. |
|---|---|---|---|---|
| `partida.servicio_conforme` / `servicio.conformidad` (devengo) | 633101 (CC del proceso) | 421101 (anexo tercero) | Cantidad conforme × tarifa pactada; las rechazadas no se pagan | CI-7, CI-9, CI-14 |
| | 92xxxx del proceso | 791101 | Mismo | |
| | 23xxxx del proceso, anexo O.S. | 713101 | Mismo: única capitalización | |
| | 23xxxx anexo receptor (partida u OP) | 23xxxx anexo O.S. | Transferencia; la O.S. queda en cero | |
| `compra.comprobante` con diferencia positiva (D-050) | 421101 devengo; 633101 diferencia; 401111 | 421201 | | CI-20 |
| | 92xxxx | 791101 | Diferencia | CI-20 |
| | 23xxxx anexo del objeto que hoy tiene el costo | 713101 | Diferencia total | CI-20 |
| | 23xxxx anexo OP reabierta (con aprobación) | 23xxxx anexo partida | Parte de cada OP por kg consumidos | CI-20 |
| | 21xxxx anexo de primeras, segundas y saldos | 23xxxx anexo OP · 713101 / 711101 | Por unidades (D-049 reformulada) | CI-20 |
| | 692111 anexo terminado | 211101 anexo terminado | Parte de lo ya vendido, referenciada a la venta original (`costo_salida_importe`) (336, 337, 340) | CI-20 |
| `compra.comprobante` con diferencia negativa | Inverso de las líneas anteriores, por la ubicación del costo | | | — |

Tratamiento (342, NIC 8): la diferencia entre devengo y factura es un **cambio de estimación** del costo del servicio (el devengo se hizo con la tarifa pactada y la información disponible), no un error: se reconoce prospectivamente en el periodo de la factura, sin reabrir noviembre (CI-18 prueba que noviembre ya no admite registros). Un error de un periodo cerrado (cantidad mal digitada, tarifa equivocada) se corrige con asiento de regularización y nota en los estados financieros si es material; nunca editando el periodo.

## Partida por etapas y corte

| Evento | Cargo | Abono | Ref. |
|---|---|---|---|
| Fin de tejido | 231102 anexo partida | 231101 anexo partida | CI-9 |
| Fin de teñido (tela acabada) | 231103 anexo partida | 231102 anexo partida | CI-9 |
| `corte.salida_tela` (partida propia) | 231201 anexo de cada OP | 231103 anexo partida | CI-11 |
| `corte.salida_tela` (tela comprada acabada) | 231201 | 241xxx | — |
| `corte.salida_tela` (tela del cliente) | Sin asiento: kárdex con propietario tercero, valor cero | | T23 |
| `corte.retazos` al VNR (subproducto incidental, NIC 2.14) | 222101 anexo retazos / 712101 · 713101 / 231201 anexo OP | | CI-11 |
| `corte.cerrado` | 231202 anexo OP | 231201 anexo OP | CI-12 |

## Mano de obra y CIF

| Evento | Cargo | Abono | Ref. |
|---|---|---|---|
| `planilla.devengada` | 621101, 621401, 621501, 627101, 629101 (con CC) | 411101, 403201, 403101, 411401, 411501, 415101 | CI-15 |
| | 923101 | 791101 | CI-15 |
| Reparto de MOD por minutos | 231202 anexo OP | 713101 | CI-15 |
| `cif.devengado` | 684121 (fijo), 636101 (variable) con CC; 401111 | 395201; 421201 | CI-16 |
| Reparto de CIF | 924101 absorbido; 692401 no absorbido | 791101 | CI-16 |
| | 231202 anexo OP | 713101 | Solo lo absorbido: tasa fija = `cif_tasa(fijos, real, normal)` (D-048, 344) |

Destino (332): cada costo de naturaleza lleva centro de costo; el centro define el destino (clase 9) y la elegibilidad la define el componente (`capitalizable`, `fuentes_permitidas`). El caso verifica clase 9 = 71 neto = absorbido por fuente (S/ 15,940.00) y clase 9 + 6924 = 79 (§7 del resultado).

## Terminado, segundas, saldos, mermas y desvalorización (D-049 reformulada)

| Evento | Cargo | Abono | Importe | Ref. |
|---|---|---|---|---|
| `terminado.ingresado` primeras | 211101 anexo PT / 711101 · 713101 / 231202 anexo OP | | Costo unitario × primeras | CI-17 |
| Segundas (349) | 211103 anexo segundas / 711101 · 713101 / 231202 anexo OP | | Costo unitario × segundas | CI-17 |
| Saldos de primera (350) | 211102 anexo saldos / 711101 · 713101 / 231202 anexo OP | | Costo unitario × saldos | CI-17 |
| Desvalorización al VNR (347, 351) | 695201 | 292101 | Costo − VNR; VNR = precio esperado − costos de terminación y venta | CI-17 |
| Actualización del VNR al cierre (354) | 695201 / 292101 si baja; 292101 / 695201 si sube | | Reversión limitada a lo desvalorizado (NIC 2.33) | CI-23 |
| Merma normal (hasta el estándar) | Sin asiento: queda en el costo | | | CI-6, CI-9 |
| Pérdida anormal (NIC 2.16 a) (325, 343) | 692501 anexo objeto | 23xxxx anexo objeto | Costo de lo perdido | CI-21 |
| Baja por destrucción | 292101 por lo provisionado y 659 o 6952 por el resto (P-23) | 21xxxx | Acta; comunicación a SUNAT según el Reglamento de la LIR | — |
| `op.cancelada` | Existencia recuperable al menor entre costo atribuible y VNR; gasto por el exceso | 231xxx | Con autorización (P-34) | — |

Distinción (324, 348): **segunda** y **saldo** = producto principal (21) a costo unitario y luego al menor entre costo y VNR; **subproducto incidental de poca importancia** (retazo) = se mide al VNR y se resta del costo principal (NIC 2.14); **desperdicio** = sin valor, no se registra como existencia.

Separación gerencial y financiera (355, 356): la vista gerencial puede mostrar segundas y saldos a costo cero y cargar todo el costo a las primeras; el libro financiero los mantiene a costo unitario con provisión 292. El reporte de conciliación por OP muestra: costo de primeras gerencial − costo de primeras financiero = costo asignado a segundas y saldos. La desvalorización (695) es gasto contable; su deducción tributaria se rige por la LIR y su reglamento (en general, al momento de la venta, baja o destrucción acreditada) y se controla como diferencia temporaria; el criterio exacto lo confirma Pablo (P-41).

Datos del caso (352): los VNR de S/ 4.00 (segundas) y S/ 6.00 (saldos) son supuestos del ejemplo: precio esperado menos S/ 0.50 de costos de venta. Los reales salen de la lista de precios de tienda y de venta de saldos aprobada (P-38).

## Ventas, cobranza y moneda extranjera

| Evento | Cargo | Abono | Ref. |
|---|---|---|---|
| `venta.reconocida` FOB | 121201 (USD, importe ME y TC) | 702111 (USD) | CI-19, CI-25 |
| | 692111 anexo terminado | 211101 anexo terminado | CI-19, CI-25 |
| Ajuste de costo vendido | 692111 / 211101 | | Referenciado a la venta original | CI-20 |
| Devolución de venta (327) | 702111 o cuenta de devoluciones del plan; 401111 si aplica | 121201 | Nota de crédito | — |
| | 211101 o 211103 (si vuelve como segunda) | 692111 | Al costo histórico de salida; si su VNR es menor, desvalorización inmediata 695201 / 292101; costos de recuperación (flete, inspección) al gasto, no al inventario | — |
| Anticipo de cliente en ME (329) | 104101 | 122101 anticipos (no monetario) | TC de la fecha del anticipo; no se reexpresa (NIC 21, CINIIF 22) | — |
| Aplicación del anticipo | 122101 | 121201 | El ingreso de la parte anticipada usa el TC del anticipo; el saldo, el TC de la venta | — |
| `cierre.reexpresion` | 121201 | 776101 (o 676101 en pérdida) | Saldo ME × (TC cierre − TC registrado) | CI-22 |
| `pago.registrado` cobro | 104101 (ME) | 121201 (TC reexpresado); 776101 | | CI-26 |

FOB y control (328, NIIF 15.38): el ingreso se reconoce cuando el control pasa al cliente. En FOB eso ocurre al cargar la mercadería a bordo en el puerto de embarque; la fecha del evento `venta.reconocida` es la del embarque acreditada por el conocimiento de embarque (B/L), no la de la factura ni la de la DAM. Si un contrato añade condiciones (aceptación del cliente, retención de título), la fecha de control se registra por contrato y el evento se emite en esa fecha.

## Maquila: servicio con material ajeno (330)

| Evento | Cargo | Abono | Nota |
|---|---|---|---|
| Ingreso de material del cliente | Sin asiento | | Kárdex en cantidad, propietario tercero, valor cero (T23) |
| Costos propios del servicio | Naturaleza → destino 9 / 79 → 235 servicios en proceso (P-23) / 713 | | Libro de costos en la `orden_recibida` (T46) |
| Servicio terminado | 215 servicios terminados / 711 · 713 / 235 | | |
| Servicio facturado | 121xxx / cuenta de prestación de servicios del plan + 401111 | | La 704 del PCGE no corresponde (subproductos) |
| Costo del servicio vendido | 69 (costo de servicios, P-23) | 215 | |

## Plantillas (331, 364)

El caso integral v0.5 sigue cargando asientos con `asiento_registrar` desde un guion, no con el motor de plantillas: ese motor es código funcional de la fase 2, no autorizado antes de R4. Criterio de aceptación de la fase 2: el motor de plantillas regenera los asientos del caso integral desde sus eventos y el resultado es idéntico, línea por línea, al caso manual corregido (`CASO_INTEGRAL_resultados_v05.md` §4 y §6).

## Cuadres verificados en el caso integral v0.5

| Control | Resultado |
|---|---|
| Cargos = abonos del balance de comprobación | Cuadra |
| Conciliación por objeto, fuente y cuenta después de cada paso (26 pasos) | 0 diferencias |
| Costos de conversión absorbidos por fuente | 15,940.00, fuente por fuente |
| Clase 9 = 71 neto = absorbido por fuente; clase 9 + 6924 = 79 | 15,940.00; 15,940.00 + 240.00 = 16,180.00 |
| 241101 y 251101 = kárdex valorizado | Cuadra |
| Costo de ventas, provisión 292, 6924, 6925, ventas y diferencia de cambio = oráculo independiente | Cuadra (9 cifras) |
