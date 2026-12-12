-- ============================================================================================================
-- v0.95 · Migración 0087 · Transporte T.2: tarifario por ruta y mantenimiento preventivo por kilómetro (D-211)
-- Tarifa por ruta (origen y destino), general o del cliente, por viaje o por tonelada, con vigencia: el viaje que no trae su flete lo toma de
-- la tarifa vigente a su salida (primero la del cliente). Plan de mantenimiento de cada unidad (cambio de aceite, filtros, llantas, frenos,
-- revisión técnica) cada tantos kilómetros o días, con la última vez que se hizo; el tablero dice qué está vencido o por vencer contra el
-- odómetro que dejan los viajes.
-- ============================================================================================================
CREATE TABLE trp_tarifa (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  origen text NOT NULL CHECK (length(origen) BETWEEN 2 AND 80),
  destino text NOT NULL CHECK (length(destino) BETWEEN 2 AND 80),
  cliente_id uuid,                                                          -- vacío: tarifa general de la ruta
  modalidad text NOT NULL CHECK (modalidad IN ('viaje','tonelada')),
  precio numeric(14,2) NOT NULL CHECK (precio > 0),                         -- soles sin IGV
  desde date NOT NULL,
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)
);
CREATE UNIQUE INDEX trp_tarifa_vigencia ON trp_tarifa (empresa_id, lower(origen), lower(destino), coalesce(cliente_id, '00000000-0000-0000-0000-000000000000'), desde);

CREATE TABLE trp_mantenimiento (                                         -- plan preventivo de una unidad
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  unidad_id uuid NOT NULL,
  tarea text NOT NULL CHECK (length(tarea) BETWEEN 3 AND 80),
  cada_km numeric(10,1) CHECK (cada_km > 0),
  cada_dias int CHECK (cada_dias > 0),
  ultimo_km numeric(12,1) NOT NULL CHECK (ultimo_km >= 0),
  ultima_fecha date NOT NULL,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, unidad_id, tarea),
  FOREIGN KEY (empresa_id, unidad_id) REFERENCES trp_unidad(empresa_id, id),
  CHECK (cada_km IS NOT NULL OR cada_dias IS NOT NULL)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['trp_tarifa','trp_mantenimiento'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''transporte'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS ''capa=modulo;modulo=transporte''', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT ON trp_tarifa TO nexia_app;
GRANT SELECT, INSERT, UPDATE ON trp_mantenimiento TO nexia_app;
