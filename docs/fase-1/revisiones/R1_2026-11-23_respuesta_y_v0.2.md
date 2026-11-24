# Respuesta a la revisión externa 1 · Fase 1

Informe revisado: `NEXIA_V2_Observaciones_Fase1.md` (23/11/2026, 140 observaciones, dictamen "Fase 1 observada — no aprobada para programación").
Respuesta: 23/11/2026. Se conserva la numeración del informe.

Clasificación: **A** aceptada · **PA** parcialmente aceptada · **R** rechazada · **PN** pendiente de decisión del responsable de negocio (Pablo).
Documentos donde se aplica (versión vigente v0.3): `MODELO_DATOS_v0.3.md` (MOD), `PRUEBAS_DISENO_v0.3.md` (PD), `ARQUITECTURA_v0.3.md` (ARQ), `CATALOGO_EVENTOS_v0.3.md` (EVT), `MATRIZ_CONTABLE_v0.3.md` (MC), `DICCIONARIO_FASE2_v0.3.md` (DIC), `DECISIONES.md` (D-), `PENDIENTES.md` (P-).

## Resumen

| Clasificación | Cantidad | Observaciones |
|---|---|---|
| Aceptada | 108 | Las demás |
| Parcialmente aceptada | 16 | 3, 7, 8, 14, 21, 32, 46, 47, 53, 69, 75, 79, 103, 122, 124, 136 |
| Rechazada | 2 | 15, 78 |
| Pendiente de decisión del negocio | 14 | 38, 41, 57, 59, 65, 66, 67, 68, 70, 77, 85, 89, 106, 139 |
| **Total** | **140** | |

Nota: las PN no frenan el diseño estructural; el modelo v0.2 deja el parámetro o la tabla lista y la decisión solo fija el valor o la política. Bloquean la fase 3 (Manufactura), no la fase 2 (núcleo), salvo P-23 (plan de cuentas) que se necesita para las pruebas del motor contable de la fase 2.

Conteo verificado contra la columna de clasificación de las 140 filas.

## Núcleo y trazabilidad (1–21)

