-- ============================================================================================================
-- v0.25 · Migración 0017 · Costos: mano de obra directa y CIF (D-119; decisiones de Pablo del 28/11)
-- Mano de obra directa: Confección imputa a cada orden sus cupones del periodo (cantidad × tarifa × (1 + % de cargas
-- sociales)) con los minutos estándar como cantidad; documento LMO, una sola vez por cupón.
-- CIF: Contabilidad lleva al pool del periodo los gastos (clase 6) contabilizados con los centros de costo marcados como CIF,
-- separados en fijo (cuenta marcada) y variable; documento CIF. Costos reparte por minutos estándar: el variable completo;
-- el fijo a la tasa de la capacidad normal (NIC 2 p. 13) y lo no absorbido sale como gasto del periodo; documento DCI.
-- ============================================================================================================

ALTER TABLE conf_parametro ADD COLUMN cargas numeric(5,2) NOT NULL DEFAULT 0 CHECK (cargas >= 0 AND cargas <= 100);   -- % sobre el destajo
ALTER TABLE conf_avance ADD COLUMN imputacion_id uuid,
  ADD CONSTRAINT conf_avance_imputacion_fk FOREIGN KEY (empresa_id, imputacion_id) REFERENCES documento(empresa_id, id);
ALTER TABLE centro_costo ADD COLUMN cif boolean NOT NULL DEFAULT false;      -- centro de costos indirectos de producción
ALTER TABLE cuenta ADD COLUMN cif_fijo boolean NOT NULL DEFAULT false;       -- en un centro CIF, la cuenta es costo fijo
ALTER TABLE centro_costo ADD CONSTRAINT centro_costo_cif_produccion CHECK (NOT cif OR destino = 'produccion');

INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo, puede_tener_padre, puede_ser_padre, recibe_transferencias, controla_inventario, transitorio)
VALUES (NULL, 'pool_cif', 'costos', false, false, true, false, true);
