-- ============================================================================================================
-- v0.57 · Migración 0049 · Catálogo: Manufactura con sus submódulos (Pablo, 30/11; D-149, D-155)
-- Manufactura es la familia de producción por OP; sus submódulos (Corte, Costura, Acabado y Calidad) se contratan y se desmontan por
-- separado. El actual módulo Confección del taller es el submódulo Costura: conserva su código interno, sus tablas, sus permisos y sus
-- contratos, y la edición NEXIA Confección se mantiene (M-4). Corte, Acabado y Calidad se agregarán al catálogo cuando estén completos.
-- ============================================================================================================
ALTER TABLE modulo ADD COLUMN padre text REFERENCES modulo(codigo) CHECK (padre <> codigo);   -- familia a la que pertenece el submódulo
UPDATE modulo SET nombre = 'Costura', padre = 'manufactura' WHERE codigo = 'confeccion';