| N.° | Clas. | Justificación técnica | Dónde queda |
|---|---|---|---|
| 1 | A | Correcto: el modelo lo daba por implícito y no basta. Toda tabla de negocio lleva `empresa_id NOT NULL`; las llaves únicas incluyen `empresa_id`; las relaciones dentro de un módulo usan llave compuesta (`empresa_id`, `id`) para que una fila no apunte a otra empresa. RLS de PostgreSQL como segunda barrera (la primera es el filtro del repositorio). | ARQ §3, DIC |
| 2 | A | D-005 pedía un objeto de costo genérico y el modelo v0.1 amarró el costo a `op`. Se crea `objeto_costo`; en la v0.3 sus tipos pasan a un catálogo configurable (`tipo_objeto_costo`) y el motor opera con acumulación, transferencia, distribución y consolidación (D-044). | MOD v0.3 §3 |
| 3 | PA | La distribución del costo ya ocurría: cada fila de `orden_corte_consumo` pertenece a una OP y consume kg de un lote a su costo. Faltaba la reserva de una partida entre varias OP y el saldo remanente. Se agrega `lote_asignacion` (lote, objeto de costo, kg reservados) y el costo se reparte por kg consumidos (ver 76). | MOD §4 |
| 4 | A | Sin detalle de caja no se cierra la trazabilidad caja → paquete. Se crea `caja_detalle` (caja, paquete, presentación, talla, cantidad). | MOD §6 |
| 5 | A | Se crea `transformacion` con `transformacion_entrada` y `transformacion_salida` (muchos a muchos, kg y lote). Sirve para tejido, teñido, lavado y cualquier proceso que cambie la identidad del lote (D-005). | MOD §4 |
| 6 | A | Un lote puede tener GOTS y OCS a la vez, con vigencias distintas. Se crea `lote_certificado` (lote, certificado, esquema, alcance, vigencia, sitio). | MOD §7 |
| 7 | PA | Cierto para la tela comprada acabada. En GOTS la cadena de custodia la prueba el certificado de transacción del proveedor, no la identidad del hilo; se registra `genealogia_externa` (lote del proveedor, TC, lote de hilado declarado) y la evidencia faltante queda como alerta. No se exige rastrear al hilandero cuando el esquema no lo pide. | MOD §7 |
| 8 | PA | Se vincula el consumo con el tizado y el componente (aceptado). El rollo como entidad depende de si la empresa identifica rollos; en LIVES el control es por partida. Se deja `rollo` opcional por configuración de empresa. Pendiente P-30. | MOD §5, P-30 |
| 9 | A | En planta se dividen y juntan paquetes (reprocesos, cambios de talla). Se crea `paquete_genealogia` (origen, destino, cantidad, motivo). | MOD §5 |
| 10 | A | Mismo criterio que D-029: ningún traslado sin documento ni recepción. `paquete_movimiento` lleva origen, destino, orden de confección u O.S., guía, custodio que entrega, custodio que recibe y fecha de recepción confirmada. | MOD §5 |
| 11 | A | El levantamiento ya mostraba la orden de acabado y el modelo la omitió. Se agrega `orden_acabado` con sus paquetes, operaciones, inspecciones y reprocesos. | MOD §5 |
| 12 | A | Se crea `ingreso_terminado_detalle` por paquete e inspección de calidad. | MOD §5 |
| 13 | A | `lote` guarda solo identidad, propietario y costo; dónde está y cuánto hay sale del kárdex único (`movimiento_inventario`) y de su proyección `existencia` por lote, almacén y ubicación. | MOD §2, D-031 |
| 14 | PA | `estilo_version` existía, pero componentes y operaciones colgaban del estilo. Se cuelgan de la versión y la versión se congela al emitir la primera OP. Las tarifas ya eran versionadas por periodo (`tasa_minuto`); se agrega la línea base de costo por OP (ver 117). | MOD §5 |
| 15 | R | La unidad de asignación es la orden: una OP mixta tiene varias órdenes de corte o de confección, cada una propia o de un tercero. Eso ya permite la mezcla por proceso, paquete, planta y taller. Asignar modalidades dentro de una misma orden duplicaría la información y rompería el expediente por O.S. (D-020). Los paquetes se reasignan entre órdenes con `paquete_movimiento`. | MOD §5 (aclaración) |
| 16 | A | Correcto y crítico: una OP puede usar tela propia y avíos del cliente. Propietario y custodio se registran por lote y por movimiento; `op.material_de` desaparece. Es la base de la maquila (60) y de los bienes de terceros ante SUNAT. | MOD §2, D-037 |
| 17 | A | Se crea `segunda_disposicion` (almacenada, reproceso, venta, destrucción, devolución, donación) con su documento y, en destrucción, el acta y la comunicación a SUNAT. | MOD §5 |
| 18 | A | `saldo_prenda` guarda `contrato_cliente_id`, versión del contrato, fecha de liberación calculada y congelada, y excepciones aprobadas. | MOD §5 |
| 19 | A | Kilos, metros, conos, unidades y docenas conviven. Se crea `item_unidad` con factor de conversión; cada movimiento guarda la cantidad en la unidad del documento y en la unidad base. | MOD §1, DIC |
| 20 | A | `documento.asiento_id` se elimina. La relación documento–asiento vive en Contabilidad (`asiento.documento_id`, `asiento.evento_id`), que admite varios asientos por documento (original, ajustes, extornos). | MOD §8, D-034 |
| 21 | PA | El contrato se define ahora (137): `op_detalle.po_linea_ref` y `op.tipo` (normal, reposición, adicional, muestra) con su revisión comercial. Las tablas de PO, revisiones y cancelaciones son de Comercial y se detallan en la fase 6. | MOD §9 |

## Desmontaje D-013 (22–37)

