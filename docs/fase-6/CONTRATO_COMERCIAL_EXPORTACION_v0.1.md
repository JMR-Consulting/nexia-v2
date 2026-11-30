# Contrato de alcance · NEXIA Comercial y exportación · v0.1

Pablo, 30/11/2026 (D-144). Se trabaja por bloques; cada uno cierra con migración, endpoints, pruebas, pantalla y su línea en DECISIONES.md.

## Principios

| N.° | Principio |
|---|---|
| CE-1 | Un solo módulo, del pedido u orden de compra (PO) del cliente aceptado, con su negociación, hasta el packing list, la exportación y el drawback. Exige Ventas, por el comprobante de exportación. |
| CE-2 | Planta o tercero (D-144). Cada línea del pedido se produce en planta propia o se encarga a un tercero con RUC cuando no hay capacidad instalada. El módulo de producción (Confección hoy; Textil y Manufactura después) recibe la orden por evento (D-013). |
| CE-3 | Un pedido puede salir en uno o varios embarques; cada embarque tiene su packing list, su factura de exportación y su DAM. |
| CE-4 | El valor FOB es la base de todo: drawback, notas de crédito y reportes. Si el Incoterm no es FOB, el valor FOB se obtiene restando el flete y el seguro declarados. |
| CE-5 | Los montos se llevan en la moneda del pedido (normalmente USD) y en soles al tipo de cambio de la fecha del comprobante, como en Ventas. |

## Bloques

| Bloque | Contenido | Estado |
|---|---|---|
| C.1 | Pedido del cliente: cliente, número y fecha de la PO, Incoterm (los 11 de Incoterms 2020), puerto, moneda, condiciones y fecha de embarque pactada. Líneas por estilo del cliente, color y talla, con cantidad y precio. Negociación: cada cambio de precio, cantidad, fecha o condición queda como revisión con su motivo y lo que había antes, hasta la aceptación. Estados: en negociación, aceptado, en producción, embarcado parcial, embarcado, cerrado, anulado | Hecho (D-145) |
| C.2 | Producción del pedido: el pedido aceptado se desagrega en órdenes de producción, una por cada destino. A planta: orden de servicio interna de Confección. A tercero: servicio de taller externo con RUC (D-135). Seguimiento de avance y fechas por pedido | Hecho (D-147) |
| C.3 | Embarque y packing list: cajas con prendas por modelo, color y talla, peso neto y bruto, y medidas. Factura comercial y comprobante de exportación en Ventas. DAM, con su número y fechas de numeración y de embarque. Valor FOB por línea y subpartida nacional | Embarque, packing list, DAM y FOB hechos (D-148); comprobante de exportación en Ventas y subpartida por hacer |
| C.4 | Notas de crédito de exportación ligadas a su DAM, con alerta de rectificación pendiente cuando la nota de crédito no está reflejada en la DAM | Por hacer |
| C.5 | Drawback (restitución simplificada). Insumos importados (DAM de importación, valor CIF, fecha de nacionalización) asignados a cada exportación según el consumo del modelo. Controles: CIF de los insumos hasta el 50 % del FOB; insumos importados dentro de los 36 meses anteriores al embarque; solicitud dentro de los 180 días hábiles desde el término del embarque; tope de US$ 20 millones anuales por subpartida y empresa. Monto: 3 % del FOB, con tope del 50 % del costo de producción (tomado del motor de costos). Seguimiento de la solicitud hasta el abono | Por hacer |
| C.6 | Tablero del pedido: cumplimiento de fechas, saldo por embarcar y rentabilidad por pedido (precio frente a costo de producción de planta o de tercero) | Por hacer |

## Lo que necesita la dirección (en PENDIENTES.md)

| Pendiente | Tema |
|---|---|
| P-80 | Muestras reales, aunque sea con datos tachados, de una PO de cliente, un packing list y un expediente de drawback |
| P-81 | Tratamiento contable y tributario del drawback: cuenta del derecho por cobrar, cuenta del ingreso y oportunidad de reconocimiento |

## Textil (alcance acordado; se programa después de Comercial y exportación)

Va del ingreso del hilo, a planta o a un tercero, hasta la entrega de la tela acabada (lavada o teñida), a la producción propia o a un taller externo. Etapas: hilo recibido (propio o del cliente), tejeduría, tela cruda, tintorería o lavandería, tela acabada y entrega. Cada etapa puede hacerse en planta o encargarse a un tercero (CE-2). Se controlan partidas, kilos y metros, rendimiento y mermas. Antes de programarlo hace falta levantar el proceso en una tejeduría o tintorería real (P-82).
