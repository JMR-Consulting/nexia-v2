# Caso contable integral · hilo → FOB · v0.4

Responde a la observación 270 y demuestra en una base real que ningún costo se capitaliza dos veces.

**Cómo se generó.** `pruebas_diseno/caso_integral_v04.py` crea la base `nx04_caso` con `DDL_FASE2_v0.4.sql`, siembra una empresa exportadora ficticia (no son datos de LIVES) y registra cada paso con las funciones del diseño: kárdex (`inv_registrar`), libro de costos (`costo_acumular`, `costo_transferir_fraccion`, `costo_transferir`, `costo_salida`), eventos (`evento_publicar`, `evento_marcar_procesado`) y asientos (`asiento_registrar`, que valida cuadre, cuentas imputables, anexos, centros de costo y moneda al contabilizar). Las líneas de cada asiento siguen `MATRIZ_CONTABLE_v0.4.md`; el motor que las arma desde la plantilla es código de la fase 2. Todo lo que sigue es la salida del script.

**Supuestos del ejemplo.** Merma estándar de tejido 2.5 % y de teñido 3.5 % (P-37); capacidad normal de planta 15,000 minutos al mes (P-26); segundas y saldos al VNR de S/ 4.00 y S/ 6.00 (D-049, P-38); TC 3.75 al embarque 1, 3.77 al cierre de noviembre y 3.80 en diciembre; precios FOB US$ 4.50 y US$ 5.00.

**Lectura rápida.**
- Costo incurrido S/ 28,940.00 = S/ 13,000.00 de materiales comprados (hilo y avíos consumidos) + S/ 15,940.00 de costos de naturaleza (servicios, mano de obra y CIF absorbidos).
- Los S/ 15,940.00 aparecen una vez en la clase 9 de producción, una vez como capitalización neta en 71 y una vez como acumulación en el libro de costos. La capacidad ociosa (S/ 240.00) va a 929101 y no entra a ningún objeto.
- Cada cuenta 23, 21 y 22 cuadra por anexo con el saldo del objeto de costo; 241101 y 251101 cuadran con el kárdex valorizado; 692101 cuadra con las salidas por venta del libro.

## Pasos del caso

| N.° | Paso |
|---|---|
| 1 | Compra de 1,000 kg de hilo a S/ 12.00 + IGV |
| 2 | Compra de 3,000 avíos a S/ 0.50 + IGV |
| 3 | Tejido de P-001: 1,000 kg de hilo → 980 kg de tela cruda (merma 2.0 %, estándar 2.5 %: normal) |
| 4 | Conformidad de tejeduría: devengo S/ 2,450 en OS-T1 y transferencia a P-001 (O.S. cerrada en cero, I13) |
| 5 | Teñido: 980 kg cruda → 950 kg acabada (merma 3.06 %, estándar 3.5 %: normal); P-001 = S/ 17,390 por 950 kg |
| 6 | Corte: OP-001 recibe S/ 10,983.16 y OP-002 S/ 4,027.16; quedan 130 kg en P-001; avíos y retazos |
| 7 | Confección tercerizada de OP-001: conformidad de 1,480 prendas a S/ 3.00; 20 rechazadas no se pagan |
| 8 | Planilla S/ 4,300 (costo laboral completo) repartida por 12,000 minutos: OP-001 1,612.50, OP-002 2,687.50 |
| 9 | CIF S/ 2,000: absorbidos 1,760.00 con capacidad normal de 15,000 min; 240.00 de capacidad ociosa al gasto (I14) |
| 10 | OP-001: 1,500 cortadas = 1,450 primeras + 30 segundas + 20 saldos; a terminado S/ 18,190.66. OP-002: 500 primeras, 0 segundas declaradas; a terminado S/ 8,064.66 |
| 11 | Embarque FOB 1: venta US$ 7,000 (S/ 26,250); costo de ventas OP-001 S/ 12,545.29 (1,000/1,450) y OP-002 S/ 8,064.66 |
| 12 | Reexpresión de cuentas por cobrar en US$ al TC de cierre 3.77: ganancia S/ 140 (no toca el costo) |
| 13 | Factura tardía con diferencia S/ 50: P-001 6.84 (130 kg), PT-OP001 31.58, PT-OP002 11.58 que pasa a costo de ventas (ya vendido) |
| 14 | Embarque FOB 2: venta US$ 2,025 (S/ 7,695); costo de ventas OP-001 S/ 5,676.95 (saldo completo) |
| 15 | Cobro del embarque 1 a TC 3.80: diferencia de cambio S/ 210 a resultados |