| N.° | Clas. | Justificación técnica | Dónde queda |
|---|---|---|---|
| 22 | A | Había contradicción: D-013 limitaba el núcleo a cuatro maestros y el modelo le agregaba documento, evento, almacén y centro de costo. Se definen tres capas: núcleo (maestros), plataforma (servicios compartidos que no se licencian: documentos, numeración, eventos, kárdex, auditoría, periodos operativos) y módulos licenciados. | ARQ §1, D-030 |
| 23 | A | `tipo_documento` ya no conoce plantillas. Contabilidad es dueña de la asociación tipo de evento → plantilla. | MC, D-034 |
| 24 | A | Igual que 20. Contabilidad expone un contrato público ("proyectar documento") y guarda sus propias referencias. | ARQ §4 |
| 25 | A | Crítica y correcta: Almacenes y Manufactura habrían movido el mismo material por caminos distintos. El kárdex es único y es de la plataforma; los módulos registran movimientos solo por su contrato. El módulo Almacenes agrega los documentos y pantallas (ingresos, transferencias, conteos), no un segundo kárdex. | ARQ §1, D-031 |
| 26 | A | Se separan: `orden_confeccion` es operativa (Manufactura); la O.S. es contractual (Compras). La orden guarda la referencia a la O.S. Si Compras no está contratado, la orden lleva el precio pactado y la O.S. no existe. | MOD §5 |
| 27 | A | `evento` (outbox) + `evento_entrega` por suscriptor con estado, intentos, último error y fecha del siguiente intento. | ARQ §5, DIC |
| 28 | A | Activar un módulo tarde: por defecto, fecha de corte con saldos iniciales cargados; el reproceso de eventos históricos solo con autorización y solo para periodos abiertos. | ARQ §6, D-033 |
| 29 | A | Se resuelve la contradicción: la proyección contable es síncrona, por contrato, dentro de la misma transacción de confirmación (si Contabilidad está activa y falla, el documento no se confirma, lección de v31). Lo demás (alertas, expediente, trazabilidad) es asíncrono por outbox, con estados pendientes explícitos. | ARQ §4, D-032 |
| 30 | A | El evento se inserta en el outbox en la misma transacción que el documento. | ARQ §5 |
| 31 | A | Evento con UUID, versión de esquema, secuencia por agregado y clave de idempotencia única por suscriptor. | ARQ §5, EVT |
| 32 | PA | La validación al escribir es por contrato (`existe(empresa_id, id)`), aceptada. No se crean proyecciones locales completas: el documento congela los atributos que necesita (nombre y RUC del cliente, código del ítem) al momento de emitirse, que además es lo que exige la evidencia histórica. | ARQ §3 |
| 33 | A | La edición Confección no depende de la OP: `orden_confeccion` puede nacer de una `orden_recibida` (orden del cliente fabricante, ficha simplificada, material ajeno). El detalle es de la fase 4, la estructura queda ahora. | MOD §5 |
| 34 | A | Contabilidad sola: asiento manual, importación de asientos y saldos iniciales (la v31 ya los tiene; se rescatan). | ARQ §6 |
| 35 | A | Estados del módulo por empresa: activo, en cierre (no admite documentos nuevos, sí terminar los abiertos), suspendido (solo consulta). No se suspende con documentos abiertos sin cierre forzado autorizado. | ARQ §6 |
| 36 | A | `CATALOGO_EVENTOS_v0.3.md`: nombre, versión, productor, suscriptores, campos con tipo y unidad, y cómo se corrige (evento compensatorio, nunca edición). | EVT |
| 37 | A | La matriz de ediciones se prueba desde la fase 2 con módulos vacíos de prueba; la fase 3 entra con la prueba de Manufactura sola. | ARQ §9, PLAN |

## Asientos PCGE (38–63)

