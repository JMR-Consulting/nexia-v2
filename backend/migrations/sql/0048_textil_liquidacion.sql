-- ============================================================================================================
-- v0.56 · Migración 0048 · NEXIA Textil X.5 y X.6: liquidación de la partida y control de la factura del taller (D-154)
-- Pablo (30/11): costo por kilo de tela acabada = hilo + servicios de tejido, teñido y lavado + costos de planta, entre los kilos
-- finales, con el control del rendimiento de la tela y de las mermas invisibles; toda la merma, normal o en exceso, se queda en el
-- costo de la partida; la tela acabada propia entra a la 24 y sale de la 24 cuando va a producción. El taller factura en Compras,
-- con la partida como objeto de costo; Textil recibe la factura por el evento y la controla contra los kilos y el precio pactado.
-- ============================================================================================================
ALTER TABLE tex_movimiento ADD COLUMN precio_kilo numeric(12,4) CHECK (precio_kilo > 0);
ALTER TABLE tex_movimiento ADD CONSTRAINT tex_movimiento_precio_envio CHECK (precio_kilo IS NULL OR (tipo = 'envio' AND destino = 'tercero'));

CREATE TABLE tex_liquidacion (
  empresa_id uuid NOT NULL,
  partida_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  fecha date NOT NULL,
  hilo numeric(12,3) NOT NULL CHECK (hilo > 0),                              -- kilos de hilo enviados a tejer
  crudo numeric(12,3) NOT NULL CHECK (crudo >= 0),
  rechazado numeric(12,3) NOT NULL CHECK (rechazado >= 0),                   -- merma visible: rollos rechazados
  tenido_enviado numeric(12,3) NOT NULL CHECK (tenido_enviado >= 0),
  tenido numeric(12,3) NOT NULL CHECK (tenido >= 0),
  lavado_enviado numeric(12,3) NOT NULL CHECK (lavado_enviado >= 0),
  lavado numeric(12,3) NOT NULL CHECK (lavado >= 0),
  acabado numeric(12,3) NOT NULL CHECK (acabado > 0),                        -- kilos de tela acabada
  metros numeric(12,2) CHECK (metros > 0),                                   -- metros lineales medidos, si se miden
  item_id uuid,                                                              -- la tela propia que entra al almacén
  almacen text CHECK (almacen ~ '^[A-Z0-9_-]{2,20}$'),                       -- dónde entra (código; Almacenes lo resuelve por el evento)
  material numeric(14,2) NOT NULL DEFAULT 0,
  mano_obra numeric(14,2) NOT NULL DEFAULT 0,
  servicio numeric(14,2) NOT NULL DEFAULT 0,
  cif_variable numeric(14,2) NOT NULL DEFAULT 0,
  cif_fijo numeric(14,2) NOT NULL DEFAULT 0,
  observacion text CHECK (length(observacion) BETWEEN 2 AND 300),
  PRIMARY KEY (empresa_id, partida_id),
  UNIQUE (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  CHECK ((item_id IS NULL) = (almacen IS NULL))
);
CREATE TABLE tex_servicio_factura (                                         -- la factura del taller, como llegó de Compras
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  linea integer NOT NULL,
  partida_id uuid NOT NULL,
  tercero_id uuid NOT NULL,
  comprobante text NOT NULL,
  fecha date NOT NULL,
  cantidad numeric(14,3) NOT NULL,                                           -- kilos facturados
  importe numeric(14,2) NOT NULL,
  PRIMARY KEY (empresa_id, documento_id, linea),
  FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)
);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['tex_liquidacion','tex_servicio_factura'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''textil'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=textil');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT ON tex_liquidacion, tex_servicio_factura TO nexia_app;
