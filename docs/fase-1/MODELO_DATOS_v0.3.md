# Modelo de datos v0.3 · Núcleo, plataforma y Manufactura

Estado: **reemplazado por `MODELO_DATOS_v0.4.md`** (23/11/2026). Emitido el 23/11/2026. Incorpora la revisión externa 1 (`revisiones/R1_2026-11-23_respuesta_y_v0.2.md`, v0.2) y la decisión de negocio D-044 sobre el objeto de costo genérico y las siete ediciones (v0.3). Reemplaza a la v0.2, que se conserva como historia. Pendiente: segunda revisión externa; la fase 2 no empieza sin su aprobación.

Documentos que lo completan: `PRUEBAS_DISENO_v0.3.md` (seis escenarios verificados), `ARQUITECTURA_v0.3.md` (capas, eventos, documentos, pruebas, glosario), `CATALOGO_EVENTOS_v0.3.md`, `MATRIZ_CONTABLE_v0.3.md`, `DICCIONARIO_FASE2_v0.3.md` (esquema físico de lo que se programa en la fase 2).

Convenciones para todas las tablas (salvo indicación): `id uuid` PK, `empresa_id uuid NOT NULL`, `creado_en`, `creado_por`; llaves únicas de negocio con `empresa_id`; importes `NUMERIC(18,2)`, cantidades `NUMERIC(18,6)`, tipo de cambio `NUMERIC(12,6)`. Entre módulos no hay llave foránea (ARQ §3). Entre paréntesis, la observación de la revisión que origina el cambio.

## 0. Cambios principales

**v0.3 (D-044).**

| Cambio | Origen |
|---|---|
| Objeto de costo genérico y configurable: catálogo `tipo_objeto_costo` por módulo, sector y empresa, en lugar de una lista fija | D-044 puntos 6 y 7 |
| Cuatro operaciones del motor de costos: acumulación, transferencia, distribución y consolidación; las tres primeras escriben movimientos que suman cero entre origen y destinos; la consolidación se calcula y nunca escribe | D-044 punto 7 |
| Grupo de producción como entidad propia y objeto de costo padre de sus OP | D-044 puntos 1 y 2 |
| Partida como unidad de control de la tela, muchos a muchos con las OP por consumo | D-044 puntos 3 y 4 |
| Orden de servicio como objeto de costo que transfiere a su objeto receptor (partida u OP) | D-044 punto 5 |
| Siete ediciones comerciales (§11) | D-044 puntos 9 y 10 |

**v0.2 (revisión externa 1).**

| Cambio | Observaciones |
|---|---|
| Tres capas: núcleo, plataforma y módulos | 22, 25 |
| Kárdex único en la plataforma: `lote`, `movimiento_inventario`, `existencia`, `conteo` | 13, 25, 113 |
| Propietario y custodio por lote y movimiento; desaparece `op.material_de` | 16, 60 |
| Costo genérico: `objeto_costo`, `movimiento_costo` inmutable, `transformacion` | 2, 5, 73 |
| `documento` sin `asiento_id`; Contabilidad dueña de plantillas y de la relación con el asiento | 20, 23, 24 |
| Trazabilidad completa del paquete: genealogía, movimientos con custodios, orden de acabado, detalle de terminado y de caja | 4, 9, 10, 11, 12 |
| Segundas con disposición, saldos con contrato, reprocesos, estados excluyentes de cada prenda | 17, 18, 81, 111 |
| Costeo: presupuesto por OP, tasa por fondo y planta, costo de ventas acumulado con línea y versión | 64, 72, 82, 117 |
| Control: reglas versionadas, catálogo SPOT, capacidad de terceros, expediente por contrato y periodo | 86, 90, 94, 102 |

