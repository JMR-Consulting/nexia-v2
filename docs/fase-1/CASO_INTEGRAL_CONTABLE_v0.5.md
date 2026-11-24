# Caso integral contable · v0.5

Reemplaza a `CASO_INTEGRAL_CONTABLE_v0.4.md` (historial). Responde a 320–356 y 366 de R3. Empresa exportadora ficticia; cifras en soles. El caso corre en PostgreSQL 16 sobre `DDL_FASE2_v0.5.sql` con `pruebas_diseno/caso_integral_v05.py`; las secciones numeradas de abajo son su salida sin editar (`CASO_INTEGRAL_resultados_v05.md`).

## Qué cambió respecto de v0.4

| Obs. | v0.4 | v0.5 |
|---|---|---|
| 334 | Terminado el 28/11, antes de MOD y CIF del 30/11 | Planilla, CIF y terminado el 30/11, en ese orden (pasos 15–17) |
| 335 | Venta el 25/11, antes del terminado | Embarque 1 el 03/12; embarque 2 el 10/01/2027 (pasos 19, 25) |
| 341 | Factura tardía con noviembre abierto | Noviembre cerrado (costos y contabilidad) antes de la factura; un costo y un asiento de noviembre se rechazan después del cierre (paso 18) |
| 336, 337, 340 | Diferencia de OP-001 al terminado y al costo de ventas sin distinguir | Se reabren las OP con aprobación del gerente; la diferencia pasa por la OP a primeras, segundas y saldos por unidades; lo vendido sale referenciado a la venta 1 (paso 20) |
| 320 | Compra con IGV al ingreso | Recepción (4211) y factura (4212 + IGV) separadas (pasos 1–4) |
| 322, 323, 324 | 701211; 681401 / 391301; segundas en 221101 | 702111; 684121 / 395201; segundas en 211103 |
| 325, 343 | Sin pérdida anormal | 10 kg de tela de P-001 dañados: 692501 / 231103 (paso 21) |
| 347–354 | Segundas y saldos al VNR como asignación inicial | Costo unitario y luego desvalorización 695 / 292; VNR actualizado al cierre con reversión limitada (pasos 17, 23) |
| 345 | 20 rechazadas sin rastro | Lote SEG-TAL (20, rechazo del taller, no pagadas) y SEG-INS (10, inspección) (pasos 14, 17) |
| 338, 339 | Conciliación solo al final | `conciliacion()` después de cada paso; tabla de los S/ 15,940 por fuente (§7) |
| 366 | Sin oráculo | `oraculo_caso_v05.py` y comparación (§2) |
| 342 | — | La diferencia de factura es cambio de estimación: periodo de la factura, sin reabrir noviembre |

## Supuestos

| Dato | Valor | Fuente |
|---|---|---|
| Hilo 30/1 | 1,000 kg a S/ 12.00 | Ejemplo |
| Avíos | 3,000 a S/ 0.50; 1,500 a OP-001 y 500 a OP-002 | Ejemplo |
| Tejido / teñido | 980 kg × S/ 2.50 / 980 kg × S/ 3.00; mermas 2.0 % y 3.06 % (estándar 2.5 % y 3.5 %, P-37) | Ejemplo |
| Corte | P-001 (950 kg) → OP-001 600 kg, OP-002 220 kg; quedan 130 kg | Ejemplo |
| Confección OP-001 | Taller: 1,500 enviadas, 1,480 conformes × S/ 3.00 | Ejemplo |
| Mano de obra | S/ 4,300; 12,000 minutos (OP-001 4,500; OP-002 7,500) | Ejemplo |
| CIF | Fijo S/ 1,200 (depreciación); variable S/ 800; capacidad normal 15,000 min (P-26) | Ejemplo |
| OP-001 | 1,500 prendas = 1,450 primeras + 30 segundas + 20 saldos; 15 kg de retazos a S/ 1.00 | Ejemplo |
| VNR | Segundas S/ 4.00 (sube a 4.50 al 31/12); saldos S/ 6.00 = precio − 0.50 de costos de venta (P-38, P-40) | Supuesto |
| Ventas FOB | 1,000 OP-001 a US$ 4.50 y 500 OP-002 a US$ 5.00 el 03/12 (TC 3.75); 450 OP-001 a US$ 4.50 el 10/01 (TC 3.80) | Ejemplo |
| Factura tardía | Tejeduría S/ 2,500 contra devengo S/ 2,450 (05/12) | Ejemplo |
| Cierre | TC 3.77 al 31/12; cobro del embarque 1 el 15/01 a 3.80 | Ejemplo |

