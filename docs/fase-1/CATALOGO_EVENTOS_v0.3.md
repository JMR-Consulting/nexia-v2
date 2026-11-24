# Catálogo de eventos · v0.3

> Historial: versión v0.3. **Reemplazada por `CATALOGO_EVENTOS_v0.4.md`.**

Responde a las observaciones 27, 31, 36, 53, 56, 96, 98 y 100. Reglas generales en `ARQUITECTURA_v0.3.md` §5.

Campos comunes de todo evento (sobre): `id`, `tipo`, `version_esquema`, `empresa_id`, `agregado_tipo`, `agregado_id`, `secuencia`, `documento_id`, `ocurrido_en` (fecha operativa), `registrado_en`, `usuario_id`, `compensa_evento_id` (si corrige otro).
Unidades: cantidades en la unidad base del ítem (`NUMERIC(18,6)`) más la unidad del documento; importes en moneda funcional (`NUMERIC(18,2)`) más moneda e importe original cuando aplica.
Corrección: siempre con un evento `*.anulado` o `*.ajustado` que referencia al original. Nunca edición.

Suscriptores: CON Contabilidad (síncrono por contrato, ver ARQ §4) · CTL Control (alertas) · TRZ Trazabilidad y expediente · CST Costos de plataforma · otros módulos por nombre.

## Plataforma

| Evento | v | Productor | Campos propios | Suscriptores |
|---|---|---|---|---|
| `inventario.movimiento_registrado` | 1 | Plataforma (a pedido de cualquier módulo) | movimiento_id, tipo (ingreso, salida, transferencia, ajuste, cambio de custodia), lote_id, ítem, ubicación origen y destino, propietario_id, custodio_id, cantidad, unidad, costo unitario, guía | CTL, TRZ |
| `inventario.conteo_cerrado` | 1 | Almacenes | conteo_id, líneas con diferencia, ajuste propuesto | CTL |
| `inventario.ajuste_aprobado` | 1 | Almacenes | conteo_id, lote, ubicación, sobrante o faltante, importe, aprobado por | CON, CTL |
| `costo.movimiento_registrado` | 1 | Plataforma | movimiento_costo_id, objeto_costo_id, operación, proceso, rubro, importe, cantidad, origen | CTL |
| `costo.transferido` | 1 | Plataforma | grupo_movimiento_id, objeto origen, objetos destino con importe y cantidad, motivo (consumo de partida, conformidad de O.S.) | CON (reclasificación de anexo en la 23), CTL |
| `costo.distribuido` | 1 | Plataforma | grupo_movimiento_id, objeto origen, base de reparto, destinos con base e importe | CON, CTL |
| `objeto_costo.creado` | 1 | Plataforma | objeto_costo_id, tipo, padre, referencia, módulo | CTL |
| `periodo.cerrado` | 1 | Plataforma | periodo, módulo | CON, CTL |

## Manufactura

| Evento | v | Campos propios | Suscriptores |
|---|---|---|---|
| `op.liberada` | 1 | op_id, objeto_costo_id, estilo_version_id, presupuesto_op_id, po_linea_ref | CTL, TRZ |
| `op.cancelada` | 1 | op_id, motivo, costo acumulado, destino del costo | CON, CTL |
| `op.cerrada` | 1 | op_id, balance de prendas por estado, liquidación_id | CON, CTL |
| `op.reabierta` | 1 | op_id, autorizado por, motivo | CON, CTL |
| `corte.salida_tela` | 1 | orden_corte_id, lote_id, kg, propietario, origen del lote | CON, CST, TRZ |
| `corte.cerrado` | 1 | orden_corte_id, prendas cortadas, kg consumidos, retazos, puntas, fallada, devoluciones | CON, CST, CTL |
| `paquete.enviado` | 1 | paquete_id, orden_confeccion_id, taller, guía, cantidad | CTL, TRZ |
| `paquete.recibido` | 1 | paquete_id, aceptadas, rechazadas, faltantes, custodio que recibe | CON, CST, CTL, TRZ, Compras (conformidad de la O.S.) |
| `servicio.conformidad` | 1 | O.S. y su objeto de costo, objeto receptor (OP u orden de confección), prendas conformes, precio pactado, importe | CON, CST (acumula en la O.S. y transfiere al receptor), CTL, TRZ |
| `grupo.creado` / `grupo.op_agregada` | 1 | grupo_produccion_id, objeto de costo, OP agregada | CST, CTL |
| `parte.registrado` | 1 | trabajador_id, fecha, proceso, centro de costo, OP, minutos pagados | CST, CTL |
| `ticket.registrado` | 1 | paquete_id, operación, trabajador, minutos estándar | CST |
| `segunda.declarada` | 1 | OP, paquete, cantidad (puede ser 0), motivo, proceso y tercero de origen | CON, CTL, TRZ |
| `segunda.dispuesta` | 1 | segunda_id, disposición (venta, destrucción, reproceso, devolución, donación), documento | CON, CTL |
| `reproceso.cerrado` | 1 | orden_reproceso_id, paquete, costo, normal o anormal | CON, CST |
| `terminado.ingresado` | 1 | OP, paquetes, cantidades por talla y presentación, costo de unidades | CON, CTL, TRZ |
| `saldo.packing_emitido` | 1 | OP, cajas, cantidades, contrato_cliente_id, fecha de liberación | CTL, TRZ |
| `saldo.recibido` | 1 | packing de saldos, cantidades recibidas, diferencia | CTL |
| `merma.declarada` | 1 | proceso, lote u OP, kg o prendas, normal o anormal, informe técnico | CON, CTL |
| `indirectos.repartidos` | 1 | periodo, fondo, tasa, absorbido por OP, no absorbido | CON |

## Otros módulos (contrato definido; detalle en su fase)

| Evento | v | Productor | Campos propios | Suscriptores |
|---|---|---|---|---|
| `compra.ingreso` | 1 | Compras | OC, lote, cantidad, costo | CON, CTL, TRZ |
| `compra.devolucion` | 1 | Compras | ingreso original, cantidad, nota de crédito | CON, CTL |
| `comprobante.recibido` | 1 | Compras | tipo, serie, número, emisor, base, IGV, detracción, validación SUNAT | CON, CTL |
| `comprobante.anulado` | 1 | Compras / Ventas | comprobante original, motivo | CON, CTL |
| `planilla.devengada` | 1 | Planillas | periodo, costo laboral completo por trabajador y centro | CON, CST |
| `guia.emitida` | 1 | Almacenes | GRE: origen, destino, transportista, ítems, cantidades, estado | CTL, TRZ |
| `partida.servicio_conforme` | 1 | Textil | O.S. de tejeduría o tintorería, partida receptora, kg conformes, importe | CON, CST (O.S. → partida), CTL, TRZ |
| `po.revisada` | 1 | Comercial | po_id, líneas con cantidad y estado | Manufactura, CTL |
| `venta.reconocida` | 1 | Ventas / Exportación | comprobante, líneas, OP, prendas, Incoterm, fecha de transferencia del control | CON, CST, CTL, TRZ |
| `exportacion.dam_regularizada` | 1 | Exportación | DAM, comprobantes, acogida a restitución | CON, CTL |
| `pago.registrado` | 1 | Tesorería | obligación, medio de pago, bancarizado, constancia de detracción | CON, CTL, TRZ |