## 1. Núcleo (maestros; no se licencia)

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `empresa` | ruc, razón social, moneda funcional, régimen, zona horaria | Sin `modalidad_material` (pasa al lote) |
| `usuario`, `rol`, `permiso`, `rol_permiso`, `usuario_empresa_rol` | — | Incluye matriz de funciones incompatibles (`permiso_incompatible`) (118) |
| `modulo_empresa` | empresa, módulo, edición, estado (activo, en cierre, suspendido), fecha de corte, vigencia | Estados y fecha de corte (28, 35) |
| `tercero` | tipo y número de documento, nombre, país, roles (cliente, proveedor, trabajador, taller, transportista) | — |
| `tercero_consulta_ruc` | tercero, fecha, estado, condición (habido, no habido), fuente | Historia del RUC (97) |
| `contrato_cliente` | cliente, número, versión, vigencia, plazo de retención de saldos, exige certificación (esquemas), formato de trazabilidad | Versión (18) |
| `unidad` | código SUNAT, nombre, magnitud (masa, longitud, unidad) | Nueva (19) |
| `item` | código, descripción, tipo, unidad base, rubro | — |
| `item_unidad` | ítem, unidad, factor a la unidad base | Nueva (19) |
| `rubro` | código, nombre, afecta almacén, maneja lote, método de valuación (P-27) | Ya no guarda cuentas: las asocia Contabilidad (`rubro_cuenta`) (23) |
| `centro_costo` | código, nombre, tipo (proceso, sede, área), planta, destino | Planta (72) |
| `almacen`, `ubicacion` | almacén: código, sede, tipo (propio, en tercero, saldos, segundas, tienda); ubicación: almacén, código, tercero que custodia | Ubicaciones en terceros (13, 16) |

## 2. Plataforma (servicios compartidos; no se licencia)

| Tabla | Campos principales | Para qué |
|---|---|---|
| `tipo_documento` | código, módulo dueño, nombre, máquina de estados | Sin plantilla contable (23) |
| `correlativo` | empresa, tipo, serie, último número | Numeración con bloqueo de fila (128) |
| `documento` | tipo, serie, número, fecha operativa, fecha contable, tercero y atributos congelados, moneda, importe original, tipo de cambio, estado | Cabecera común; sin `asiento_id` (20, 131) |
| `documento_transicion` | documento, estado anterior, estado nuevo, usuario, fecha, motivo | Historia de estados (130) |
| `evento`, `evento_entrega` | ver ARQ §5 | Outbox y entrega por suscriptor (27, 30, 31) |
| `lote` | ítem, código, origen (compra, partida propia, transformación, del cliente), propietario (empresa o tercero), costo unitario, moneda, lote del proveedor, fecha | Identidad del material (13, 16) |
| `movimiento_inventario` | documento, evento, tipo (ingreso, salida, transferencia, ajuste, cambio de custodia), lote, ubicación origen y destino, propietario, custodio que entrega, custodio que recibe, cantidad en unidad del documento y en unidad base, costo unitario, guía, recepción confirmada en | Kárdex único (10, 13, 25) |
| `existencia` | lote, ubicación, propietario, cantidad, costo | Proyección del kárdex con bloqueo para consumos; cantidad ≥ 0 (129) |
| `conteo`, `conteo_linea` | conteo: almacén, fecha, estado; línea: lote, ubicación, cantidad sistema, contada, reconteo, diferencia | Inventario físico (113) |
| `tipo_objeto_costo` | código, módulo, empresa (vacío = global), puede tener padre, puede ser padre, recibe transferencias, controla inventario | Catálogo configurable (D-044) |
| `objeto_costo` | tipo, objeto padre (solo para consolidar), referencia, módulo, estado | Objeto de costo genérico (2, D-044) |
| `movimiento_costo` | objeto de costo, operación (acumulación, transferencia o distribución con su salida y entradas, pérdida, venta, compensación), grupo de movimiento, base de reparto, proceso, rubro, documento, evento, importe, cantidad, periodo, compensa a | Libro de costos inmutable (73, D-044) |
| `transformacion`, `transformacion_entrada`, `transformacion_salida` | proceso, objeto de costo; entradas y salidas: lote, cantidad, costo | Genealogía de lotes: tejido, teñido, lavado (5) |
| `periodo_operativo` | empresa, módulo, año, mes, estado | Cierre operativo por módulo |
| `auditoria` | usuario, tabla, registro, antes, después, motivo, fecha | Solo anexar (132) |
| `evidencia`, `evidencia_archivo` | ver §10 | Solo anexar (103) |

## 3. Motor de costos genérico (D-035, D-044)

