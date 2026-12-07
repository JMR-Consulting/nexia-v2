-- ============================================================================================================
-- v0.83 · Migración 0075 · Decisiones de Pablo del 07/12 sobre los pendientes (D-191)
-- P-36: cada edición sectorial incluye su módulo, Contabilidad y Tesorería; Enterprise incluye todo. NEXIA Confección sigue sola (es la del
-- taller, D-123): Contabilidad y Tesorería se le ofrecen como adicionales.
-- P-93: la tela teñida de segunda entra al almacén aparte, a su valor de realización; el resto del costo de la partida va a la de primera.
-- ============================================================================================================
UPDATE edicion_modulo SET incluido = true
 WHERE edicion IN ('textil','manufactura','comercial','export','agro') AND modulo IN ('contabilidad','tesoreria');

ALTER TABLE tex_liquidacion
  ADD COLUMN segunda numeric(12,3) NOT NULL DEFAULT 0 CHECK (segunda >= 0),              -- kilos de tela de segunda del teñido
  ADD COLUMN segunda_item_id uuid,
  ADD COLUMN valor_kilo_segunda numeric(12,4) CHECK (valor_kilo_segunda > 0),             -- valor de realización por kilo
  ADD COLUMN costo_segunda numeric(14,2) NOT NULL DEFAULT 0 CHECK (costo_segunda >= 0),
  ADD CONSTRAINT tex_liquidacion_segunda_item FOREIGN KEY (empresa_id, segunda_item_id) REFERENCES item(empresa_id, id),
  ADD CONSTRAINT tex_liquidacion_segunda CHECK ((segunda_item_id IS NULL) = (valor_kilo_segunda IS NULL) AND (segunda_item_id IS NULL OR segunda > 0));
