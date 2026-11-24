# Decisiones · v0.4

> Copia del registro vivo (`docs/DECISIONES.md`) al emitir el diseño v0.4 (23/11/2026).

Cada decisión: fecha, quién decidió, qué y por qué. No se borra una decisión; si cambia, se agrega otra que la reemplaza.

## 2026-11-23 · Pablo Quiroz

| # | Decisión | Motivo |
|---|---|---|
| D-001 | Se construye un sistema nuevo (v2) en el repositorio `JMR-Consulting/nexia-v2`, privado y de JMR. La v31 no se modifica desde aquí: solo se lee. | La v31 acumuló esquema armado a parches (tablas fantasma, tipos de ID mezclados, tablas duplicadas, migraciones con varias ramas). |
| D-002 | La v2 la desarrollan Pablo y Claude; los técnicos entran cuando el producto funcione. | Los técnicos sostienen la v31 en producción mientras tanto. |
| D-003 | Mismo stack que v31. | El problema fue el orden de construcción, no la tecnología. |
| D-004 | Cuentas contables a 6 dígitos (PCGE 2026). El detalle va en anexo y centro de costo, no en más dígitos. | Regla de Pablo. |
| D-005 | Costos sobre un motor genérico: objeto de costo, unidad de control por tramo y proceso. Los sectores (textil, agro, servicios) son configuración, no tablas propias. | Evitar tablas por sector como `lotes_agro` en v31. |
| D-006 | Textil: objeto de costo = OP (grupo de producción). Tela controlada por partida en textil y por orden de corte desde corte. Una orden de corte puede consumir varias partidas. | Proceso real de LIVES, definido por Pablo. |
| D-007 | Costo de ventas al cierre del mes: la OP terminada se cierra y se liquida por proceso, del hilo a la venta (cuánto entró y cuánto salió por proceso). | Definido por Pablo. |
| D-008 | Indirectos por minuto producido en el mes. Minutos: estándar y real propios; estándar y facturado de talleres. El tiempo manual lo hace la empresa: confección = tarifa del taller + minuto manual propio. | Definido por Pablo. |
| D-009 | Muestras (grupos M): la mayoría se cobran. Se distingue cobrable (costo de ventas) de no cobrable (gasto de ventas). | Definido por Pablo. |
| D-010 | Revisión externa por otra IA al cierre de cada fase. | Control independiente del código. |

## 2026-11-23 · Pablo Quiroz · Alcance y diseño