| N.° | Clas. | Justificación técnica | Dónde queda |
|---|---|---|---|
| 38 | PN | Correcto: falta el catálogo. El plan de 6 dígitos es el de la empresa (D-004); se necesita el plan nuevo de Pablo para cargarlo como semilla y probar el motor. | P-23 |
| 39 | A | La salida a corte depende del origen del lote: partida propia (231103), tela comprada acabada (materia prima, 24), tela del cliente (sin asiento, solo kárdex). La plantilla toma la cuenta desde la clasificación y el propietario del lote. | MC |
| 40 | A | Correcto: el pasivo y el gasto de personal nacen de Planillas una sola vez. El parte diario solo reparte (destino y capitalización); no genera 62/41. | MC, D-040 |
| 41 | PN | En el PCGE 6212 es Comisiones; sueldos y salarios van en 6211. La v0.1 tomó 621201 del plan de la empresa. Si el plan de LIVES usa 621201 para salarios de obreros, es una desviación del PCGE que Pablo debe confirmar o corregir (propuesta: 621101 sueldos, 621102 salarios). | P-24 |
| 42 | A | Planillas proyecta el costo laboral completo (remuneración, gratificación, vacaciones, CTS, aportes del empleador) y el reparto a la OP usa ese costo completo por minuto. | MC |
| 43 | A | Omisión de la v0.1. Base 633301, IGV 401111, total 421201 (cuentas según el plan de la empresa). | MC |
| 44 | A | El servicio del taller se devenga con la recepción conforme de paquetes (cargo 633301 / abono 421101 por recibir), no con la factura; la factura reclasifica 421101 → 421201 y agrega el IGV. Elimina la subvaluación de la OP por facturas tardías. | MC, D-040 |
| 45 | A | La cuenta de destino (clase 9) sale del centro de costo y del proceso, no de una 911101 fija. | MC |
| 46 | PA | El esquema naturaleza → destino 9/79 → capitalización 23/71 es la práctica peruana y no duplica si se aplica una sola vez. Se acepta el control: punto único de capitalización (el reparto por OP) y prueba de cuadre mensual 9x de producción = capitalizado + no absorbido. | MC §cuadres, ARQ §9 |
| 47 | PA | Se separan: la custodia (piezas en el taller) va al kárdex sin asiento; el paso contable de 231201 (corte) a 231202 (costura) se registra al cerrar el corte de esa orden. En la práctica coinciden, pero son dos eventos. | MC, EVT |
| 48 | A | La recepción transfiere el costo de las unidades aceptadas; rechazos y faltantes quedan en 231202 hasta su disposición. | MC |
| 49 | A | Importe = costo de las unidades terminadas según el método de valuación aprobado (75). | MC |
| 50 | A | Se registra el fondo de indirectos del mes, lo absorbido por OP y lo no absorbido (ver 68). | MC, MOD §8 |
| 51 | A | Correcto: 691 es mercaderías; productos terminados van en 692 (692101). | MC |
| 52 | A | El costo de ventas se reconoce en el mismo evento que el ingreso (transferencia del control según Incoterm), no en el despacho físico. Es lo que D-018 quiso decir con "embarque". | MC, D-041 |
| 53 | PA | Se aceptan los eventos de cantidad (clasificación, deterioro, disposición). El asiento depende de la política de valuación de segundas, que es decisión del negocio (66–67). | EVT, P-25 |
| 54 | A | NIC 2.16 a): la merma anormal no es costo del inventario. Merma hasta el estándar del proceso va al costo; el exceso va a gasto del periodo, con su informe técnico para la deducción tributaria (87). | MC, D-042 |
| 55 | A | Desvalorización 695/29 y baja contra 29, sin duplicar el gasto; la baja tributaria exige la destrucción acreditada (88). | MC |
| 56 | A | La devolución al proveedor se vincula al ingreso y a la nota de crédito del comprobante original. Detalle en Compras (fase 5); evento ahora. | EVT |
| 57 | PN | Correcto: la nota de débito la emite el vendedor; la empresa no puede reducir la factura del taller con una nota de débito propia. D-027 queda corregido: el descuento se hace por nota de crédito del taller, penalidad contractual o indemnización. El tratamiento tributario de cada vía (IGV, renta) lo define Pablo. | D-038, P-31 |
| 58 | A | Sobrantes y faltantes con plantilla propia, autorización y sustento; se generan desde el conteo (113). | MC |
| 59 | PN | Las plantillas se separan (cobrable: costo de ventas e ingreso; no cobrable: gasto de ventas e IGV por retiro, D-021). Qué entregas gratuitas no son retiro lo define Pablo (89). | MC, P-32 |
| 60 | A | Maquila: el material ajeno se controla en cantidad en el kárdex con propietario tercero y sin valor; se costean solo los costos propios del servicio; el ingreso es prestación de servicio. | MC, MOD §5 |
| 61 | A | Anulación y reapertura por eventos compensatorios: extorno, nunca borrado ni edición. | ARQ §7 |
| 62 | A | `plantilla_asiento` con versión y vigencia; cada asiento guarda la versión aplicada. | DIC |
| 63 | A | Importes `NUMERIC(18,2)`, cantidades `NUMERIC(18,6)`, tipo de cambio `NUMERIC(12,6)`; validación cargos = abonos por asiento y por moneda; regla de redondeo a la última línea. | DIC |

## Costeo y liquidación (64–85)

