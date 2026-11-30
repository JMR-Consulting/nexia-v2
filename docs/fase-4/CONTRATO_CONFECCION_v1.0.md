# NEX.IA v2 · Fase 4 · NEXIA Confección para talleres · Contrato funcional v1.0

Pedido de Pablo (28/11/2026): «Donde debemos incidir es en el sistema modular de confecciones, tenemos que hacerlo muy
detallado y de alto beneficio para los talleres; hay clientes en Lima y en especial en el Cono Norte».

v1.0 (28/11): bloque 4.8 hecho: destino contable mensual del costo (D-124, P-69 opción B), cierre de la orden con su costeo final y tablero del taller (D-125). Cuentas por cobrar del tablero: con Tesorería (P-57).

v0.9 (28/11): bloque 4.7 hecho: auditoría del cliente con sus defectos a cargo de quien cosió el cupón (el importe que descuenta el cliente pasa a la planilla), salida de prendas solo con la auditoría aprobada y vínculo de la factura de Ventas con la orden. Ventas en la edición: aprobado por Pablo, incluida con alcance registro (D-123).

v0.8 (28/11): Pablo: los talleres no suelen recibir las piezas completas y piden reposición (bloque 4.3c, hecho); las prendas
quedan aprobadas recién con la auditoría del cliente conforme, y después el cliente las recoge (regla del bloque 4.7).

v0.7 (28/11): bloque 4.6 hecho, planilla semanal del destajo; C-13 decidido (P-67).

v0.6 (28/11): bloque 4.5 hecho, liquidación y devolución de avíos con guía del taller y calidad interna por cupón.

v0.5 (28/11): registro de la producción con cupones desprendibles del ticket del paquete, por escaneo o tecleo (C-10); tres sistemas de
costura, línea, prenda completa y modular (C-12); reparto del destajo del módulo por horas trabajadas (C-11). Bloque 4.4 hecho.

v0.4 (28/11): Pablo fijó el recorrido de punta a punta de la orden (§4): empieza con la guía de remisión del cliente que trae los
cortes y los avíos y termina con la auditoría del cliente conforme, la guía de salida y la factura, más el control de la devolución
de los saldos de hilo y demás avíos. Agregó los documentos básicos de entrada: la orden de compra del cliente y la hoja de
especificaciones (§9).

v0.3 (28/11): Pablo validó todas las decisiones de la §12. El taller no corta: recibe las piezas cortadas en paquetes con sus avíos (C-4). Cambia el
orden de construcción de D-015 (Confección como recorte de Manufactura): Confección pasa a construirse primero y
Manufactura se apoyará en ella.

## 1. Cliente objetivo

| Rasgo | Supuesto de trabajo (Pablo lo confirma o corrige en la §12) |
|---|---|
| Tipo | Taller de confección de 5 a 80 operarios: costura y acabado; algunos también cortan |
| Zona | Lima, en especial el Cono Norte (Comas, Independencia, Los Olivos, San Martín de Porres, Puente Piedra, Carabayllo) |
| A quién sirve | Exportadoras y empresas textiles que le envían tela cortada o por cortar; tiendas y mayoristas de Gamarra |
| Modalidad | Servicio por encargo: el cliente entrega la tela y los avíos, el taller cobra un precio por prenda. Algunos talleres también producen prenda propia para vender |
| Quién usa el sistema | Dueño o administrador (costos, cobranza, pagos), jefe de producción o supervisor (avance, eficiencia), almacenero (material del cliente). Los operarios no usan la computadora: su avance se registra por paquete |
| Equipo | Una PC o laptop en la oficina y celulares; internet móvil |

## 2. Lo que le duele al taller y lo que NEXIA Confección le resuelve

