-- ============================================================================================================
-- v0.21 · Migración 0013 · NEXIA Confección: recepción de cortes y avíos del cliente (fase 4, bloque 4.3; D-115)
-- Flujo de la orden validado por Pablo (28/11): empieza con la guía de remisión del cliente que trae los cortes y los
-- avíos y termina con la auditoría del cliente conforme, la guía de salida, la factura y la devolución de los saldos de
-- avíos. Estados de la orden: registrada → recibida → en_proceso → en_auditoria → (observada →) aprobada → despachada
-- → facturada → cerrada; o anulada.
-- Avíos por prenda del modelo (consumo y merma permitida): base del control de lo recibido y de la liquidación (4.4).
-- Recepción: documento RMC contra la guía del cliente; cortes en paquetes numerados por orden (color y talla de la
-- orden, cantidad de la guía, recibidas y falladas) y avíos por ítem (cantidad de la guía y recibida). Material ajeno en
-- custodia: sin valor y sin kárdex propio (I5).
-- ============================================================================================================

ALTER TABLE conf_orden DROP CONSTRAINT conf_orden_estado_check;
ALTER TABLE conf_orden ADD CONSTRAINT conf_orden_estado_check CHECK (estado IN
  ('registrada','recibida','en_proceso','en_auditoria','observada','aprobada','despachada','facturada','cerrada','anulada'));

CREATE TABLE conf_modelo_avio (
  empresa_id uuid NOT NULL,
  modelo_id uuid NOT NULL,
  item_id uuid NOT NULL,
  consumo numeric(12,4) NOT NULL CHECK (consumo > 0),                 -- por prenda, en la unidad del ítem
  merma numeric(5,2) NOT NULL DEFAULT 0 CHECK (merma >= 0 AND merma < 100),   -- % permitido sobre el consumo
  PRIMARY KEY (empresa_id, modelo_id, item_id),
  FOREIGN KEY (empresa_id, modelo_id) REFERENCES conf_modelo(empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)
);

CREATE TABLE conf_recepcion (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  guia text NOT NULL CHECK (guia ~ '^[A-Z0-9]{4}-[0-9]{1,8}$'),        -- guía de remisión del cliente: serie-número
  fecha date NOT NULL,
  observacion text CHECK (length(observacion) BETWEEN 1 AND 300),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, orden_id, guia),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)
);

CREATE TABLE conf_paquete (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  recepcion_id uuid NOT NULL,
  numero integer NOT NULL CHECK (numero > 0),                         -- correlativo por orden: va en el ticket
  color text NOT NULL,
  talla text NOT NULL,
  cantidad_guia integer NOT NULL CHECK (cantidad_guia > 0),
  recibidas integer NOT NULL CHECK (recibidas >= 0),
  falladas integer NOT NULL DEFAULT 0 CHECK (falladas >= 0),
  CHECK (falladas <= recibidas),
  UNIQUE (empresa_id, id), UNIQUE (empresa_id, orden_id, numero),
  FOREIGN KEY (empresa_id, recepcion_id) REFERENCES conf_recepcion(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, orden_id, color, talla) REFERENCES conf_orden_linea(empresa_id, documento_id, color, talla)
);

CREATE TABLE conf_recepcion_avio (
  empresa_id uuid NOT NULL,
  recepcion_id uuid NOT NULL,
  item_id uuid NOT NULL,
  cantidad_guia numeric(14,4) NOT NULL CHECK (cantidad_guia >= 0),
  recibida numeric(14,4) NOT NULL CHECK (recibida >= 0),
  PRIMARY KEY (empresa_id, recepcion_id, item_id),
  FOREIGN KEY (empresa_id, recepcion_id) REFERENCES conf_recepcion(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)
);

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['conf_modelo_avio','conf_recepcion','conf_paquete','conf_recepcion_avio'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''confeccion'')', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=confeccion');
  END LOOP;
END $$;
GRANT DELETE ON conf_modelo_avio TO nexia_app;
CREATE TRIGGER config_sensible BEFORE INSERT OR UPDATE OR DELETE ON conf_modelo_avio FOR EACH ROW EXECUTE FUNCTION tg_config_sensible('confeccion.maestro.administrar');
CREATE TRIGGER auditar_conf_modelo_avio AFTER INSERT OR UPDATE OR DELETE ON conf_modelo_avio FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_conf_recepcion AFTER INSERT OR UPDATE ON conf_recepcion FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_conf_paquete AFTER INSERT OR UPDATE ON conf_paquete FOR EACH ROW EXECUTE FUNCTION tg_auditar();