| N.° | Clas. | Justificación técnica | Dónde queda |
|---|---|---|---|
| 64 | A | Correcto: con D-018 los saldos absorbían costo y con D-025 debían quedar en cero. Se reconcilian con el método acumulado: costo de ventas objetivo = costo total de la OP × prendas vendidas acumuladas ÷ prendas de primera destinadas a la venta; cada mes se reconoce objetivo − ya reconocido. Al declarar los saldos, el denominador baja y el costo pendiente pasa a lo vendido. | MOD §8, D-036 |
| 65 | PN | El método acumulado de 64 reparte también los costos que llegan tarde; eso es la opción A de P-13. Queda implementado como opción por defecto hasta que Pablo confirme. | P-13 |
| 66 | PN | Técnicamente el revisor tiene razón: un saldo de primera que se vende en tienda tiene valor neto realizable positivo y la NIC 2 pide medirlo al menor entre costo y VNR. El costo cero es válido como política gerencial y defendible en lo financiero solo si es inmaterial. Pablo decide: costo cero en ambos, o costo cero gerencial y costo/VNR financiero. El modelo soporta las dos. | P-25 |
| 67 | PN | Igual que 66 para las segundas; la NIC 2.14 permite medir subproductos inmateriales al VNR deduciéndolo del costo del producto principal. | P-25 |
| 68 | PN | NIC 2.13: los indirectos fijos se asignan con capacidad normal; la capacidad ociosa va a gasto. D-008 usa la tasa real del mes, que en un mes bajo carga todo el costo a pocas prendas. Requiere que Pablo defina capacidad normal por planta. | P-26 |
| 69 | PA | El modelo ya separa minutos estándar y reales propios, y estándar y facturados de talleres (D-008); se aceptan fondos separados. Si los indirectos de planta deben o no absorberse con minutos cosidos por talleres es decisión de Pablo (D-016 los incluye). Propuesta: dos fondos, indirectos de planta (solo minutos propios) e indirectos generales de producción (todos los minutos). | P-26 |
| 70 | PN | Espera, mantenimiento y ociosidad: definir si entran al denominador o al costo no absorbido. Se suma a P-12. | P-12 |
| 71 | A | Fuente primaria por magnitud: el parte diario da los minutos pagados (denominador del costo propio); el ticket da los minutos estándar producidos (eficiencia y base de reparto). No se suman entre sí; se concilian. | MOD §5 |
| 72 | A | `tasa_minuto` con planta, proceso, centro, fondo, capacidad y versión aprobada. | MOD §8 |
| 73 | A | Mejora clave. Se crea `movimiento_costo` inmutable (objeto de costo, proceso, rubro, documento y evento de origen, importe, cantidad, periodo). La liquidación por proceso se deriva de él y no guarda importes propios. | MOD §8, D-035 |
| 74 | A | La liquidación muestra saldo inicial, entradas, agregados, transferencias, pérdidas y saldo final por proceso, y cuadra contra la 23. | MOD §8 |
| 75 | PA | Se acepta separar proceso, terminado y vendido. El método para valuar las unidades terminadas de una OP parcial (costo estimado de la línea base con ajuste al cierre, o unidades equivalentes por proceso) es decisión de Pablo. | P-28 |
| 76 | A | Por kg consumidos; el costo remanente queda en el lote. | MOD §4 |
| 77 | PN | Propuesta: identificación específica para lotes de tela (partida), promedio ponderado por ítem y almacén para hilo, avíos y suministros, identificación específica por OP para producto terminado. Decide Pablo. | P-27 |
| 78 | R | El objeto de costo es la OP (D-006) y el costo de ventas es proporcional a prendas de primera (D-018), por decisión del negocio. Diferenciar el costo por talla o color dentro de una OP agrega complejidad sin decisión que lo pida. Se deja la posibilidad de ponderar por consumo si una auditoría lo exige. | — |
| 79 | PA | La provisión por recepción conforme (44) reduce los casos. Lo que siga llegando tarde se reparte con el método acumulado (64); distinguir error de estimación sigue la NIC 8. La regla final depende de P-13. | MC, P-13 |
| 80 | A | Liquidaciones versionadas; reabrir una OP requiere autorización y genera movimientos compensatorios, sin tocar periodos cerrados. | MOD §8, ARQ §7 |
| 81 | A | `orden_reproceso` vinculada a paquete y defecto; reproceso normal al costo de la OP, anormal a gasto (mismo umbral que mermas). | MOD §5 |
| 82 | A | `costo_venta_op` con línea de embarque o de comprobante, versión y clave única (OP, línea, versión). | MOD §8 |
| 83 | A | Costo en moneda funcional al tipo de cambio de la fecha de la operación; las diferencias de cambio de las cuentas por pagar van a resultados (676/776), nunca al costo. | MC, ARQ §7 |
| 84 | A | El criterio de salida de la fase 3 pasa a ser un juego de OP: compartiendo partidas, con embarques parciales, mermas anormales, reproceso, saldos y una reapertura. | PLAN |
| 85 | PN | Mecanismo aceptado (recuperable al VNR, exceso a gasto con autorización, sin dividir entre cero). Si el cliente paga penalidad por cancelación y cómo se registra lo decide Pablo. | P-34 |