| # | Decisión | Motivo |
|---|---|---|
| D-011 | Alcance de la v2: sistema administrativo y de producción textil-confección-exportación. Circuito completo desde la PO del cliente hasta la exportación con packing list: comercial, textil (hilo, tejido, teñido), confección (corte, costura, acabado), exportación, más compras, almacenes, contabilidad, tesorería y planillas. | Definido por Pablo. El núcleo sigue siendo genérico (D-005) pero el primer y único paquete sectorial de la v2 es textil. |
| D-012 | Cada proceso (tejido, teñido, corte, costura, acabado) se configura como propio, de tercero o mixto, por empresa y por documento (partida, orden de corte, O.S.). Los módulos se venden por separado: un taller puede comprar solo el control de confección sin comercial, textil ni exportación. | Definido por Pablo. LIVES terceriza textil y parte de confección; otras textiles hacen todo en planta; un taller solo confecciona. |
| D-013 | Toda la arquitectura es desmontable: cada módulo (comercial, textil, confección, exportación, compras, almacenes, contabilidad, tesorería, planillas) funciona solo o combinado. Un módulo no lee las tablas de otro: se comunican por documentos y eventos (por ejemplo, la salida de almacén emite su asiento al motor contable si contabilidad está activa; si no, solo queda el movimiento). El núcleo obligatorio se limita a empresas, usuarios y permisos, terceros e ítems. | Definido por Pablo: vender por partes sin reprogramar. |
| D-014 | Cuatro ediciones comerciales sobre los mismos módulos: **Confección** (talleres que solo confeccionan: órdenes recibidas, paquetes, operarios, producción, eficiencia, entregas, facturación del servicio); **Textil** (tejedurías y tintorerías: partidas, kilos, máquinas, procesos, mermas, servicios, costos); **Manufactura** (fabricantes de prendas: corte, confección, acabado, calidad, producto terminado, planta propia o terceros); **ERP Integral** (exportadoras textiles: de la PO comercial al packing list, con compras, producción, inventarios, costos y contabilidad). Lo administrativo (compras, almacenes, contabilidad, tesorería, planillas) se puede agregar a cualquier edición. En material comercial no se nombra a LIVES sin su autorización escrita. | Definido por Pablo. |
| D-015 | Orden de construcción: núcleo y Manufactura primero; Confección sale como recorte de Manufactura; luego Textil e Integral. | Recomendación aceptada por Pablo: Confección e Integral se apoyan en Manufactura. |
| D-016 | Base del minuto producido = costura + manual + inspección. Es el minuto real que reparte los indirectos (completa D-008). | Definido por Pablo. |
| D-017 | El tiempo manual y la inspección los hace la empresa y se valorizan a la tasa del minuto propio de la empresa (no a la tarifa del taller). | Definido por Pablo. |
| D-018 | Costo de ventas por embarque, no por cierre de la OP (reemplaza la parte de D-007 que lo ataba al cierre). En el mes del embarque: costo de ventas = costo acumulado de la OP × prendas embarcadas ÷ prendas producidas de primera. Si sale el 100 %, va todo el costo; si sale el 90 %, va el 90 % y el 10 % queda en producto terminado hasta el embarque siguiente. El cierre de la OP sigue existiendo para la liquidación por proceso, pero no limita el costo de ventas. | Definido por Pablo. |
| D-019 | Control tributario como módulo transversal: escucha los eventos de todos los módulos y levanta alertas por regla (mermas, segundas y desmedros, almacenes e inventarios, guías de remisión, talleres y servicios, muestras, exportación), cada una con su base legal, umbral configurable y el sustento que la cierra. | Pedido de Pablo: prevenir los reparos tributarios más comunes desde la operación. |
| D-020 | Trazabilidad por expediente: cada operación con un tercero (taller, tejedor, tintorería) arma solo su expediente con toda la evidencia del negocio: orden de servicio y origen del precio (cotización), guías de envío y retorno, paquetes enviados y recibidos, kárdex en poder del tercero, avance y tickets, inspecciones de calidad, comunicaciones (correos y adjuntos), factura, constancia de detracción, pago bancarizado y conformidad. Cada evidencia queda con fecha y huella (hash) para demostrar que no se alteró. El expediente se exporta por proveedor y periodo para una fiscalización. | Pablo: SUNAT ya no se queda con factura y guía; revisa comunicaciones, kárdex e historial con los talleres para probar que la operación es real. |
| D-021 | Detracción del servicio de confección (fabricación por encargo): 12 %. La muestra no cobrable es retiro de bienes y genera alerta. | Definido por Pablo. |
| D-022 | Responsables: las segundas las registra Calidad Manufactura; los saldos de prendas (primera calidad que no se embarca) los registra Acabados. Son registros distintos: la segunda tiene motivo de defecto; el saldo es excedente de primera. | Definido por Pablo. |
| D-023 | Trazabilidad de producto para el cliente: de cada prenda (caja del packing list) se llega a la OP, a la orden de corte, al lote de tela o partida, al lote de hilado y a la hilandería, con los certificados de cada eslabón (GOTS, orgánico, reciclado, OEKO-TEX u otros), su vigencia y los certificados de transacción. Incluye balance de masa: los kg certificados consumidos no pueden superar los kg certificados comprados. Es la misma cadena que la trazabilidad tributaria (D-020), vista desde el producto. | Pablo: los clientes piden saber de dónde viene el hilo de la prenda que reciben y si tiene certificado. El ERP de referencia ya separa "Grupos GOTS" y "Grupos Orgánicos". |
| D-024 | Segundas y saldos que ya no se exportan van a costo cero; su costo lo absorben las prendas exportadas. El saldo de primera espera un plazo prudente (configurable por empresa) por si hay otro embarque; vencido el plazo pasa a la tienda a costo cero, controlado en cantidad, y el costo que le quedaba se carga al costo de ventas de lo exportado de esa OP. | Confirmado por Pablo: así está estructurado el costo en LIVES. |
| D-025 | Corrige D-024: al cierre de la OP los saldos pasan a almacén **a costo cero de inmediato**; su costo ya lo asumió la venta principal de primera. Quedan retenidos el plazo que fija el contrato con el cliente (por ejemplo 6 meses o 1 año) y recién después se liberan para la venta en tienda. El plazo es un dato del cliente (o del contrato), no de la empresa. | Pablo. |
| D-026 | La trazabilidad de producto (D-023) cubre las certificaciones GOTS y orgánico y los pedidos de información de la aduana de destino (por ejemplo la de EE. UU.) sobre lo exportado: el sistema entrega por embarque el expediente de la cadena de suministro, desde el origen del hilo hasta la caja, con documentos de compra, producción y proveedores. | Pablo. |
| D-027 | El registro de segundas es obligatorio: la OP no se cierra si prendas cortadas ≠ primeras + segundas + saldos + faltantes declarados. La segunda imputable a un taller genera el descuento en su liquidación (nota de débito) o una justificación firmada; sin una de las dos, alerta. | En LIVES la pantalla existe pero no se usa desde 2012 por debilidad del control interno; las segundas no informadas no se descuentan al taller. |
| D-028 | Alertas de control interno (pérdidas y sobrecostos) junto a las tributarias en el mismo módulo transversal (D-019), con balance de masa por partida, orden de corte, O.S. y OP. | Pedido de Pablo: detectar dónde se pierden telas y prendas, sobrecostos y segundas que no se descuentan al taller. |
| D-029 | Los saldos se trasladan con documento: packing list de saldos (Acabados) → recepción en el almacén de saldos (Logística) → transferencia a tienda al vencer la retención. Sin recepción firmada el saldo sigue a cargo de Acabados y salta la alerta. | Así opera LIVES hoy (botón del packing de saldos al almacén de Logística); la v2 agrega la recepción para que la diferencia tenga responsable. |

