-- ============================================================================================================
-- v0.94 · Migración 0086 · Contabilidad · control tributario T.2: requerimientos de SUNAT con plazo (D-209)
-- Cada requerimiento, carta inductiva o esquela se registra con su notificación, su vencimiento (el que fija SUNAT o el plazo en días
-- hábiles desde el día siguiente a la notificación), la materia, la prórroga si se concede y la atención con su número de escrito. La lista
-- de comprobantes que pide se cruza con el índice de comprobantes y su expediente de sustento (D-146): qué está, qué le falta y qué no está
-- registrado. Los modelos reales de requerimiento (P-84) ajustarán los campos; esto no los inventa.
-- ============================================================================================================
CREATE TABLE ctb_requerimiento (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  tipo text NOT NULL CHECK (tipo IN ('requerimiento','carta_inductiva','esquela','resolucion','otro')),
  numero text NOT NULL CHECK (numero ~ '^[0-9A-Z/-]{4,40}$'),
  notificacion date NOT NULL,
  plazo_habiles int CHECK (plazo_habiles BETWEEN 1 AND 90),
  vencimiento date NOT NULL,
  materia text NOT NULL CHECK (length(materia) BETWEEN 3 AND 200),          -- tributo, periodos y lo que pide
  responsable text CHECK (length(responsable) BETWEEN 3 AND 120),
  prorroga date,                                                            -- nuevo vencimiento concedido
  motivo_prorroga text CHECK (length(motivo_prorroga) BETWEEN 3 AND 300),
  presentado date,
  escrito text CHECK (length(escrito) BETWEEN 3 AND 60),                    -- número del escrito o expediente de la respuesta
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, numero),
  CHECK (vencimiento >= notificacion),
  CHECK ((prorroga IS NULL) = (motivo_prorroga IS NULL)),
  CHECK (prorroga IS NULL OR prorroga > vencimiento),
  CHECK ((presentado IS NULL) = (escrito IS NULL)),
  CHECK (presentado IS NULL OR presentado >= notificacion)
);

CREATE TABLE ctb_requerimiento_comprobante (                             -- la lista de comprobantes que pide SUNAT
  empresa_id uuid NOT NULL,
  requerimiento_id uuid NOT NULL,
  orden int NOT NULL CHECK (orden >= 1),
  ruc char(11) NOT NULL CHECK (ruc ~ '^[0-9]{11}$'),
  comprobante text NOT NULL CHECK (comprobante ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'),
  PRIMARY KEY (empresa_id, requerimiento_id, orden),
  UNIQUE (empresa_id, requerimiento_id, ruc, comprobante),
  FOREIGN KEY (empresa_id, requerimiento_id) REFERENCES ctb_requerimiento(empresa_id, id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['ctb_requerimiento','ctb_requerimiento_comprobante'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''contabilidad'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=contabilidad');
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON ctb_requerimiento TO nexia_app;
GRANT SELECT, INSERT ON ctb_requerimiento_comprobante TO nexia_app;
