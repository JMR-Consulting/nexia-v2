# Pendientes de información

Lista única de lo que falta conseguir o aclarar. Cada línea dice quién puede darlo y qué fase detiene. Se marca como resuelto con fecha y se mueve la respuesta a `DECISIONES.md` o al levantamiento que corresponda.

Estados: **Abierto** · **En curso** · **Resuelto**.

## Procesos y pantallas del ERP de referencia

| # | Pendiente | Quién puede darlo | Detiene | Estado |
|---|---|---|---|---|
| P-02 | Pantalla o documento de **ingreso a producto terminado** | Acabados / Almacén | Fase 3 | Cerrado: modelo de Gestión (Control de Producción x Grupo Estilo) revisado el 01/12; en NEX.IA el ingreso a producto terminado sale de la liquidación de la OP y el control por OP muestra lo que falta ingresar (D-163) |
| P-03 | **Parte diario de mano de obra**: dónde se registran los minutos por trabajador (planta y acabado) | Ingeniería / Planeamiento | Fase 3 (tasa del minuto propio) | En parte: minutos por colaborador (D-163) y costo minuto del mes (D-172) hechos. Gestión (03/12, Control Gestión › Evolución Costo Minuto Confecciones) costea por semana: remuneración bruta + aportes + gastos de personal, repartido por grupo (sem. 47: S/ 50,172.90). Diferencia por aclarar: el grupo EFI-140 tiene S/ 1,581.27 en ese reporte (sem. 42 y 47) y S/ 1,094.15 de mano de obra en Costos x Grupo; falta saber qué base usa cada reporte (Pablo o Costos) |
| P-04 | **Packing list**: pantalla y campos (Acabados › Packing List) | Acabados / Comercial | Fase 6 | Abierto |
| P-05 | Cómo se calcula el **precio por prenda de la O.S.** a partir de la cotización (minutos × tarifa u otra fórmula) | Planeamiento / Comercial | Fase 3 | Abierto |
| P-06 | Diferencia de 6 % entre minutos de talleres en Perspectiva Interna (13.21 M) y en las O.S. (12.47 M), ene–set 2026 | Ingeniería / Costos | Validación de minutos (fase 3) | Abierto |
| P-22 | Pantalla del **packing list de saldos** y qué documento genera su botón de traslado al almacén de Logística (sin presionarlo) | Acabados / Logística (Sara) | Fase 3 | Abierto |
| P-07 | Tabla de la base de datos de la que sale cada reporte clave (segundas, Cotizado/Real, Capacidad Vendida) | Sistemas (Juan Villegas) | Migración (fase 5) | Abierto |

## Certificaciones y trazabilidad

| # | Pendiente | Quién puede darlo | Detiene | Estado |
|---|---|---|---|---|
| P-08 | Certificado de transacción **GOTS** real (en blanco o con datos tapados) | Comercial / Calidad | Formato del documento (fase 6) | Abierto |
| P-09 | Pedido de información de la **aduana de EE. UU.** sobre lo exportado y la respuesta que se envió | Comercial / Exportaciones | Formato del expediente por embarque (fase 6) | Abierto |
| P-10 | Formato propio de trazabilidad que pida algún cliente (por ejemplo Coyuchi, Sezane) | Comercial | Formato del pasaporte (fase 6) | Abierto |
| P-11 | Qué datos guarda hoy LIVES del **lote de hilado** (lote del proveedor, certificado) y dónde | Logística / Textil | Diseño de `lote_hilado` (fase 6) | Abierto |

## Reglas de negocio por definir