Los pendientes de decisión se llevan en `PENDIENTES.md`.

## 2026-11-23 · Respuesta a la revisión externa 1 · propuestas de Claude, sujetas a aprobación de Pablo

| # | Decisión | Motivo |
|---|---|---|
| D-030 | Tres capas: núcleo (maestros), plataforma (documentos, numeración, eventos, kárdex, costo genérico, periodos, auditoría, evidencia, motor de alertas) y módulos licenciados. Núcleo y plataforma no se licencian ni se apagan. Precisa D-013. | Obs. 22: el núcleo de D-013 y el modelo v0.1 no coincidían. |
| D-031 | Kárdex único en la plataforma; todos los módulos mueven material por su contrato. | Obs. 25: riesgo de dos kárdex para el mismo material. |
| D-032 | Monolito modular. Contabilidad se proyecta de forma síncrona por contrato dentro de la transacción de confirmación; lo demás por outbox transaccional con entrega por suscriptor e idempotencia. | Obs. 29–31, 126. |
| D-033 | Activar un módulo tarde: fecha de corte con saldos iniciales; reproceso histórico solo autorizado y en periodos abiertos. Estados del módulo: activo, en cierre, suspendido. | Obs. 28, 35. |
| D-034 | El documento no guarda el asiento; Contabilidad es dueña de las plantillas (versionadas) y de la relación documento–asientos. | Obs. 20, 23, 24, 62. |
| D-035 | `movimiento_costo` inmutable es el libro de costos; la liquidación por proceso se deriva de él. | Obs. 73, 74. |
| D-036 | Costo de ventas por método acumulado: objetivo = costo total de la OP × vendidas acumuladas ÷ primeras destinadas a la venta; se reconoce objetivo − reconocido. Reconcilia D-018 con D-025 sin cambiar su intención. | Obs. 64, 65. |
| D-037 | Propietario y custodio por lote y por movimiento; reemplaza `op.material_de`. El material ajeno va al kárdex con costo cero. | Obs. 16, 60. |
| D-038 | Corrige D-027: Calidad declara las segundas de cada OP también cuando son cero. El descuento al taller se hace por nota de crédito del taller, penalidad contractual o indemnización (no por nota de débito de la empresa); tratamiento tributario en P-31. | Obs. 57, 114. |
| D-039 | Precisa D-005: el motor genérico (lote, kárdex, transformación, objeto y movimiento de costo) está en la plataforma; los documentos propios del proceso textil (orden de corte, paquete) viven en sus módulos. "Sin tablas por sector" prohíbe duplicar conceptos genéricos, no los documentos de proceso. | Obs. 123. |
| D-040 | El servicio del taller se devenga con la recepción conforme, no con la factura. El costo de personal nace una sola vez en Planillas; parte diario y ticket solo dan bases de reparto. | Obs. 40, 44, 71. |
| D-041 | El costo de ventas se reconoce en el mismo evento que el ingreso (transferencia del control según Incoterm). Precisa D-018. | Obs. 52. |
| D-042 | Merma y reproceso hasta el estándar del proceso van al costo; el exceso es pérdida del periodo (NIC 2.16 a), con informe técnico para su deducción. | Obs. 54, 81, 87. |

