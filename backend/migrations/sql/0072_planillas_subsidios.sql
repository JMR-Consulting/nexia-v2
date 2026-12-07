-- ============================================================================================================
-- v0.80 · Migración 0072 · NEXIA Planillas: descansos médicos y subsidios de EsSalud (D-188)
-- Reglas propuestas, por confirmar con Pablo (P-95): los primeros 20 días de incapacidad del año los paga el empleador (Tabla 21,
-- código 20); desde el día 21 y en maternidad (98 días) corre el subsidio (códigos 21 y 22), la básica se reduce en esos días y el
-- subsidio (Tabla 22: 0916 y 0915, sin aportes) se paga en la planilla y queda por cobrar a EsSalud. Subsidio diario: promedio de las
-- remuneraciones afectas de los 12 meses anteriores al inicio ÷ 360, o de los meses que haya ÷ (meses × 30).
-- ============================================================================================================
CREATE TABLE pla_descanso (                                                 -- descanso médico con su CITT
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  contrato_id uuid NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('enfermedad','maternidad')),
  citt text NOT NULL CHECK (citt ~ '^[A-Z0-9-]{3,30}$'),                     -- certificado de incapacidad temporal para el trabajo
  desde date NOT NULL,
  hasta date NOT NULL,
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK (hasta >= desde AND hasta - desde < 366),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, citt),
  FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id),
  EXCLUDE USING gist (empresa_id WITH =, contrato_id WITH =, daterange(desde, hasta, '[]') WITH &&)   -- sin descansos superpuestos
);
ALTER TABLE pla_planilla_linea ADD COLUMN dias_subsidio numeric(5,2) NOT NULL DEFAULT 0, ADD COLUMN subsidio numeric(12,2) NOT NULL DEFAULT 0;

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['pla_descanso'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''planillas'')', t);
    EXECUTE format('GRANT SELECT, INSERT, DELETE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=planillas');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  END LOOP;
END $$;