## Libro diario

| Fecha · glosa | Cuenta | Nombre | Cargo | Abono | Anexo | CC |
|---|---|---|---|---|---|---|
| 2026-11-02 · Compra 3,000 avíos | 602101 | Compras de materiales auxiliares | 1,500.00 |  |  |  |
|  | 401111 | IGV - cuenta propia | 270.00 |  |  |  |
|  | 421201 | Facturas por pagar emitidas |  | 1,770.00 | Hilandería Andina S.A. |  |
|  | 251101 | Materiales auxiliares - avíos | 1,500.00 |  |  |  |
|  | 612101 | Variación de materiales auxiliares |  | 1,500.00 |  |  |
| 2026-11-02 · Compra 1,000 kg hilo 30/1 | 601101 | Compras de materias primas | 12,000.00 |  |  |  |
|  | 401111 | IGV - cuenta propia | 2,160.00 |  |  |  |
|  | 421201 | Facturas por pagar emitidas |  | 14,160.00 | Hilandería Andina S.A. |  |
|  | 241101 | Materias primas - hilo | 12,000.00 |  |  |  |
|  | 611101 | Variación de materias primas |  | 12,000.00 |  |  |
| 2026-11-08 · Hilo consumido en tejido de P-001 | 231101 | Productos en proceso - partida tejido | 12,000.00 |  | P-001 |  |
|  | 241101 | Materias primas - hilo |  | 12,000.00 |  |  |
| 2026-11-09 · Conformidad tejido OS-T1 980 kg × 2.50 | 633301 | Producción encargada a terceros | 2,450.00 |  |  | TEJ |
|  | 421101 | Facturas por recibir (no emitidas) |  | 2,450.00 | Tejeduría Lima S.A.C. |  |
|  | 921101 | Costo de producción - tejido | 2,450.00 |  |  |  |
|  | 791101 | Cargas imputables a cuenta de costos |  | 2,450.00 |  |  |
|  | 231101 | Productos en proceso - partida tejido | 2,450.00 |  | OS-T1 |  |
|  | 713101 | Variación de productos en proceso |  | 2,450.00 |  |  |
|  | 231101 | Productos en proceso - partida tejido | 2,450.00 |  | P-001 |  |
|  | 231101 | Productos en proceso - partida tejido |  | 2,450.00 | OS-T1 |  |
| 2026-11-14 · Conformidad teñido OS-D1 980 kg × 3.00; P-001 pasa a teñido y a tela acabada | 231102 | Productos en proceso - partida teñido | 14,450.00 |  | P-001 |  |
|  | 231101 | Productos en proceso - partida tejido |  | 14,450.00 | P-001 |  |
|  | 633301 | Producción encargada a terceros | 2,940.00 |  |  | TIN |
|  | 421101 | Facturas por recibir (no emitidas) |  | 2,940.00 | Tintorería Norte S.A.C. |  |
|  | 922101 | Costo de producción - teñido | 2,940.00 |  |  |  |
|  | 791101 | Cargas imputables a cuenta de costos |  | 2,940.00 |  |  |
|  | 231102 | Productos en proceso - partida teñido | 2,940.00 |  | OS-D1 |  |
|  | 713101 | Variación de productos en proceso |  | 2,940.00 |  |  |
|  | 231102 | Productos en proceso - partida teñido | 2,940.00 |  | P-001 |  |
|  | 231102 | Productos en proceso - partida teñido |  | 2,940.00 | OS-D1 |  |
|  | 231103 | Productos en proceso - tela acabada | 17,390.00 |  | P-001 |  |
|  | 231102 | Productos en proceso - partida teñido |  | 17,390.00 | P-001 |  |
| 2026-11-16 · Avíos a OP-001 y OP-002 | 231201 | Productos en proceso - OP corte | 750.00 |  | OP-001 |  |
|  | 231201 | Productos en proceso - OP corte | 250.00 |  | OP-002 |  |
|  | 251101 | Materiales auxiliares - avíos |  | 1,000.00 |  |  |
| 2026-11-16 · Salida de tela P-001 a corte de OP-001 (600 kg) y OP-002 (220 kg) | 231201 | Productos en proceso - OP corte | 10,983.16 |  | OP-001 |  |
|  | 231201 | Productos en proceso - OP corte | 4,027.16 |  | OP-002 |  |
|  | 231103 | Productos en proceso - tela acabada |  | 15,010.32 | P-001 |  |
| 2026-11-16 · Retazos recuperados de OP-001 al VNR | 222101 | Desechos - retazos | 15.00 |  | RET-OP001 |  |
|  | 712101 | Variación de subproductos y desechos |  | 15.00 |  |  |
|  | 713101 | Variación de productos en proceso | 15.00 |  |  |  |
|  | 231201 | Productos en proceso - OP corte |  | 15.00 | OP-001 |  |
| 2026-11-17 · Cierre de corte: 231201 → 231202 | 231202 | Productos en proceso - OP costura | 11,718.16 |  | OP-001 |  |
|  | 231201 | Productos en proceso - OP corte |  | 11,718.16 | OP-001 |  |
|  | 231202 | Productos en proceso - OP costura | 4,277.16 |  | OP-002 |  |
|  | 231201 | Productos en proceso - OP corte |  | 4,277.16 | OP-002 |  |
| 2026-11-24 · Conformidad confección OS-C1 1,480 × 3.00 | 633301 | Producción encargada a terceros | 4,440.00 |  |  | COS |
|  | 421101 | Facturas por recibir (no emitidas) |  | 4,440.00 | Taller Confecciones Sur E.I.R.L. |  |
|  | 923101 | Costo de producción - costura | 4,440.00 |  |  |  |
|  | 791101 | Cargas imputables a cuenta de costos |  | 4,440.00 |  |  |
|  | 231202 | Productos en proceso - OP costura | 4,440.00 |  | OS-C1 |  |
|  | 713101 | Variación de productos en proceso |  | 4,440.00 |  |  |
|  | 231202 | Productos en proceso - OP costura | 4,440.00 |  | OP-001 |  |
|  | 231202 | Productos en proceso - OP costura |  | 4,440.00 | OS-C1 |  |
| 2026-11-25 · Exportación FOB 1: 1,000 OP-001 a US$ 4.50 y 500 OP-002 a US$ 5.00 | 121201 | Facturas por cobrar emitidas | 26,250.00 |  | Cliente EE. UU. Inc. |  |
|  | 701211 | Ventas de productos terminados - exportación |  | 26,250.00 | Cliente EE. UU. Inc. |  |
|  | 692101 | Costo de ventas - productos terminados | 12,545.29 |  | PT-OP001 |  |
|  | 211101 | Productos terminados |  | 12,545.29 | PT-OP001 |  |
|  | 692101 | Costo de ventas - productos terminados | 8,064.66 |  | PT-OP002 |  |
|  | 211101 | Productos terminados |  | 8,064.66 | PT-OP002 |  |
| 2026-11-28 · Segundas y saldos al VNR; ingreso a terminado de OP-001 (1,450) y OP-002 (500) | 221101 | Subproductos - segundas | 120.00 |  | SEG-OP001 |  |
|  | 712101 | Variación de subproductos y desechos |  | 120.00 |  |  |
|  | 713101 | Variación de productos en proceso | 120.00 |  |  |  |
|  | 231202 | Productos en proceso - OP costura |  | 120.00 | OP-001 |  |
|  | 211102 | Productos terminados - saldos de producción | 120.00 |  | SAL-OP001 |  |
|  | 711101 | Variación de productos terminados |  | 120.00 |  |  |
|  | 713101 | Variación de productos en proceso | 120.00 |  |  |  |
|  | 231202 | Productos en proceso - OP costura |  | 120.00 | OP-001 |  |
|  | 211101 | Productos terminados | 18,190.66 |  | PT-OP001 |  |
|  | 211101 | Productos terminados | 8,064.66 |  | PT-OP002 |  |
|  | 711101 | Variación de productos terminados |  | 26,255.32 |  |  |
|  | 713101 | Variación de productos en proceso | 26,255.32 |  |  |  |
|  | 231202 | Productos en proceso - OP costura |  | 18,190.66 | OP-001 |  |
|  | 231202 | Productos en proceso - OP costura |  | 8,064.66 | OP-002 |  |
| 2026-11-30 · CIF absorbidos con capacidad normal (NIC 2.13); no absorbido al gasto | 924101 | Costo de producción - CIF absorbidos | 1,760.00 |  |  |  |
|  | 929101 | Costo de producción - capacidad no absorbida | 240.00 |  |  |  |
|  | 791101 | Cargas imputables a cuenta de costos |  | 2,000.00 |  |  |
|  | 231202 | Productos en proceso - OP costura | 660.00 |  | OP-001 |  |
|  | 231202 | Productos en proceso - OP costura | 1,100.00 |  | OP-002 |  |
|  | 713101 | Variación de productos en proceso |  | 1,760.00 |  |  |
| 2026-11-30 · Capitalización de mano de obra por minutos | 231202 | Productos en proceso - OP costura | 1,612.50 |  | OP-001 |  |
|  | 231202 | Productos en proceso - OP costura | 2,687.50 |  | OP-002 |  |
|  | 713101 | Variación de productos en proceso |  | 4,300.00 |  |  |
| 2026-11-30 · Depreciación y energía de planta | 681401 | Depreciación de maquinaria y equipo | 1,200.00 |  |  | PLA |
|  | 391301 | Depreciación acumulada - maquinaria |  | 1,200.00 |  |  |
|  | 636101 | Energía eléctrica | 800.00 |  |  | PLA |
|  | 401111 | IGV - cuenta propia | 144.00 |  |  |  |
|  | 421201 | Facturas por pagar emitidas |  | 944.00 | Hilandería Andina S.A. |  |
| 2026-11-30 · Planilla noviembre: remuneraciones, aportes, retenciones y provisiones | 621101 | Sueldos y salarios | 3,000.00 |  |  | COS |
|  | 621401 | Gratificaciones | 500.00 |  |  | COS |
|  | 621501 | Vacaciones | 250.00 |  |  | COS |
|  | 627101 | Régimen de prestaciones de salud (EsSalud) | 270.00 |  |  | COS |
|  | 629101 | Compensación por tiempo de servicios | 280.00 |  |  | COS |
|  | 411101 | Remuneraciones por pagar |  | 2,610.00 |  |  |
|  | 403201 | ONP por pagar |  | 390.00 |  |  |
|  | 403101 | EsSalud por pagar |  | 270.00 |  |  |
|  | 411401 | Gratificaciones por pagar |  | 500.00 |  |  |
|  | 411501 | Vacaciones por pagar |  | 250.00 |  |  |
|  | 415101 | CTS por pagar |  | 280.00 |  |  |
|  | 923101 | Costo de producción - costura | 4,300.00 |  |  |  |
|  | 791101 | Cargas imputables a cuenta de costos |  | 4,300.00 |  |  |
| 2026-11-30 · Diferencia de cambio por reexpresión de cuentas por cobrar (TC 3.77) | 121201 | Facturas por cobrar emitidas | 140.00 |  | Cliente EE. UU. Inc. |  |
|  | 776101 | Diferencia de cambio - ganancia |  | 140.00 |  |  |
| 2026-12-03 · Factura tejeduría S/ 2,500 + IGV: cancela devengo 2,450 y diferencia 50 | 421101 | Facturas por recibir (no emitidas) | 2,450.00 |  | Tejeduría Lima S.A.C. |  |
|  | 633301 | Producción encargada a terceros | 50.00 |  |  | TEJ |
|  | 401111 | IGV - cuenta propia | 450.00 |  |  |  |
|  | 421201 | Facturas por pagar emitidas |  | 2,950.00 | Tejeduría Lima S.A.C. |  |
|  | 921101 | Costo de producción - tejido | 50.00 |  |  |  |
|  | 791101 | Cargas imputables a cuenta de costos |  | 50.00 |  |  |
|  | 231103 | Productos en proceso - tela acabada | 6.84 |  | P-001 |  |
|  | 713101 | Variación de productos en proceso |  | 6.84 |  |  |
|  | 211101 | Productos terminados | 31.58 |  | PT-OP001 |  |
|  | 211101 | Productos terminados | 11.58 |  | PT-OP002 |  |
|  | 711101 | Variación de productos terminados |  | 43.16 |  |  |
|  | 692101 | Costo de ventas - productos terminados | 11.58 |  | PT-OP002 |  |
|  | 211101 | Productos terminados |  | 11.58 | PT-OP002 |  |
| 2026-12-10 · Exportación FOB 2: 450 OP-001 a US$ 4.50 | 121201 | Facturas por cobrar emitidas | 7,695.00 |  | Cliente EE. UU. Inc. |  |
|  | 701211 | Ventas de productos terminados - exportación |  | 7,695.00 | Cliente EE. UU. Inc. |  |
|  | 692101 | Costo de ventas - productos terminados | 5,676.95 |  | PT-OP001 |  |
|  | 211101 | Productos terminados |  | 5,676.95 | PT-OP001 |  |
| 2026-12-15 · Cobro embarque 1 al TC 3.80 | 104101 | Bancos - cuenta corriente | 26,600.00 |  |  |  |
|  | 121201 | Facturas por cobrar emitidas |  | 26,390.00 | Cliente EE. UU. Inc. |  |
|  | 776101 | Diferencia de cambio - ganancia |  | 210.00 |  |  |

