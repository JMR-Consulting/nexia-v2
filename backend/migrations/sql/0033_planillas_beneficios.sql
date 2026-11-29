-- ============================================================================================================
-- v0.41 · Migración 0033 · Planillas P.4: pago de gratificaciones y depósito de CTS (Pablo, 29/11; D-136)
-- Gratificación de julio y diciembre (Ley 27735: una remuneración por semestre, proporcional a los meses calendario completos;
-- bonificación extraordinaria de la Ley 30334) y depósito de CTS de mayo y noviembre (D. Leg. 650: computable con 1/6 de la
-- gratificación del semestre, dozavos y treintavos). El documento ajusta la provisión mensual al importe real y deja el neto de
-- cada trabajador por pagar en Tesorería.
-- ============================================================================================================
CREATE TABLE pla_beneficio (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('gratificacion','cts')),
  periodo text NOT NULL CHECK (periodo ~ '^[0-9]{4}-(05|07|11|12)$'),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, tipo, periodo),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  CHECK ((tipo = 'gratificacion') = (right(periodo, 2) IN ('07','12')))
);
CREATE TABLE pla_beneficio_linea (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  contrato_id uuid NOT NULL,
  meses integer NOT NULL CHECK (meses BETWEEN 0 AND 6),
  dias integer NOT NULL CHECK (dias BETWEEN 0 AND 30),
  computable numeric(12,2) NOT NULL,
  importe numeric(12,2) NOT NULL,                                         -- gratificación o CTS
  bonificacion numeric(12,2) NOT NULL DEFAULT 0,                          -- Ley 30334, solo gratificación
  provisionado numeric(12,2) NOT NULL,                                    -- lo provisionado en las planillas del semestre
  PRIMARY KEY (empresa_id, documento_id, contrato_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES pla_beneficio(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)
);
ALTER TABLE pla_contrato ADD COLUMN cts_entidad text CHECK (length(cts_entidad) BETWEEN 2 AND 60),   -- entidad depositaria elegida por el trabajador
  ADD COLUMN cts_cuenta text CHECK (cts_cuenta ~ '^[0-9-]{6,30}$');
ALTER TABLE tes_documento DROP CONSTRAINT tes_documento_clase_check,
  ADD CONSTRAINT tes_documento_clase_check CHECK (clase IN ('comprobante','remuneracion','destajo','recibo_simple','gratificacion','cts'));
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['pla_beneficio','pla_beneficio_linea'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''planillas'')', t);
    EXECUTE format('GRANT SELECT, INSERT ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=planillas');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  END LOOP;
END $$;