**Tipos de objeto de costo.** No son una lista fija: viven en `tipo_objeto_costo` (catálogo global sembrado por migración, ampliable por empresa). Cada tipo declara su módulo, si puede tener padre, si puede ser padre, si recibe transferencias y si controla inventario en la cuenta 23 (anexo).

| Tipo sembrado | Módulo | Padre posible | Controla inventario en 23 | Uso |
|---|---|---|---|---|
| Grupo de producción | Manufactura | — | No (consolida) | Contiene varias OP; consolida su costo |
| OP | Manufactura | Grupo de producción | Sí | Objeto de costo individual de la prenda |
| Partida | Textil | — | Sí | Control de la tela: transformación, kg, valor, trazabilidad |
| Orden de servicio | Compras / Confección | — | Transitorio | Acumula el servicio de un tercero y lo transfiere a su receptor |
| Orden recibida | Confección | — | No (material ajeno) | Servicio del taller independiente |
| Proyecto | Cualquiera | Cualquiera | Configurable | Extensión para otros sectores |

**Cuatro operaciones** sobre `movimiento_costo`:

| Operación | Qué hace | Movimientos | Ejemplo |
|---|---|---|---|
| Acumulación | Carga un costo incurrido a un objeto | Una fila positiva | Hilo comprado a la partida; mano de obra a la OP |
| Transferencia | Pasa costo identificado de un objeto a otro(s) | Una salida negativa en el origen y entradas positivas en los destinos, con el mismo `grupo_movimiento_id`; suman cero | O.S. de tintorería → partida; partida → OP por kg consumidos |
| Distribución | Reparte el saldo de un objeto entre varios según una base declarada | Igual que la transferencia, más la base de reparto; redondeo a la última línea | Costo cargado al grupo → sus OP (base en P-35) |
| Consolidación | Suma el costo de un objeto padre y sus hijos | **Ninguno**: se calcula sobre la jerarquía al consultar | Grupo = Σ OP + saldo propio del grupo |

**Reglas contra la duplicidad (verificadas en `PRUEBAS_DISENO_v0.3.md`).**

| # | Invariante | Cómo se asegura |
|---|---|---|
| I1 | Toda transferencia y distribución suma cero | Restricción diferida por `grupo_movimiento_id` |
| I2 | Costo incurrido = suma de saldos de todos los objetos | Prueba de invariante; solo la acumulación agrega costo nuevo |
| I3 | Consolidado del padre = Σ hijos + saldo propio | Cálculo; no hay tabla de consolidados |
| I4 | La consolidación no escribe movimientos | `operacion` no admite "consolidación" |
| I5 | Material ajeno con valor cero | `CHECK` en `lote` |
| I6 | Kg de la partida = consumidos por las OP + existencia | Kárdex único |

**Relación con el inventario y la cuenta 23.** La cuenta 23 se lleva por anexo del objeto que controla el inventario (partida u OP). La orden de servicio es transitoria: su costo se capitaliza al devengar la conformidad y, en la misma transacción, se transfiere a su receptor, con la reclasificación de anexo en la 23 (ver `MATRIZ_CONTABLE_v0.3.md`). Al cierre de mes una O.S. solo puede tener saldo si su conformidad no se transfirió, y eso levanta alerta.

Correcciones: fila compensatoria que referencia la original; nunca edición.

## 4. Lotes, partidas y tela

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `lote_asignacion` | lote, objeto de costo (OP), kg reservados, kg consumidos, estado | Reserva de una partida entre varias OP (3) |
| `partida` (Textil, fase 6; contrato ahora) | lote resultante, procesos (tejido, teñido, lavado), modalidad por proceso, tercero, transformaciones | Usa `transformacion` (5, 137) |
| `rollo` (opcional por empresa) | lote, número, kg, metros | Solo si la empresa controla rollos (8, P-30) |

El costo de la tela consumida se reparte por kg consumidos a cada OP; el saldo queda en el lote (76).

