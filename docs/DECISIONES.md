# Decisiones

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

## 2026-11-23 · Pablo Quiroz · Alcance

| # | Decisión | Motivo |
|---|---|---|
| D-011 | Alcance de la v2: sistema administrativo (compras, almacenes, ventas, tesorería, contabilidad), RRHH, producción, textil (hilo, tejido, teñido), confección (corte, costura, acabado) y exportación. El circuito va desde que se recibe la PO (orden de compra del cliente) hasta que se exporta la prenda con su packing list. | Definido por Pablo. La v2 nace como ERP textil completo sobre el núcleo genérico; otros sectores se agregan después como configuración. |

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

## Pendientes de decidir

- Taller de servicio (maquila): la tela y las piezas son del cliente, no del taller. Se controlan en cantidad, sin valorizarlas como inventario propio; el ingreso es el servicio. Definir cómo se configura esta modalidad frente a la de fabricante dueño del material.
- Confección para talleres: control por paquete (bulto) y por operario, eficiencia contra minuto estándar, pago a destajo.
- Cálculo de la tasa del minuto propio: propuesta = costo de la mano de obra propia del mes ÷ minutos propios trabajados (por confirmar con Pablo).
- Costos que llegan a la OP después de un embarque parcial (facturas tardías de talleres o servicios): si ajustan el costo unitario de lo ya vendido en el mes del ajuste o se quedan en lo pendiente de embarcar.
- Validar con Pablo el catálogo inicial de alertas tributarias, sus bases legales marcadas \"por validar\" y los umbrales por defecto.
- Qué certificaciones manejan hoy los clientes y proveedores de referencia y qué formato de reporte de trazabilidad exige cada cliente.
- Plazo por defecto para que el saldo de primera pase a tienda.
