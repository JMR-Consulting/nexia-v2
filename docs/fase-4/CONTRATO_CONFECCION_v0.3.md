# NEX.IA v2 · Fase 4 · NEXIA Confección para talleres · Contrato funcional v0.3

Pedido de Pablo (28/11/2026): «Donde debemos incidir es en el sistema modular de confecciones, tenemos que hacerlo muy
detallado y de alto beneficio para los talleres; hay clientes en Lima y en especial en el Cono Norte».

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

## 4. Flujo de una orden de servicio

1. **Orden de servicio** (pedido del cliente): cliente, modelo, ficha técnica, colores y tallas con cantidades (matriz talla × color), precio por prenda, fecha de entrega, si incluye corte o llega cortado.
2. **Recepción de paquetes del cliente (C-4)**: el taller no corta. Recibe las piezas cortadas en paquetes (talla, color, cantidad) con sus avíos: hilo de costura, botones, twill tapes, etiquetas. Se registran contra la guía del cliente y quedan en custodia, sin valor (material ajeno, I5).
3. **Control de lo recibido**: piezas faltantes o falladas por paquete y avíos incompletos, para reclamar al cliente antes de coser.
4. **Ticket del paquete**: cada paquete recibido tiene su número y su ticket impreso con las operaciones del modelo, que se usa para anotar el parte diario.
5. **Costura por operaciones**: ruta del modelo (cerrar hombros, pegar cuello, pegar mangas…), cada operación con minutos estándar y tarifa de destajo. El avance se anota en el parte diario en papel (operario, paquete, operación, cantidad) y se digita al final del día en una pantalla rápida (C-3).
6. **Acabado y calidad**: atraque, ojal y botón, limpieza, planchado, doblado, embolsado. Calidad por paquete: primeras, segundas y reprocesos, con la operación y el operario que la originó.
7. **Despacho**: guía de remisión por entrega parcial o total; prendas por talla y color.
8. **Liquidación de material**: tela y avíos recibidos, consumidos, merma permitida y real, y sobrantes devueltos. Documento para el cliente.
9. **Factura del servicio**: por entrega o al cierre, con detracción si corresponde, y su cobranza.
10. **Cierre de la orden**: costo real contra precio, margen, eficiencia y desvíos de minutos.

## 5. Mano de obra

| Esquema | Cómo se calcula | Uso |
|---|---|---|
| Destajo | Prendas por operación × tarifa de la operación | El más común en talleres |
| Jornal | Días u horas × jornal | Supervisores, cortadores, ayudantes |
| Mixto | Jornal base más destajo sobre una meta | Talleres que pagan un básico |

- La planilla semanal de destajo se calcula por operario, con detalle por orden, paquete y operación, para firma.
- Eficiencia del operario = minutos estándar producidos ÷ minutos presentes.
- El costo de la mano de obra se carga a la orden en el componente «mano de obra» del libro de costos (D-109).
- Lo laboral formal (régimen MYPE, gratificaciones, CTS, PLAME) corresponde al módulo Planillas. Confección entrega el destajo calculado.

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

Orden de servicio, nota de ingreso de material del cliente, orden de corte, ticket de paquete, parte diario de producción
(avance), control de calidad, guía de remisión, liquidación de material, factura o boleta del servicio, planilla
semanal de destajo, cotización.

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

## 11. Bloques de construcción propuestos

| Bloque | Contenido | Depende de |
|---|---|---|
| 4.1 | Maestros de confección: modelos con ficha técnica, operaciones con minutos y tarifa, ruta por modelo, tallas y colores, operarios, líneas o módulos | — |
| 4.2 | Orden de servicio con matriz talla × color, precio y entrega; cotizador con costo minuto | 4.1 |
| 4.3 | Recepción de paquetes cortados con sus avíos, contra la guía del cliente; faltantes y fallas | 4.2 |
| 4.4 | Ticket impreso del paquete; avíos en custodia, consumo, devolución de sobrantes y liquidación | 4.2, 4.3 |
| 4.5 | Parte diario digitado (operario, paquete, operación, cantidad) con validaciones; calidad | 4.4 |
| 4.6 | Destajo y planilla semanal; eficiencia | 4.5 |
| 4.7 | Costeo de la orden: costo minuto, CIF por minutos, margen; cierre | 4.5, 4.6 |
| 4.8 | Despacho con guía, facturación del servicio por entrega, cobranza; tablero del taller | 4.2, 4.5 |

Cada bloque sale con sus tablas migradas, API, pruebas, pantalla y presencia en el catálogo de la edición, según las reglas del proyecto.

## 12. Decisiones de Pablo

| # | Pregunta | Estado |
|---|---|---|
| C-1 | Taller tipo | **Validado (28/11):** ambos, empezando por el servicio por encargo |
| C-2 | Pago a operarios | **Validado (28/11):** destajo por operación; jornal para supervisores, cortadores y ayudantes |
| C-3 | Registro del avance | **Validado (28/11):** parte diario en papel, digitado al final del día |
| C-4 | ¿El taller corta o recibe la tela cortada? | **Validado (28/11):** no corta; recibe las piezas en paquetes con avíos (hilo, botones, twill tapes) |
| C-5 | ¿Contabilidad completa o solo costos, producción y facturación? | **Validado (28/11):** contabilidad opcional |
| C-6 | Taller piloto del Cono Norte | **Validado (28/11):** Pablo lo coordina; el levantamiento sigue la §13 |
| C-7 | Detracción del servicio de confección por encargo | **Validado (28/11):** tasa 10 %; el código se elige en la factura del servicio |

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