Las cuentas siguen la propuesta de referencia de `MATRIZ_CONTABLE_v0.5.md`, que Pablo aprueba con el plan de la empresa (P-23). Los asientos se cargan con `asiento_registrar` desde el guion: el motor de plantillas es de la fase 2 (331, 364).

## Resultado de la ejecución

Generado por `caso_integral_v05.py` sobre `DDL_FASE2_v0.5.sql` en PostgreSQL 16, empresa ficticia. Cifras en soles.

### 1. Pasos y conciliación al cierre de cada paso

| N.° | Paso | Periodo | Filas conciliadas | Diferencias |
|---|---|---|---|---|
| 1 | Recepción de 1,000 kg de hilo a S/ 12.00 (guía; factura por recibir 4211) | 2026-11 | 2 | 0 |
| 2 | Factura de hilo S/ 12,000 + IGV: cancela la factura por recibir; IGV recién con el comprobante | 2026-11 | 2 | 0 |
| 3 | Recepción de 3,000 avíos a S/ 0.50 (603/613, no 601/611) | 2026-11 | 2 | 0 |
| 4 | Factura de avíos S/ 1,500 + IGV | 2026-11 | 2 | 0 |
| 5 | Hilo en custodia de la tejeduría (no cambia propiedad ni valor) | 2026-11 | 2 | 0 |
| 6 | Tejido de P-001: 1,000 kg hilo → 980 kg cruda (merma 2.0 %, estándar 2.5 %) | 2026-11 | 4 | 0 |
| 7 | Conformidad de tejeduría S/ 2,450 en OS-T1 y traslado a P-001; OS cerrada en cero | 2026-11 | 7 | 0 |
| 8 | Tela cruda en custodia de la tintorería | 2026-11 | 7 | 0 |
| 9 | Teñido: 980 kg cruda → 950 kg acabada; P-001 = S/ 17,390 | 2026-11 | 10 | 0 |
| 10 | Tela acabada vuelve a planta | 2026-11 | 10 | 0 |
| 11 | Corte: OP-001 S/ 10,983.16, OP-002 S/ 4,027.16; quedan 130 kg en P-001 (S/ 2,379.68); avíos; 15 kg de retazos a S/ 1.00 | 2026-11 | 17 | 0 |
| 12 | Fin de corte: las OP pasan a costura (misma OP, otra subcuenta) | 2026-11 | 19 | 0 |
| 13 | Envío al taller de 1,500 piezas cortadas de OP-001 (control físico de la OP; costo en el libro) | 2026-11 | 19 | 0 |
| 14 | Taller: 1,480 conformes pagadas a S/ 3.00; las 20 rechazadas vuelven como segundas y no se pagan (control D-028) | 2026-11 | 22 | 0 |
| 15 | Planilla S/ 4,300 por 12,000 minutos: OP-001 1,612.50, OP-002 2,687.50 | 2026-11 | 24 | 0 |
| 16 | CIF S/ 2,000: absorbidos 1,760.00 (clase 9 → 23 / 71); 240.00 de capacidad ociosa a 6924 contra 79 (no entra a ningún objeto ni a la 71, I14) | 2026-11 | 26 | 0 |
| 17 | Terminado: PT-OP001 17,816.30; segundas 368.62 → VNR 120.00 (695: 248.62); saldos 245.74 → VNR 120.00 (695: 125.74); PT-OP002 8,064.66. 30 segundas = 20 rechazadas del taller + 10 de inspección | 2026-11 | 36 | 0 |
| 18 | Cierre de noviembre: costos (sin O.S. con saldo, I13) y contabilidad. Prueba de inmutabilidad: costo con periodo 2026-11 → NX060; asiento del 30/11 → NX101 | 2026-11 | 36 | 0 |
| 19 | Embarque FOB 1 (03/12): venta US$ 7,000 = S/ 26,250; costo OP-001 12,287.10 (1,000/1,450), OP-002 8,064.66 | 2026-12 | 38 | 0 |
| 20 | Factura tardía S/ 50 (05/12): P-001 6.84 (130 kg); OP-001 31.58 → primeras 30.53 (vendido 21.06, queda 9.47), segundas 0.63, saldos 0.42; OP-002 11.58 → todo a costo de ventas. OP reabiertas con aprobación del gerente | 2026-12 | 45 | 0 |
| 21 | Pérdida anormal: 10 kg de P-001, S/ 183.58 a 6925 con abono a 23 (una sola vez) | 2026-12 | 46 | 0 |
| 22 | Reexpresión al cierre de diciembre (TC 3.77): ganancia S/ 140 | 2026-12 | 46 | 0 |
| 23 | VNR al 31/12: segundas reversión 14.37 (≤ 248.62 registrado); saldos +0.42 por la diferencia de factura | 2026-12 | 46 | 0 |
| 24 | Cierre de diciembre: costos y contabilidad | 2026-12 | 46 | 0 |
| 25 | Embarque FOB 2 (10/01): US$ 2,025 = S/ 7,695; costo OP-001 5,538.67 (saldo completo, incluye 9.47 de la diferencia) | 2027-01 | 47 | 0 |
| 26 | Cobro del embarque 1 (TC 3.80): diferencia de cambio S/ 210 | 2027-01 | 47 | 0 |