| # | Pendiente | Quién decide | Detiene | Estado |
|---|---|---|---|---|
| P-12 | Cálculo de la **tasa del minuto propio**: propuesta = costo laboral completo propio del mes ÷ minutos propios; definir si espera, mantenimiento y ociosidad entran al denominador o van a costo no absorbido (obs. 70) | Pablo | Fase 3 | Abierto |
| P-13 | **Costos que llegan tarde** a una OP con embarque parcial: opción A (ajuste al costo de ventas del mes) u opción B (todo al pendiente). Recomendada: A, ya implementada por defecto en el método acumulado (D-036; obs. 65, 79) | Pablo | Fase 3 | Abierto |
| P-14 | **Umbrales por defecto** de cada alerta tributaria y de control interno (merma por proceso, tasa de segundas, días de tela en terceros) | Pablo | Fase 2 (catálogo de alertas) | Abierto |
| P-15 | Cómo entran los **correos con talleres** al expediente: A buzón, B conexión al correo (recomendada), C carga manual | Pablo | Fase 2 (trazabilidad) | Abierto |
| P-16 | Modalidad **prestador de servicio** (taller que recibe material ajeno): control en cantidad sin valorizar | Pablo | Fase 4 (edición Confección) | Abierto |
| P-17 | Confección para talleres: control por paquete y por operario, pago a destajo | Pablo + un taller de referencia | Fase 4 | Abierto |
| P-18 | Otros reparos frecuentes en fiscalizaciones textiles para el catálogo de alertas | Pablo | Fase 2 | Abierto |

## Revisión externa 1 · decisiones del negocio

| # | Pendiente | Quién decide | Detiene | Estado |
|---|---|---|---|---|
| P-23 | Plan de cuentas de 6 dígitos de la empresa (catálogo con naturaleza, jerarquía, anexo y centro) para la semilla y las plantillas; incluye cuentas de pérdida anormal, faltantes, sobrantes, gasto de muestras y servicio en proceso (obs. 38) | Pablo | **Fase 2** (pruebas del motor contable) | Abierto |
| P-24 | Cuenta de salarios: PCGE 6212 es Comisiones; confirmar si el plan usa 621201 para salarios o se corrige a 6211xx (obs. 41) | Pablo | Fase 3 | Abierto |
| P-26 | Dato: capacidad normal por planta (minutos al mes) para la regla D-048; y si los indirectos de planta se absorben solo con minutos propios (fondo de planta) o también con los de talleres (fondo general) (obs. 68, 69, 227) | Pablo / Ingeniería | Fase 3 | Abierto |
| P-27 | Método de valuación por tipo de existencia. Propuesta: identificación específica para tela por lote; promedio ponderado para hilo, avíos y suministros; específica por OP para terminado (obs. 77) | Pablo | Fase 3 | En curso: D-060 implementa promedio ítem × almacén para hilo y avíos; falta confirmar tela y terminado |
| P-28 | Valuación de unidades terminadas en una OP parcial: costo de la línea base con ajuste al cierre, o unidades equivalentes por proceso (obs. 75) | Pablo | Fase 3 | Abierto |
| P-30 | ¿Se identifican rollos de tela o el control es solo por partida? (obs. 8) | Pablo / Corte | Fase 3 | Abierto |
| P-31 | Tratamiento tributario del descuento a talleres por segundas: nota de crédito del taller, penalidad o indemnización (IGV y renta) (obs. 57) | Pablo | Fase 3 | Abierto |
| P-32 | Excepciones a la muestra no cobrable como retiro de bienes (obs. 59, 89) | Pablo | Fase 3 | Abierto |
| P-33 | Volúmenes de referencia: OP por mes, paquetes, tickets por día, movimientos de kárdex; de LIVES y de un taller (obs. 139) | Pablo | Pruebas de carga (fase 3) | Abierto |
| P-35 | Costos que se registren directamente en el grupo de producción (no identificables con una OP): ¿existen en la práctica y con qué base se reparten a sus OP (prendas, minutos, kg)? | Pablo | Fase 3 | Abierto |
| P-36 | Composición de módulos de cada una de las siete ediciones (propuesta en `MODELO_DATOS_v0.5.md` §11 y sembrada en `edicion_modulo`), en especial Contable (¿incluye Compras, Ventas y Planillas?) y si Control va incluido o es adicional | Pablo | Catálogo de ediciones (fase 2) | Abierto |
| P-37 | Merma estándar por proceso (tejido, teñido, corte) para separar normal de anormal; el caso integral usa 2.5 % y 3.5 % como ejemplo (obs. 54, 235) | Pablo / Textil | Fase 3 | Abierto |
| P-38 | Fuente del VNR de segundas y saldos (precio de tienda, venta de saldos) y su aprobación (obs. 101, D-049) | Pablo / Tienda | Fase 3 | Abierto |
| P-34 | OP cancelada: ¿hay penalidad del cliente? destino del costo acumulado (obs. 85) | Pablo | Fase 3 | Abierto |

