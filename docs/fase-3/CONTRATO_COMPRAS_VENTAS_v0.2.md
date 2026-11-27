# NEX.IA v2 · Fase 3 · Contrato de Compras y Ventas · v0.2

Alcance aprobado por Pablo el 27/11/2026 (D-096, D-100):
- Ventas **emite** a SUNAT desde NEX.IA.
- Comprobantes: factura, boleta, notas de crédito y débito, recibo por honorarios e importaciones (DAM).
- Detracciones, retenciones y percepciones del IGV desde la primera versión.
- Las compras de bienes ingresan al kárdex valorizado.

Las tasas (§3) y las plantillas (§4) fueron validadas por Pablo el 27/11 (P-55). v0.2 agrega dos decisiones del 27/11: el alcance «registro contable» incluido en Contabilidad (§8, D-103) y la conexión con SIRE para asientos automáticos por revisar y conciliación (§9, D-104).

## 1. Principios (no cambian la arquitectura)

| Regla | Aplicación |
|---|---|
| D-013 desmontable | `compras` y `ventas` son módulos con tablas propias y rol `nexia_mod_<m>`. No leen tablas de otros módulos: publican eventos; contabilidad, inventario y tesorería los consumen si están activos. |
| Contabilidad nace de la operación | Cada tipo de comprobante publica un evento con sus importes en `evento.datos` (D-089). El asiento lo genera el motor con la plantilla vigente: ningún asiento queda programado en el código. |
| Kárdex | La compra de bienes con almacén publica `inventario.ingreso`; inventario valoriza y el motor toma el hecho `kardex`. |
| Aviso SUNAT (P-50) | Todo comprobante con un tercero de RUC no activo o no habido devuelve el aviso en la respuesta y lo muestra en pantalla. |
| Identificadores | UUID internos; en pantalla, serie-número y RUC. |

## 2. Documentos y eventos

| Tipo | Código SUNAT | Módulo | Evento al confirmar | Datos publicados |
|---|---|---|---|---|
| Factura de compra | 01 | compras | `compras.registrada` | base_gravada, base_no_gravada, igv, isc, otros, total, moneda, tc, detraccion, percepcion |
| Boleta de compra | 03 | compras | `compras.registrada` | total (sin crédito fiscal) |
| Nota de crédito recibida | 07 | compras | `compras.nota_credito` | igual que la factura, referida al comprobante original |
| Nota de débito recibida | 08 | compras | `compras.nota_debito` | concepto: interés, penalidad u otro (D-093) |
| Recibo por honorarios | 02 | compras | `compras.honorarios` | honorario, retencion_4ta |
| Importación (DAM) | 50 | compras | `compras.importacion` | valor_aduana, advalorem, igv, ipm, percepcion, gastos_vinculados |
| Factura de venta | 01 | ventas | `ventas.emitida` | base_gravada, exonerada, inafecta, exportacion, igv, total, detraccion, retencion |
| Boleta de venta | 03 | ventas | `ventas.emitida` | igual que la factura |
| Nota de crédito emitida | 07 | ventas | `ventas.nota_credito` | motivo SUNAT (catálogo 09) y comprobante referido |
| Nota de débito emitida | 08 | ventas | `ventas.nota_debito` | motivo SUNAT (catálogo 10) |
| Pago o cobro con detracción, retención o percepción | — | tesorería (fase 3) | `tesoreria.pago` / `tesoreria.cobro` | documento cancelado (D-091), importe, detraccion, retencion, percepcion |

Los estados son borrador → confirmado → anulado. En ventas el estado se completa con la respuesta de SUNAT o del OSE: aceptado, observado o rechazado. El correlativo lo asigna la plataforma por serie.

## 3. Tasas como configuración con vigencia (`tasa_tributaria`)

| Concepto | Valor inicial | Condición | Fuente |
|---|---|---|---|
| IGV + IPM | 18 % | Régimen general | Ley del IGV |
| Detracción, servicios del Anexo 3 (intermediación laboral, mantenimiento, otros servicios empresariales, demás servicios) | 12 % | Operación mayor a S/ 700 | R.S. 183-2004/SUNAT y modificatorias |
| Detracción: arrendamiento de bienes, movimiento de carga, comisión mercantil, fabricación por encargo | 10 % | Ídem | Ídem |
| Retención del IGV | 3 % | El comprador es agente de retención y la operación es mayor a S/ 700 | R.S. 037-2002/SUNAT; tasa del 3 % según R.S. 033-2014/SUNAT |
| Percepción, venta interna | 2 % general; 0.5 % si el cliente es agente de percepción | Bienes del apéndice 1 de la Ley 29173 | Ley 29173 |
| Retención de renta de cuarta categoría | 8 % | Recibo mayor a S/ 1,500, sin constancia de suspensión | Art. 74 de la LIR; portal SUNAT |