## Libro mayor y balance de comprobación al 31/12/2026

| Cuenta | Nombre | Cargos | Abonos | Saldo deudor | Saldo acreedor |
|---|---|---|---|---|---|
| 104101 | Bancos - cuenta corriente | 26,600.00 | 0.00 | 26,600.00 |  |
| 121201 | Facturas por cobrar emitidas | 34,085.00 | 26,390.00 | 7,695.00 |  |
| 211101 | Productos terminados | 26,298.48 | 26,298.48 |  |  |
| 211102 | Productos terminados - saldos de producción | 120.00 | 0.00 | 120.00 |  |
| 221101 | Subproductos - segundas | 120.00 | 0.00 | 120.00 |  |
| 222101 | Desechos - retazos | 15.00 | 0.00 | 15.00 |  |
| 231101 | Productos en proceso - partida tejido | 16,900.00 | 16,900.00 |  |  |
| 231102 | Productos en proceso - partida teñido | 20,330.00 | 20,330.00 |  |  |
| 231103 | Productos en proceso - tela acabada | 17,396.84 | 15,010.32 | 2,386.52 |  |
| 231201 | Productos en proceso - OP corte | 16,010.32 | 16,010.32 |  |  |
| 231202 | Productos en proceso - OP costura | 30,935.32 | 30,935.32 |  |  |
| 241101 | Materias primas - hilo | 12,000.00 | 12,000.00 |  |  |
| 251101 | Materiales auxiliares - avíos | 1,500.00 | 1,000.00 | 500.00 |  |
| 391301 | Depreciación acumulada - maquinaria | 0.00 | 1,200.00 |  | 1,200.00 |
| 401111 | IGV - cuenta propia | 3,024.00 | 0.00 | 3,024.00 |  |
| 403101 | EsSalud por pagar | 0.00 | 270.00 |  | 270.00 |
| 403201 | ONP por pagar | 0.00 | 390.00 |  | 390.00 |
| 411101 | Remuneraciones por pagar | 0.00 | 2,610.00 |  | 2,610.00 |
| 411401 | Gratificaciones por pagar | 0.00 | 500.00 |  | 500.00 |
| 411501 | Vacaciones por pagar | 0.00 | 250.00 |  | 250.00 |
| 415101 | CTS por pagar | 0.00 | 280.00 |  | 280.00 |
| 421101 | Facturas por recibir (no emitidas) | 2,450.00 | 9,830.00 |  | 7,380.00 |
| 421201 | Facturas por pagar emitidas | 0.00 | 19,824.00 |  | 19,824.00 |
| 601101 | Compras de materias primas | 12,000.00 | 0.00 | 12,000.00 |  |
| 602101 | Compras de materiales auxiliares | 1,500.00 | 0.00 | 1,500.00 |  |
| 611101 | Variación de materias primas | 0.00 | 12,000.00 |  | 12,000.00 |
| 612101 | Variación de materiales auxiliares | 0.00 | 1,500.00 |  | 1,500.00 |
| 621101 | Sueldos y salarios | 3,000.00 | 0.00 | 3,000.00 |  |
| 621401 | Gratificaciones | 500.00 | 0.00 | 500.00 |  |
| 621501 | Vacaciones | 250.00 | 0.00 | 250.00 |  |
| 627101 | Régimen de prestaciones de salud (EsSalud) | 270.00 | 0.00 | 270.00 |  |
| 629101 | Compensación por tiempo de servicios | 280.00 | 0.00 | 280.00 |  |
| 633301 | Producción encargada a terceros | 9,880.00 | 0.00 | 9,880.00 |  |
| 636101 | Energía eléctrica | 800.00 | 0.00 | 800.00 |  |
| 681401 | Depreciación de maquinaria y equipo | 1,200.00 | 0.00 | 1,200.00 |  |
| 692101 | Costo de ventas - productos terminados | 26,298.48 | 0.00 | 26,298.48 |  |
| 701211 | Ventas de productos terminados - exportación | 0.00 | 33,945.00 |  | 33,945.00 |
| 711101 | Variación de productos terminados | 0.00 | 26,418.48 |  | 26,418.48 |
| 712101 | Variación de subproductos y desechos | 0.00 | 135.00 |  | 135.00 |
| 713101 | Variación de productos en proceso | 26,510.32 | 15,896.84 | 10,613.48 |  |
| 776101 | Diferencia de cambio - ganancia | 0.00 | 350.00 |  | 350.00 |
| 791101 | Cargas imputables a cuenta de costos | 0.00 | 16,180.00 |  | 16,180.00 |
| 921101 | Costo de producción - tejido | 2,500.00 | 0.00 | 2,500.00 |  |
| 922101 | Costo de producción - teñido | 2,940.00 | 0.00 | 2,940.00 |  |
| 923101 | Costo de producción - costura | 8,740.00 | 0.00 | 8,740.00 |  |
| 924101 | Costo de producción - CIF absorbidos | 1,760.00 | 0.00 | 1,760.00 |  |
| 929101 | Costo de producción - capacidad no absorbida | 240.00 | 0.00 | 240.00 |  |
| **Total** |  | **306,453.76** | **306,453.76** |  |  |

