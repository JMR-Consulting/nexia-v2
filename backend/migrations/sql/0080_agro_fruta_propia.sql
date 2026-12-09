-- ============================================================================================================
-- v0.88 · Migración 0080 · Agroexportación: costo de la fruta propia separado del de la comprada (D-200)
-- Pablo (08/12: «Separamos»): la fruta de cosecha propia, a valor razonable menos costos de venta (NIC 41), no se promedia con la comprada
-- en el kárdex. Cada producto agrícola declara el ítem de su fruta propia; la cosecha entra al kárdex con ese ítem y el vale al proceso
-- la descarga de ese mismo ítem. Las cosechas guardan el ítem con que entraron (las anteriores, el del producto).
-- ============================================================================================================
CREATE TABLE agr_producto_propio (
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,                                                    -- producto que se recibe y procesa
  item_propio_id uuid NOT NULL,                                             -- ítem del kárdex de su fruta de cosecha propia
  PRIMARY KEY (empresa_id, item_id),
  UNIQUE (empresa_id, item_propio_id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  FOREIGN KEY (empresa_id, item_propio_id) REFERENCES item(empresa_id, id),
  CHECK (item_id <> item_propio_id)
);
ALTER TABLE agr_cosecha ADD COLUMN item_id uuid;
UPDATE agr_cosecha c SET item_id = r.item_id FROM agr_recepcion r WHERE r.empresa_id = c.empresa_id AND r.documento_id = c.recepcion_id;
ALTER TABLE agr_cosecha ALTER COLUMN item_id SET NOT NULL;
ALTER TABLE agr_cosecha ADD CONSTRAINT agr_cosecha_item_fkey FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id);
COMMENT ON COLUMN agr_cosecha.item_id IS 'ítem del kárdex con que entró la cosecha (D-200)';

ALTER TABLE agr_producto_propio ENABLE ROW LEVEL SECURITY;
ALTER TABLE agr_producto_propio FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON agr_producto_propio USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON agr_producto_propio FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('agro');
CREATE TRIGGER auditar_agr_producto_propio AFTER INSERT OR UPDATE OR DELETE ON agr_producto_propio FOR EACH ROW EXECUTE FUNCTION tg_auditar();
GRANT SELECT, INSERT, UPDATE ON agr_producto_propio TO nexia_app;
GRANT SELECT ON agr_producto_propio TO nexia_motor;
COMMENT ON TABLE agr_producto_propio IS 'capa=modulo;modulo=agro';