## 5. Manufactura

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `estilo`, `estilo_version` | código, cliente, temporada; versión, estado (borrador, vigente, congelada) | Se congela al emitir la primera OP (14) |
| `estilo_componente` | estilo_version, componente, ítem de tela, consumo neto por prenda (kg) | Cuelga de la versión (14) |
| `estilo_operacion` | estilo_version, proceso, operación, minutos estándar, familia de máquina | Cuelga de la versión (14) |
| `grupo_produccion` | objeto de costo, código, descripción, cliente, temporada, estado | Entidad propia que contiene varias OP; objeto de costo padre (D-044) |
| `op` | objeto de costo (hijo del grupo), número, estilo_version, cliente, contrato_cliente, grupo, tipo (normal, reposición, adicional, muestra), muestra cobrable, estado | Sin `material_de` (16); tipo (21) |
| `op_detalle` | presentación, talla, requeridas, a producir, % sobrecorte, `po_linea_ref` | Contrato con la PO (21, 137) |
| `orden_recibida` | cliente fabricante, referencia del cliente, ficha simplificada, cantidades, precio por prenda | Edición Confección sin OP (33) |
| `orden_corte` | OP, presentación, modalidad (propio, tercero), tercero, estado | — |
| `orden_corte_tizado` | orden de corte, tizado, componente, capas programadas y reales, prendas programadas y cortadas, largo de tizado | — |
| `orden_corte_consumo` | orden de corte, tizado, componente, lote, rollo (opcional), movimiento de inventario, kg entregados, consumidos, retazos, puntas, entre cortes, fallada, devolución 1.ª y 2.ª | Vínculo con tizado y movimiento (8) |
| `orden_confeccion` | OP u orden recibida, orden de corte, modalidad (planta, taller), tercero, línea, `os_ref` (Compras) y su objeto de costo, precio pactado y origen (cotización), minutos de costura, manual e inspección | Separa operación de contrato (26, 33) |
| `paquete` | orden de confección, presentación, talla, cantidad en prendas equivalentes, numeración desde–hasta, estado | Prendas equivalentes (110) |
| `paquete_pieza` | paquete, componente, piezas | Piezas sueltas (110) |
| `paquete_genealogia` | paquete origen, paquete destino, cantidad, motivo | División y fusión (9) |
| `paquete_movimiento` | paquete, tipo, origen, destino, orden de confección, `os_ref`, guía, custodio que entrega, custodio que recibe, enviadas, aceptadas, rechazadas, faltantes, recepción confirmada en | Custodia y recepción (10, 48) |
| `orden_acabado`, `orden_acabado_paquete` | OP, modalidad, tercero; paquetes, operaciones | Nueva (11) |
| `inspeccion` | paquete o caja, proceso, inspector, resultado, defectos | Calidad en costura y acabado (11, 12) |
| `orden_reproceso` | paquete, defecto, proceso, consumos, minutos, normal o anormal, estado | Nueva (81) |
| `ticket` | paquete, operación, trabajador, fecha, minutos estándar | Base de eficiencia y reparto (71) |
| `parte_mano_obra` | trabajador, fecha, proceso, centro de costo, OP, minutos pagados, tipo de tiempo (productivo, espera, mantenimiento) | Denominador del costo propio (70, 71) |
| `motivo_defecto` | código, descripción, proceso de origen | — |
| `segunda` | OP, paquete, cantidad (admite 0 como declaración), motivo, proceso de origen, tercero de origen, declarada por, tratamiento con el taller (nota de crédito, penalidad, indemnización, justificación) | Declaración explícita (114); descuento (57) |
| `segunda_disposicion` | segunda, disposición, cantidad, documento, acta, comunicación SUNAT | Nueva (17) |
| `saldo_prenda` | OP, presentación, talla, cantidad, caja, packing de saldos, contrato_cliente y versión, fecha de liberación congelada, excepción aprobada, estado (en Acabados, recibido por Logística, liberado, vendido) | Contrato y estados (18, D-029) |
| `ingreso_terminado`, `ingreso_terminado_detalle` | OP; detalle por paquete, presentación, talla, cantidad, inspección | Procedencia del paquete (12) |
| `capacidad_tercero` | tercero, fecha, trabajadores, máquinas por familia, turnos, declarada o verificada, evidencia | Nueva (94) |

**Estados de cada prenda cortada (111).** Toda prenda cortada está en uno y solo uno: en proceso · en reproceso · primera en existencia · primera vendida · saldo · segunda · faltante declarado. Al cerrar la OP: cortadas = suma de los estados, y "en proceso" debe ser 0 (D-027).