## Revisión externa 3 · decisiones del negocio (v0.5)

| # | Pendiente | Quién decide | Detiene | Estado |
|---|---|---|---|---|
| P-39 | Saldos retenidos para el cliente (353): ¿de quién es la propiedad durante la retención, quién controla su venta, hay restricción contractual (exclusividad, destrucción)? Si el cliente los controla, no son existencia de la empresa; si la empresa los controla con restricción, se miden a costo y VNR con la restricción. Dato: un contrato real (Sara / Comercial) | Pablo | Fase 3 | Abierto |
| P-40 | Precio esperado y costos de venta de segundas y saldos por canal (tienda, venta a granel) para el VNR (352); complementa P-38 | Pablo / Tienda / Logística | Fase 3 | Abierto |
| P-41 | Tratamiento tributario de la desvalorización de existencias (695): momento de deducción y sustento exigido; control como diferencia temporaria (355) | Pablo | Fase 3 | Abierto |
| P-43 | Cuenta de ingreso y de costo de servicios de maquila y su cuenta de servicios en proceso y terminados (235, 215) para Confección (330) | Pablo | Fase 4 | Abierto |

## Repositorio y entorno

| # | Pendiente | Quién | Detiene | Estado |
|---|---|---|---|---|
| P-19 | Poner privado el repositorio antiguo `PabloQuiroz-50/nexia-v30` (hoy público) | Pablo | Seguridad | Abierto |
| P-20 | Revisión y fusión de la propuesta #179 en la v31 (correcciones de diferencia de cambio y cierre de OP) | Técnicos + Pablo | v31 en producción | Abierto |
| P-21 | Ruta de cierre de OP en `costos/lote_service.py` que no genera asiento: ¿algún cliente la usa? | Pablo | v31 en producción | Abierto |

## Fase 2

