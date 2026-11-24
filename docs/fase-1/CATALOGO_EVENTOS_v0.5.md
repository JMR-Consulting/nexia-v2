# Catálogo de eventos · v0.5

Responde a las observaciones 27, 31, 36, 53, 56, 96, 98 y 100 (R1), 175–181 (R2) y 286–290, 365 (R3). Reemplaza a `CATALOGO_EVENTOS_v0.4.md`. Reglas generales en `ARQUITECTURA_v0.5.md` §5; el sobre y los nombres de este catálogo son contrato congelado para la fase 2 (ARQ §14).

Campos comunes de todo evento (sobre): `id`, `tipo`, `version_esquema`, `empresa_id`, `agregado_tipo`, `agregado_id`, `secuencia`, `documento_id`, `ocurrido_en` (fecha operativa), `registrado_en`, `usuario_id`, `compensa_evento_id` (si corrige otro).
Reglas (175–181 de v0.4; 286–290 de v0.5), implementadas en `DDL_FASE2_v0.5.sql`:

| Regla | Mecanismo | Prueba |
|---|---|---|
| El tipo sigue el formato `modulo.hecho` | `CHECK (tipo ~ '^[a-z_]+\.[a-z_]+$')` | DDL |
| Secuencia positiva asignada en la transacción del documento | `evento_publicar` con `secuencia_agregado` | T31 |
| Un evento compensatorio y su documento son de la misma empresa | FK compuestas (`empresa_id`, `compensa_evento_id`) y (`empresa_id`, `documento_id`) | T32 |
| Entrega por suscriptor aislada por empresa | `evento_entrega` con `empresa_id` y FK compuesta | T32 |
| Kárdex y libro de costos referencian eventos de su empresa | FK compuestas (`empresa_id`, `evento_id`) | DDL |
| Efecto y marca de procesado en la misma transacción; duplicado sin efecto; secuencia faltante detectada | `evento_marcar_procesado` y `suscriptor_cursor` | T31 |
| Dos consumidores del mismo evento: un solo efecto (288) | `evento_reclamar` con `FOR UPDATE SKIP LOCKED` sobre la entrega | T76 |
| El orden se exige solo entre eventos con entrega para el mismo suscriptor (286) | Predecesores pendientes buscados en `evento_entrega` del suscriptor | T31, T92 |
| Error con reintento y descarte autorizado; el cursor no retrocede (287) | `evento_marcar_error` (espera exponencial, máx. 24 h); `evento_descartar` con aprobación de otro usuario (`documentos.evento.descartar`); cursor con `greatest()` | T90 |
| El compensatorio corresponde al original (290) | Mismo agregado y módulo; tipo de anulación o ajuste (NX043) | T89 |
| Cada operación de kárdex, costo y asiento lleva el evento que la originó | Parámetro `evento` en las funciones; `conciliacion()` cruza por evento | Caso integral |
| El evento es inmutable | Trigger `evento_inmutable` | DDL |
| Esquema del contenido | DTO Pydantic por `tipo` y `version_esquema`; un cambio incompatible crea versión nueva | Fase 2 |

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
| `textil.consumo_hilo` | 1 | partida, lote de hilado, kg, costo, transformación | CON, CST, TRZ |
| `corte.consumo_avios` | 1 | OP, lote de avío, unidades, costo | CON, CST |
| `corte.retazos` | 1 | OP, kg, VNR, objeto subproducto | CON, CST, CTL |
| `cif.devengado` | 1 | periodo, planta, fijo y variable por naturaleza | CON |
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
| `inventario.perdida` | 1 | lote, objeto, cantidad, causa, anormal (NIC 2.16 a), acta | CON, CST, CTL |
| `terminado.vnr` / `cierre.vnr` | 1 | objeto (segundas, saldos), unidades, costo, precio esperado, costos de venta, VNR, provisión anterior, ajuste | CON, CTL |
| `indirectos.repartidos` | 1 | periodo, fondo, tasa, absorbido por OP, no absorbido | CON |

## Otros módulos (contrato definido; detalle en su fase)

| Evento | v | Productor | Campos propios | Suscriptores |
|---|---|---|---|---|
| `compra.recepcion` | 1 | Compras / Almacenes | OC, guía, lote, cantidad, costo al precio de la OC (sin comprobante) | CON, CTL, TRZ |
| `compra.comprobante` | 1 | Compras | comprobante, recepciones que cancela, diferencia de precio, IGV | CON, CST (diferencia, D-050), CTL |
| `inventario.custodia` | 1 | Almacenes | lote, de y a quién, guía; no cambia propiedad ni valor | CTL, TRZ |
| `compra.devolucion` | 1 | Compras | ingreso original, cantidad, nota de crédito | CON, CTL |
| `comprobante.recibido` | 1 | Compras | tipo, serie, número, emisor, base, IGV, detracción, validación SUNAT | CON, CTL |
| `comprobante.anulado` | 1 | Compras / Ventas | comprobante original, motivo | CON, CTL |
| `planilla.devengada` | 1 | Planillas | periodo, costo laboral completo por trabajador y centro | CON, CST |
| `guia.emitida` | 1 | Almacenes | GRE: origen, destino, transportista, ítems, cantidades, estado | CTL, TRZ |
| `partida.servicio_conforme` | 1 | Textil | O.S. de tejeduría o tintorería, partida receptora, kg conformes, importe | CON, CST (O.S. → partida), CTL, TRZ |
| `po.revisada` | 1 | Comercial | po_id, líneas con cantidad y estado | Manufactura, CTL |
| `venta.reconocida` | 1 | Ventas / Exportación | comprobante, líneas, OP, prendas, Incoterm, fecha de transferencia del control | CON, CST, CTL, TRZ |
| `exportacion.dam_regularizada` | 1 | Exportación | DAM, comprobantes, acogida a restitución | CON, CTL |
| `cierre.reexpresion` | 1 | Contabilidad | periodo, TC de cierre, saldos en moneda extranjera, diferencia | CON |
| `pago.registrado` | 1 | Tesorería | obligación, medio de pago, bancarizado, constancia de detracción | CON, CTL, TRZ |