**Modalidad mixta (15, aclarada).** La unidad de asignación es la orden: una OP mixta tiene varias órdenes de corte, confección o acabado, cada una propia o de un tercero. Los paquetes se reasignan con `paquete_movimiento`.

**Maquila (60).** El material del cliente entra al kárdex con propietario tercero y costo cero; el objeto de costo es la `orden_recibida`; solo los costos propios se acumulan.

## 6. Packing y caja

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `caja` | packing (exportación o saldos), número, peso, medidas | Antes `caja_packing` |
| `caja_detalle` | caja, paquete, OP, presentación, talla, cantidad | Nueva (4) |

Cadena: caja → caja_detalle → paquete → paquete_genealogia → orden de confección → orden de corte → orden_corte_consumo → lote → transformación → lote de hilado → certificado.

## 7. Certificación y trazabilidad

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `esquema_certificacion` | código (GOTS, OCS, GRS, orgánico, OEKO-TEX), reglas de cadena de custodia, exige TC por envío, porcentaje mínimo | Nueva (105) |
| `certificado` | tercero o empresa, esquema, número, alcance, sitios, vigencia, archivo | Esquema y sitios (6) |
| `lote_certificado` | lote, certificado, esquema, contenido certificado (%), vigencia al ingreso | Nueva (6) |
| `certificado_transaccion` | certificado, documento de compra o venta, lotes, kg, archivo | — |
| `genealogia_externa` | lote, lote del proveedor, TC del proveedor, lote de hilado declarado, evidencia faltante | Nueva (7) |
| `balance_certificado` | esquema, lote o ítem, ubicación, periodo, saldo inicial, ingresos, transformaciones, consumos, saldo final | Cálculo, no captura (104) |

## 8. Costeo (Manufactura) y contabilidad

| Tabla | Módulo | Campos principales | Cambio v0.2 |
|---|---|---|---|
| `presupuesto_op` | Manufactura | OP, rubro, proceso, cantidad, importe, versión de la cotización, congelado en | Línea base (117) |
| `fondo_indirectos` | Manufactura | periodo, planta, tipo (planta, generales de producción), fijo o variable, importe | Fondos separados (50, 69) |
| `tasa_minuto` | Manufactura | periodo, planta, proceso, centro, fondo, importe, minutos base, capacidad normal, tasa, versión aprobada | (72) |
| `reparto_indirectos` | Manufactura | tasa, OP, minutos, absorbido; no absorbido del fondo | (50, 68) |
| `liquidacion_op`, `liquidacion_proceso` | Manufactura | OP, versión, estado; por proceso: saldo inicial, entradas, agregados, transferencias, pérdidas, saldo final (cantidades e importes calculados desde `movimiento_costo`) | Versionada (74, 80) |
| `costo_venta_op` | Manufactura | OP, línea de venta reconocida, periodo, prendas vendidas acumuladas, prendas destinadas a la venta, costo objetivo acumulado, reconocido antes, reconocido ahora, versión | Método acumulado (64, 82); única (OP, línea, versión) |
| `cuenta` | Contabilidad | código (6), nombre, naturaleza, nivel, padre, acepta movimiento, pide anexo, pide centro de costo | Jerarquía (38) |
| `rubro_cuenta` | Contabilidad | rubro, cuenta de existencia, cuenta de consumo, cuenta de gasto | Sale del núcleo (23) |
| `plantilla_asiento`, `plantilla_linea` | Contabilidad | tipo de evento, versión, vigencia; líneas con regla de cuenta, importe, anexo y centro | Versión (62) |
| `asiento`, `asiento_linea` | Contabilidad | asiento: documento_id, evento_id, plantilla y versión, periodo, estado, extorna a; línea: cuenta, cargo, abono, moneda, importe ME, anexo, centro | Varios asientos por documento (20, 61) |
| `periodo_contable` | Contabilidad | año, mes, estado | — |

**Costo de ventas acumulado (D-036, obs. 64–65).**