## 2026-11-23 · Pablo Quiroz · Objeto de costo

| # | Decisión | Motivo |
|---|---|---|
| D-043 | Precisa D-006. Todos pueden ser objeto de costo y cuál se usa depende del módulo: la **partida** (control de la tela, Textil), la **orden de servicio** (Confección), la **OP** (Manufactura) y el **grupo de producción**, que contiene varias OP (Integral). El grupo es objeto de costo padre de sus OP. | Respuesta de Pablo a P-29 (obs. 122). Confirma también la división en ediciones (D-014). |

## 2026-11-23 · Pablo Quiroz · Decisión de negocio aprobada: objeto de costo y ediciones

| # | Decisión | Motivo |
|---|---|---|
| D-044 | Reemplaza D-043 y amplía D-006 y D-014. (1) El grupo de producción es una entidad independiente que puede contener varias OP. (2) La OP mantiene su identidad operativa y puede ser objeto de costo individual. (3) La partida es la unidad de control de la tela: transformación, cantidad, valoración y trazabilidad. (4) Una partida puede abastecer varias OP y una OP puede consumir varias partidas. (5) La orden de servicio también puede ser objeto de costo independiente. (6) El objeto de costo es genérico, configurable y extensible según módulo, sector y empresa. (7) El motor de costos soporta acumulación, distribución, transferencia y consolidación entre objetos de costo, sin duplicidades. (8) La producción puede ser propia, tercerizada o mixta. (9) Se aprueban las ediciones NEXIA Confección, Textil, Manufactura, Comercial, Contable, Export y Enterprise (reemplaza las cuatro de D-014; Enterprise ocupa el lugar de "ERP Integral"). (10) Cada edición opera de forma independiente sobre un núcleo tecnológico común y contratos de integración entre módulos. | Resolución de Pablo sobre la observación 122 y P-29. Instrucción: emitir el diseño v0.3 con pruebas de diseño y no programar la fase 2 hasta aprobar la segunda revisión técnica. |

