# Contrato de alcance · NEXIA Agroexportación (fruta fresca) · v0.1

Pablo, 03/12/2026 (P-91): «no solo para agrícolas sino para agroexportadores»; fruta fresca; al productor se le paga en cuenta o en efectivo; el costeo es por lote cuando la empresa es agricultor y también por proceso, porque hay que saber cuánto cuesta cada uno. Amplía el alcance de D-011. Propuesta de Claude sujeta a aprobación de Pablo. Se trabaja por bloques; cada uno cierra con migración, endpoints, pruebas, pantalla y su línea en DECISIONES.md.

## Principios

| N.° | Principio |
|---|---|
| AG-1 | Un módulo, `agro`, desmontable (D-013): se apoya en el núcleo (terceros, ítems, lote, kárdex, objeto y movimiento de costo) y habla con Compras, Almacén, Tesorería, Planillas, Contabilidad y Comercial por documentos y eventos. No lee tablas de otros módulos. |
| AG-2 | Dos orígenes de la fruta: **propia** (la empresa es agricultor: fundo, lote de campo, campaña) y **comprada** (acopio a productores). Las dos entran a planta por el mismo ticket de recepción y desde ahí siguen el mismo proceso. |
| AG-3 | Trazabilidad de punta a punta con códigos de lote: lote de campo o productor → lote de recepción → orden de proceso → caja → pallet → contenedor y embarque. Desde cualquier pallet se llega al fundo y la fecha de cosecha, y al revés. |
| AG-4 | Dos costos que se ven por separado y se suman: **costo de campo** por lote y campaña (cuánto cuesta producir el kilo en el fundo) y **costo de proceso** por orden de proceso (cuánto cuesta convertir el kilo recibido en cajas exportables). Costo de la caja = fruta (de campo o de compra) + proceso. |
| AG-5 | El peso manda: todo se mide en kilos (bruto, tara, neto) y en cajas por calibre y categoría; el rendimiento (kilos exportables ÷ kilos recibidos) y el descarte quedan por lote. |
| AG-6 | Al productor se le liquida por lo recibido según lo que se pacte (kilo neto o kilo exportable por calibre y categoría, con descuentos por calidad) y se le paga en cuenta o en efectivo por Tesorería, contra la cartera por pagar. |

## Bloques

| Bloque | Qué hace |
|---|---|
| A.1 Maestros y recepción | Fundos, lotes de campo (hectáreas, cultivo, variedad), campañas; productores (tercero con su fundo); variedades, calibres y categorías por cultivo; presentaciones de caja (kilos por caja, material). **Ticket de recepción en balanza**: productor o lote propio, guía de remisión, placa, jabas, peso bruto, tara, neto; genera el lote de recepción y su ingreso al kárdex. |
| A.2 Calidad de recepción | Muestreo por lote de recepción: defectos por tipo y %, distribución por calibre, parámetros del cultivo (materia seca, °Brix, firmeza, temperatura de pulpa), decisión aceptado, aceptado con descuento o rechazado. |
| A.3 Liquidación al productor | Kilos que se pagan según el acuerdo (neto o exportable por calibre y categoría), precio, descuentos por calidad y por jabas; comprobante del productor (factura o liquidación de compra); a la cartera por pagar; pago en cuenta o efectivo desde Tesorería. |
| A.4 Proceso (packing) | Orden de proceso por uno o varios lotes de recepción: etapas configurables (volcado, selección, calibrado, empaque, paletizado, frío). Salida en cajas por calibre y categoría, descarte (mercado nacional o desecho) y merma. **Costo de proceso**: mano de obra del packing (Planillas, régimen agrario), materiales de empaque desde Almacén (cajas, etiquetas, bolsas), frío y energía, CIF; costo por kilo procesado y por caja. |
| A.5 Campo (agricultor) | Costo por lote de campo y campaña: labores (mano de obra agraria por lote), insumos aplicados (fertilizantes, agroquímicos) desde Almacén, servicios, riego, depreciación; cosecha en kilos por lote; costo por hectárea y por kilo cosechado; la cosecha pasa a planta al costo de campo. |
| A.6 Pallets y despacho | Armado de pallets (cajas, calibre, lote, código), cámara de frío; contenedor con su packing list por pallet, termógrafo, certificado fitosanitario de SENASA, certificado de origen; pasa a Comercial y exportación para la factura de exportación, la DAM y el drawback. |
| A.7 Tablero | Kilos recibidos, rendimiento y descarte por productor, lote y variedad; costo de campo y de proceso por kilo y por caja; margen por embarque. |

## Respuestas de Pablo (03/12)

Aprueba empezar por A.1 y A.2. Productos: páprika, ajo, pasas y fruta (el contrato vale para todos los productos agrícolas, no solo la fruta fresca). El sector acopia y también alquila terrenos para sembrar y cosechar. Muestras: llegado el momento. Cuentas: siempre de 6 dígitos. Cosecha propia: NIC 41. Compra al productor: con factura y también con liquidación de compra con detracción. Precio al productor: por kilo neto recibido, por calibre y categoría.

## Lo que necesita la dirección (se anota en PENDIENTES.md)

| N.° | Punto |
|---|---|
| 1 | Muestras con datos tachados (Pablo: «ok»): ticket de balanza, informe de calidad de recepción, parte de proceso o empaque, packing list por pallet, certificado fitosanitario. |
| 2 | Cultivo de referencia (palta, uva, arándano, mango u otro): define calibres, categorías y parámetros de calidad de la configuración inicial. |
| 3 | Cuentas de 6 dígitos: costo de la campaña en curso (activo biológico o producto en proceso agrícola), cosecha que pasa a planta, fruta comprada, envases y embalajes, producto terminado (cajas) y descarte vendible. |
| 4 | Medición de la fruta propia al cosechar: al costo de campo acumulado o a valor razonable menos costos de venta (NIC 41), y dónde va la diferencia. |
| 5 | Tratamiento tributario de la compra al productor: comprobante (factura o liquidación de compra), IGV de la operación y retenciones o detracciones aplicables. Lo confirma Pablo. |
| 6 | Acuerdo de precio con el productor: por kilo neto recibido o por kilo exportable, por calibre y categoría; descuentos por calidad y por jabas. |