Cada tasa lleva código, vigencia y base legal. Pablo valida los valores iniciales (P-55). SUNAT anunció cambios en detracciones y retenciones en setiembre de 2026; hay que revisarlos antes de instalar.

## 4. Plantillas de asiento propuestas (cuentas a 6 dígitos, PCGE 2019; por validar)

### 4.1 Compras

| Evento | Cargo | Abono |
|---|---|---|
| Factura de bienes con almacén | cuenta de compra del rubro (601111, 602101, 603101…) por la base; 401111 IGV | 421201 facturas por pagar, por el total |
| — destino del mismo evento (hecho kárdex) | existencia del rubro (201111, 241101, 251101…) | variación del rubro (611111, 612101, 613101…) |
| Factura de servicio | gasto del ítem o rubro (63xxxx) con centro de costo; 401111 IGV | 421201 |
| — destino (D-090) | cuenta de destino del centro de costo (9xxxxx) | 791101 cargas imputables a cuentas de costos |
| Boleta | gasto o compra por el total (sin crédito fiscal) | 421201 |
| Recibo por honorarios | 632101 asesoría y consultoría, por el honorario | 401721 renta de cuarta categoría (retención); 424101 honorarios por pagar, por el neto |
| Importación (DAM) | 609101 costos vinculados (ad valorem, gastos); 401111 IGV de importación; 401131 percepción | 421201 o 469xxx según el pagador; la compra del exterior (601111/602101) contra 421201 del proveedor extranjero en ME |
| Nota de crédito recibida | 421201 | las mismas cuentas de la compra, en sentido inverso (no es extorno: es un documento nuevo) |
| Nota de débito por intereses / por penalidad (D-093) | 673101 intereses / 659101 penalidad | 421201 |

### 4.2 Ventas

| Evento | Cargo | Abono |
|---|---|---|
| Factura o boleta gravada | 121201 facturas por cobrar, por el total | 401111 IGV; ingreso por la base: 701111 mercaderías, 702111 productos terminados o 704101 prestación de servicios |
| Exportación | 121201 en ME | 702111 / 704101 (sin IGV) |
| Costo de ventas (hecho kárdex, plantilla COSTO_VENTA existente) | 691xxx / 692111 | 201111 / 211101 |
| Nota de crédito por devolución | 709101 devoluciones sobre ventas; 401111 | 121201 |
| Nota de crédito por descuento o rebaja | 741101 descuentos concedidos; 401111 | 121201 |
| Nota de débito (interés, penalidad) | 121201 | 772101 intereses / 759101 otros ingresos |

### 4.3 Retenciones, percepciones y detracciones (al cobrar o pagar; tesorería)

| Caso | Cargo | Abono |
|---|---|---|
| Compra con detracción: depósito en la cuenta del proveedor en el Banco de la Nación | 421201 | 104101 (o 101101) |
| Venta con detracción: el cliente deposita en nuestra cuenta de detracciones | 107101 cuenta de detracciones (fondos sujetos a restricción) | 121201 |
| Somos agentes de retención y pagamos | 421201 por el total | 401141 IGV retenido por pagar (3 %); 104101 por el 97 % |
| El cliente nos retiene | 401141 crédito por retenciones; 104101 | 121201 |
| Percepción que nos cobran en una compra | 401131 percepciones por aplicar | 421201 (forma parte del total por pagar) |

Las subcuentas que no están en el plan de referencia (401131, 401141, 401721, 424101, 107101, 704101, 709101, 741101, 632101, 609101, 673101, 772101) se agregan al plan de referencia al validarlas.

## 5. Facturación electrónica (Ventas)

| Parte | Diseño |
|---|---|
| Generación | Comprobante UBL 2.1 armado desde el documento confirmado: catálogos SUNAT 01 (tipo), 05 (tributos), 06 (documento de identidad), 07 (afectación del IGV), 09/10 (motivos de nota), 51 (tipo de operación), 54 (bienes y servicios sujetos a detracción). |
| Envío | Adaptador por proveedor (OSE o PSE). Interfaz única: `emitir(comprobante) → {estado, cdr, hash, enlace}`. Las credenciales se guardan en el panel del servidor, nunca en el repositorio. |
| Bloqueante | **P-51: falta elegir el proveedor y obtener sus credenciales de prueba.** Sin ellas se construye todo lo demás: el comprobante, el asiento, el PDF de representación impresa y la cola de envío. |
| Resumen diario de boletas y comunicación de baja | En el mismo adaptador. |

## 6. Orden de construcción

