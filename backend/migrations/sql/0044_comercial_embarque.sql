-- ============================================================================================================
-- v0.52 · Migración 0044 · Comercial y exportación C.3: embarque, packing list y DAM (D-148)
-- Un pedido sale en uno o varios embarques (CE-3). Cada embarque lleva su packing list: rangos de cajas iguales con estilo, color,
-- talla, prendas por caja, pesos neto y bruto y medidas. Con la DAM (número, fecha de numeración y de embarque) queda embarcado.
-- El valor FOB por línea sale del precio del pedido; si el Incoterm incluye flete o seguro, se restan prorrateados (CE-4).
-- ============================================================================================================
CREATE TABLE com_embarque (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  pedido_id uuid NOT NULL,
  fecha date NOT NULL,                                                    -- salida prevista de la mercadería
  puerto text NOT NULL CHECK (length(puerto) BETWEEN 2 AND 60),          -- de embarque
  destino text NOT NULL CHECK (length(destino) BETWEEN 2 AND 60),        -- puerto o ciudad de destino
  nave text CHECK (length(nave) BETWEEN 2 AND 60),
  contenedor text CHECK (contenedor ~ '^[A-Z]{4}[0-9]{7}$'),             -- ISO 6346
  flete numeric(14,2) NOT NULL DEFAULT 0 CHECK (flete >= 0),              -- en la moneda del pedido
  seguro numeric(14,2) NOT NULL DEFAULT 0 CHECK (seguro >= 0),
  dam text CHECK (dam ~ '^[0-9]{3}-[0-9]{4}-40-[0-9]{6}$'),               -- aduana-año-40 (exportación definitiva)-número
  dam_numeracion date,
  dam_embarque date,
  estado text NOT NULL DEFAULT 'preparado' CHECK (estado IN ('preparado','embarcado','anulado')),
  motivo_anulacion text CHECK (length(motivo_anulacion) BETWEEN 3 AND 300),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, dam),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, pedido_id) REFERENCES com_pedido(empresa_id, documento_id),
  CHECK ((estado = 'embarcado') = (dam IS NOT NULL AND dam_numeracion IS NOT NULL AND dam_embarque IS NOT NULL)),
  CHECK (dam_embarque IS NULL OR dam_embarque >= dam_numeracion),
  CHECK ((estado = 'anulado') = (motivo_anulacion IS NOT NULL))
);
CREATE TABLE com_caja (                                                    -- rango de cajas iguales del packing list
  empresa_id uuid NOT NULL,
  embarque_id uuid NOT NULL,
  desde integer NOT NULL CHECK (desde >= 1),
  hasta integer NOT NULL CHECK (hasta BETWEEN desde AND 99999),
  estilo text NOT NULL,
  color text NOT NULL,
  talla text NOT NULL,
  prendas_caja integer NOT NULL CHECK (prendas_caja BETWEEN 1 AND 10000),
  peso_neto numeric(9,3) NOT NULL CHECK (peso_neto > 0),                  -- kg por caja
  peso_bruto numeric(9,3) NOT NULL CHECK (peso_bruto > 0),
  largo numeric(6,1) NOT NULL CHECK (largo > 0),                          -- cm
  ancho numeric(6,1) NOT NULL CHECK (ancho > 0),
  alto numeric(6,1) NOT NULL CHECK (alto > 0),
  PRIMARY KEY (empresa_id, embarque_id, desde),
  FOREIGN KEY (empresa_id, embarque_id) REFERENCES com_embarque(empresa_id, documento_id) ON DELETE CASCADE,
  CHECK (peso_bruto >= peso_neto)
);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['com_embarque','com_caja'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''comercial'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=comercial');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON com_embarque TO nexia_app;
GRANT SELECT, INSERT ON com_caja TO nexia_app;
