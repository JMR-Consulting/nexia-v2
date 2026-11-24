# Modelo de datos v0.1 · Núcleo y Manufactura

Estado: **reemplazado por `MODELO_DATOS_v0.2.md`** (23/11/2026). Se conserva como historia. Basado en D-001 a D-018 y en `LEVANTAMIENTO_MANUFACTURA.md`.

## Reglas que el modelo cumple

| Regla | Cómo se cumple |
|---|---|
| Un solo tipo de ID (UUID) | Todas las tablas usan `id uuid`. Catálogos oficiales (SUNAT) también. |
| Desmontable (D-013) | Cada módulo es dueño de sus tablas. Entre módulos no hay llaves foráneas: se guarda el `id` del documento de otro módulo como referencia y se comunican por la tabla `evento`. Solo el núcleo puede ser referenciado con llave foránea por todos. |
| 6 dígitos + anexo + centro de costo (D-004) | `asiento_linea` lleva `cuenta` (6), `anexo_tipo`, `anexo_id`, `centro_costo_id`. |
| Contabilidad desde la operación | Cada `tipo_documento` tiene su `plantilla_asiento`; el asiento lo arma el motor, no el módulo. Si contabilidad no está activa, el evento queda sin procesar y no bloquea la operación. Si está activa y el asiento falla, el documento no se confirma. |
| Propio, tercero o mixto (D-012) | `modalidad` y `tercero_id` en orden de corte, orden de confección y procesos. |
| Dueño del material o servicio | `empresa.modalidad_material` por defecto y `op.material_de` (empresa / cliente) por OP. |

## Núcleo (obligatorio en todo cliente)

| Tabla | Campos principales | Para qué |
|---|---|---|
| `empresa` | ruc, razón social, moneda funcional, régimen, modalidad de material por defecto | Tenant |
| `usuario`, `rol`, `permiso`, `usuario_empresa` | — | Acceso por empresa y rol |
| `modulo_activo` | empresa, módulo, edición, vigencia | Lo que el cliente compró (D-014) |
| `tercero` | tipo y número de documento, nombre, país, es_cliente, es_proveedor, es_trabajador, es_taller | Clientes, proveedores, talleres, trabajadores en una sola tabla |
| `contrato_cliente` | cliente, vigencia, plazo de retención de saldos, exige certificación, formato de trazabilidad | Condiciones del cliente que el sistema hace cumplir (D-025, D-026) |
| `item` | código, descripción, tipo (hilo, tela, avío, prenda, servicio, envase, suministro), unidad SUNAT, rubro | Todo lo que se compra, produce o vende |
| `rubro` | código, cuenta de existencia, cuenta de gasto, afecta almacén, crédito fiscal, detracción | Lleva el ítem a su cuenta (v31, rescatado) |
| `centro_costo` | código, nombre, tipo (proceso, sede, área), destino (producción, administración, ventas) | Detalle del 9 y de los procesos |
| `almacen` | código, nombre, sede, `en_poder_de_tercero_id` | Incluye ubicaciones en terceros (taller, tejedor) |
| `tipo_documento` | código, módulo, serie, correlativo, plantilla de asiento | Numeración y contabilización |
| `documento` | tipo, serie, número, fecha, tercero, moneda, tipo de cambio, estado, asiento_id | Cabecera común: numera, da estado y enlaza el asiento. Cada módulo guarda su detalle en sus tablas |
| `evento` | tipo, documento, datos, procesado_en, error | Comunicación entre módulos (D-013) |

## Contabilidad (motor)

| Tabla | Campos principales |
|---|---|
| `cuenta` | código (6), nombre, naturaleza, acepta movimiento, pide anexo, pide centro de costo, fijo/variable |
| `plantilla_asiento` | tipo de documento, evento, descripción |
| `plantilla_linea` | orden, regla de cuenta (fija, desde rubro del ítem, desde tercero), cargo o abono, regla de importe, regla de anexo, regla de centro de costo |
| `asiento` | documento, fecha, periodo, estado (pendiente, contabilizado, extornado), modo (automático o supervisado) |
| `asiento_linea` | cuenta, cargo, abono, moneda, importe ME, anexo_tipo, anexo_id, centro_costo_id |
| `periodo` | año, mes, estado |