- Costo objetivo acumulado = costo total de la OP × prendas vendidas acumuladas ÷ prendas de primera destinadas a la venta.
- Costo a reconocer en el periodo = objetivo acumulado − ya reconocido.
- Prendas destinadas a la venta = primeras − saldos declarados (D-025) − muestras no cobrables.
- Al declarar saldos o al llegar costos tardíos, el objetivo se recalcula y la diferencia pasa al costo de ventas del periodo (opción A de P-13, por confirmar).
- Si el denominador es 0 (OP cancelada o sin primeras), no se divide: se aplica la regla de OP cancelada (85).

## 9. Contratos con fases posteriores (137)

| Contrato | Lado que produce | Lado que consume | Qué se fija ahora |
|---|---|---|---|
| PO → OP | Comercial (`po.revisada`) | Manufactura | `op_detalle.po_linea_ref`, `op.tipo`, reacción a revisión y cancelación de líneas |
| Lote → corte | Textil o Compras (`lote`) | Manufactura | Lote con propietario, origen, costo, certificados; reserva por `lote_asignacion` |
| Terminado → packing | Manufactura (`terminado.ingresado`) | Exportación | Caja con detalle por paquete; `venta.reconocida` con OP y prendas |
| Servicio → O.S. | Manufactura (`servicio.conformidad`) | Compras | `os_ref`, prendas conformes, precio pactado |
| Planilla → costo | Planillas (`planilla.devengada`) | Manufactura | Costo laboral completo por trabajador y centro |

## 10. Control tributario e interno

| Tabla | Campos principales | Cambio v0.2 |
|---|---|---|
| `regla_alerta`, `regla_alerta_version` | código, tema (tributario, control interno), versión: norma, artículo, condición, umbral, severidad, bloquea, criterio de aceptación del sustento, revisor, vigencia, validada por | Versionada (86, 119) |
| `alerta` | regla y versión, evento, documento, periodo, valor detectado, umbral, estado, responsable, revisor, vencimiento, reabierta | (119) |
| `alerta_sustento` | alerta, tipo, evidencia, aprobado por, criterio cumplido | (119) |
| `spot_tipo` | código del anexo, descripción, tasa, monto mínimo, excepciones, vigencia | Catálogo SPOT (90) |
| `detraccion` | comprobante, tipo SPOT, importe, vencimiento, constancia, fecha de depósito, periodo de crédito fiscal | (91) |
| `expediente`, `expediente_corte` | expediente: tercero, tipo, documento raíz (O.S. o contrato), estado; corte: periodo, estado | Contractual con cortes (102) |
| `evidencia` | expediente, tipo, origen (sistema, manual), documento, archivo, hash, versión, usuario, fecha | Solo anexar (103) |
| `subcontratacion_tercero` | tercero, subcontratista, autorización, establecimiento, vigencia | (95) |
| `precio_referencia` | ítem o categoría (saldos, segundas), calidad, comparables, precio, autorizado por | (101) |

**Balances de control (107–112).** Se calculan desde el kárdex, los movimientos de paquete y `movimiento_costo`, siempre con saldo inicial y final:

| Balance | Ecuación |
|---|---|
| Tejeduría | Hilo enviado = tela cruda recibida + hilo en el tercero (final − inicial) + devoluciones + residuos declarados + merma estándar ± diferencia |
| Tintorería | Cruda enviada = acabada recibida (corregida por humedad del pesaje propio) + en el tercero + merma estándar del proceso ± diferencia |
| Corte | Kg entregados = kg netos consumidos + retazos + puntas + entre cortes + fallada + devoluciones ± diferencia; kg netos por prenda vs ficha aparte del sobrecorte en prendas |
| Taller | Prendas equivalentes enviadas = aceptadas + rechazadas + en el taller (final − inicial) + faltantes declarados ± diferencia |
| OP | Cortadas = suma de los estados excluyentes (§5) |
| Packing | Recibidas en acabado + existencia inicial = encajadas + saldos + segundas de acabado + en reproceso + existencia final ± diferencia |

**Controles de servicios (115–116).** Precio unitario facturado vs pactado; cantidad facturada vs recibida conforme; importe acumulado vs O.S.; unicidad por comprobante y por paquete facturado.

**Controles de operación real (93).** Minutos facturados vs capacidad registrada del taller; material enviado vs prendas recibidas; comprobante validado; pago bancarizado; comunicaciones y conformidades en el expediente.

## 11. Ediciones comerciales (D-044)

