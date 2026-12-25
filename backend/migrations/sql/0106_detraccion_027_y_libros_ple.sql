-- 0106 · D-247 (P-112): detracción del transporte de bienes por vía terrestre (código 027 del catálogo 54) y tipo de existencia del rubro para el PLE 13.1.
-- R.S. 073-2006/SUNAT: 4 % sobre el importe de la operación o el valor referencial (D.S. 020-2021-MTC), el que resulte mayor,
-- siempre que supere S/ 400. Tasa de la R.S. 343-2014/SUNAT (01/01/2015); en la tabla rige desde el 01/04/2018, como el resto del catálogo de detracciones.
INSERT INTO tasa_tributaria (concepto, codigo, descripcion, tasa, monto_minimo, vigencia, base_legal) VALUES
 ('detraccion','027','Servicio de transporte de bienes realizado por vía terrestre',0.04,400,'[2018-04-01,)',
  'R.S. 073-2006/SUNAT; R.S. 343-2014/SUNAT; valores referenciales D.S. 020-2021-MTC');
INSERT INTO catalogo_sunat (catalogo, codigo, descripcion) VALUES
 ('cat54','027','Servicio de transporte de carga');

-- valor referencial del servicio (carga efectiva × valor por TM de la ruta): solo en la detracción 027
ALTER TABLE venta ADD COLUMN detraccion_valor_referencial numeric(18,2) CHECK (detraccion_valor_referencial > 0);
ALTER TABLE venta ADD CONSTRAINT venta_valor_referencial_027 CHECK (detraccion_valor_referencial IS NULL OR detraccion_codigo = '027');
COMMENT ON COLUMN venta.detraccion_valor_referencial IS 'Valor referencial del transporte de carga (D.S. 020-2021-MTC); la detracción 027 se calcula sobre el mayor entre este y el importe';

-- D-247: tipo de existencia del rubro (tabla 5 del anexo 3 del PLE) para el registro de inventario permanente valorizado (13.1)
ALTER TABLE rubro ADD COLUMN tipo_existencia text CHECK (tipo_existencia ~ '^(0[1-9]|10|9[1-9])$');
COMMENT ON COLUMN rubro.tipo_existencia IS 'Tabla 5 del PLE: 01 mercaderías, 02 productos terminados, 03 materias primas, 04 envases, 05 materiales auxiliares, 06 suministros, 07 repuestos, 08 embalajes, 09 subproductos, 10 desechos y desperdicios, 91-99 otros';

-- D-247: la liquidación de compra (04) de Agro entra al índice de comprobantes; es el sustento de su ingreso en el 13.1 y en el 8.1
ALTER TABLE ctb_comprobante DROP CONSTRAINT ctb_comprobante_tipo_check;
ALTER TABLE ctb_comprobante ADD CONSTRAINT ctb_comprobante_tipo_check CHECK (tipo IN ('01','02','03','04','07','08'));
