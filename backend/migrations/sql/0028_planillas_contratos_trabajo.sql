-- ============================================================================================================
-- v0.36 · Migración 0028 · Planillas: perfil laboral de la empresa y contratos de trabajo (Pablo, 29/11; D-131)
-- El régimen laboral es del contrato, no de la empresa: el perfil (sectores y REMYPE) decide qué regímenes se ofrecen y el
-- contrato se valida contra él. Cada contrato tiene su modalidad (indeterminado o sujeto a modalidad, TUO del D. Leg. 728),
-- causa objetiva, plazo, prórrogas y su presentación a la Autoridad de Trabajo; el sistema arma el documento y avisa antes
-- del vencimiento.
-- ============================================================================================================
CREATE TABLE pla_perfil (                                                 -- perfil laboral de la empresa
  empresa_id uuid PRIMARY KEY REFERENCES empresa(id),
  sectores text[] NOT NULL CHECK (cardinality(sectores) BETWEEN 1 AND 5
    AND sectores <@ ARRAY['comercio','servicios','industria','textil','agrario','construccion','pesca','mineria','transporte','otros']),
  remype text CHECK (remype IN ('micro','pequena')),                      -- condición acreditada en el REMYPE
  remype_desde date,                                                      -- fecha de acreditación
  domicilio text NOT NULL CHECK (length(domicilio) BETWEEN 5 AND 200),
  representante text NOT NULL CHECK (length(representante) BETWEEN 3 AND 150),
  representante_documento text NOT NULL CHECK (representante_documento ~ '^[0-9A-Z]{8,12}$'),
  representante_cargo text NOT NULL CHECK (length(representante_cargo) BETWEEN 3 AND 80),
  dias_alerta integer NOT NULL DEFAULT 30 CHECK (dias_alerta BETWEEN 1 AND 120),
  actualizado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK ((remype IS NULL) = (remype_desde IS NULL))
);

ALTER TABLE pla_contrato
  ADD COLUMN modalidad text NOT NULL DEFAULT 'indeterminado' CHECK (modalidad IN ('indeterminado','inicio_actividad','necesidad_mercado','reconversion',
    'ocasional','suplencia','emergencia','especifico','intermitente','temporada','exportacion')),
  ADD COLUMN fin date,                                                    -- vencimiento del contrato sujeto a modalidad (sin prórrogas)
  ADD COLUMN causa text CHECK (length(causa) BETWEEN 20 AND 2000),       -- causa objetiva de la contratación temporal
  ADD COLUMN funciones text CHECK (length(funciones) BETWEEN 5 AND 2000),
  ADD COLUMN jornada text NOT NULL DEFAULT 'completa' CHECK (jornada IN ('completa','parcial')),
  ADD COLUMN horas_semana numeric(4,1) NOT NULL DEFAULT 48 CHECK (horas_semana > 0 AND horas_semana <= 48),
  ADD COLUMN prueba_meses integer NOT NULL DEFAULT 3 CHECK (prueba_meses IN (3, 6, 12)),
  ADD COLUMN domicilio text CHECK (length(domicilio) BETWEEN 5 AND 200),  -- del trabajador, para el contrato
  ADD COLUMN registro_aat date,                                           -- presentación a la Autoridad Administrativa de Trabajo
  ADD CONSTRAINT pla_contrato_modalidad_coherente CHECK (
    (modalidad = 'indeterminado' AND fin IS NULL AND causa IS NULL)
    OR (modalidad = 'intermitente' AND fin IS NULL AND causa IS NOT NULL)
    OR (modalidad NOT IN ('indeterminado','intermitente') AND fin IS NOT NULL AND fin >= ingreso AND causa IS NOT NULL)),
  ADD CONSTRAINT pla_contrato_jornada_coherente CHECK ((jornada = 'parcial') = (horas_semana < 24));

CREATE TABLE pla_prorroga (                                               -- prórroga (renovación) de un contrato sujeto a modalidad
  empresa_id uuid NOT NULL,
  contrato_id uuid NOT NULL,
  numero integer NOT NULL CHECK (numero > 0),
  desde date NOT NULL,
  hasta date NOT NULL,
  causa text NOT NULL CHECK (length(causa) BETWEEN 20 AND 2000),
  registro_aat date,
  creado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, contrato_id, numero),
  FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id),
  CHECK (hasta >= desde)
);

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['pla_perfil','pla_prorroga'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''planillas'')', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=planillas');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  END LOOP;
END $$;
