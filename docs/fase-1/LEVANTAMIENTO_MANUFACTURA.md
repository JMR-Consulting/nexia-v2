# Fase 1 · Levantamiento de Manufactura en el ERP actual de referencia

Fuente: recorrido de pantallas del ERP de escritorio de la empresa de referencia, 23/11/2026, solo consulta (ningún botón de generar ni grabar). Se registran estructuras y campos; no se copian datos ni nombres de clientes. Las capturas quedan fuera del repositorio.

## 1. Cadena de documentos observada

PO del cliente → OP (por estilo y versión) → grupo textil (agrupa OP) → orden de corte (por OP y color) → orden de confección (OP + secuencia, ligada a una orden de corte) → paquetes → operaciones y tickets → orden de acabado → packing list.

## 2. Documentos y campos

| Documento | Cabecera | Detalle | Observaciones para la v2 |
|---|---|---|---|
| PO del cliente | Cliente, temporada, PO, estilo del cliente, grupo, fecha de despacho, total e importe de prendas, destino | Estilos: estilo propio, OP, descripción, exportado/despachado/real, precio | La OP se genera desde la PO (botón "Genera O/P"). Existen OP de reposición y OP adicional. |
| OP (orden de producción) | Fábrica, código, estilo propio, versión, cliente, estilo cliente, clase, grupo, destino, fecha | Por presentación (color) y talla: prendas requeridas, a producir, despachadas, secuencia de operación, talla de packing, stock | La OP tiene versión y tarifado asignado. Requeridas ≠ a producir (sobrecorte). |
| Orden de corte | Código, grupo, OP, proveedor (puede ser tercero), código numerado, observaciones, estado | Por tizado × componente (cuerpo, refuerzo, tapete…): presentación, partida, capas programadas y reales, prendas programadas y cortadas, estado, fechas, proveedor | Cada componente consume su propia tela y partida. |
| Tela requerida (de la orden de corte) | Orden de corte | Por componente: lavado de paños, partida, código y descripción de tela, color, calidad, kg programados y atendidos, proveedor, total de la partida, bultos enviados y recibidos, retazos, puntas, entre cortes, tela fallada, devolución de primera y de segunda, stock actual | Es la liquidación de tela por orden de corte. **La partida se guarda como texto con varias partidas concatenadas**: en la v2 va como relación con kg por partida (resuelve D-006 con exactitud). |
| Orden de confección | OP, secuencia, orden de corte (numerado), correlativo | Estilo, presentación, prendas, mermas, estado de tickets y de avíos, tarifado y su versión, si tiene orden de compra, último paquete, fechas de explosión de avíos | Puede tener procesos externos y cambio de línea. |
| Paquete (bulto) | Orden de confección | Paquete, presentación, talla, cantidad, numeración desde–hasta, mermas, fecha de habilitado y de despacho; resumen por talla | Existe ajuste de terceros y saldos de costura. Base de la edición Confección. |
| Operaciones de la orden | Orden, secuencia, orden de corte | Por grupo (cuello, ensamble, etiqueta, mangas…): operación, variante, **tiempo estándar (min)**, familia y grupo de máquina, estado, prendas terminadas | Con lectura de tickets por paquete y operación se mide la eficiencia por trabajador. |
| Orden de compra / servicio | Número, clase (compra de avíos, compra de tela acabada para OP, etc.), proveedor, condición, moneda, estado, fechas, grupo, proceso textil, centro de costo | Ítems; hilados requeridos; insumos enviados; entregas | **La tela también se compra acabada**, sin pasar por partidas propias: la v2 debe aceptar tela comprada acabada y tela producida por partida. |
| Orden de servicio de confección | Es una orden de compra de clase "Servicios Manufactura", centro de costo Costura, emitida por Planeamiento (las demás órdenes de compra las emite Logística); grupo, taller, condición, moneda, fechas | Ítem "Servicio de confección", unidad, **precio por prenda** (calculado internamente a partir de la cotización), cantidad requerida y comprada, **cantidad recibida en 0** aunque la orden esté cerrada | El taller cobra por prenda; los minutos (costura, manual, inspección) están en el tarifado y en el reporte de producción de servicios, no en la O.S. La recepción del servicio no se registra en la O.S. |
| Orden de acabado | Orden, OP | Presentación, estilo cliente, talla, prendas, movimiento de origen, fecha | Tiene paquetes, operaciones y tickets propios. |
| Clasificación de segundas | Fecha o fábrica + OP | — | **Día abierto: 20/09/2012.** Es la pantalla donde Calidad debe ingresar las segundas (Control Calidad › Clasificación de segundas). No se registra desde 2012 por debilidad del control interno (confirmado por Pablo, 23/11/2026). |
| Segundas por hilandería (Control de Gestión) | Año | Proveedor de hilado, grupo, segundas por defecto: fibras muertas, hilo contaminado, irregularidad de hilo, motas y nudos | Calidad registra las segundas en el ERP con su motivo de defecto; es un reporte que pide el Directorio. La v2 registra la segunda por OP con motivo y origen del defecto (hilandería, tejeduría, tintorería, confección), para atribuirla y, si corresponde, reclamarla al proveedor. |

## 2.1 Certificaciones en el ERP de referencia

| Pantalla | Contenido | Observación |
|---|---|---|
| Grupos GOTS / Grupos Orgánicos | Código de grupo, cliente, fecha de actualización, usuario, tipo (GOTS, No GOTS, OCS), observación | Solo marca el grupo. 6 grupos GOTS desde 2020 (el último de agosto 2026); 0 grupos OCS. No guarda certificados, vigencias, certificados de transacción, lotes de hilado ni balance de masa. |
| Pedidos de información de aduana de destino | No se encontró pantalla | Se atienden fuera del ERP. |

## 3. Kárdex observados

Hilo crudo, hilo teñido, tela cruda, tela acabada, ítems, avíos por grupo, trazabilidad de telas por grupo, movimientos de confección, stocks por almacén.

## 4. Consecuencias para el diseño

1. Objeto de costo: OP; agrupador: grupo textil. Unidad de control: partida en textil, orden de corte desde corte (D-006), paquete dentro de confección.
2. Orden de corte con componentes: el consumo de tela se registra por componente y por partida, con kg.
3. Liquidación de tela por orden de corte con todos sus destinos: cortada, retazos, puntas, entre cortes, fallada, devolución de primera y de segunda, saldo.
4. Operaciones con tiempo estándar por orden de confección: de ahí sale el minuto estándar del estilo y, con los tickets, el minuto real por trabajador (D-008, D-016).
5. Tela comprada acabada como alternativa a la partida propia (D-012).
6. La O.S. al taller se emite por Planeamiento y se valoriza por prenda; la v2 debe registrar su recepción (prendas recibidas del taller por paquete), hoy ausente, y vincular los minutos del tarifado a la O.S.

## 5. Pendiente de levantar

- Ingreso a producto terminado (probable: movimientos de confección).
- Parte diario de mano de obra (registro de minutos por colaborador).
- Packing list (Acabados).

## Saldos de prendas (Pablo, 23/11/2026)

- Acabados arma un **packing list de saldos** por OP.
- Un botón de ese packing traslada las prendas al almacén de saldos, a cargo de la gerente de Logística (Sara).
- Desde ese almacén pasan a la tienda.
- Falta ubicar la pantalla en el ERP y ver qué documento genera el traslado (P-22).