| # | Pendiente | Quién | Detiene | Estado |
|---|---|---|---|---|
| P-46 | Cuentas PCGE a 6 dígitos para la corrección de errores de ejercicios anteriores (resultados acumulados, NIC 8; D-080) y para la reversión de la desvalorización de existencias (D-081). Se validan junto con el plan de referencia (P-23) | Pablo | Fases 3 y 4/6 | Abierto |
| P-49 | El control NX122 (DDL v0.7) exige que el total declarado en las líneas de asiento del documento sea el total contabilizado; con asientos compuestos que genera el motor (comercial + costo), el módulo no conoce ese total de antemano. Rediseñarlo (por concepto o por hecho) junto con los contratos de fase 3 | Claude | Contratos de fase 3 (§8) | Abierto |
| P-51 | Proveedor de facturación electrónica (OSE/PSE) para emitir desde NEX.IA (D-100) y, con su API, la consulta de RUC y DNI en línea sin costo adicional (Pablo, 25/11). Falta elegirlo y tener credenciales de prueba | Pablo | Emisión electrónica de Ventas (bloque 3.6) | Abierto |
| P-52 | Cuenta de Railway a nombre de JMR (plan Hobby, tarjeta, tope de gasto) y proyecto con PostgreSQL conectado al repositorio, para la prueba en línea con JMR Consulting (docs/fase-2/DESPLIEGUE_RAILWAY.md) | Pablo | Prueba en línea; no detiene el desarrollo | Abierto |
| P-53 | Sumar a una empresa un usuario que ya existe en NEX.IA (consultor con varias empresas): hoy el alta rechaza el correo existente. Opciones: invitación que el usuario acepta, o asignación por correo sin revelar datos | Pablo (criterio) | No detiene la prueba con JMR | Cerrado (Pablo, 03/12): un mismo usuario puede estar en varias empresas; el administrador lo suma directo por su correo, sin invitación (D-173) |
| P-54 | Libros electrónicos PLE de SUNAT (diario 5.1 y 5.2, mayor 6.1, registros de compras y ventas en SIRE): estructura de los archivos y periodo desde el que se exigen a las empresas usuarias | Pablo (criterio tributario) | Ventas y Compras (fase 3) | Abierto |
| P-56 | Credenciales SIRE de JMR para la prueba real (usuario SOL secundario con perfil SIRE, client_id y client_secret de «Credenciales de API SUNAT» en Menú SOL); se registran en la pantalla de NEX.IA ya en Railway, nunca en el chat ni en el repositorio | Pablo | Prueba real de SIRE (bloque 3.9); el desarrollo sigue | Abierto |
| P-57 | Redondeo del depósito de detracción: hoy se calcula al céntimo (total en soles × tasa). Confirmar si se redondea al entero como exige el depósito en el Banco de la Nación. Mientras tanto Tesorería acepta el depósito al céntimo o redondeado al entero (D-127) | Pablo | Tesorería (bloque 3.7) | Abierto |
| P-58 | Asiento manual: el anexo se escribe como identificador interno (contra §5); cambiarlo por un selector de terceros, objetos y documentos | Equipo | Interfaz | Abierto |
| P-59 | Validar con SUNAT real el cliente SIRE (token, ticket, descarga) y el lector con archivos reales de propuesta RCE/RVIE; hoy probado solo con archivos armados según los títulos del manual | Pablo (credenciales vía pantalla, P-56) y equipo en Railway | Uso de SIRE en producción | Abierto |
| P-60 | Confirmar la asignación de los motivos SUNAT de notas de crédito y débito emitidas a sus cuentas (D-107: devolución o anulación 709101; descuento, rebaja o bonificación 741101; intereses 772101; aumento de valor a la cuenta de venta; penalidades 759101) | Pablo | Ninguna (plantillas editables por versión) | Lo configura Pablo en las plantillas |
| P-61 | Devoluciones con kárdex: la nota de crédito de compra o de venta todavía no mueve el almacén (la devolución física se registraría con un ajuste, aún no programado); definir si la NC por devolución debe reingresar o descargar el bien y a qué costo | Pablo | Uso de NC con bienes y Almacenes activo | Resuelto (D-111) |
| P-62 | Cuentas de destino por defecto de los centros ADM (941101) y VEN (951101) en la configuración inicial; hoy el centro sin cuenta de destino impide el vale de salida y el sistema lo avisa | Pablo | Ninguna (se completa en «Centros de costo») | Cerrado: se deja igual (Pablo, 28/11) |
| P-63 | Costos: mano de obra directa y CIF hechos (D-119). Lo que falta (de la OP a producto terminado y el costo de ventas desde la orden) usa los tipos de objeto 'op' y 'terminado', que pertenecen al módulo Manufactura (DDL 0001). Se programa al abrir Manufactura; Costos no tiene más pendientes propios | Pablo | Manufactura | Cerrado: de la OP a producto terminado y el costo de ventas por OP proporcional al embarque (D-163) |
| P-64 | Decisiones abiertas del contrato de Confección: C-4 (corte propio o tela cortada), C-5 (contabilidad completa u opcional), C-7 (detracción del servicio). C-1, C-2, C-3 y C-6 validadas el 28/11 | Pablo | Bloques 4.3 a 4.8 | Resuelto (contrato v0.3, D-113) |
| P-65 | Levantamiento del proceso real en el taller piloto del Cono Norte con la guía §13 del contrato v0.2 | Pablo (coordina el taller) | Ajuste de datos de referencia del bloque 4.1 | Abierto |
| P-66 | Muestra real (foto o PDF) de una OC del cliente y de una hoja de especificaciones del taller piloto, para confirmar los puntos de medida e indicaciones que se usan. La estructura ya está hecha y es genérica (D-143) | Pablo (taller piloto) | Validación del bloque 4.3b | En curso |
| P-67 | Descuento del destajo por defectos | Pablo | Bloque 4.6 | Resuelto (28/11, D-120): descuentos del cliente trasladados al costurero; reproceso y segunda internos también, a la tarifa del tramo |
| P-68 | Plan de Railway para producción: Hobby (US$ 5 al mes de consumo mínimo; sin respaldos del volumen) o Pro (US$ 20 al mes; con respaldos del volumen y recuperación a un punto en el tiempo). En ambos va el respaldo diario propio a un bucket (Railway Bucket o S3 externo) | Pablo | Despliegue (P-52) |
| P-69 | Tratamiento contable del costeo por orden: ¿asiento por el CIF fijo no absorbido (reclasificación a gasto del periodo) y, al cerrar la orden de servicio, por su costo (cuentas de clase 9 y costo del servicio vendido)? Hoy el costeo es analítico y el gasto ya está contabilizado por naturaleza | Pablo | Cierre de órdenes (4.8) | Resuelto: opción B, destino mensual (D-124, 28/11) |
| P-70 | Edición NEXIA Confección: hoy Ventas es adicional (siembra de P-36). La factura del servicio con detracción se registra en Ventas y se vincula a la orden (D-122). Propuesta: incluir Ventas con alcance registro en la edición Confección; si no, el taller contrata Ventas o factura fuera y la orden queda despachada | Pablo | Catálogo de la edición Confección; cierre de la orden (4.8) | Resuelto: Pablo aprobó incluir Ventas con alcance registro (D-123, 28/11) |
| P-92 | Formatos a talleres (levantamiento en el ERP de referencia, 03/12). Hecho: orden de servicio al taller con tabla de descuentos genérica, cláusulas, liquidación neta y control de la factura (D-181). Faltan: (a) la otra tabla de descuentos con más tipos que indicó Pablo, para cargarla en la empresa (la estructura ya la admite); (b) envío al taller por paquete y por talla (numeración de prendas, OC y partida en cada paquete); (c) en Textil, teñido de primera y de segunda en la partida y visto bueno de calidad antes del despacho de tejido y teñido | Pablo (a); programación (b, c) | Manufactura y Textil | En parte |
| P-91 | Sector agroexportador (Pablo, 03/12). Contrato de alcance docs/fase-6/CONTRATO_AGROEXPORTACION_v0.1.md. Definido por Pablo: productos como páprika, ajo, pasas y fruta; acopio a productores y terrenos alquilados para sembrar y cosechar; pago al productor en cuenta o efectivo; precio por kilo neto recibido, por calibre y categoría; costeo por lote de campo y por proceso; cosecha propia a valor razonable menos costos de venta (NIC 41); compra con factura y también con liquidación de compra con detracción. Hechos A.1, A.2 (D-178) y A.3 (D-180). Pablo confirmó el mínimo de S/ 700 de la detracción para los bienes 011, 032 y 035 (03/12). Faltan: (a) muestras reales (ticket de balanza, calidad de recepción, parte de proceso, packing list por pallet, certificado fitosanitario): Pablo las dará llegado el momento; (b) cuentas de 6 dígitos de la campaña en curso, la cosecha, el producto comprado, los envases, el producto terminado y el descarte vendible; (c) si habrá una edición NEXIA Agro propia en el catálogo (hoy es adicional y Enterprise lo incluye) | Pablo | A.3 a A.7 | En parte |
| P-91 | Sector agroexportador (Pablo, 03/12: «no solo para agrícolas sino para agroexportadores»). Amplía el alcance de D-011 (textil-confección-exportación). Para diseñarlo: (a) empresa de referencia y su proceso real (fruta fresca, deshidratado o especias: Golden Spices, Industria Sudamericana de Alimentos u otra); (b) muestras con datos tachados: guía o ticket de recepción en balanza, informe de calidad de recepción, parte de proceso o empaque, packing list por pallet, certificado fitosanitario de SENASA; (c) cómo se paga al productor (por kilo neto, por calibre, con descuentos por calidad); (d) si se costea por lote de campo o por lote de proceso | Pablo | Nuevo módulo Agroexportación | Abierto |
| P-90 | Manufactura M.2b: (a) las segundas de la OP, ¿entran a la 211103 (productos terminados - segundas) a un valor propio (cuál: precio de venta de saldo menos gastos, o una proporción del costo) y rebajan el costo de las buenas, o quedan en el costo de las buenas como hoy? (b) Los minutos por colaborador, ¿se valorizan como mano de obra de la OP con una tarifa por minuto (de dónde sale: planilla del mes ÷ minutos producidos o una tarifa estándar) o solo sirven de base para repartir la mano de obra y el CIF? (c) ¿Se ingresa producto terminado por partes antes de liquidar la OP (embarques parciales) y a qué costo provisional, o el ingreso es siempre al liquidar? | Pablo | Manufactura M.2b (ajuste) y M.5 | Cerrado (Pablo, 03/12): segundas a costo cero; costo minuto = mano de obra directa del mes (básica + beneficios sociales) ÷ minutos producidos; la parte exportada sale al costo proporcional y al terminar se toma el total con la diferencia (D-172) |
| P-89 | Manufactura M.3: la devolución de tela del corte al almacén. (a) La de primera, ¿reingresa a la 24 al mismo costo con que salió y rebaja el costo de la OP? (b) La de segunda, ¿reingresa como tela de segunda a un valor menor (cuál) o se queda como merma de la OP? (c) Retazos y puntas, ¿se valorizan como desperdicio vendible (cuenta 22) o quedan en el costo de la OP? | Pablo | Manufactura M.3 (ajuste) y M.2b (liquidación de la OP) | Cerrado (Pablo, 01/12): la de primera reingresa a la 24 y rebaja la OP; la de segunda sin valor; retazos y puntas, desperdicio vendible a la 22 (D-164) |
| P-88 | Textil X.5: contrapartida del ingreso de la tela acabada propia a la 24 | Pablo | Textil X.5 | Cerrado: Pablo confirmó 711101 (30/11). La tela del cliente se devuelve con guía y su servicio se factura en Ventas |
| P-87 | Textil X.3: (a) el exceso de merma de tejido sobre la tolerancia (hoy queda en kilos), ¿también se descuenta al taller y a qué precio por kilo? (b) ¿la nota de crédito del taller por el rollo rechazado se cruza automáticamente con la registrada en Compras o basta la referencia? (c) ¿el costo del rollo rechazado en planta propia se queda en la partida o va a merma anormal del periodo? | Pablo | Textil X.3 (ajuste) y X.6 (costeo de la partida) | Cerrado: la mayor merma se reclama con descuento acordado; basta el número de la NC; todo al costo (D-154, D-158) |
| P-86 | Manufactura, Corte: una orden de corte real con los datos tachados (tizado o marcada, consumo de tela por talla, capas, numeración de paquetes y retazos), de LIVES o del taller piloto | Pablo | Manufactura M.3 | En parte: modelo de Gestión revisado el 01/12 (orden de corte, tela requerida por componente, tendidos y mermas) y usado en M.3 (D-162). Falta una orden con el Detalle de tallas lleno: consumo por talla y numeración de paquetes |
| P-85 | Tolerancia de cantidad en el embarque: hoy no se embarca más de lo pedido por estilo, color y talla. ¿Se admite un exceso (p. ej. ±3 % o ±5 %) por cliente o por pedido, y quién lo autoriza? | Pablo | Comercial y exportación C.3 (ajuste) | Cerrado: tolerancia por cliente hasta 5 % (D-156) |
| P-84 | Control tributario T.2 y T.3: modelos reales (datos tachados) de un requerimiento o una carta de SUNAT con la lista de comprobantes, y qué controles internos alertar primero (proveedor no habido, bancarización, guías sin factura) | Pablo | Contabilidad · control tributario T.2 y T.3 | Abierto |
| P-83 | Sustento que se exige por tipo de comprobante (hoy: factura de compra con OC, guía de remisión del remitente y constancia de pago; recibo por honorarios con conformidad; factura de venta con OC del cliente y guía). Una factura de servicio (transporte, mantenimiento) no lleva guía del remitente: ¿se distingue por el rubro del ítem, por el proveedor o se deja a criterio del contador? | Pablo | Contabilidad · control tributario T.1 (ajuste) | Cerrado: alerta, se distingue por rubro (D-157) |
| P-82 | Textil: levantamiento del proceso en una tejeduría o tintorería real (planta y tercero): partidas, kilos y metros, rendimiento y mermas | Pablo | Textil | Cerrado: proceso descrito por Pablo el 30/11 (D-150) y precisado en D-151 (tolerancias en tabla, cobro sobre kilos recibidos, auditoría por defectos). La tolerancia del lavado la define cada empresa |
| P-81 | Drawback: tratamiento contable y tributario (cuenta del derecho por cobrar, cuenta del ingreso, oportunidad de reconocimiento) | Pablo | Comercial y exportación C.5 | En parte: el drawback se reconoce al provisionarlo, con cargo a la 16 (cuenta por cobrar) y abono a la 75 (Pablo, 30/11 y 03/12). Falta: las cuentas exactas de 6 dígitos de su plan y qué documento dispara la provisión (se revisará en Gestión); C.5 también espera las muestras de P-80 |
| P-80 | Muestras reales (con datos tachados) de una PO de cliente, un packing list y un expediente de drawback | Pablo | Comercial y exportación C.1, C.3 y C.5 | Abierto |
| P-79 | P.4c PLAME y T-Registro: obtener de orientacion.sunat.gob.pe el Anexo 3 (estructuras de importación, julio 2023), el Anexo 2 (tablas paramétricas al 20/11/2026) y el modelo de ejemplos. El proxy del entorno bloquea el sitio: los baja Pablo o se descargan desde su PC | Pablo | Planillas P.4c | En parte (03/12): PLAME .rem, .jor y .snl con construcción civil (D-174, D-176) y T-Registro .ide, .tra y .per con la ficha del trabajador (D-175). Falta: subsidios de EsSalud (21 y 22) y validar la primera importación en el PDT y el T-Registro |
| P-78 | P.4b liquidación: resuelto en D-139 y D-140 | Pablo | Planillas P.4 | Cerrado |
| P-77 | P.4: resuelto en D-139 y D-142 | Pablo | Planillas P.4 | Cerrado |
| P-76 | Régimen agrario: confirmar la tasa de EsSalud agrario 2026 (cargada 7 %; Ley 31110 escalonada y cambios de la Ley 32434 y proyectos de derogación) y su base (RB sin gratificación), si la gratificación prorrateada aporta a ONP o AFP y entra a 5.ª, si lleva bonificación extraordinaria cuando no se prorratea, la cuenta 622101 para la BETA, y la participación en utilidades agraria | Pablo | Planillas (régimen agrario) | Abierto |
| P-75 | Construcción civil: resuelto en D-141 y D-142. Quedan: (1) asignación escolar: 30 jornales por hijo; falta registrar los hijos de cada obrero y saber cuándo se paga; (2) bonificaciones por contacto con agua y turno nocturno: falta su tasa vigente, que la tabla CAPECO 2026 no trae; (3) asignación por feriado laborado: 25 % de la BAE; (4) validar las cuentas 621901, 627901, 469902, 469903, 469904 y 622901 | Pablo | Planillas (construcción civil) | En curso |
| P-74 | Cuenta de correo central de NEX.IA para los avisos (servidor SMTP, usuario, clave y remitente) y programar la tarea diaria en Railway (DESPLIEGUE_RAILWAY §9) | Pablo | Avisos por correo en producción | En parte: Pablo definió una cuenta nueva del dominio jmrconsulting.org llamada «alerta» (no «administración») y el doble aviso, a 3 días y el mismo día (D-173). Falta: crear la cuenta, entregar servidor SMTP, usuario y clave para las variables de Railway y programar la tarea diaria |
| P-73 | Validar el texto de los modelos de contrato y de prórroga por modalidad (app/planillas/contratos.py) y confirmar: textil exportador (D. L. 22342) como modalidad y no régimen; si a los contratos de exportación les alcanza el tope de cinco años; si la MYPE agraria puede usar el régimen MYPE en lugar del agrario; si el trabajador contratado como microempresa sigue en ese régimen cuando la empresa pasa a pequeña | Pablo | Planillas (contratos y regímenes por sector) | Abierto |
| P-72 | Trabajo a domicilio (D-130): porcentajes de gratificación, CTS, vacaciones y primero de mayo sobre lo percibido, afiliación a EsSalud y pensiones, y formato del Registro y de la libreta (arts. 87–96 del TUO del D. Leg. 728; no se pudo leer el texto oficial desde aquí) | Pablo | Planillas P.3 (cálculo de la modalidad a domicilio) | Postergado (Pablo, 03/12): en sus empresas y clientes no hay trabajadores a domicilio; todos trabajan dentro del taller |
| P-71 | Confirmar las reglas de cálculo y los valores legales de Planillas (contrato de Planillas v0.1 §2 y §3): asignación familiar en MYPE (hoy por contrato), SIS en microempresa (hoy EsSalud 9 %), CTS de la pequeña empresa (hoy remuneración ÷ 24), comisión de Profuturo (fuente secundaria) y la actualización mensual de las tasas AFP | Pablo | Planillas (P.2 y P.4) | Resuelto por Pablo (D-129, 29/11); queda verificar la primera lectura automática de la SBS en el servidor y la comisión de Profuturo |