### 2. Comparación con el oráculo independiente

| Cifra | Oráculo | Base de datos | Resultado |
|---|---|---|---|
| P-001 al cierre | 2,202.94 | 2,202.94 | cuadra |
| Segundas al costo | 369.25 | 369.25 | cuadra |
| Saldos al costo | 246.16 | 246.16 | cuadra |
| Provisión 292 al cierre | 360.41 | 360.41 | cuadra |
| Costo de ventas total | 25,923.07 | 25,923.07 | cuadra |
| Pérdida anormal (6925) | 183.58 | 183.58 | cuadra |
| CIF no absorbidos (6924) | 240.00 | 240.00 | cuadra |
| Ventas | 33,945.00 | 33,945.00 | cuadra |
| Diferencia de cambio | 350.00 | 350.00 | cuadra |

Además, cada paso comparó con el oráculo sus importes intermedios (costo de corte, total de cada OP, CIF, costo de ventas, reparto de la diferencia, pérdida y VNR) con `assert`: el caso no termina si alguno difiere.

### 3. Reparto de la factura tardía (S/ 50.00) frente a R3

| Destino | R3 (sobre 1,450 primeras) | v0.5 (D-049 reformulada: 1,500 prendas) | Cuenta |
|---|---|---|---|
| P-001 (130 kg en proceso) | 6.84 | 6.84 | 231103 |
| Costo de ventas OP-001 (1,000 vendidas) | 21.78 | 21.06 | 692111 |
| Terminado OP-001 (450 en almacén) | 9.80 | 9.47 | 211101 |
| Segundas OP-001 (30) | — | 0.63 | 211103 |
| Saldos OP-001 (20) | — | 0.42 | 211102 |
| Costo de ventas OP-002 (500 vendidas) | 11.58 | 11.58 | 692111 |
| Total | 50.00 | 50.00 |  |

La diferencia con R3 (0.73 + 0.32) es consecuencia de la D-049 reformulada aprobada: segundas y saldos son producto principal a costo unitario, así que la diferencia de OP-001 se reparte entre 1,500 prendas y no entre 1,450. Si el revisor sostiene el reparto sobre 1,450, el cambio es de un parámetro (fracciones del paso 20); el resto del circuito no cambia.

### 4. Balance de comprobación al 15/01/2027