| Bloque | Contenido | Depende de |
|---|---|---|
| 3.1 | Migración 0005: `tasa_tributaria`, tipos de comprobante y catálogos SUNAT mínimos, rol y tablas de `compras` (comprobante, línea, referencia) | — |
| 3.2 | Compras: factura, boleta, NC, ND y RH; eventos; plantillas validadas; aviso SUNAT; pantallas | Validación de §4.1 |
| 3.3 | Compras de bienes al kárdex (`inventario.ingreso`), almacenes y ubicaciones | 3.2 |
| 3.4 | Importación (DAM) con percepción | 3.2 |
| 3.5 | Ventas: factura, boleta, NC y ND; plantillas; representación impresa en PDF | Validación de §4.2 |
| 3.6 | Emisión electrónica (adaptador del OSE/PSE) | P-51 |
| 3.7 | Tesorería mínima: pagos y cobros con detracción, retención y percepción; cancelación por documento (D-091) | 3.2, 3.5 |
| 3.8 | Alcance registro / completo en modulo_empresa (D-103) | — |
| 3.9 | SIRE: credenciales cifradas, descarga de propuestas, carga, conciliación y bandeja de asientos por revisar (D-104) | Prueba real: P-56 y servidor con salida a SUNAT (Railway) |
| 3.10 | Aceptar o reemplazar la propuesta SIRE y libros PLE | P-54 |

## 8. Alcance «registro contable» dentro de Contabilidad (D-103)

| Regla | Aplicación |
|---|---|
| Contabilidad trae Compras y Ventas | Toda empresa con Contabilidad tiene `compras` y `ventas` con alcance **registro**: registra comprobantes recibidos y emitidos (con su asiento), sin orden de compra, almacén ni flujo comercial. |
| Si contrata el módulo completo | El alcance pasa a **completo** en esa empresa: se desactiva la opción de registro contable manual de ese lado (no hay doble entrada) y los comprobantes nacen de la operación (orden de compra, ingreso al almacén, pedido, despacho). |
| Desmontable (D-013, misma política) | Cada alcance funciona y pasa sus pruebas con los demás módulos apagados. Al dejar el módulo completo, vuelve el alcance registro; lo ya registrado se conserva. |
| Dónde se guarda | `modulo_empresa.alcance` (registro, completo), validado por la base: la escritura de cada flujo exige su alcance. |

## 9. Conexión con SUNAT SIRE: asientos automáticos por revisar y conciliación (D-104)

| Paso | Diseño |
|---|---|
| Credenciales | Por empresa: RUC, usuario SOL secundario con perfil SIRE, clave SOL, client_id y client_secret de «Credenciales de API SUNAT». Se guardan cifradas en la base con una llave del servidor (variable del panel, nunca en el repositorio); solo el proceso de SIRE las descifra; la pantalla nunca las muestra. |
| Token | OAuth de SUNAT: api-seguridad.sunat.gob.pe/v1/clientessol/{client_id}/oauth2/token/ con alcance api-sire.sunat.gob.pe. |
| Descarga | Propuesta del RCE (compras) y del RVIE (ventas) por periodo; se pide por ticket, se consulta su estado y se descarga el archivo (manuales SIRE Compras v26 y Ventas v25). Diario y bajo demanda. |
| Carga | Cada comprobante de la propuesta queda en `sire_comprobante` (empresa, libro, periodo, RUC del emisor o receptor, tipo, serie, número, fecha, importes, moneda, TC, estado en SUNAT) sin duplicarse. |
| Conciliación automática | Llave: RUC + tipo + serie + número. Conciliado si importes y fecha coinciden con un comprobante registrado; diferencia si alguno difiere; faltante en NEX.IA o faltante en SIRE. |
| Asiento automático por revisar | Por cada faltante en NEX.IA se crea el comprobante en **borrador** con las cuentas sugeridas (rubro y centro de costo del último comprobante del mismo proveedor o cliente; si no hay, queda sin sugerencia) y la vista previa de su asiento. El contador revisa, corrige y confirma: recién entonces se genera el asiento. Nada se contabiliza solo. |
| Aviso SUNAT | El proveedor o cliente de baja o no habido lleva el aviso (P-50) en la bandeja de revisión. |
| Envío a SUNAT | Aceptar o reemplazar la propuesta desde NEX.IA queda para una versión posterior (P-54). |

## 7. Pendientes que abre este contrato

| Código | Pendiente | Quién | Detiene |
|---|---|---|---|
| P-51 | Proveedor de facturación electrónica (OSE/PSE) y credenciales de prueba | Pablo | Bloque 3.6 |
| P-56 | Credenciales SIRE de JMR para la prueba (usuario SOL secundario con perfil SIRE, client_id y client_secret); se registran en la pantalla de NEX.IA en Railway, no en el chat | Pablo | Prueba real de la conexión SIRE (bloque 3.9) |
