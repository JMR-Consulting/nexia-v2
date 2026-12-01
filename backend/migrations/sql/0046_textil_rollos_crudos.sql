-- ============================================================================================================
-- v0.54 · Migración 0046 · NEXIA Textil X.3: rollos crudos, auditoría por defectos y merma de tejido (D-152)
-- La tejeduría devuelve la partida en rollos crudos pesados uno por uno, con su guía. La última recepción de cada tejeduría cierra
-- su tejido: la merma (kilos de hilo enviados menos kilos de crudo recibidos) se compara con la tolerancia de la tabla. El auditor
-- califica cada rollo con la tabla de defectos de la empresa (Pablo, 30/11): conforme, observado o rechazado. El rollo rechazado
-- de un taller tercero se le reclama (puede emitir nota de crédito con el descuento); el de planta propia se repone con más hilo.
-- ============================================================================================================
INSERT INTO permiso VALUES ('textil.rollo.auditar','textil','Auditar rollos crudos con la tabla de defectos y registrar el reclamo al taller',false);

ALTER TABLE tex_movimiento ADD COLUMN cierra boolean NOT NULL DEFAULT false;   -- última recepción de la etapa en esa tejeduría

CREATE TABLE tex_defecto (                                                  -- tabla de defectos del auditor, propia de cada empresa
  empresa_id uuid NOT NULL,
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9]{1,10}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 60),
  PRIMARY KEY (empresa_id, codigo)
);
CREATE TABLE tex_rollo (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  partida_id uuid NOT NULL,
  movimiento_id uuid NOT NULL,                                               -- la recepción (con su guía) en que llegó
  numero text NOT NULL CHECK (numero ~ '^[A-Z0-9-]{1,20}$'),                -- número del rollo, único en la partida
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0 AND kilos < 1000),
  dictamen text CHECK (dictamen IN ('conforme','observado','rechazado')),
  observacion text CHECK (length(observacion) BETWEEN 2 AND 200),
  auditor_id uuid,
  auditado timestamptz,
  reclamo text CHECK (reclamo IN ('pendiente','atendido')),                  -- solo el rechazado de un taller tercero
  nota_credito text CHECK (nota_credito ~ '^[A-Z0-9]{4}-[0-9]{1,8}$'),
  descuento numeric(12,2) CHECK (descuento >= 0),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, partida_id, numero),
  FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, movimiento_id) REFERENCES tex_movimiento(empresa_id, id),
  CHECK ((dictamen IS NULL) = (auditor_id IS NULL) AND (dictamen IS NULL) = (auditado IS NULL)),
  CHECK (reclamo IS NULL OR dictamen = 'rechazado'),
  CHECK ((reclamo = 'atendido') = (nota_credito IS NOT NULL) AND (nota_credito IS NULL) = (descuento IS NULL))
);
CREATE TABLE tex_rollo_defecto (                                            -- cuántas veces aparece cada defecto en el rollo
  empresa_id uuid NOT NULL,
  rollo_id uuid NOT NULL,
  defecto text NOT NULL,
  cantidad integer NOT NULL CHECK (cantidad BETWEEN 1 AND 999),
  PRIMARY KEY (empresa_id, rollo_id, defecto),
  FOREIGN KEY (empresa_id, rollo_id) REFERENCES tex_rollo(empresa_id, id),
  FOREIGN KEY (empresa_id, defecto) REFERENCES tex_defecto(empresa_id, codigo)
);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['tex_defecto','tex_rollo','tex_rollo_defecto'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''textil'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=textil');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE, DELETE ON tex_defecto TO nexia_app;
GRANT SELECT, INSERT, UPDATE ON tex_rollo TO nexia_app;
GRANT SELECT, INSERT, DELETE ON tex_rollo_defecto TO nexia_app;
GRANT UPDATE ON tex_partida_hilo TO nexia_app;                               -- reposición: más kilos de un lote ya asignado
