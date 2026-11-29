-- ============================================================================================================
-- v0.40 · Migración 0032 · Confección: taller externo con RUC ligado a la orden (Pablo, 29/11; D-130 punto 5, D-135)
-- La orden deriva un servicio (confección, bordado, estampado, lavado…) a un taller con RUC a un precio por prenda. Se registran
-- las prendas que salen al taller y las que vuelven (buenas y defectuosas). La factura del taller se registra en Compras con la
-- orden como objeto de costo; Confección la recibe por evento (D-013) y la controla contra las prendas recibidas al precio pactado.
-- ============================================================================================================
CREATE TABLE conf_subcontrato (
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  tercero_id uuid NOT NULL,                                               -- el taller, con RUC
  servicio text NOT NULL CHECK (length(servicio) BETWEEN 3 AND 80),
  precio numeric(12,4) NOT NULL CHECK (precio > 0),                       -- soles por prenda, sin IGV
  creado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, orden_id, tercero_id, servicio),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)
);
CREATE TABLE conf_subcontrato_movimiento (                               -- prendas que salen al taller y que vuelven
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  subcontrato_id uuid NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('envio','recepcion')),
  fecha date NOT NULL,
  buenas integer NOT NULL CHECK (buenas >= 0),                            -- en el envío, las prendas enviadas
  defectuosas integer NOT NULL DEFAULT 0 CHECK (defectuosas >= 0),
  guia text CHECK (guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'),
  creado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, subcontrato_id) REFERENCES conf_subcontrato(empresa_id, id),
  CHECK (buenas + defectuosas > 0 AND (tipo = 'recepcion' OR defectuosas = 0))
);
CREATE TABLE conf_servicio_factura (                                      -- facturas de servicios cargadas a la orden en Compras
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,                                             -- el comprobante de compra
  linea integer NOT NULL,
  orden_id uuid NOT NULL,
  tercero_id uuid NOT NULL,
  comprobante text NOT NULL,
  fecha date NOT NULL,
  cantidad numeric(20,6) NOT NULL,
  importe numeric(14,2) NOT NULL,                                         -- en soles, sin IGV
  PRIMARY KEY (empresa_id, documento_id, linea),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)
);
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['conf_subcontrato','conf_subcontrato_movimiento','conf_servicio_factura'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''confeccion'')', t);
    EXECUTE format('GRANT SELECT, INSERT ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=confeccion');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  END LOOP;
END $$;
