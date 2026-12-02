# Contrato de alcance · NEXIA Manufactura · v0.1

Pablo, 30/11/2026 (D-149). Retoma D-014, D-015 y la fase 3 del PLAN. Se trabaja por bloques; cada uno cierra con migración, endpoints, pruebas, pantalla y su línea en DECISIONES.md.

## Principios

| N.° | Principio |
|---|---|
| M-1 | El corazón es para todos los sectores y trabaja por OP (D-005). La OP lleva producto, cantidad, fechas y, si lo hay, el pedido del cliente. Tiene una ruta de etapas, la receta de materiales, el avance por etapa (entra, sale, merma, segunda), el producto terminado al almacén y la liquidación por proceso con su costo de ventas (D-007, P-63). |
| M-2 | Las etapas son configuración, no tablas por sector. Prendas: corte, costura, acabado y calidad. Alimentos: recepción, selección, proceso y envasado. Cada empresa arma su ruta. |
| M-3 | Corte, Costura, Acabado y Calidad son submódulos desmontables. Cada uno funciona en planta propia o con un tercero con RUC (D-012, CE-2) y se comunica por documentos y eventos (D-013). |
| M-4 | El actual módulo Confección del taller pasa a ser el submódulo Costura, sin perder datos ni funciones. La edición Confección es Manufactura con solo Costura y Calidad activas: el recorte de D-015. |
| M-5 | En la cadena, Textil entrega tela a Corte, y Manufactura entrega prendas acabadas a Comercial y exportación para el packing list. |

## Bloques

| Bloque | Contenido | Estado |
|---|---|---|
| M.1 | Catálogo: Manufactura con submódulos Corte, Costura, Acabado y Calidad. Confección pasa a Costura y su edición se mantiene | Hecho (D-155, D-168): Corte, Acabado y Calidad ya están en el catálogo como submódulos contratables |
| M.2 | Núcleo por OP para todos los sectores: OP, ruta de etapas, receta, avance por etapa, producto terminado en el kárdex, liquidación por proceso y costo de ventas (cierra P-63). El pedido de Comercial puede generar la OP por evento | En parte (D-161, D-163): OP, etapas, ruta, receta, avance por etapa, minutos por colaborador, control de producción, liquidación con ingreso a la 21 y costo de ventas por OP proporcional al embarque; la OP desde el pedido de Comercial (D-167). Falta: los ajustes de P-90 |
| M.3 | Corte: orden de corte desde la OP, consumo de tela por talla, paquetes numerados hacia Costura, retazos y mermas | En parte (D-162): orden de corte con tizado, tela por componente y partida, atención del almacén a la OP, tendidos, mermas por tipo y merma invisible. Falta: consumo por talla y paquetes numerados (P-86); devoluciones y desperdicio hechos (D-164) |
| M.4 | Costura: el taller actual, que recibe paquetes de Corte (OP propia) o del cliente (servicio) | Hecho como Confección; falta enlazarlo a la OP |
| M.5 | Acabado: planchado, etiquetado, embolsado y empaque por caja; prendas listas para el packing list; saldos de primera (D-022) | Hecho (D-165): distribución por color y talla, empaque por rangos de cajas con el formato del packing list y saldos de primera. Comercial recibe las prendas empacadas de su pedido (D-167) |
| M.6 | Calidad: auditorías por etapa, defectos, segundas (D-022) y reprocesos, para todas las etapas | Hecho (D-166): tabla de defectos, inspección por etapa de la OP con reproceso, segunda o merma, y resumen por etapa y defecto; la calidad del taller de Costura sigue en su submódulo |

## Lo que se necesita de la dirección

| N.° | Qué | Para |
|---|---|---|
| P-90 | Segundas a la 211103, valorización de los minutos e ingresos parciales antes de liquidar | M.2 y M.5 |
| P-86 | Orden de corte real (datos tachados): consumo por talla, numeración de paquetes (el resto ya se tomó de Gestión) | M.3 |
