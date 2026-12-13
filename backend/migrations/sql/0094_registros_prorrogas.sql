-- ============================================================================================================
-- v1.02 · Migración 0094 · Registros electrónicos y prórrogas en el estudio contable (D-219)
-- Los registros de ventas e ingresos y de compras electrónicos (RVIE y RCE) tienen su propio cronograma de atraso: el Anexo II de la
-- R.S. 281-2022/SUNAT. El cronograma pasa a distinguir el anexo. SUNAT prorroga vencimientos por domicilio en zona de emergencia o por
-- sector (p. ej., R.S. 228-2026/SUNAT): el estudio registra la prórroga por cliente, periodo y obligación con su base legal.
-- ============================================================================================================
ALTER TABLE cronograma_tributario ADD COLUMN anexo text NOT NULL DEFAULT 'I' CHECK (anexo IN ('I','II'));   -- I: obligaciones mensuales; II: registros
ALTER TABLE cronograma_tributario DROP CONSTRAINT cronograma_tributario_pkey;
ALTER TABLE cronograma_tributario ADD PRIMARY KEY (anexo, periodo, grupo);
ALTER TABLE cronograma_tributario ALTER COLUMN anexo DROP DEFAULT;
-- Anexo II de la R.S. 281-2022/SUNAT para 2026: fecha máxima de atraso del RVIE y del RCE (el periodo es el mes de las operaciones)
INSERT INTO cronograma_tributario (anexo, periodo, grupo, vence) VALUES
  ('II','2026-01','0','2026-02-13'), ('II','2026-01','1','2026-02-16'), ('II','2026-01','2-3','2026-02-17'), ('II','2026-01','4-5','2026-02-18'), ('II','2026-01','6-7','2026-02-19'), ('II','2026-01','8-9','2026-02-20'), ('II','2026-01','buc','2026-02-23'),
  ('II','2026-02','0','2026-03-13'), ('II','2026-02','1','2026-03-16'), ('II','2026-02','2-3','2026-03-17'), ('II','2026-02','4-5','2026-03-18'), ('II','2026-02','6-7','2026-03-19'), ('II','2026-02','8-9','2026-03-20'), ('II','2026-02','buc','2026-03-23'),
  ('II','2026-03','0','2026-04-16'), ('II','2026-03','1','2026-04-17'), ('II','2026-03','2-3','2026-04-20'), ('II','2026-03','4-5','2026-04-21'), ('II','2026-03','6-7','2026-04-22'), ('II','2026-03','8-9','2026-04-23'), ('II','2026-03','buc','2026-04-24'),
  ('II','2026-04','0','2026-05-15'), ('II','2026-04','1','2026-05-18'), ('II','2026-04','2-3','2026-05-19'), ('II','2026-04','4-5','2026-05-20'), ('II','2026-04','6-7','2026-05-21'), ('II','2026-04','8-9','2026-05-22'), ('II','2026-04','buc','2026-05-25'),
  ('II','2026-05','0','2026-06-12'), ('II','2026-05','1','2026-06-15'), ('II','2026-05','2-3','2026-06-16'), ('II','2026-05','4-5','2026-06-17'), ('II','2026-05','6-7','2026-06-18'), ('II','2026-05','8-9','2026-06-19'), ('II','2026-05','buc','2026-06-22'),
  ('II','2026-06','0','2026-07-14'), ('II','2026-06','1','2026-07-15'), ('II','2026-06','2-3','2026-07-16'), ('II','2026-06','4-5','2026-07-17'), ('II','2026-06','6-7','2026-07-20'), ('II','2026-06','8-9','2026-07-21'), ('II','2026-06','buc','2026-07-22'),
  ('II','2026-07','0','2026-08-17'), ('II','2026-07','1','2026-08-18'), ('II','2026-07','2-3','2026-08-19'), ('II','2026-07','4-5','2026-08-20'), ('II','2026-07','6-7','2026-08-21'), ('II','2026-07','8-9','2026-08-24'), ('II','2026-07','buc','2026-08-25'),
  ('II','2026-08','0','2026-09-14'), ('II','2026-08','1','2026-09-15'), ('II','2026-08','2-3','2026-09-16'), ('II','2026-08','4-5','2026-09-17'), ('II','2026-08','6-7','2026-09-18'), ('II','2026-08','8-9','2026-09-21'), ('II','2026-08','buc','2026-09-22'),
  ('II','2026-09','0','2026-10-15'), ('II','2026-09','1','2026-10-16'), ('II','2026-09','2-3','2026-10-19'), ('II','2026-09','4-5','2026-10-20'), ('II','2026-09','6-7','2026-10-21'), ('II','2026-09','8-9','2026-10-22'), ('II','2026-09','buc','2026-10-23'),
  ('II','2026-10','0','2026-11-13'), ('II','2026-10','1','2026-11-16'), ('II','2026-10','2-3','2026-11-17'), ('II','2026-10','4-5','2026-11-18'), ('II','2026-10','6-7','2026-11-19'), ('II','2026-10','8-9','2026-11-20'), ('II','2026-10','buc','2026-11-23'),
  ('II','2026-11','0','2026-12-16'), ('II','2026-11','1','2026-12-17'), ('II','2026-11','2-3','2026-12-18'), ('II','2026-11','4-5','2026-12-21'), ('II','2026-11','6-7','2026-12-22'), ('II','2026-11','8-9','2026-12-23'), ('II','2026-11','buc','2026-12-24'),
  ('II','2026-12','0','2027-01-15'), ('II','2026-12','1','2027-01-18'), ('II','2026-12','2-3','2027-01-19'), ('II','2026-12','4-5','2027-01-20'), ('II','2026-12','6-7','2027-01-21'), ('II','2026-12','8-9','2027-01-22'), ('II','2026-12','buc','2027-01-25');

