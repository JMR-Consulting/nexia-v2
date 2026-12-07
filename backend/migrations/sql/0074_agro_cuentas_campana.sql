-- ============================================================================================================
-- v0.82 · Migración 0074 · NEXIA Agroexportación: cuentas de Pablo para el campo y la edición NEXIA Agro (D-190)
-- Pablo, 07/12 (P-91 b y c, P-94): la campaña en curso acumula su costo en la 231101 (cultivo anual o estacional) o en la 352101 (plantación
-- permanente en desarrollo) contra la 713101 al cierre de cada mes; al cosechar sale de la 23 o la 35 y la cosecha propia entra a la 241101
-- a su valor razonable menos costos de venta, con la diferencia en la 762201 (NIC 41). Lo comprado al productor va a la 241102 con su
-- rubro (602102 / 612102). NEXIA Agro es una edición propia del catálogo.
-- ============================================================================================================
ALTER TABLE edicion DROP CONSTRAINT edicion_codigo_check;
ALTER TABLE edicion ADD CONSTRAINT edicion_codigo_check CHECK (codigo IN ('confeccion','textil','manufactura','comercial','contable','export','agro','enterprise'));
INSERT INTO edicion VALUES ('agro', 'NEXIA Agro');
INSERT INTO edicion_modulo SELECT 'agro', m.codigo, m.codigo = 'agro' FROM modulo m WHERE m.capa = 'modulo'
  AND m.codigo IN (SELECT DISTINCT modulo FROM edicion_modulo WHERE edicion = 'contable');

ALTER TABLE agr_lote_campo ADD COLUMN cultivo text NOT NULL DEFAULT 'anual' CHECK (cultivo IN ('anual','permanente'));
ALTER TABLE agr_cosecha ADD COLUMN costo numeric(14,2) NOT NULL DEFAULT 0 CHECK (costo >= 0);   -- costo de la campaña que sale con la cosecha

CREATE TABLE agr_campana_proceso (                                          -- lo contabilizado en la 23 o la 35 por campaña
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  campana_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  fecha date NOT NULL,
  cuenta text NOT NULL CHECK (cuenta IN ('231101','352101')),
  importe numeric(14,2) NOT NULL CHECK (importe <> 0),                        -- sube (+) o baja (−)
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, campana_id) REFERENCES agr_campana(empresa_id, id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['agr_campana_proceso'] LOOP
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