## Control tributario e interno (86–119)

| N.° | Clas. | Justificación técnica | Dónde queda |
|---|---|---|---|
| 86 | A | `regla_alerta_version` con norma, artículo, condiciones, vigencia y quién la validó. | MOD §10 |
| 87 | A | La merma deducible exige el informe técnico del art. 21 c) del Reglamento de la LIR; la alerta controla el informe, no solo el porcentaje. | MOD §10 |
| 88 | A | Expediente de desmedro con comunicación previa, valorización y acta de destrucción. Pablo valida la base legal vigente de cada modalidad. | MOD §10 |
| 89 | PN | D-021 define la muestra no cobrable como retiro de bienes; la regla se vuelve parametrizable para que Pablo registre las excepciones que correspondan. | P-32 |
| 90 | A | Catálogo SPOT con código, tasa, monto mínimo, excepciones y vigencia; la confección por encargo al 12 % (D-021) es una fila del catálogo, no una constante. | MOD §10 |
| 91 | A | Se registra vencimiento, depósito y periodo desde el que se usa el crédito fiscal. | MOD §10 |
| 92 | A | La bancarización se evalúa sobre el importe total de la obligación, en su moneda, con los medios admitidos (Ley 28194); umbral parametrizado. | MOD §10 |
| 93 | A | Un expediente completo no prueba por sí solo la prestación; se agregan cruces de capacidad, material enviado, producción recibida, comprobantes y pagos. | MOD §10 |
| 94 | A | `capacidad_tercero` histórica: trabajadores, máquinas por familia, turnos; declarada y verificada (visita). | MOD §10 |
| 95 | A | Se registra si el taller subcontrata, con autorización y establecimientos efectivos; la custodia del material sigue al establecimiento real. | MOD §10 |
| 96 | A | La guía de remisión electrónica como documento con origen, destino, transportista, ítems, cantidades y estado. Detalle en Almacenes (fase 5); contrato ahora. | EVT |
| 97 | A | Consulta histórica de estado y condición del RUC guardada con fecha. | MOD §10 |
| 98 | A | Validación del comprobante electrónico, notas y anulaciones como eventos. | EVT |
| 99 | A | El control de insumo importado aplica solo a exportaciones acogidas a restitución. | MOD §10 |
| 100 | A | Saldo a favor del exportador: contrato entre compras, ventas y DAM con conciliación mensual. Detalle en fases 5–6. | EVT |
| 101 | A | Precio de mercado de saldos y segundas con comparables, calidad y autorización. | MOD §10 |
| 102 | A | El expediente es contractual (raíz: O.S.) con cortes por periodo. | MOD §10 |
| 103 | PA | Se acepta almacenamiento solo de anexar (sin edición ni borrado), con origen, usuario y versiones. El sello de tiempo de un tercero (TSA) se evalúa en la fase 7 por costo. | ARQ §8 |
| 104 | A | Balance certificado por esquema, lote, ubicación y periodo, con existencias y transformaciones. | MOD §7 |
| 105 | A | `esquema_certificacion` con sus reglas de cadena de custodia configurables. | MOD §7 |
| 106 | PN | Qué evidencias pide cada mercado y cliente depende de casos reales (P-09, P-10). El expediente queda configurable y con faltantes explícitos. | P-09, P-10 |
| 107 | A | Balance de tejeduría con existencias en el tercero, devoluciones, residuos y pérdidas. | MOD §10 |
| 108 | A | Balance de tintorería cruda → acabada con humedad, tratamientos y pesaje propio. | MOD §10 |
| 109 | A | Se comparan kg netos por prenda contra la ficha; el sobrecorte se controla aparte en prendas. | MOD §10 |
| 110 | A | Piezas y prendas no se suman: el paquete se mide en prendas equivalentes (juegos completos) y la pieza suelta en piezas por componente. | MOD §5 |
| 111 | A | Estados mutuamente excluyentes para cada prenda cortada: primera vendida, primera en existencia, saldo, segunda, en reproceso, faltante declarado. | MOD §5 |
| 112 | A | Balance de packing con existencias iniciales y finales, reprocesos y saldos. | MOD §10 |
| 113 | A | Se crean `conteo`, `conteo_linea` y el ajuste aprobado que de ahí nace. | MOD §2 |
| 114 | A | Cero segundas es posible; se exige la declaración explícita de Calidad, también con cero (corrige D-027). | D-038 |
| 115 | A | Se separan tres controles: precio unitario facturado vs pactado, cantidad facturada vs recibida conforme, importe acumulado vs O.S. | MOD §10 |
| 116 | A | La unicidad es por comprobante y por paquete facturado, no por O.S. | MOD §10 |
| 117 | A | `presupuesto_op`: línea base por OP, rubro y proceso, congelada al liberar la OP. | MOD §8 |
| 118 | A | Matriz de funciones incompatibles y doble autorización en cierres, extornos, ajustes y cierre de alertas. | ARQ §8 |
| 119 | A | Cada tipo de alerta define criterios de aceptación del sustento, revisor y reapertura. | MOD §10 |

