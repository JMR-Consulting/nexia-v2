-- ============================================================================================================
-- v0.62 · Migración 0054 · NEXIA Manufactura M.3: devoluciones y desperdicio del corte (D-164, P-89 respondido por Pablo el 01/12)
-- La devolución de primera reingresa la tela al almacén al costo con que salió y rebaja la OP. La de segunda no tiene valor: queda en el
-- costo de la OP. Los retazos y las puntas son desperdicio vendible: entran a la 22 al valor por kilo que se registra y rebajan la OP.
-- ============================================================================================================
ALTER TABLE mfg_corte_merma
  ADD COLUMN documento_id uuid,
  ADD COLUMN almacen text,
  ADD COLUMN item_id uuid,
  ADD COLUMN importe numeric(14,2) CHECK (importe > 0),
  ADD FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  ADD FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  ADD CHECK ((documento_id IS NULL) = (importe IS NULL) AND (documento_id IS NULL) = (almacen IS NULL) AND (documento_id IS NULL) = (item_id IS NULL)),
  ADD CHECK (tipo IN ('devolucion_primera','retazo','punta') OR documento_id IS NULL);