| Dolor | Qué hace el sistema | Beneficio medible |
|---|---|---|
| No sabe cuánto le cuesta cada prenda ni si la orden le dejó ganancia | Costo por orden y por prenda: mano de obra por minuto, insumos propios, servicios de terceros y gastos de la planta | Margen por orden antes de aceptar el precio y al liquidarla |
| Acepta precios por debajo de su costo | Cotizador: minutos estándar del modelo × costo minuto + insumos + margen | Precio mínimo sugerido por prenda |
| Pago a destajo en cuadernos, con errores y reclamos | Tarifa por operación y avance por operario y paquete; planilla semanal de destajo calculada | Pago exacto, sustentado y sin doble pago |
| No sabe cuánto avanza cada orden; se entera tarde de los atrasos | Avance por paquete y por operación desde el parte diario digitado; alerta de entrega en riesgo | Entregas a tiempo y menos penalidades |
| Reclamos del cliente por tela y avíos que faltan | Material del cliente en custodia: ingreso, consumo en corte, mermas, devolución de sobrantes | Liquidación de material firmada, sin discusiones |
| Prendas con fallas que se descubren al final | Control de calidad por paquete: primeras, segundas y reprocesos, con su responsable | Menos reprocesos y descuentos |
| Baja eficiencia sin saber dónde | Eficiencia por operario, por línea y por día (minutos producidos ÷ minutos presentes) | Decisiones de capacitación, balance de línea y horas extra |
| Cobranza desordenada | Factura del servicio por entrega, con detracción, y estado de cuenta por cliente | Menos días de cobro |
| Mezcla de lo propio con lo del cliente | El material del cliente no se valoriza ni entra al inventario de la empresa (regla I5) | Inventario y contabilidad limpios ante SUNAT |

## 3. Modalidades que el sistema soporta (D-012)

| Modalidad | Material | Qué factura el taller | Costo que controla |
|---|---|---|---|
| Servicio por encargo | Del cliente: tela, avíos, a veces tela ya cortada | Servicio de confección por prenda | Mano de obra, hilos y avíos propios, servicios subcontratados, gastos de planta |
| Producción propia | Comprado por el taller | Venta de prendas | Todo lo anterior más la tela y los avíos |
| Mixta | Parte del cliente, parte propia | Servicio + material propio incorporado | Ambos |
| Subcontrato | El taller deriva operaciones a otro taller (bordado, estampado, remallado, lavado) | — | Servicio de tercero cargado a la orden |

## 4. Flujo de una orden de servicio (validado por Pablo el 28/11)

| # | Paso | Documento | Estado de la orden |
|---|---|---|---|
| 1 | **Pedido del cliente**: orden de compra del cliente (número, fecha, modelo, colores y tallas con cantidades, precio, entrega) y su hoja de especificaciones (medidas por talla, tolerancias, costuras, hilo, avíos, etiquetado, empaque) | OC del cliente, hoja de especificaciones, orden de servicio OSC | registrada |
| 2 | **Recepción con la guía del cliente**: cortes en paquetes (color, talla, cantidad según guía, recibidas, falladas) y avíos (hilo, botones, twill tapes, etiquetas: según guía y recibido). Puede haber varias guías por orden. Material ajeno en custodia, sin valor (I5) | Guía de remisión del cliente, recepción RMC | recibida |
| 3 | **Control de lo recibido**: pedido contra útil por color y talla; avíos esperados (prendas × consumo × (1 + merma)) contra recibidos; reclamo al cliente antes de coser | Control de recepción | recibida |
| 4 | **Ticket del paquete y costura por operaciones**; parte diario digitado (C-3); acabado y calidad interna | Ticket, parte diario, control de calidad | en_proceso |
| 5 | **Auditoría del cliente**: el auditor del cliente revisa por muestreo; si observa, reproceso y nueva auditoría | Acta de auditoría | en_auditoria → observada → aprobada |
| 6 | **Salida de las prendas con guía de remisión** por entrega parcial o total, por color y talla | Guía de salida | despachada |
| 7 | **Factura del servicio** con detracción del 10 % del total (C-7) y su cobranza | Factura | facturada |
| 8 | **Devolución de avíos**: saldos de hilo, botones, twill tapes, etiquetas; liquidación recibido − consumo estándar − merma permitida = saldo a devolver, contra lo devuelto con su guía; diferencias | Liquidación de avíos, guía de devolución | — |
| 9 | **Cierre**: auditoría aprobada, salida total, factura emitida y avíos liquidados; costo real contra precio, margen y eficiencia | Cierre de la orden | cerrada |

