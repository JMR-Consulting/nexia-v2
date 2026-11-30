-- ============================================================================================================
-- v0.49 · Migración 0041 · NEXIA Comercial y exportación, bloque C.1: pedido del cliente y su negociación (Pablo, 30/11; D-145)
-- El pedido u orden de compra (PO) del cliente con su Incoterm, puerto, moneda y fecha de embarque pactada; líneas por estilo del
-- cliente, color y talla con cantidad y precio. Mientras está en negociación, cada cambio queda como revisión con lo que había antes y
-- el motivo; al aceptarse queda fijo y pasa a producción.
-- ============================================================================================================
INSERT INTO permiso VALUES ('comercial.pedido.registrar','comercial','Registrar, negociar y aceptar pedidos de clientes',false);

CREATE TABLE com_pedido (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  cliente_id uuid NOT NULL,
  po_numero text NOT NULL CHECK (length(po_numero) BETWEEN 1 AND 40),
  po_fecha date NOT NULL,
  incoterm text NOT NULL CHECK (incoterm IN ('EXW','FCA','FAS','FOB','CFR','CIF','CPT','CIP','DAP','DPU','DDP')),
  puerto text CHECK (length(puerto) BETWEEN 2 AND 60),                 -- de embarque o de destino, según el Incoterm
  moneda text NOT NULL CHECK (moneda IN ('USD','PEN','EUR')),
  embarque date NOT NULL,                                               -- fecha de embarque pactada
  condiciones text CHECK (length(condiciones) <= 2000),                -- pago, tolerancias de cantidad, penalidades
  estado text NOT NULL DEFAULT 'negociacion'
    CHECK (estado IN ('negociacion','aceptado','en_produccion','embarcado_parcial','embarcado','cerrado','anulado')),
  revision integer NOT NULL DEFAULT 0 CHECK (revision >= 0),
  aceptado date,
  motivo_anulacion text CHECK (length(motivo_anulacion) BETWEEN 3 AND 300),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, cliente_id, po_numero),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id),
  CHECK (embarque >= po_fecha),
  CHECK ((estado = 'negociacion') = (aceptado IS NULL) OR estado = 'anulado'),
  CHECK ((estado = 'anulado') = (motivo_anulacion IS NOT NULL))
);
CREATE TABLE com_pedido_linea (
  empresa_id uuid NOT NULL,
  pedido_id uuid NOT NULL,
  linea integer NOT NULL CHECK (linea BETWEEN 1 AND 500),
  estilo text NOT NULL CHECK (length(estilo) BETWEEN 1 AND 40),          -- código del estilo del cliente
  descripcion text NOT NULL CHECK (length(descripcion) BETWEEN 2 AND 120),
  color text NOT NULL CHECK (length(color) BETWEEN 1 AND 40),
  talla text NOT NULL CHECK (length(talla) BETWEEN 1 AND 10),
  cantidad integer NOT NULL CHECK (cantidad > 0),
  precio numeric(12,4) NOT NULL CHECK (precio > 0),
  PRIMARY KEY (empresa_id, pedido_id, linea),
  UNIQUE (empresa_id, pedido_id, estilo, color, talla),
  FOREIGN KEY (empresa_id, pedido_id) REFERENCES com_pedido(empresa_id, documento_id) ON DELETE CASCADE
);
CREATE TABLE com_pedido_revision (
  empresa_id uuid NOT NULL,
  pedido_id uuid NOT NULL,
  revision integer NOT NULL CHECK (revision >= 1),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  usuario_id uuid NOT NULL,
  motivo text NOT NULL CHECK (length(motivo) BETWEEN 3 AND 300),
  anterior jsonb NOT NULL,                                              -- cabecera y líneas antes del cambio
  PRIMARY KEY (empresa_id, pedido_id, revision),
  FOREIGN KEY (empresa_id, pedido_id) REFERENCES com_pedido(empresa_id, documento_id)
);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['com_pedido','com_pedido_linea','com_pedido_revision'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''comercial'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=comercial');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON com_pedido TO nexia_app;
GRANT SELECT, INSERT, DELETE ON com_pedido_linea TO nexia_app;
GRANT SELECT, INSERT ON com_pedido_revision TO nexia_app;
