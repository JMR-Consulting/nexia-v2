-- ============================================================================================================
-- v1.32 · Migración 0124 · Tasa especial del IGV y división IGV/IPM (D-271)
-- (1) Ley 31556, modificada por la Ley 32219: las MYPE cuya actividad principal es restaurante, hotel o alojamiento turístico aplican una tasa
--     especial del IGV. Con el IPM, que la Ley 32387 sube cada año, la tasa del comprobante es 10 % desde el 01/09/2022, 10.5 % en 2026 y
--     15 % en 2027 (12 % de IGV y 3 % de IPM); desde 2028 vuelve la general. Es una opción de la empresa (Datos de la empresa) y, en cada venta,
--     se puede emitir a la tasa general si la operación no está comprendida. En la compra se marca cuando el proveedor facturó con esa tasa.
-- (2) Ley 32387: el total sigue en 18 %, pero el IPM sube 0.5 puntos al año (2.5 % en 2026 hasta 4 % en 2029) y el IGV baja lo mismo. Se
--     registra el IPM para mostrar la composición; el comprobante y la declaración siguen con el total.
-- Cada comprobante guarda la tasa con que se calculó, para que su XML, sus notas y sus reportes no dependan de la tasa vigente el día que se lean.
-- ============================================================================================================
ALTER TABLE tasa_tributaria DROP CONSTRAINT tasa_tributaria_concepto_check;
ALTER TABLE tasa_tributaria ADD CONSTRAINT tasa_tributaria_concepto_check
  CHECK (concepto IN ('igv','ipm','detraccion','retencion_igv','percepcion','retencion_cuarta'));

INSERT INTO tasa_tributaria (concepto, codigo, descripcion, tasa, monto_minimo, vigencia, base_legal) VALUES
 ('igv','especial','IGV más IPM, tasa especial de la MYPE de restaurantes, hoteles y alojamientos turísticos',0.10,NULL,'[2022-09-01,2026-01-01)','Ley 31556, art. 3; Ley 32219'),
 ('igv','especial','IGV más IPM, tasa especial de la MYPE de restaurantes, hoteles y alojamientos turísticos',0.105,NULL,'[2026-01-01,2027-01-01)','Ley 31556, art. 3; Ley 32219; Ley 32387 (IPM 2.5 %)'),
 ('igv','especial','IGV más IPM, tasa especial de la MYPE de restaurantes, hoteles y alojamientos turísticos',0.15,NULL,'[2027-01-01,2028-01-01)','Ley 31556, art. 3; Ley 32219 (IGV 12 %); Ley 32387 (IPM 3 %)'),
 ('ipm','general','Impuesto de Promoción Municipal, incluido en la tasa del IGV',0.02,NULL,'[2011-03-01,2026-01-01)','D. Leg. 776, art. 76'),
 ('ipm','general','Impuesto de Promoción Municipal, incluido en la tasa del IGV',0.025,NULL,'[2026-01-01,2027-01-01)','D. Leg. 776, art. 76; Ley 32387'),
 ('ipm','general','Impuesto de Promoción Municipal, incluido en la tasa del IGV',0.03,NULL,'[2027-01-01,2028-01-01)','D. Leg. 776, art. 76; Ley 32387'),
 ('ipm','general','Impuesto de Promoción Municipal, incluido en la tasa del IGV',0.035,NULL,'[2028-01-01,2029-01-01)','D. Leg. 776, art. 76; Ley 32387'),
 ('ipm','general','Impuesto de Promoción Municipal, incluido en la tasa del IGV',0.04,NULL,'[2029-01-01,)','D. Leg. 776, art. 76; Ley 32387');

ALTER TABLE empresa_perfil ADD COLUMN igv_tasa_especial boolean NOT NULL DEFAULT false;   -- MYPE de restaurante, hotel o alojamiento (Ley 31556)

ALTER TABLE venta ADD COLUMN tasa_igv numeric(7,4) NOT NULL DEFAULT 0.18 CHECK (tasa_igv > 0 AND tasa_igv <= 0.18);
ALTER TABLE compra ADD COLUMN tasa_igv numeric(7,4) NOT NULL DEFAULT 0.18 CHECK (tasa_igv > 0 AND tasa_igv <= 0.18);
COMMENT ON COLUMN venta.tasa_igv IS 'tasa de IGV más IPM con que se calculó el comprobante (general o especial, D-271)';
COMMENT ON COLUMN compra.tasa_igv IS 'tasa de IGV más IPM que consignó el proveedor (general o especial, D-271)';
