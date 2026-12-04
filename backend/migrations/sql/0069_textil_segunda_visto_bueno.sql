-- ============================================================================================================
-- v0.77 · Migración 0069 · NEXIA Textil: tela teñida de segunda y visto bueno de calidad antes del despacho del taller (D-183)
-- Levantamiento del 03/12 en el ERP de referencia: la partida de tintorería lleva los kilos teñidos de primera y de segunda, y la orden de
-- compra al taller dice que tejido y teñido no despachan sin el visto bueno del inspector de aseguramiento de la calidad de la empresa.
-- La segunda se registra en la recepción del teñido; el visto bueno lo da el auditor por partida, etapa y taller, y la empresa decide si lo
-- exige para recibir (configuración). Avanza P-92 (c).
-- ============================================================================================================
CREATE TABLE tex_configuracion (
  empresa_id uuid NOT NULL PRIMARY KEY,
  visto_bueno_despacho boolean NOT NULL DEFAULT false                       -- tejido y teñido de tercero no se reciben sin visto bueno
);
CREATE TABLE tex_recepcion_segunda (                                        -- la parte de una recepción de teñido que vino de segunda
  empresa_id uuid NOT NULL,
  movimiento_id uuid NOT NULL,
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0),
  PRIMARY KEY (empresa_id, movimiento_id),
  FOREIGN KEY (empresa_id, movimiento_id) REFERENCES tex_movimiento(empresa_id, id)
);
CREATE TABLE tex_visto_bueno (                                              -- visto bueno de calidad para que el taller despache
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  partida_id uuid NOT NULL,
  etapa text NOT NULL CHECK (etapa IN ('tejido','tenido')),
  destino text NOT NULL CHECK (destino IN ('planta','tercero')),
  tercero_id uuid,
  fecha date NOT NULL,
  auditor_id uuid NOT NULL,
  observacion text CHECK (length(observacion) BETWEEN 2 AND 200),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK ((destino = 'tercero') = (tercero_id IS NOT NULL))
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['tex_configuracion','tex_recepcion_segunda','tex_visto_bueno'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''textil'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=textil');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON tex_configuracion TO nexia_app;
GRANT SELECT, INSERT ON tex_recepcion_segunda, tex_visto_bueno TO nexia_app;