## Manufactura

| Tabla | Campos principales | Origen en el levantamiento |
|---|---|---|
| `estilo`, `estilo_version` | código, cliente, temporada, versión vigente | OP con versión |
| `estilo_componente` | componente (cuerpo, refuerzo, tapete…), ítem de tela, consumo por prenda | Tizado por componente |
| `estilo_operacion` | proceso (corte, costura, manual, inspección, acabado), operación, variante, **minutos estándar**, familia de máquina | Operaciones con T/S |
| `grupo_produccion` | código, descripción, temporada | Grupo textil |
| `op` | número, estilo_version, cliente, grupo, tipo (normal, muestra), muestra_cobrable, material_de, estado, referencia a PO (sin llave foránea) | OP (D-006, D-009) |
| `op_detalle` | presentación (color), talla, requeridas, a producir, % sobrecorte | Detalle de la OP |
| `lote_tela` | ítem de tela, origen (partida propia, compra acabada, del cliente), kg, costo por kg, almacén | Tela comprada acabada (hallazgo 2) |
| `orden_corte` | OP, presentación, modalidad (propio, tercero), tercero, estado | Orden de corte |
| `orden_corte_tizado` | tizado, componente, capas programadas y reales, prendas programadas y cortadas | Grilla de la orden de corte |
| `orden_corte_consumo` | componente, **lote_tela (una fila por partida)**, kg entregados, kg consumidos, retazos, puntas, entre cortes, fallada, devolución 1.ª y 2.ª | Corrige las partidas concatenadas |
| `orden_confeccion` | OP, orden de corte, secuencia, modalidad (planta, taller), tercero (taller), línea, precio por prenda y su origen (cotización), minutos de costura, manual e inspección | Orden de confección + O.S. |
| `paquete` | orden de confección, presentación, talla, cantidad, numeración desde–hasta, estado | Paquetes |
| `paquete_movimiento` | tipo (envío a taller, recepción del taller, ingreso a acabado, encajado), fecha, cantidad, mermas | **Recepción del taller (hoy no existe)** |
| `ticket` | paquete, estilo_operacion, trabajador, fecha, minutos estándar, minutos reales | Eficiencia por operario |
| `parte_mano_obra` | trabajador, fecha, proceso, centro de costo, OP, minutos | Minuto real propio (D-016, D-017) |
| `motivo_defecto` | código, descripción, proceso de origen | Motivos de Calidad |
| `segunda` | OP, paquete, cantidad, motivo, proceso de origen, proveedor de origen, reclamo; registra Calidad Manufactura | Segundas por OP (D-018, D-022) |
| `saldo_prenda` | OP, presentación, talla, cantidad, caja, packing list de saldos, destino (próximo embarque, tienda, venta de saldos), almacén, fecha de liberación según contrato con el cliente; registra Acabados en el packing list de saldos y lo recibe Logística en su almacén | Saldo de cierre: entra a almacén a costo cero (D-025); retenido hasta la fecha de liberación y luego disponible para tienda |
| `ingreso_terminado` | OP, presentación, talla, cantidad de primera | Producto terminado |
| `tasa_minuto` | periodo, tipo (mano de obra propia, indirectos), importe, minutos, tasa | D-008, D-016, D-017 |
| `liquidacion_proceso` | OP, periodo, proceso, unidad, entra, agrega, sale, pérdida (cantidad y soles) | D-007 |
| `costo_venta_op` | OP, periodo, prendas embarcadas, prendas de primera, costo asignado, referencia al embarque | D-018 |

## Trazabilidad de producto (D-023)

