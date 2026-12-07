-- ============================================================================================================
-- v0.81 · Migración 0073 · NEXIA Agroexportación A.5: campo, costo de la campaña y cosecha propia a valor razonable (D-189)
-- Reglas propuestas, por confirmar con Pablo (P-94; NIC 41 confirmada el 03/12): la campaña es un objeto de costo (campana_agro) al que
-- llegan insumos, mano de obra, servicios y CIF como gasto del periodo; la cosecha propia (el ticket de balanza de origen propio) se reconoce
-- al cosechar a su valor razonable menos los costos de venta por kilo y entra al kárdex contra la ganancia por medición (762201, de
-- referencia), para procesarse en A.4 como la fruta del acopio. El cierre de la campaña guarda su costo real y su resultado
-- (valor de lo cosechado menos costo).
-- ============================================================================================================
INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo, puede_tener_padre, puede_ser_padre, recibe_transferencias, controla_inventario, transitorio)
VALUES (NULL, 'campana_agro', 'agro', false, false, true, false, false);

ALTER TABLE agr_campana ADD COLUMN objeto_costo_id uuid,
  ADD CONSTRAINT agr_campana_objeto_costo FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id),
  ADD CONSTRAINT agr_campana_objeto_unico UNIQUE (empresa_id, objeto_costo_id);

CREATE TABLE agr_cosecha (                                                  -- cosecha propia valorizada (CSA)
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  campana_id uuid NOT NULL,
  recepcion_id uuid NOT NULL,                                               -- ticket de balanza de origen propio
  fecha date NOT NULL,
  almacen text NOT NULL CHECK (almacen ~ '^[A-Z0-9_-]{1,20}$'),
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0),
  valor_kilo numeric(12,4) NOT NULL CHECK (valor_kilo > 0),                 -- valor razonable menos costos de venta
  valor numeric(14,2) NOT NULL CHECK (valor > 0),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, recepcion_id),                                        -- cada ticket se valoriza una sola vez
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, campana_id) REFERENCES agr_campana(empresa_id, id),
  FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_recepcion(empresa_id, documento_id)
);
CREATE TABLE agr_campana_cierre (                                           -- costo real y resultado de la campaña (CCA)
  empresa_id uuid NOT NULL,
  campana_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  fecha date NOT NULL,
  material numeric(14,2) NOT NULL,
  mano_obra numeric(14,2) NOT NULL,
  servicio numeric(14,2) NOT NULL,
  cif_variable numeric(14,2) NOT NULL,
  cif_fijo numeric(14,2) NOT NULL,
  costo numeric(14,2) NOT NULL,
  kilos numeric(14,3) NOT NULL,
  valor numeric(14,2) NOT NULL,                                             -- valor razonable de lo cosechado
  resultado numeric(14,2) NOT NULL,                                         -- valor menos costo
  PRIMARY KEY (empresa_id, campana_id),
  UNIQUE (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, campana_id) REFERENCES agr_campana(empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  CHECK (costo = material + mano_obra + servicio + cif_variable + cif_fijo AND resultado = valor - costo)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['agr_cosecha','agr_campana_cierre'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''agro'')', t);
    EXECUTE format('GRANT SELECT, INSERT ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=agro');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  END LOOP;
END $$;