| Cuenta | Nombre | Cargos | Abonos | Saldo deudor | Saldo acreedor |
|---|---|---|---|---|---|
| 104101 | Cuentas corrientes operativas | 26,600.00 | 0.00 | 26,600.00 | 0.00 |
| 121201 | Facturas por cobrar emitidas en cartera | 34,085.00 | 26,390.00 | 7,695.00 | 0.00 |
| 211101 | Productos terminados - primeras | 25,923.07 | 25,923.07 | 0.00 | 0.00 |
| 211102 | Productos terminados - saldos de producción | 246.16 | 0.00 | 246.16 | 0.00 |
| 211103 | Productos terminados - segundas | 369.25 | 0.00 | 369.25 | 0.00 |
| 222101 | Desechos y desperdicios - retazos | 15.00 | 0.00 | 15.00 | 0.00 |
| 231101 | Productos en proceso - partida en tejido | 16,900.00 | 16,900.00 | 0.00 | 0.00 |
| 231102 | Productos en proceso - partida en teñido | 20,330.00 | 20,330.00 | 0.00 | 0.00 |
| 231103 | Productos en proceso - tela acabada | 17,440.00 | 15,237.06 | 2,202.94 | 0.00 |
| 231201 | Productos en proceso - OP en corte | 16,010.32 | 16,010.32 | 0.00 | 0.00 |
| 231202 | Productos en proceso - OP en costura | 30,978.48 | 30,978.48 | 0.00 | 0.00 |
| 241101 | Materias primas para productos manufacturados - hilo | 12,000.00 | 12,000.00 | 0.00 | 0.00 |
| 251101 | Materiales auxiliares - avíos | 1,500.00 | 1,000.00 | 500.00 | 0.00 |
| 292101 | Desvalorización de productos terminados - costo | 14.37 | 374.78 | 0.00 | 360.41 |
| 395201 | Depreciación acumulada - maquinaria y equipo (costo) | 0.00 | 1,200.00 | 0.00 | 1,200.00 |
| 401111 | IGV - cuenta propia | 3,024.00 | 0.00 | 3,024.00 | 0.00 |
| 403101 | Instituciones públicas - EsSalud | 0.00 | 270.00 | 0.00 | 270.00 |
| 403201 | Instituciones públicas - ONP | 0.00 | 390.00 | 0.00 | 390.00 |
| 411101 | Sueldos y salarios por pagar | 0.00 | 2,610.00 | 0.00 | 2,610.00 |
| 411401 | Gratificaciones por pagar | 0.00 | 500.00 | 0.00 | 500.00 |
| 411501 | Vacaciones por pagar | 0.00 | 250.00 | 0.00 | 250.00 |
| 415101 | Compensación por tiempo de servicios | 0.00 | 280.00 | 0.00 | 280.00 |
| 421101 | Facturas no emitidas (recepción sin comprobante) | 15,950.00 | 23,330.00 | 0.00 | 7,380.00 |
| 421201 | Facturas emitidas por pagar | 0.00 | 19,824.00 | 0.00 | 19,824.00 |
| 602101 | Compras de materias primas - productos manufacturados | 12,000.00 | 0.00 | 12,000.00 | 0.00 |
| 603101 | Compras de materiales auxiliares | 1,500.00 | 0.00 | 1,500.00 | 0.00 |
| 612101 | Variación de materias primas | 0.00 | 12,000.00 | 0.00 | 12,000.00 |
| 613101 | Variación de materiales auxiliares | 0.00 | 1,500.00 | 0.00 | 1,500.00 |
| 621101 | Sueldos y salarios | 3,000.00 | 0.00 | 3,000.00 | 0.00 |
| 621401 | Gratificaciones | 500.00 | 0.00 | 500.00 | 0.00 |
| 621501 | Vacaciones | 250.00 | 0.00 | 250.00 | 0.00 |
| 627101 | Régimen de prestaciones de salud | 270.00 | 0.00 | 270.00 | 0.00 |
| 629101 | Compensación por tiempo de servicios | 280.00 | 0.00 | 280.00 | 0.00 |
| 633101 | Producción encargada a terceros | 9,880.00 | 0.00 | 9,880.00 | 0.00 |
| 636101 | Energía eléctrica | 800.00 | 0.00 | 800.00 | 0.00 |
| 684121 | Depreciación de IME - maquinarias y equipos (costo) | 1,200.00 | 0.00 | 1,200.00 | 0.00 |
| 692111 | Costo de ventas - productos terminados - terceros | 25,923.07 | 0.00 | 25,923.07 | 0.00 |
| 692401 | Costo de producción no absorbido - productos terminados | 240.00 | 0.00 | 240.00 | 0.00 |
| 692501 | Costo de ineficiencia - pérdida anormal | 183.58 | 0.00 | 183.58 | 0.00 |
| 695201 | Gastos por desvalorización - productos terminados | 374.78 | 14.37 | 360.41 | 0.00 |
| 702111 | Productos terminados - venta local/exterior - terceros | 0.00 | 33,945.00 | 0.00 | 33,945.00 |
| 711101 | Variación de productos terminados | 0.00 | 26,538.48 | 0.00 | 26,538.48 |
| 712101 | Variación de subproductos, desechos y desperdicios | 0.00 | 15.00 | 0.00 | 15.00 |
| 713101 | Variación de productos en proceso | 26,553.48 | 15,940.00 | 10,613.48 | 0.00 |
| 776101 | Diferencia en cambio - ganancia | 0.00 | 350.00 | 0.00 | 350.00 |
| 791101 | Cargas imputables a cuenta de costos y gastos | 0.00 | 16,180.00 | 0.00 | 16,180.00 |
| 921101 | Costo de producción - tejido | 2,500.00 | 0.00 | 2,500.00 | 0.00 |
| 922101 | Costo de producción - teñido | 2,940.00 | 0.00 | 2,940.00 | 0.00 |
| 923101 | Costo de producción - costura | 8,740.00 | 0.00 | 8,740.00 | 0.00 |
| 924101 | Costo de producción - CIF absorbidos | 1,760.00 | 0.00 | 1,760.00 | 0.00 |
|  | Totales | 320,280.56 | 320,280.56 |  |  |