## Kárdex por lote

| Lote | Valoración | Fecha | Tipo | Cantidad | Costo | Desde | Hacia | Objeto |
|---|---|---|---|---|---|---|---|---|
| AV-001 | kardex | 2026-11-02 | ingreso | 3,000.00 | 1,500.00 |  | MP |  |
| AV-001 | kardex | 2026-11-16 | consumo | 1,500.00 | 750.00 | MP |  | OP-001 |
| AV-001 | kardex | 2026-11-16 | consumo | 500.00 | 250.00 | MP |  | OP-002 |
| HIL-001 | kardex | 2026-11-02 | ingreso | 1,000.00 | 12,000.00 |  | MP |  |
| HIL-001 | kardex | 2026-11-03 | custodia | 1,000.00 | 12,000.00 | MP | TEJ |  |
| HIL-001 | kardex | 2026-11-08 | consumo | 1,000.00 | 12,000.00 | TEJ |  | P-001 |
| P001-ACA | libro_costos | 2026-11-14 | ingreso | 950.00 | 0.00 |  | TIN |  |
| P001-ACA | libro_costos | 2026-11-15 | custodia | 950.00 | 0.00 | TIN | MP |  |
| P001-ACA | libro_costos | 2026-11-16 | consumo | 600.00 | 0.00 | MP |  | OP-001 |
| P001-ACA | libro_costos | 2026-11-16 | consumo | 220.00 | 0.00 | MP |  | OP-002 |
| P001-CRU | libro_costos | 2026-11-08 | ingreso | 980.00 | 0.00 |  | TEJ |  |
| P001-CRU | libro_costos | 2026-11-10 | custodia | 980.00 | 0.00 | TEJ | TIN |  |
| P001-CRU | libro_costos | 2026-11-14 | consumo | 980.00 | 0.00 | TIN |  | P-001 |
| PT-001 | libro_costos | 2026-11-25 | venta | 1,000.00 | 0.00 | PT |  |  |
| PT-001 | libro_costos | 2026-11-28 | ingreso | 1,450.00 | 0.00 |  | PT |  |
| PT-001 | libro_costos | 2026-12-10 | venta | 450.00 | 0.00 | PT |  |  |
| PT-002 | libro_costos | 2026-11-25 | venta | 500.00 | 0.00 | PT |  |  |
| PT-002 | libro_costos | 2026-11-28 | ingreso | 500.00 | 0.00 |  | PT |  |
| RET-001 | libro_costos | 2026-11-16 | ingreso | 15.00 | 0.00 |  | MP |  |
| SAL-001 | libro_costos | 2026-11-28 | ingreso | 20.00 | 0.00 |  | SAL |  |
| SEG-001 | libro_costos | 2026-11-28 | ingreso | 30.00 | 0.00 |  | SEG |  |