Una orden puede anularse mientras no tenga salida de prendas (estado anulada).

## 5. Mano de obra y registro de la producción (C-2, C-10 a C-12)

| Tema | Regla |
|---|---|
| Sistemas de costura | **Línea**: cada costurero hace una o pocas operaciones (destajo por operación). **Prenda completa**: un costurero arma toda la prenda (destajo por prenda). **Modular**: un equipo arma la prenda y cobra el módulo. Se elige por orden; la línea trae su sistema por defecto |
| Tramos | La ruta de la orden se agrupa en tramos; cada tramo es un cupón del ticket, con la suma de minutos y tarifas de sus operaciones. Por defecto: un tramo por operación en línea y uno solo en prenda completa y modular. Fijos desde el primer cupón |
| Ticket del paquete | A4 normal, un ticket por paquete y un cupón por tramo, con código de barras y el mismo código en números |
| Código del cupón | 10 dígitos: orden (4) + paquete (3) + tramo (2) + verificador Luhn. Un dígito mal tecleado se rechaza |
| Fichas | Operario 1 a 8999 y línea o módulo 9001 a 9999, asignadas por el sistema. La pantalla distingue ficha (hasta 4 dígitos) y cupón (10) por la longitud |
| Registro | Se lee la ficha y luego sus cupones, con lector o tecleando, en la misma casilla. La cantidad sale del paquete (útiles); nadie digita cantidades ni soles. Un cupón se cobra una sola vez; si el paquete se divide, se indica la cantidad de cada uno. El parte diario en papel queda como alternativa con el mismo código (C-3) |
| Reparto del módulo (C-11) | Por horas trabajadas en el periodo; el redondeo se ajusta en quien tiene más horas. Sin horas registradas, el importe queda «sin repartir» |
| Jornal | Supervisores y ayudantes a jornal pueden cobrar cupones para medir su producción, sin importe de destajo |
| Eficiencia | Minutos estándar producidos (propios más su parte del módulo) ÷ minutos trabajados |

## 6. Costeo

- **Costo minuto de la planta** = (planilla del mes + gastos de la planta: alquiler, luz, mantenimiento, depreciación de máquinas) ÷ minutos disponibles del mes.
- **Costo de la orden** = mano de obra directa (destajo y jornal asignado) + insumos propios (hilos, avíos propios) + servicios de terceros + gastos de planta distribuidos por minutos estándar producidos.
- **Costo por prenda** = costo de la orden ÷ prendas buenas entregadas, con las segundas y los reprocesos visibles.
- **Margen** = precio del servicio − costo por prenda. Se calcula proyectado al cotizar y real al cerrar.
- Se apoya en el motor de costos existente: la orden de servicio es el objeto de costo y hay componentes de material, mano de obra, servicio y CIF, con distribución por minutos.

## 7. Contabilidad (opcional para el taller)

| Hecho | Asiento propuesto (cuentas a 6 dígitos, por validar) |
|---|---|
| Factura del servicio | 121201 / 401111 y 704101 (prestación de servicios); con detracción, el cobro va a 107101 |
| Mano de obra y gastos de planta cargados a órdenes | Gastos por naturaleza (62x, 63x…) contra su destino 9x y 791101 |
| Insumos propios consumidos | Consumo 6x / existencia 2x, con destino a la orden |
| Material del cliente | No se contabiliza: solo control físico. Opcional: cuentas de orden 0x |
| Producción propia | Producto terminado 21x contra variación de la producción 71x; costo de ventas 692x al vender |

## 8. Lo que ve el dueño del taller (tablero)

