-- ============================================================================================================
-- v0.31 · Migración 0023 · NEXIA Confección: cierre de la orden con su costeo final (fase 4, bloque 4.8; D-125)
-- Cierre (documento COC): con la orden facturada, la mano de obra imputada y el CIF de sus meses repartido; los avíos con
-- saldo sin devolver exigen una observación. Costos cierra el objeto de costo de la orden y devuelve su costo real por
-- componente, que queda aquí junto a las prendas, el ingreso según el precio de la orden y el costo presupuestado. Sin
-- asiento al cierre: el destino ya se hizo mes a mes (D-124).
-- ============================================================================================================
CREATE TABLE conf_orden_cierre (
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  fecha date NOT NULL,
  prendas_pedidas integer NOT NULL CHECK (prendas_pedidas > 0),
  prendas_utiles integer NOT NULL CHECK (prendas_utiles >= 0),
  prendas_despachadas integer NOT NULL CHECK (prendas_despachadas >= 0),
  prendas_facturadas integer NOT NULL CHECK (prendas_facturadas >= 0),
  precio numeric(12,4) NOT NULL CHECK (precio > 0),                 -- soles por prenda sin IGV, de la orden
  ingreso numeric(14,2) NOT NULL CHECK (ingreso >= 0),              -- prendas facturadas × precio
  costo_presupuesto numeric(14,2) NOT NULL CHECK (costo_presupuesto >= 0),   -- prendas útiles × costo por prenda de la cotización
  material numeric(14,2) NOT NULL CHECK (material >= 0),
  mano_obra numeric(14,2) NOT NULL CHECK (mano_obra >= 0),
  servicio numeric(14,2) NOT NULL CHECK (servicio >= 0),
  cif_variable numeric(14,2) NOT NULL CHECK (cif_variable >= 0),
  cif_fijo numeric(14,2) NOT NULL CHECK (cif_fijo >= 0),
  observacion text CHECK (length(observacion) BETWEEN 1 AND 300),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, orden_id),
  UNIQUE (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['conf_orden_cierre'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''confeccion'')', t);
    EXECUTE format('GRANT SELECT, INSERT ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=confeccion');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  END LOOP;
END $$;