### 5. Liquidación por objeto de costo (saldo acumulado al cierre de enero)

| Objeto | Tipo | Saldo inicial | Acumulado | Recibido | Transferido | Vendido | Bajas | Compensado | Saldo final |
|---|---|---|---|---|---|---|---|---|---|
| G-01 | grupo_produccion | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-001 | op | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OP-002 | op | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-C1 | orden_servicio | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-D1 | orden_servicio | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| OS-T1 | orden_servicio | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| P-001 | partida | 2,202.94 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 2,202.94 |
| PT-OP001 | terminado | 5,538.67 | 0.00 | 0.00 | 0.00 | 5,538.67 | 0.00 | 0.00 | 0.00 |
| PT-OP002 | terminado | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| RET-OP001 | subproducto | 15.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 15.00 |
| SAL-OP001 | terminado | 246.16 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 246.16 |
| SEG-OP001 | terminado | 369.25 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 369.25 |

### 6. Conciliación final (enero 2027): libro de costos, contabilidad y kárdex

| Control | Clave | Libro de costos | Contabilidad | Kárdex | Diferencia |
|---|---|---|---|---|---|
| cuenta | 241101 |  | 0.00 | 0.00 | 0.00 |
| cuenta | 251101 |  | 500.00 | 500.00 | 0.00 |
| fuente | cif.devengado 1009c11a OP-001 | 660.00 | 660.00 |  | 0.00 |
| fuente | cif.devengado 1009c11a OP-002 | 1,100.00 | 1,100.00 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 OP-001 | 0.00 | 0.00 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 OP-002 | 0.00 | 0.00 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 P-001 | 6.84 | 6.84 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 PT-OP001 | 9.47 | 9.47 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 PT-OP002 | 0.00 | 0.00 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 SAL-OP001 | 0.42 | 0.42 |  | 0.00 |
| fuente | compra.comprobante 519fa2d6 SEG-OP001 | 0.63 | 0.63 |  | 0.00 |
| fuente | corte.cerrado e0168e18 OP-001 | 0.00 | 0.00 |  | 0.00 |
| fuente | corte.cerrado e0168e18 OP-002 | 0.00 | 0.00 |  | 0.00 |
| fuente | corte.salida_tela e5df5dc7 OP-001 | 11,718.16 | 11,718.16 |  | 0.00 |
| fuente | corte.salida_tela e5df5dc7 OP-002 | 4,277.16 | 4,277.16 |  | 0.00 |
| fuente | corte.salida_tela e5df5dc7 P-001 | -15,010.32 | -15,010.32 |  | 0.00 |
| fuente | corte.salida_tela e5df5dc7 RET-OP001 | 15.00 | 15.00 |  | 0.00 |
| fuente | inventario.perdida 5b3422d5 P-001 | -183.58 | -183.58 |  | 0.00 |
| fuente | partida.servicio_conforme de8d302b OS-T1 | 0.00 | 0.00 |  | 0.00 |
| fuente | partida.servicio_conforme de8d302b P-001 | 2,450.00 | 2,450.00 |  | 0.00 |
| fuente | partida.servicio_conforme eb26e48f OS-D1 | 0.00 | 0.00 |  | 0.00 |
| fuente | partida.servicio_conforme eb26e48f P-001 | 2,940.00 | 2,940.00 |  | 0.00 |
| fuente | planilla.devengada 7708922c OP-001 | 1,612.50 | 1,612.50 |  | 0.00 |
| fuente | planilla.devengada 7708922c OP-002 | 2,687.50 | 2,687.50 |  | 0.00 |
| fuente | servicio.conformidad b30b626d OP-001 | 4,440.00 | 4,440.00 |  | 0.00 |
| fuente | servicio.conformidad b30b626d OS-C1 | 0.00 | 0.00 |  | 0.00 |
| fuente | terminado.ingresado 94313759 OP-001 | -18,430.66 | -18,430.66 |  | 0.00 |
| fuente | terminado.ingresado 94313759 OP-002 | -8,064.66 | -8,064.66 |  | 0.00 |
| fuente | terminado.ingresado 94313759 PT-OP001 | 17,816.30 | 17,816.30 |  | 0.00 |
| fuente | terminado.ingresado 94313759 PT-OP002 | 8,064.66 | 8,064.66 |  | 0.00 |
| fuente | terminado.ingresado 94313759 SAL-OP001 | 245.74 | 245.74 |  | 0.00 |
| fuente | terminado.ingresado 94313759 SEG-OP001 | 368.62 | 368.62 |  | 0.00 |
| fuente | textil.consumo_hilo ac6a7669 P-001 | 12,000.00 | 12,000.00 |  | 0.00 |
| fuente | venta.reconocida 2921a1c8 PT-OP001 | -5,538.67 | -5,538.67 |  | 0.00 |
| fuente | venta.reconocida 6f4de791 PT-OP001 | -12,287.10 | -12,287.10 |  | 0.00 |
| fuente | venta.reconocida 6f4de791 PT-OP002 | -8,064.66 | -8,064.66 |  | 0.00 |
| objeto | OP-001 | 0.00 | 0.00 |  | 0.00 |
| objeto | OP-002 | 0.00 | 0.00 |  | 0.00 |
| objeto | OS-C1 | 0.00 | 0.00 |  | 0.00 |
| objeto | OS-D1 | 0.00 | 0.00 |  | 0.00 |
| objeto | OS-T1 | 0.00 | 0.00 |  | 0.00 |
| objeto | P-001 | 2,202.94 | 2,202.94 |  | 0.00 |
| objeto | PT-OP001 | 0.00 | 0.00 |  | 0.00 |
| objeto | PT-OP002 | 0.00 | 0.00 |  | 0.00 |
| objeto | RET-OP001 | 15.00 | 15.00 |  | 0.00 |
| objeto | SAL-OP001 | 246.16 | 246.16 |  | 0.00 |
| objeto | SEG-OP001 | 369.25 | 369.25 |  | 0.00 |