- Órdenes en curso: avance por orden contra la fecha de entrega, en riesgo o atrasadas.
- Prendas producidas por día, por línea y por operario.
- Eficiencia de la planta y por operario.
- Costo minuto del mes y margen por orden.
- Destajo de la semana por pagar.
- Material de clientes en custodia y liquidaciones pendientes.
- Cuentas por cobrar por cliente.

## 9. Documentos de la edición

**De entrada (los trae el cliente):** orden de compra del cliente, hoja de especificaciones, guía de remisión del cliente con
cortes y avíos.

**Del taller:** orden de servicio, cotización, recepción de cortes y avíos, ticket de paquete, parte diario de producción,
control de calidad, acta de auditoría del cliente, guía de remisión de salida, liquidación y devolución de avíos, factura del
servicio, planilla semanal de destajo.

## 10. Sobre qué se construye (ya existe en v2)

| Pieza existente | Uso en Confección |
|---|---|
| Objeto de costo `orden_recibida` y `orden_servicio` (D-043/D-044) | La orden de servicio como objeto de costo |
| Lote con propietario tercero (material del cliente, I5) | Material del cliente en custodia, sin valor |
| Kárdex único (D-108) | Movimientos físicos de tela y avíos e insumos propios |
| Libro de costos y componentes (D-109) | Mano de obra, insumos, servicios y CIF por orden |
| Ventas con asiento automático (D-107) | Factura del servicio con detracción |
| Compras (D-105) | Insumos propios y servicios subcontratados cargados a la orden |
| Documentos, eventos y numeración | Cada documento de la §9 |

## 11. Bloques de construcción

| Bloque | Contenido | Estado |
|---|---|---|
| 4.1 | Maestros: operaciones con minutos y tarifa, modelos con tallas y ruta, líneas y operarios | Hecho (D-113) |
| 4.2 | Orden de servicio con matriz talla × color, precio y entrega; parámetros del taller y cotizador | Hecho (D-114) |
| 4.3 | Estados de la orden de punta a punta; avíos por prenda del modelo; recepción con la guía del cliente (paquetes y avíos) y control de lo recibido | Hecho (D-115) |
| 4.3c | Reposición de piezas falladas o faltantes: solicitud al cliente en PDF, llegada con su guía, efecto en las prendas útiles del paquete (útiles = recibidas − falladas − faltantes + repuestas) | Hecho (D-121) |
| 4.3b | OC del cliente (número y fecha) y hoja de especificaciones de la orden: medidas por talla con tolerancia e indicaciones, más el archivo del cliente adjunto | Hecho (D-143); la muestra real (P-66) confirma los puntos de medida |
| 4.4 | Sistemas de costura y tramos; ticket con cupones; fichas; registro por escaneo o tecleo; horas del día; destajo semanal con reparto del módulo y eficiencia | Hecho (D-116) |
| 4.5 | Liquidación de avíos (recibido − consumo estándar de las prendas útiles − merma permitida = saldo a devolver) y devolución con guía del taller (DAV); calidad interna: defecto leído desde el cupón, a cargo de quien lo cobró, con tipo y acción (reproceso o segunda) | Hecho (D-117) |
| 4.6 | Planilla semanal del destajo: cupones propios, parte del módulo por horas neta de sus defectos, defectos a la tarifa del tramo, descuentos del cliente y otros, adelantos; cierre que paga cada cosa una sola vez, saldo negativo a la semana siguiente; boletas en PDF para firma | Hecho (D-120) |
| 4.7 | Auditoría del cliente (muestra, resultado, defectos por cupón con el descuento del cliente, que pasa al costurero); salida de prendas GSC con guía del taller o del cliente solo con la auditoría aprobada y sin pasar de las útiles; factura de Ventas (con su detracción) vinculada a la orden por prendas | Hecho (D-122); Ventas con alcance registro en la edición (D-123) |
| 4.8 | Costeo real y cierre de la orden; tablero del taller | Hecho (D-124, D-125); cuentas por cobrar con Tesorería (P-57) |

Cada bloque sale con sus tablas migradas, API, pruebas, pantalla y presencia en el catálogo de la edición, según las reglas del proyecto.