Siete ediciones sobre el mismo núcleo y la misma plataforma; cada una opera sola y se integra con las demás por contratos (ARQ §1). La composición de módulos es una propuesta para confirmación de Pablo (P-36).

| Edición | Módulos que incluye | Objeto de costo principal | Para quién |
|---|---|---|---|
| NEXIA Confección | Confección | Orden recibida u orden de servicio | Talleres que confeccionan para terceros |
| NEXIA Textil | Textil | Partida | Tejedurías y tintorerías |
| NEXIA Manufactura | Manufactura | OP y grupo de producción | Fabricantes de prendas con planta propia, terceros o mixta |
| NEXIA Comercial | Comercial | — | Gestión de clientes, PO, estilos, cotización con factores y explosión de materiales |
| NEXIA Contable | Contabilidad, Tesorería | — | Empresas que solo llevan contabilidad, libros y tesorería |
| NEXIA Export | Exportación | — | Packing list, factura de exportación, DAM, drawback, expediente de aduana de destino y certificaciones |
| NEXIA Enterprise | Todos | Todos, consolidados | Exportadoras textiles de la PO al packing list (antes "ERP Integral") |

Módulos adicionales que se suman a cualquier edición: Compras, Almacenes, Ventas, Planillas y Control (alertas tributarias y de control interno).

## Anexo A · Matriz decisión → tabla → evento → regla → prueba (120)

| Decisión | Tablas | Eventos | Regla o alerta | Prueba |
|---|---|---|---|---|
| D-004 cuentas 6 dígitos | cuenta, asiento_linea | — | Cuenta de 6 dígitos que acepta movimiento | Unitaria del DTO; integración del motor |
| D-006/D-043/D-044 objeto de costo | objeto_costo, op, movimiento_costo | op.liberada | — | Módulo: costo acumulado = 23 por OP |
| D-008/D-016/D-017 minutos | parte_mano_obra, ticket, tasa_minuto, reparto_indirectos | parte.registrado, ticket.registrado, indirectos.repartidos | Minutos sobre estándar | Invariante: fondo = absorbido + no absorbido |
| D-012 modalidad | orden_corte, orden_confeccion, orden_acabado | paquete.enviado | — | Integración por modalidad |
| D-013 desmontable | modulo_empresa | — | — | Matriz de ediciones |
| D-018/D-036 costo de ventas | costo_venta_op | venta.reconocida | — | Módulo: parciales, saldos, costos tardíos |
| D-020 expediente | expediente, expediente_corte, evidencia | todos los de terceros | Expediente incompleto al pagar | Integración: expediente se arma solo |
| D-021 detracción | spot_tipo, detraccion | comprobante.recibido, pago.registrado | Factura sin detracción | Módulo del catálogo |
| D-023/D-026 trazabilidad | caja_detalle, paquete_genealogia, lote_certificado, transformacion | terminado.ingresado | Certificado vencido, balance negativo | Integración: caja → hilandería |
| D-025/D-029 saldos | saldo_prenda | saldo.packing_emitido, saldo.recibido | Packing sin recepción | Integración del flujo |
| D-027/D-038 segundas | segunda, segunda_disposicion | segunda.declarada, segunda.dispuesta | OP sin declaración; segunda de taller sin tratamiento | Módulo: cierre de OP bloqueado |
| D-028 control interno | balances (§10) | movimientos | 16 alertas | Invariantes de masa |
| D-031 kárdex único | lote, movimiento_inventario, existencia | inventario.movimiento_registrado | Existencia negativa imposible | Concurrencia |
| D-034 contabilidad dueña | plantilla_asiento, asiento | todos con CON | Documento sin asiento con módulo activo | Integración: falla de asiento revierte |
| D-035 libro de costos | movimiento_costo | costo.movimiento_registrado | — | Inmutabilidad |
| D-044 objeto de costo genérico | tipo_objeto_costo, objeto_costo, movimiento_costo, grupo_produccion | costo.transferido, costo.distribuido | O.S. con saldo al cierre | `PRUEBAS_DISENO_v0.3.md` escenarios E1–E6 e invariantes I1–I6 |
| D-044 ediciones | modulo_empresa | — | — | Matriz de siete ediciones (ARQ §9) |