Filas: {'cuenta': 2, 'fuente': 34, 'objeto': 11}; diferencias distintas de cero: 0.

### 7. Costos de conversión absorbidos, fuente por fuente (339)

| Fecha | Fuente | Documento | Objeto que la recibe | Componente | Importe | Evento |
|---|---|---|---|---|---|---|
| 2026-11-09 | conformidad | 0001-1 | OS-T1 | servicio | 2,450.00 | partida.servicio_conforme |
| 2026-11-14 | conformidad | 0002-1 | OS-D1 | servicio | 2,940.00 | partida.servicio_conforme |
| 2026-11-24 | conformidad | 0003-1 | OS-C1 | servicio | 4,440.00 | servicio.conformidad |
| 2026-11-30 | cif_reparto | 0001-1 | OP-001 | cif_fijo | 360.00 | cif.devengado |
| 2026-11-30 | cif_reparto | 0001-1 | OP-002 | cif_fijo | 600.00 | cif.devengado |
| 2026-11-30 | cif_reparto | 0001-1 | OP-001 | cif_variable | 300.00 | cif.devengado |
| 2026-11-30 | cif_reparto | 0001-1 | OP-002 | cif_variable | 500.00 | cif.devengado |
| 2026-11-30 | planilla_reparto | 0001-1 | OP-001 | mano_obra | 1,612.50 | planilla.devengada |
| 2026-11-30 | planilla_reparto | 0001-1 | OP-002 | mano_obra | 2,687.50 | planilla.devengada |
| 2026-12-05 | diferencia_factura | 0003-1 | P-001 | servicio | 50.00 | compra.comprobante |
|  |  |  |  | Total | 15,940.00 |  |