Existencias finales:

| Lote | Almacén | Cantidad | Costo en kárdex |
|---|---|---|---|
| AV-001 | MP | 1,000.00 | 500.00 |
| P001-ACA | MP | 130.00 | 0.00 |
| RET-001 | MP | 15.00 | 0.00 |
| SAL-001 | SAL | 20.00 | 0.00 |
| SEG-001 | SEG | 30.00 | 0.00 |

## Libro de costos y liquidación por objeto

| Objeto | Tipo | Estado | Acumulado | Recibido | Transferido | Vendido | Saldo |
|---|---|---|---|---|---|---|---|
| G-01 | grupo_produccion | abierto | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-001 | op | cerrado | 3,022.50 | 15,423.16 | 18,445.66 | 0.00 | 0.00 |
| OP-002 | op | cerrado | 4,037.50 | 4,027.16 | 8,064.66 | 0.00 | 0.00 |
| OS-C1 | orden_servicio | cerrado | 4,440.00 | 0.00 | 4,440.00 | 0.00 | 0.00 |
| OS-D1 | orden_servicio | cerrado | 2,940.00 | 0.00 | 2,940.00 | 0.00 | 0.00 |
| OS-T1 | orden_servicio | cerrado | 2,450.00 | 0.00 | 2,450.00 | 0.00 | 0.00 |
| P-001 | partida | abierto | 12,050.00 | 5,390.00 | 15,053.48 | 0.00 | 2,386.52 |
| RET-OP001 | subproducto | abierto | 0.00 | 15.00 | 0.00 | 0.00 | 15.00 |
| SEG-OP001 | subproducto | abierto | 0.00 | 120.00 | 0.00 | 0.00 | 120.00 |
| PT-OP001 | terminado | abierto | 0.00 | 18,222.24 | 0.00 | 18,222.24 | 0.00 |
| PT-OP002 | terminado | abierto | 0.00 | 8,076.24 | 0.00 | 8,076.24 | 0.00 |
| SAL-OP001 | terminado | abierto | 0.00 | 120.00 | 0.00 | 0.00 | 120.00 |