## 2026-11-23 · Respuesta a la revisión externa 2 (v0.4) · propuestas de Claude, sujetas a aprobación de Pablo

| # | Decisión | Motivo |
|---|---|---|
| D-045 | Las tablas del motor (kárdex, existencias, libro de costos, secuencias, correlativos, transiciones) solo se escriben desde funciones `SECURITY DEFINER` cuyo dueño es el rol `nexia_motor`; la aplicación (`nexia_app`, sin BYPASSRLS) no tiene INSERT ni UPDATE sobre ellas. Una bandera en variable de sesión no basta porque cualquiera la fija con `set_config`. | Obs. 185, 257 (I12). Probado en T08. |
| D-046 | El libro de costos tiene cabecera `operacion_costo` con clave idempotente única por empresa y, en las acumulaciones, una fuente económica única (tipo e id). Los componentes de costo son un catálogo por empresa con naturaleza y marca de capitalizable (NIC 2). | Obs. 142, 145, 157, 252, 259. |
| D-047 | Dónde vive el valor: el kárdex valoriza el material comprado (cuentas 20, 24, 25); el producto en proceso, el terminado y los subproductos se valorizan en el libro de costos por objeto, y su kárdex es físico (`lote.valoracion`). Así un mismo costo nunca está en dos registros. | Obs. 148, 171, I9. Probado en T28 y en el caso integral. |
| D-048 | Los CIF fijos se absorben con tasa = CIF fijos ÷ máx(minutos reales, capacidad normal); la diferencia es capacidad ociosa y va a gasto, nunca a un objeto de costo (componente no capitalizable). La regla es obligatoria para el libro financiero; el valor de la capacidad normal por planta es un dato (P-26). | Obs. 68, 227, 259 (I14), NIC 2.13. |
| D-049 | En el libro financiero, segundas, retazos y saldos de primera se miden al menor entre costo y valor neto realizable; el VNR se deduce del costo del producto principal y nunca lo supera (NIC 2.14 y 2.9). La vista gerencial puede seguir mostrándolos a costo cero (D-024, D-025). Reemplaza la medición financiera de D-025 si Pablo lo confirma (P-25). | Obs. 53, 66, 67, 232. La revisión exige que las reglas financieras no queden pendientes. |
| D-050 | La diferencia entre factura y devengo de un servicio sigue al costo donde esté (proceso, terminado o vendido), en proporción a lo consumido; nunca se queda en la O.S. | Obs. 222, 79. Caso integral, paso 13. |
| D-051 | La máquina de estados de cada tipo de documento es relacional y versionada (`tipo_documento_transicion`); los cambios de estado solo ocurren por `documento_transicionar`, con permiso y, cuando corresponde, un autorizador distinto. | Obs. 192, 194. T34. |
| D-052 | Activar Contabilidad fija una fecha de corte: los documentos anteriores no se proyectan (ya están en los saldos iniciales). Un módulo con documentos abiertos no se suspende sin cierre forzado motivado. | Obs. 262, 263. T44, T45. |
| D-053 | La composición de ediciones y las dependencias entre módulos son datos (`edicion_modulo`, `modulo_dependencia`) y los derechos efectivos se consultan con `modulo_habilitado`. Solo Exportación exige Ventas; el resto se integra por contrato opcional. | Obs. 260, 261. T46. Composición por confirmar (P-36). |
| D-054 | En Manufactura, cada par (paquete, operación) se asigna a una sola orden, propia o de un tercero: restricción única en el DDL de la fase 3. Evita costear dos veces la misma operación en producción mixta. | Obs. 246. |
| D-055 | El costo de ventas de una OP puede ponderarse por talla, presentación o consumo cuando la diferencia sea material; por defecto es proporcional a las prendas de primera (D-018). | Revisa la obs. R1-78 (rechazada en la v0.2) a pedido del revisor. |