| Tabla | Campos principales | Para qué |
|---|---|---|
| `certificado` | tercero, tipo (GOTS, orgánico, reciclado, OEKO-TEX, otro), número, alcance, vigencia desde–hasta, archivo | Certificado del proveedor o de la propia empresa |
| `lote_hilado` | proveedor (hilandería), lote del proveedor, título, kg, certificado, certificado de transacción | Primer eslabón de la cadena |
| `certificado_transaccion` | certificado, documento de compra o de venta, kg, archivo | Certificado por envío (exigido por algunas certificaciones) |
| `caja_packing` | embarque, número de caja, OP, presentación, talla, cantidad | Último eslabón: lo que recibe el cliente |

Cadena: `caja_packing` → `op` → `paquete` → `orden_corte_consumo` → `lote_tela` (partida) → `lote_hilado` → hilandería y `certificado`. La partida (Textil) registra de qué lotes de hilado salió; cuando la tela se compra acabada, el certificado y el lote del proveedor de tela reemplazan a la hilandería.

Reportes: "pasaporte" por PO, embarque o caja para el cliente; certificado de transacción para GOTS u orgánico; expediente de cadena de suministro por embarque para la aduana de destino (D-026). Todos con con la cadena completa y los certificados vigentes a la fecha de cada eslabón.

Flujo: Acabados emite el packing list de saldos → al confirmarlo se genera la transferencia al almacén de saldos (Logística), que firma la recepción → al vencer la retención, transferencia a tienda. Cada paso es un documento con guía interna; el saldo nunca cambia de almacén sin documento.

Alertas de saldos: OP cerrada con saldo de prendas sin packing list de saldos; packing de saldos enviado y no recepcionado por Logística (o recibido con diferencia); venta en tienda de un saldo antes de su fecha de liberación (incumple el contrato con el cliente); saldo liberado sin trasladar a tienda; venta de saldos o segundas sin precio de mercado sustentado.

Alertas: certificado vencido al usar el lote; OP que exige certificación con un lote no certificado; balance de masa negativo (kg certificados consumidos mayores que los comprados).

## Control tributario (D-019)

| Tabla | Campos principales | Para qué |
|---|---|---|
| `regla_alerta` | código, tema, condición, umbral, severidad, base legal, sustento requerido, bloquea (sí/no) | Catálogo de reglas configurable por empresa |
| `alerta` | regla, evento, documento, periodo, valor detectado, umbral, estado, responsable, vencimiento | Cada caso detectado |
| `alerta_sustento` | alerta, tipo, archivo, fecha, aprobado por | Lo que cierra la alerta (informe técnico, acta notarial, guía, constancia) |
| `expediente` | tercero, tipo (servicio de taller, tejido, teñido, compra), periodo, documento raíz (O.S.), estado (completo / incompleto) | Agrupa toda la evidencia de una operación con un tercero (D-020) |
| `evidencia` | expediente, tipo (O.S., cotización, guía, paquete, kárdex, ticket, inspección, correo, adjunto, factura, detracción, pago, conformidad), origen (automático del sistema / manual), referencia al documento, archivo, fecha, hash | Cada pieza de prueba; las del sistema se agregan solas al ocurrir el evento |

Catálogo inicial: expediente incompleto al facturar o pagar; minutos facturados por el taller por encima de su capacidad (trabajadores y máquinas); operación sin comunicaciones registradas; mermas sobre el estándar y sin informe técnico; segundas destruidas sin acta y aviso a SUNAT; venta de segundas bajo valor de mercado; diferencias de inventario físico vs kárdex; kárdex negativo o sin valorizar; material en terceros sin retorno; traslados sin guía de remisión; factura de taller sin detracción (12 %); pagos sin bancarización; proveedor no habido o de baja; muestra no cobrable (retiro de bienes); factura de exportación sin DAM regularizada; exportación sin insumo importado para drawback.

## Eventos y asientos de Manufactura