Composición del costo de las OP por componente (158):

| OP | Componente | Entró | Saldo |
|---|---|---|---|
| OP-001 | cif_fijo | 360.00 | 0.00 |
| OP-001 | cif_variable | 300.00 | 0.00 |
| OP-001 | mano_obra | 1,612.50 | 0.00 |
| OP-001 | material | 8,328.95 | 0.00 |
| OP-001 | servicio | 7,844.21 | 0.00 |
| OP-002 | cif_fijo | 600.00 | 0.00 |
| OP-002 | cif_variable | 500.00 | 0.00 |
| OP-002 | mano_obra | 2,687.50 | 0.00 |
| OP-002 | material | 3,028.95 | 0.00 |
| OP-002 | servicio | 1,248.21 | 0.00 |

Balance del libro de costos · periodo 2026-11 (función costo_balance_periodo):

| Objeto | Tipo | Saldo inicial | Acumulado | Recibido | Transferido | Vendido | Bajas | Compensado | Saldo final |
|---|---|---|---|---|---|---|---|---|---|
| G-01 | grupo_produccion | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-001 | op | 0.00 | 3,022.50 | 15,423.16 | 18,445.66 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-002 | op | 0.00 | 4,037.50 | 4,027.16 | 8,064.66 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-C1 | orden_servicio | 0.00 | 4,440.00 | 0.00 | 4,440.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-D1 | orden_servicio | 0.00 | 2,940.00 | 0.00 | 2,940.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-T1 | orden_servicio | 0.00 | 2,450.00 | 0.00 | 2,450.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| P-001 | partida | 0.00 | 12,000.00 | 5,390.00 | 15,010.32 | 0.00 | 0.00 | 0.00 | 2,379.68 |
| RET-OP001 | subproducto | 0.00 | 0.00 | 15.00 | 0.00 | 0.00 | 0.00 | 0.00 | 15.00 |
| SEG-OP001 | subproducto | 0.00 | 0.00 | 120.00 | 0.00 | 0.00 | 0.00 | 0.00 | 120.00 |
| PT-OP001 | terminado | 0.00 | 0.00 | 18,190.66 | 0.00 | 12,545.29 | 0.00 | 0.00 | 5,645.37 |
| PT-OP002 | terminado | 0.00 | 0.00 | 8,064.66 | 0.00 | 8,064.66 | 0.00 | 0.00 | 0.00 |
| SAL-OP001 | terminado | 0.00 | 0.00 | 120.00 | 0.00 | 0.00 | 0.00 | 0.00 | 120.00 |