Total absorbido por fuentes de conversión: S/ 15,940.00 (R3 cita S/ 15,940 para v0.4: servicios 9,830 + mano de obra 4,300 + CIF 1,760 + diferencia 50). Cada fila es una operación con fuente única; la conciliación por fuente (sección 6) la cruza con su asiento objeto por objeto.

Destino (332): clase 9 S/ 15,940.00 + no absorbido 6924 S/ 240.00 = cuenta 79 S/ 16,180.00. La clase 9 recoge solo lo que se capitaliza; el no absorbido va directo a 6924 contra 79 y no entra a ningún objeto ni a la 71. Identidad sin doble capitalización: clase 9 = 71 neto S/ 15,940.00 = absorbido fuente por fuente S/ 15,940.00.

### 8. Doble capitalización

| Fuente | Operaciones | Fuentes distintas | Importe acumulado |
|---|---|---|---|
| cif_reparto | 4 | 4 | 1,760.00 |
| conformidad | 3 | 3 | 9,830.00 |
| consumo | 3 | 3 | 13,000.00 |
| diferencia_factura | 1 | 1 | 50.00 |
| planilla_reparto | 2 | 2 | 4,300.00 |

Cada fuente económica entra una sola vez al libro (índice único de fuente); movimientos con componentes no capitalizables: 0. El CIF no absorbido (6924), la pérdida anormal (6925) y la desvalorización (695) no están en ningún objeto: el libro conserva el costo y la provisión 292 vive solo en contabilidad (capa financiera, conciliada en la sección 2).

### 9. Kárdex de materiales (rubros valorizados en el kárdex)

| Lote | Fecha | Tipo | Cantidad | Costo |
|---|---|---|---|---|
| AV-001 | 2026-11-03 | ingreso | 3,000.00 | 1,500.00 |
| AV-001 | 2026-11-16 | consumo | 500.00 | 250.00 |
| AV-001 | 2026-11-16 | consumo | 1,500.00 | 750.00 |
| HIL-001 | 2026-11-02 | ingreso | 1,000.00 | 12,000.00 |
| HIL-001 | 2026-11-03 | custodia | 1,000.00 | 12,000.00 |
| HIL-001 | 2026-11-08 | consumo | 1,000.00 | 12,000.00 |

### Resultado

TODO CUADRA