## Resueltos

| # | Pendiente | Resuelto | Dónde quedó |
|---|---|---|---|
| — | Base del minuto producido | 23/11/2026 | D-016 |
| — | Tasa del manual e inspección | 23/11/2026 | D-017 |
| — | Costo de ventas por embarque | 23/11/2026 | D-018 |
| — | Detracción del servicio de confección (12 %) y muestra no cobrable (retiro de bienes) | 23/11/2026 | D-021 |
| — | Quién registra segundas y saldos | 23/11/2026 | D-022 |
| — | Saldos a costo cero con retención por contrato | 23/11/2026 | D-025 |
| — | Dónde se emite la O.S. de confección | 23/11/2026 | Levantamiento |
| P-01 | Pantalla de ingreso de segundas | 23/11/2026 | Control Calidad › Clasificación de segundas; sin uso desde 2012 por control interno (D-027) |
| P-25 | Medición financiera de segundas, retazos y saldos | 23/11/2026 | D-061 (D-049 reformulada, aprobada tras R3) |
| P-29 | ¿Objeto de costo OP o grupo? | 23/11/2026 | Decisión de negocio aprobada por Pablo: objeto de costo genérico; grupo, OP, partida y O.S. (D-044) |
| P-42 | Reparto de la diferencia tardía de OP-001 | 23/11/2026 | Autorización de la fase 2: sobre las 1,500 prendas, incluidas segundas y saldos, y luego VNR (D-061, D-063) |
| P-44 | Texto de las observaciones 369–382 de R4 | 24/11/2026 | Recibido en el informe de verificación (`revisiones/R4_2026-11-24_…`); respondidas en `fase-2/RESPUESTA_VERIFICACION_R4.md` |
| P-48 | Criterios contables del motor de plantillas | 25/11/2026 | Pablo: reexpresión solo de cuentas monetarias de activo y pasivo, TC compra para activos y venta para pasivos (RLIR art. 34 inc. d, cierre SBS); cancelación del documento del voucher a su valor reexpresado; diferencia de cambio a gasto o ingreso financiero; el costo adicional de una factura tardía de servicio va al costo o al inventario (633101 en el centro de costo de la partida, con destino a la 23 y luego a 21 o costo de ventas). D-091 |
| P-55 | Tasas y plantillas de Compras y Ventas | 27/11/2026 | Pablo: todas validadas (contrato v0.1 §3 y §4) |
| P-50 | RUC de baja o no habido | 25/11/2026 | Pablo: se avisa, no se bloquea, y toda operación con ese tercero va acompañada del mensaje (D-095) |
| P-47 | Instrucción cortada en §4.4 | 24/11/2026 | Superada por la instrucción de cierre y fusión del 24/11, que cubre §4.4 (comparación contra el oráculo) |
| P-45 | Límite de intentos de ingreso en memoria | 28/11/2026 | Resuelto con D-118: en la base, compartido por réplicas |