Balance del libro de costos · periodo 2026-12 (función costo_balance_periodo):

| Objeto | Tipo | Saldo inicial | Acumulado | Recibido | Transferido | Vendido | Bajas | Compensado | Saldo final |
|---|---|---|---|---|---|---|---|---|---|
| G-01 | grupo_produccion | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-001 | op | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-002 | op | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-C1 | orden_servicio | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-D1 | orden_servicio | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-T1 | orden_servicio | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| P-001 | partida | 2,379.68 | 50.00 | 0.00 | 43.16 | 0.00 | 0.00 | 0.00 | 2,386.52 |
| RET-OP001 | subproducto | 15.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 15.00 |
| SEG-OP001 | subproducto | 120.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 120.00 |
| PT-OP001 | terminado | 5,645.37 | 0.00 | 31.58 | 0.00 | 5,676.95 | 0.00 | 0.00 | 0.00 |
| PT-OP002 | terminado | 0.00 | 0.00 | 11.58 | 0.00 | 11.58 | 0.00 | 0.00 | 0.00 |
| SAL-OP001 | terminado | 120.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 120.00 |

Balance físico por lote (vista inv_balance_lote): ingresos = consumos + ventas + pérdidas + existencia

| Lote | Valoración | Ingresos | Consumos | Ventas/devol. | Pérdidas | Existencia | Cuadra |
|---|---|---|---|---|---|---|---|
| AV-001 | kardex | 3,000.00 | 2,000.00 | 0.00 | 0.00 | 1,000.00 | Sí |
| HIL-001 | kardex | 1,000.00 | 1,000.00 | 0.00 | 0.00 | 0.00 | Sí |
| P001-ACA | libro_costos | 950.00 | 820.00 | 0.00 | 0.00 | 130.00 | Sí |
| P001-CRU | libro_costos | 980.00 | 980.00 | 0.00 | 0.00 | 0.00 | Sí |
| PT-001 | libro_costos | 1,450.00 | 0.00 | 1,450.00 | 0.00 | 0.00 | Sí |
| PT-002 | libro_costos | 500.00 | 0.00 | 500.00 | 0.00 | 0.00 | Sí |
| RET-001 | libro_costos | 15.00 | 0.00 | 0.00 | 0.00 | 15.00 | Sí |
| SAL-001 | libro_costos | 20.00 | 0.00 | 0.00 | 0.00 | 20.00 | Sí |
| SEG-001 | libro_costos | 30.00 | 0.00 | 0.00 | 0.00 | 30.00 | Sí |