## Implementación (120–140)

| N.° | Clas. | Justificación técnica | Dónde queda |
|---|---|---|---|
| 120 | A | Matriz decisión → tabla → evento → regla → prueba. | MOD anexo A |
| 121 | A | D-011 duplicado y pendientes dentro de decisiones: se consolida. | DECISIONES |
| 122 | PA | Se agrega el glosario. Queda una pregunta real: en LIVES, ¿el objeto de costo es la OP o el grupo de producción (varias OP)? D-006 los iguala y el levantamiento los muestra distintos. **Resuelto por Pablo el 23/11:** el grupo contiene varias OP y todos (grupo, OP, partida, orden de servicio) pueden ser objeto de costo según el módulo (D-043). | ARQ glosario, D-043 |
| 123 | A | Frontera: motor genérico en la plataforma (lote, kárdex, transformación, objeto y movimiento de costo); documentos propios del proceso textil en sus módulos. "Sin tablas por sector" significa no duplicar conceptos genéricos por sector, no prohibir documentos de proceso. | D-039 |
| 124 | PA | El esquema físico completo de lo que se programa en la fase 2 (núcleo, plataforma, contabilidad) va en `DICCIONARIO_FASE2_v0.3.md`. El de Manufactura se completa antes de iniciar la fase 3, con la misma regla "esquema primero". | DIC |
| 125 | A | Todas las migraciones se aplican siempre; la licencia habilita uso, nunca crea ni borra tablas. | ARQ §2 |
| 126 | A | Monolito modular con contratos internos. | ARQ §1, D-032 |
| 127 | A | `import-linter`: un módulo solo importa el paquete `contrato` de otro. Falla la prueba de arquitectura si no. | ARQ §9 |
| 128 | A | Tabla `correlativo` con bloqueo de fila; unicidad (empresa, tipo, serie, número). Prohibido MAX+1. | DIC |
| 129 | A | Bloqueo de la existencia (lote, ubicación) al consumir o despachar y prueba con transacciones simultáneas. | ARQ §7 |
| 130 | A | Máquina de estados por tipo de documento con transiciones, permisos y evento de cada transición. | ARQ §7 |
| 131 | A | Fecha operativa y fecha contable separadas; un documento tardío de un periodo cerrado se contabiliza en el primer periodo abierto. | ARQ §7 |
| 132 | A | `auditoria` general: usuario, empresa, fecha, tabla, antes/después y motivo. | DIC |
| 133 | A | Pruebas de invariantes: conservación de masa, cuadre de costos contra la 23 y partida doble. | ARQ §9 |
| 134 | A | Matriz de ediciones, activación y suspensión en CI. | ARQ §9 |
| 135 | A | Pruebas de fallos de eventos: reintentos, duplicados, desorden, caída a mitad. | ARQ §9 |
| 136 | PA | Se fija la estrategia (mapa de identificadores v31 → UUID, saldos al corte, conciliación, reversión); el detalle es de la fase 5. | ARQ §10 |
| 137 | A | Los contratos PO–OP, lote–corte y terminado–packing se definen ahora. | MOD §9 |
| 138 | A | Desde la fase 2: secretos fuera del repositorio, respaldo y restauración probados, aislamiento por empresa. | ARQ §8, PLAN |
| 139 | PN | Volúmenes por edición (OP por mes, tickets por día, movimientos de kárdex) los da Pablo con datos de LIVES y de un taller. | P-33 |
| 140 | A | Se emite la v0.2 y se pide segunda revisión antes de la fase 2. | Este documento |
