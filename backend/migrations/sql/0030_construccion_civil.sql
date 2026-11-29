-- ============================================================================================================
-- v0.38 · Migración 0030 · Planillas: régimen de construcción civil, planilla semanal por obra (Pablo, 29/11; D-133)
-- Obreros por categoría (operario, oficial, peón) en obras de más de 50 UIT. Tabla del convenio CAPECO-FTCCP editable por
-- vigencia. Cada semana (lunes a domingo) se registra el tareo por obra y se cierra la planilla (documento PCC): jornal
-- básico, dominical, BUC, movilidad y horas extra; ONP o AFP y Conafovicer; EsSalud, Fondo de capacitación y provisiones de
-- CTS, vacaciones y gratificación. El costo va al centro de costo de la obra.
-- ============================================================================================================
ALTER TABLE pla_contrato DROP CONSTRAINT pla_contrato_regimen_check,
  ADD CONSTRAINT pla_contrato_regimen_check CHECK (regimen IN ('general','pequena','micro','construccion')),
  ADD COLUMN categoria text CHECK (categoria IN ('operario','oficial','peon')),
  ADD COLUMN obra_id uuid;
ALTER TABLE pla_contrato DROP CONSTRAINT pla_contrato_pago_check,
  ADD CONSTRAINT pla_contrato_pago_check CHECK (pago IN ('mensual','destajo','domicilio','jornal'));
ALTER TABLE pla_contrato ADD CONSTRAINT pla_contrato_construccion_coherente CHECK (
  (regimen = 'construccion') = (categoria IS NOT NULL) AND (regimen = 'construccion') = (obra_id IS NOT NULL) AND (regimen = 'construccion') = (pago = 'jornal'));
ALTER TABLE pla_contrato DROP CONSTRAINT pla_contrato_remuneracion_check,
  ADD CONSTRAINT pla_contrato_remuneracion_check CHECK (remuneracion > 0 OR (pago <> 'mensual' AND remuneracion = 0));

CREATE TABLE pla_obra (                                                   -- obra de construcción civil (más de 50 UIT)
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9_-]{1,20}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 3 AND 150),
  ubicacion text NOT NULL CHECK (length(ubicacion) BETWEEN 3 AND 200),
  valor numeric(16,2) NOT NULL CHECK (valor > 0),                         -- costo de la obra, en soles
  renocc text CHECK (length(renocc) BETWEEN 1 AND 40),                    -- inscripción en el Registro Nacional de Obras
  centro_costo_id uuid NOT NULL,
  inicio date NOT NULL,
  fin date,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, codigo),
  FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id),
  CHECK (fin IS NULL OR fin >= inicio)
);
ALTER TABLE pla_contrato ADD CONSTRAINT pla_contrato_obra_fkey FOREIGN KEY (empresa_id, obra_id) REFERENCES pla_obra(empresa_id, id);

CREATE TABLE pla_cc_jornal (                                              -- tabla del convenio por categoría y vigencia
  empresa_id uuid NOT NULL,
  desde date NOT NULL,
  categoria text NOT NULL CHECK (categoria IN ('operario','oficial','peon')),
  jornal numeric(10,2) NOT NULL CHECK (jornal > 0),
  buc numeric(6,4) NOT NULL CHECK (buc >= 0 AND buc < 1),
  movilidad numeric(10,2) NOT NULL CHECK (movilidad >= 0),                -- por día laborado
  PRIMARY KEY (empresa_id, desde, categoria)
);
CREATE TABLE pla_cc_tasa (                                                -- tasas del régimen por vigencia
  empresa_id uuid NOT NULL,
  desde date NOT NULL,
  cts numeric(6,4) NOT NULL CHECK (cts >= 0 AND cts < 1),                 -- sobre el jornal básico
  vacaciones numeric(6,4) NOT NULL CHECK (vacaciones >= 0 AND vacaciones < 1),
  gratificacion numeric(6,4) NOT NULL CHECK (gratificacion >= 0 AND gratificacion < 1),
  conafovicer numeric(6,4) NOT NULL CHECK (conafovicer >= 0 AND conafovicer < 1),   -- sobre básico y dominical, a cargo del trabajador
  capacitacion numeric(6,4) NOT NULL CHECK (capacitacion >= 0 AND capacitacion < 1), -- Fondo de capacitación, a cargo del empleador
  extra_1 numeric(6,4) NOT NULL CHECK (extra_1 >= 0.25),                  -- sobretasa de las dos primeras horas extra
  extra_2 numeric(6,4) NOT NULL CHECK (extra_2 >= 0.35),
  PRIMARY KEY (empresa_id, desde)
);
CREATE TABLE pla_cc_tareo (                                               -- días y horas extra de la semana por obrero
  empresa_id uuid NOT NULL,
  obra_id uuid NOT NULL,
  semana date NOT NULL CHECK (extract(isodow FROM semana) = 1),           -- lunes
  contrato_id uuid NOT NULL,
  dias numeric(3,1) NOT NULL CHECK (dias >= 0 AND dias <= 6),
  horas_1 numeric(5,2) NOT NULL DEFAULT 0 CHECK (horas_1 >= 0 AND horas_1 <= 12),
  horas_2 numeric(5,2) NOT NULL DEFAULT 0 CHECK (horas_2 >= 0 AND horas_2 <= 40),
  PRIMARY KEY (empresa_id, obra_id, semana, contrato_id),
  FOREIGN KEY (empresa_id, obra_id) REFERENCES pla_obra(empresa_id, id),
  FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)
);
CREATE TABLE pla_cc_semana (                                              -- planilla semanal cerrada (documento PCC)
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  obra_id uuid NOT NULL,
  semana date NOT NULL CHECK (extract(isodow FROM semana) = 1),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, obra_id, semana),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, obra_id) REFERENCES pla_obra(empresa_id, id)
);
CREATE TABLE pla_cc_linea (
  empresa_id uuid NOT NULL,
  semana_id uuid NOT NULL,
  contrato_id uuid NOT NULL,
  categoria text NOT NULL,
  dias numeric(3,1) NOT NULL, jornal numeric(10,2) NOT NULL, basico numeric(12,2) NOT NULL, dominical numeric(12,2) NOT NULL,
  buc numeric(12,2) NOT NULL, horas_extra numeric(12,2) NOT NULL, movilidad numeric(12,2) NOT NULL, afecta numeric(12,2) NOT NULL,
  onp numeric(12,2) NOT NULL, afp numeric(12,2) NOT NULL, conafovicer numeric(12,2) NOT NULL, neto numeric(12,2) NOT NULL,
  essalud numeric(12,2) NOT NULL, capacitacion numeric(12,2) NOT NULL, cts numeric(12,2) NOT NULL, vacaciones numeric(12,2) NOT NULL,
  gratificacion numeric(12,2) NOT NULL,
  PRIMARY KEY (empresa_id, semana_id, contrato_id),
  FOREIGN KEY (empresa_id, semana_id) REFERENCES pla_cc_semana(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)
);

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['pla_obra','pla_cc_jornal','pla_cc_tasa','pla_cc_tareo','pla_cc_semana','pla_cc_linea'] LOOP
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
GRANT DELETE ON pla_cc_tareo TO nexia_app;          -- el tareo de la semana se reemplaza mientras la planilla está abierta