## Conciliaciones e invariantes

| Control | Valores | Resultado |
|---|---|---|
| Balance cuadra: cargos = abonos | 306,453.76 = 306,453.76 | Cuadra |
| I9 · 23 por anexo = saldo de partida y OP en el libro (incl. O.S. en cero) | todas las diferencias = 0 | Cuadra |
| I9 · 231xxx total = objetos que controlan proceso | 2,386.52 = 2,386.52 | Cuadra |
| I9 · 211xxx = objetos terminados | 120.00 = 120.00 | Cuadra |
| I9 · 22xxxx = subproductos (segundas y retazos) | 135.00 = 135.00 | Cuadra |
| I9 · 241101 y 251101 = kárdex valorizado | 0.00 = 0.00; 500.00 = 500.00 | Cuadra |
| Costo de ventas: 692101 = salidas por venta del libro | 26,298.48 = 26,298.48 | Cuadra |
| Una sola capitalización: clase 9 de producción absorbida = capitalizado neto en 71 = costos de naturaleza que entraron al libro | 15,940.00 = 15,940.00 = 15,940.00 | Cuadra |
| 9 = 79 (destino completo) | 16,180.00 = 16,180.00 | Cuadra |
| Capacidad ociosa fuera del inventario (I14) | 929101 = 240.00; no entró a ningún objeto | Cuadra |
| I2 · costo incurrido = en objetos + vendido | 28,940.00 = 2,641.52 + 26,298.48 | Cuadra |
| I3/I4 · consolidado G-01 = Σ OP y terminados del grupo; sin movimientos de consolidación | 120.00 = 120.00 | Cuadra |
| I7 · cada fuente económica reconocida una vez | 13 acumulaciones, 13 fuentes distintas | Cuadra |
| I1 · transferencias suman cero por componente | 0 operaciones descuadradas | Cuadra |
| I13 · O.S. transitorias cerradas en cero | OS-T1 0.00, OS-D1 0.00, OS-C1 0.00 | Cuadra |

## Resultado por OP

| OP | Ventas FOB (S/) | Costo de ventas | Margen bruto | Margen % |
|---|---|---|---|---|
| OP-001 | 24,570.00 | 18,222.24 | 6,347.76 | 25.8 % |
| OP-002 | 9,375.00 | 8,076.24 | 1,298.76 | 13.9 % |

Ingresos financieros por diferencia de cambio: S/ 350.00 (reexpresión 140 + cobro 210); no modifican el costo.