ALTER TABLE est_cliente DROP CONSTRAINT est_cliente_obligaciones_check;
ALTER TABLE est_cliente ADD CONSTRAINT est_cliente_obligaciones_check
  CHECK (cardinality(obligaciones) BETWEEN 1 AND 3 AND obligaciones <@ ARRAY['igv_renta','plame','registros']);
ALTER TABLE est_cliente ADD CONSTRAINT est_cliente_nrus_registros CHECK (regimen <> 'nrus' OR NOT ('registros' = ANY(obligaciones)));   -- el Nuevo RUS no lleva registros
ALTER TABLE est_declaracion DROP CONSTRAINT est_declaracion_obligacion_check;
ALTER TABLE est_declaracion ADD CONSTRAINT est_declaracion_obligacion_check CHECK (obligacion IN ('igv_renta','plame','registros'));

CREATE TABLE est_prorroga (                                               -- vencimiento prorrogado de un cliente
  empresa_id uuid NOT NULL,
  tercero_id uuid NOT NULL,
  obligacion text NOT NULL CHECK (obligacion IN ('igv_renta','plame','registros')),
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  vence date NOT NULL,
  base_legal text NOT NULL CHECK (length(base_legal) BETWEEN 5 AND 200),
  registrado_por uuid NOT NULL REFERENCES usuario(id),
  PRIMARY KEY (empresa_id, tercero_id, obligacion, periodo),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES est_cliente(empresa_id, tercero_id)
);
ALTER TABLE est_prorroga ENABLE ROW LEVEL SECURITY;
ALTER TABLE est_prorroga FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON est_prorroga USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON est_prorroga FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('estudio');
CREATE TRIGGER auditar_est_prorroga AFTER INSERT OR UPDATE OR DELETE ON est_prorroga FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE est_prorroga IS 'capa=modulo;modulo=estudio';
GRANT SELECT, INSERT, UPDATE ON est_prorroga TO nexia_app;
GRANT SELECT ON est_prorroga TO nexia_motor;