## 12. Decisiones de Pablo

| # | Pregunta | Estado |
|---|---|---|
| C-1 | Taller tipo | **Validado (28/11):** ambos, empezando por el servicio por encargo |
| C-2 | Pago a operarios | **Validado (28/11):** destajo por operación; jornal para supervisores, cortadores y ayudantes |
| C-3 | Registro del avance | **Validado (28/11):** parte diario en papel, digitado al final del día. Desde C-10, alternativa al cupón |
| C-4 | ¿El taller corta o recibe la tela cortada? | **Validado (28/11):** no corta; recibe las piezas en paquetes con avíos (hilo, botones, twill tapes) |
| C-5 | ¿Contabilidad completa o solo costos, producción y facturación? | **Validado (28/11):** contabilidad opcional |
| C-6 | Taller piloto del Cono Norte | **Validado (28/11):** Pablo lo coordina; el levantamiento sigue la §13 |
| C-7 | Detracción del servicio de confección por encargo | **Validado (28/11):** tasa 10 % del total; el código se elige en la factura del servicio |
| C-8 | Recorrido de la orden | **Validado (28/11):** de la guía del cliente con cortes y avíos a la auditoría del cliente conforme, guía de salida, factura y devolución de saldos de avíos (§4) |
| C-10 | Registro de la producción | **Validado (28/11):** cupones desprendibles por escaneo o tecleo como método principal; parte diario en papel como alternativa |
| C-11 | Reparto del destajo del módulo | **Validado (28/11):** por horas trabajadas |
| C-12 | Sistema de costura | **Validado (28/11):** línea, prenda completa o modular, elegido por orden con valor por defecto de la línea |
| C-13 | ¿El reproceso o la segunda se descuenta del destajo del costurero? | **Validado (28/11):** los descuentos del cliente por defectos se trasladan al costurero; el reproceso y la segunda internos también se descuentan, a la tarifa del tramo |
| C-9 | Documentos de entrada | **Indicado (28/11):** OC del cliente y hoja de especificaciones. Contenido de la hoja por confirmar con una muestra real (P-66) |

## 13. Guía de levantamiento en el taller piloto

| Tema | Qué recoger | Para qué bloque |
|---|---|---|
| Datos del taller | Operarios por tipo (costura, corte, acabado, supervisión), máquinas por tipo, turnos y horas por día, días por semana | 4.1, 4.7 |
| Clientes | Principales clientes, modalidad (por encargo o propia), cómo llega el pedido (correo, ficha, orden de compra) | 4.2 |
| Un modelo real completo | Ficha técnica, tallas y colores, operaciones en orden, máquina de cada operación, minutos estándar si los tienen, tarifa de destajo por operación | 4.1 |
| Precio y cotización | Cómo fijan el precio por prenda hoy; si conocen su costo minuto | 4.2, 4.7 |
| Material del cliente | Cómo reciben tela y avíos (guía, kg, metros, conteo), qué consumo les reconocen, qué merma se acepta, cómo devuelven sobrantes | 4.3 |
| Paquetes | Cómo llegan los paquetes (talla, color, cantidad, etiqueta), qué avíos vienen con cada orden, cómo reclaman faltantes | 4.3, 4.4 |
| Parte diario | Una foto o copia del parte que usan hoy, quién lo llena y quién lo revisa | 4.5 |
| Pago | Planilla de destajo de una semana (sin datos personales si lo prefieren), adelantos, descuentos por fallas | 4.6 |
| Calidad | Cómo marcan segundas y reprocesos; quién responde | 4.5 |
| Gastos de la planta | Alquiler, luz, mantenimiento, depreciación o renta de máquinas, otros gastos fijos del mes | 4.7 |
| Despacho y cobro | Guías, entregas parciales, facturación (por entrega o al cierre), plazo de cobro, detracción | 4.8 |
| Sistemas que usan | Cuaderno, Excel, algún programa; qué reportes piden sus clientes | todos |
