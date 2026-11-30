-- ============================================================================================================
-- v0.48 · Migración 0040 · Catálogo de módulos (Pablo, 30/11; D-144)
-- Comercial y Exportación son un solo módulo, «Comercial y exportación»: del pedido u orden de compra del cliente aceptado, con su
-- negociación, hasta el packing list, la exportación y el drawback. El control tributario es parte de Contabilidad. Las ediciones
-- Comercial y Export se unen en «NEXIA Comercial y Export», que incluye Comercial y exportación y Ventas.
-- Los contratos vigentes de Exportación pasan a Comercial y exportación; los de Control, a Contabilidad, si la empresa no la tiene.
-- ============================================================================================================
UPDATE modulo SET nombre = 'Comercial y exportación' WHERE codigo = 'comercial';
UPDATE edicion SET nombre = 'NEXIA Comercial y Export' WHERE codigo = 'comercial';

-- contratos de las empresas
UPDATE modulo_empresa x SET modulo = 'comercial'
 WHERE x.modulo = 'exportacion'
   AND NOT EXISTS (SELECT 1 FROM modulo_empresa y WHERE y.empresa_id = x.empresa_id AND y.modulo = 'comercial' AND y.vigencia && x.vigencia);
DELETE FROM modulo_empresa WHERE modulo = 'exportacion';
UPDATE modulo_empresa x SET modulo = 'contabilidad'
 WHERE x.modulo = 'control'
   AND NOT EXISTS (SELECT 1 FROM modulo_empresa y WHERE y.empresa_id = x.empresa_id AND y.modulo = 'contabilidad' AND y.vigencia && x.vigencia);
DELETE FROM modulo_empresa WHERE modulo = 'control';
UPDATE modulo_empresa SET edicion = 'comercial' WHERE edicion = 'export';

-- ediciones
DELETE FROM edicion_modulo WHERE edicion = 'export' OR modulo IN ('exportacion', 'control');
UPDATE edicion_modulo SET incluido = true WHERE edicion = 'comercial' AND modulo IN ('comercial', 'ventas');
DELETE FROM edicion WHERE codigo = 'export';

-- dependencias: Comercial y exportación exige Ventas (el comprobante de exportación); se integra con la producción por contrato opcional
DELETE FROM modulo_dependencia WHERE modulo IN ('exportacion', 'control') OR requiere IN ('exportacion', 'control');
INSERT INTO modulo_dependencia VALUES ('comercial', 'ventas', true), ('comercial', 'confeccion', false), ('comercial', 'textil', false)
  ON CONFLICT DO NOTHING;

DELETE FROM modulo WHERE codigo IN ('exportacion', 'control');
