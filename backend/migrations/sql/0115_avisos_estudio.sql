-- 0115 · D-256: avisos del Estudio contable por correo y por WhatsApp (P-103: un solo número de NEX.IA para todos los estudios).
-- 1. est_aviso_config: por estudio, si avisa por correo y por WhatsApp y a qué correos van las declaraciones de clientes sin responsable.
-- 2. est_aviso_telefono: el número de WhatsApp de cada responsable (formato internacional sin «+», p. ej. 51987654321).
-- 3. est_aviso_enviado: cada aviso enviado (cliente, obligación, periodo, tipo, canal y destinatario), para no repetirlo. Tipos: por vencer
--    (3 días hábiles o menos), vence hoy y vencida (D-173: doble aviso antes del vencimiento y alerta el mismo día).
-- La tarea diaria (scripts/enviar_avisos_estudio.py) corre con el usuario dueño de la base, como la de contratos (D-132).
CREATE TABLE est_aviso_config (
  empresa_id uuid NOT NULL REFERENCES empresa(id) PRIMARY KEY,
  por_correo boolean NOT NULL DEFAULT true,
  por_whatsapp boolean NOT NULL DEFAULT false,
  correos_generales text[] NOT NULL DEFAULT '{}' CHECK (cardinality(correos_generales) <= 10)
);

CREATE TABLE est_aviso_telefono (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  telefono text NOT NULL CHECK (telefono ~ '^[1-9][0-9]{7,14}$'),
  PRIMARY KEY (empresa_id, usuario_id)
);

CREATE TABLE est_aviso_enviado (
  empresa_id uuid NOT NULL,
  tercero_id uuid NOT NULL,
  obligacion text NOT NULL CHECK (obligacion IN ('igv_renta','plame')),
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  tipo text NOT NULL CHECK (tipo IN ('por_vencer','vence_hoy','vencida')),
  canal text NOT NULL CHECK (canal IN ('correo','whatsapp')),
  destinatario text NOT NULL CHECK (length(destinatario) BETWEEN 5 AND 120),
  enviado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, tercero_id, obligacion, periodo, tipo, canal, destinatario),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES est_cliente(empresa_id, tercero_id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['est_aviso_config','est_aviso_telefono','est_aviso_enviado'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''estudio'')', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=estudio');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
CREATE TRIGGER auditar_est_aviso_config AFTER INSERT OR UPDATE OR DELETE ON est_aviso_config FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_est_aviso_telefono AFTER INSERT OR UPDATE OR DELETE ON est_aviso_telefono FOR EACH ROW EXECUTE FUNCTION tg_auditar();
GRANT SELECT, INSERT, UPDATE, DELETE ON est_aviso_config, est_aviso_telefono TO nexia_app;
GRANT SELECT ON est_aviso_enviado TO nexia_app;
