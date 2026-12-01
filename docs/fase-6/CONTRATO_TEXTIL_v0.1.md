# Contrato de alcance · NEXIA Textil · v0.1

Pablo, 30/11/2026 (D-150): proceso descrito para P-82. Va del ingreso del hilo a la tela acabada, entregada a Corte (Manufactura) o al cliente. Se trabaja por bloques; cada uno cierra con migración, endpoints, pruebas, pantalla y su línea en DECISIONES.md.

## El proceso, según Pablo

| Etapa | Qué entra | Qué sale | Lo que hay que ver |
|---|---|---|---|
| Ingreso del hilo | Hilo con guía de remisión (GR), peso bruto, por lote | Lote de hilo en kilos | El hilo se controla por lote y siempre en kilos |
| Tejeduría | Hilo (kg) con especificaciones del tipo de prenda y datos técnicos | Rollos de tela cruda de unos 20 kg, cada uno con su auditoría de calidad | Se entrega el crudo por kilos, pero se cobra por los kilos de hilo recibidos: hasta 1.5 % menos de peso que hoy no se ve |
| Tintorería | Tela cruda con datos técnicos y color aprobado por el cliente | Tela teñida | Diferencia de peso entre crudo y teñido |
| Lavado | Tela teñida, casi siempre en otro taller | Tela lavada | Diferencia de peso |
| Traslados | El taller no siempre hace todo: la tela va y viene al almacén del cliente o de taller en taller, siempre con GR | — | Toda la cadena genera merma |

## Principios

| N.° | Principio |
|---|---|
| TX-1 | El control es por partida y siempre en kilos. El hilo, además, por lote: una partida sabe de qué lotes de hilo salió. |
| TX-2 | Cada etapa (tejido, teñido, lavado) se hace en planta o con un tercero con RUC (D-012, CE-2). La ruta es libre: de almacén a taller, de taller a taller, de vuelta al almacén. Cada salida y cada vuelta lleva su GR. |
| TX-3 | La merma se mide en cada salto: kilos enviados contra kilos recibidos, por etapa y por partida. Se compara con la tolerancia de la etapa; lo que pasa la tolerancia es merma anormal (D-007). |
| TX-4 | Lo que se cobra se controla contra lo que se recibió. Si el taller factura por kilos de hilo recibidos, la diferencia con el crudo entregado queda a la vista. |
| TX-5 | Sirve al dueño de la tela (exportadora o confeccionista que encarga a talleres) y al taller textil que presta el servicio (el hilo o la tela es del cliente). |
| TX-6 | Sin tablas por sector fuera de Textil (D-005): kilos, lotes, partidas y mermas usan el kárdex y el motor de costos comunes. La partida es objeto de costo (D-044). |

## Bloques

| Bloque | Contenido | Estado |
|---|---|---|
| X.1 | Ingreso de hilo por lote con GR: proveedor o cliente dueño, artículo (título y composición), lote del proveedor, bultos o conos, peso bruto, tara y neto en kg | Hecho (D-151) |
| X.2 | Partida y orden de tejido: especificación técnica (tipo de tejido, galga, diámetro, densidad, ancho, prenda destino), lotes de hilo asignados en kg, tejeduría en planta o tercero, salida con GR | Hecho (D-151) |
| X.3 | Recepción de rollos de tela cruda: número, kilos y auditoría de calidad por rollo; merma de tejido contra la tolerancia (1.5 %); kilos cobrados contra kilos recibidos; auditoría por defectos (D-151) | Hecho (D-152): recepción por guía y rollo, merma por tejeduría con su exceso, tabla de defectos, dictamen del auditor, reclamo con nota de crédito y reposición en planta. Pendiente P-87 |
| X.4 | Tintorería y lavado: envío con datos técnicos y color aprobado, recepción en kilos, merma por etapa, ruta libre entre almacén y talleres | Hecho (D-153): envío con color aprobado y clase de merma, salida desde el almacén o directo del taller anterior, recepción en kilos, merma y kilos cobrables por taller |
| X.5 | Liquidación de la partida: hilo, crudo, teñido, lavado y tela acabada en kilos; mermas normales y anormales; costo por kilo; entrega a Corte o al cliente | Hecho (D-154): rendimiento, merma visible e invisible, costo por kilo con toda la merma al costo, ingreso de la tela propia a la 24. Pendiente P-88 |
| X.6 | Control de la factura del servicio (Compras, por evento): kilos y precio pactado contra kilos recibidos | Hecho (D-154) |