| Evento | Asiento (si contabilidad está activa) | Anexo / CC |
|---|---|---|
| Salida de tela a corte | Cargo 231201 / abono 231103 (o 231104 si es reserva) | OP, orden de corte · CC Corte |
| Parte de mano de obra | Cargo 621201 / abono 411101; destino 911101 / 791101; cargo 231xxx del proceso / abono 713101 | Trabajador · CC del proceso |
| Envío de paquetes al taller | Cargo 231202 / abono 231201 | OP, orden de confección, taller |
| Factura del taller | Cargo 633301 / abono 421201; destino 911101 / 791101; cargo 231202 / abono 713101 | Taller, OP · CC Costura |
| Recepción del taller a acabado | Cargo 231204 / abono 231202 | OP, paquete |
| Ingreso a terminado | Cargo 211101 / abono 711101; cargo 713101 / abono 231204 | OP |
| Tasa de indirectos del mes | Cargo 231xxx / abono 713101 por minuto producido | OP · CC del proceso |
| Embarque | Cargo 691101 / abono 211101 por costo_venta_op | OP, cliente |
| Segunda | Sin asiento propio: reduce las prendas de primera que absorben el costo | OP, motivo |

## Pendiente para v0.2

- Textil: `partida` y sus procesos (tejido, teñido) como extensión de `lote_tela`.
- Comercial y exportación: PO, cotización, packing list (fase 6).
- Modalidad prestador de servicio (taller que recibe material ajeno): tablas de control en cantidad sin valorizar.
- Revisión externa del modelo.

## Alertas de control interno: pérdidas y sobrecostos (D-027, D-028)

Cada alerta se calcula con balance de masa sobre los movimientos ya registrados; no requiere tablas nuevas salvo `regla_alerta` con tipo `control_interno`.

| Frente | Alerta | Cálculo |
|---|---|---|
| Tela | Tela perdida en tejeduría o tintorería | Kg de hilo entregado − kg de tela cruda recibida − merma estándar del proceso > umbral, por partida y proveedor |
| Tela | Tela perdida entre almacén y corte | Kg despachados a corte − kg consumidos por las órdenes de corte − retazos y retornos > umbral |
| Tela | Consumo de corte sobre el estándar | Kg consumidos ÷ prendas cortadas > consumo de la ficha + % de sobrecorte |
| Tela | Tela en terceros sin retorno | Partida en un proveedor más de N días sin guía de retorno |
| Prendas | Prendas faltantes en taller | Piezas o prendas entregadas al taller − prendas recibidas − segundas reportadas ≠ 0, por O.S. |
| Prendas | Prendas faltantes en la OP | Cortadas − (primeras + segundas + saldos + faltantes declarados) ≠ 0; bloquea el cierre |
| Prendas | Diferencia de packing | Prendas recibidas en acabado − encajadas − segundas de acabado ≠ 0 |
| Prendas | Inventario físico vs kárdex | Diferencia en conteo de producto en proceso o terminado |
| Segundas | OP sin segundas registradas | OP con ingreso a terminado y cero segundas, o tasa muy por debajo del histórico del estilo |
| Segundas | Segunda de taller sin descuento | Segunda con origen confección en un taller y sin nota de débito ni justificación en su liquidación |
| Segundas | Tasa de segundas sobre el estándar | Por OP, taller, tejeduría, tintorería o hilandería |
| Sobrecostos | Factura de taller sobre la O.S. | Precio o cantidad facturada > precio por prenda de la O.S. × prendas recibidas de primera |
| Sobrecostos | Minutos sobre el estándar | Minutos reales de la OP > minutos de la cotización + umbral |
| Sobrecostos | Costo real sobre el cotizado | Por OP y por rubro (tela, avíos, servicios, mano de obra) al cierre |
| Sobrecostos | Compra sobre el precio de referencia | OC con precio unitario > último precio o precio de la explosión + umbral |
| Sobrecostos | Servicio pagado dos veces | Mismo taller, OP y proceso con más de una O.S. o factura |
