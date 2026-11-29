-- ============================================================================================================
-- v0.37 · Migración 0029 · Planillas: avisos de contratos por correo (Pablo, 29/11; D-132)
-- Un correo diario desde la cuenta central de NEX.IA a los destinatarios del perfil laboral, solo con los avisos nuevos:
-- cada aviso (contrato, tipo y fecha) se envía una vez.
-- ============================================================================================================
ALTER TABLE pla_perfil ADD COLUMN correos_avisos text[] NOT NULL DEFAULT '{}' CHECK (cardinality(correos_avisos) <= 5);

CREATE TABLE pla_aviso_enviado (
  empresa_id uuid NOT NULL,
  contrato_id uuid NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('vencido','por_vencer','sin_registro','fin_prueba','tope_cinco_anios')),
  fecha date NOT NULL,                                                    -- fecha del aviso (vencimiento, plazo, fin de prueba)
  enviado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  destinatarios text[] NOT NULL,
  PRIMARY KEY (empresa_id, contrato_id, tipo, fecha),
  FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)
);
ALTER TABLE pla_aviso_enviado ENABLE ROW LEVEL SECURITY;
ALTER TABLE pla_aviso_enviado FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON pla_aviso_enviado USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON pla_aviso_enviado FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('planillas');
GRANT SELECT ON pla_aviso_enviado TO nexia_app, nexia_motor;
COMMENT ON TABLE pla_aviso_enviado IS 'capa=modulo;modulo=planillas';
