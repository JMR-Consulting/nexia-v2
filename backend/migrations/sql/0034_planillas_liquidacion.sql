-- ============================================================================================================
-- v0.42 · Migración 0034 · Planillas P.4b: liquidación de beneficios sociales al cese (Pablo, 29/11; D-137)
-- CTS trunca (desde el inicio del semestre de depósito en curso, con 1/6 de la última gratificación), gratificación trunca (meses
-- completos del semestre en curso, con su bonificación), vacaciones truncas (desde el último aniversario) y vacaciones pendientes
-- (días que indica el usuario). Aplica lo que queda de cada provisión del trabajador, ajusta la diferencia contra el gasto y lleva
-- el total a 411101 para pagarlo desde Tesorería.
-- ============================================================================================================
CREATE TABLE pla_liquidacion (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  contrato_id uuid NOT NULL,
  cese date NOT NULL,
  computable numeric(12,2) NOT NULL,
  cts_meses integer NOT NULL CHECK (cts_meses BETWEEN 0 AND 6), cts_dias integer NOT NULL CHECK (cts_dias BETWEEN 0 AND 30), cts numeric(12,2) NOT NULL,
  grati_meses integer NOT NULL CHECK (grati_meses BETWEEN 0 AND 6), gratificacion numeric(12,2) NOT NULL, bonificacion numeric(12,2) NOT NULL,
  vac_meses integer NOT NULL CHECK (vac_meses BETWEEN 0 AND 12), vac_dias integer NOT NULL CHECK (vac_dias BETWEEN 0 AND 30), vacaciones_truncas numeric(12,2) NOT NULL,
  vac_pendientes_dias integer NOT NULL CHECK (vac_pendientes_dias BETWEEN 0 AND 90), vacaciones_pendientes numeric(12,2) NOT NULL,
  grati_provisionado numeric(12,2) NOT NULL, cts_provisionado numeric(12,2) NOT NULL, vac_provisionado numeric(12,2) NOT NULL,
  total numeric(12,2) NOT NULL,
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, contrato_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)
);
ALTER TABLE pla_liquidacion ENABLE ROW LEVEL SECURITY;
ALTER TABLE pla_liquidacion FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON pla_liquidacion USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON pla_liquidacion FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('planillas');
GRANT SELECT, INSERT ON pla_liquidacion TO nexia_app;
GRANT SELECT ON pla_liquidacion TO nexia_motor;
COMMENT ON TABLE pla_liquidacion IS 'capa=modulo;modulo=planillas';
CREATE TRIGGER auditar_pla_liquidacion AFTER INSERT OR UPDATE ON pla_liquidacion FOR EACH ROW EXECUTE FUNCTION tg_auditar();
