-- ============================================================================================================
-- v0.79 · Migración 0071 · NEXIA Agroexportación A.6: pallets y despacho (D-185)
-- Contrato de alcance (docs/fase-6), aprobado por Pablo: armado de pallets con cajas de las órdenes de proceso cerradas (presentación,
-- calibre y categoría), cámara de frío, y despacho en contenedor con su packing list por pallet, precinto, termógrafo, certificado
-- fitosanitario de SENASA y certificado de origen. Cierra la trazabilidad pallet → orden de proceso → lote de recepción → productor o
-- lote de campo (AG-3). El despacho es físico: la venta (factura de exportación, DAM, costo de ventas) la hacen Ventas y Comercial.
-- ============================================================================================================
CREATE TABLE agr_pallet (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9-]{1,20}$'),
  fecha date NOT NULL,
  camara text CHECK (length(camara) BETWEEN 1 AND 30),                       -- cámara de frío o zona de almacenaje
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, codigo)
);
CREATE TABLE agr_pallet_caja (
  empresa_id uuid NOT NULL,
  pallet_id uuid NOT NULL,
  linea integer NOT NULL CHECK (linea BETWEEN 1 AND 50),
  proceso_id uuid NOT NULL,
  presentacion text NOT NULL,
  calibre text,
  categoria text,
  cajas integer NOT NULL CHECK (cajas > 0),
  PRIMARY KEY (empresa_id, pallet_id, linea),
  FOREIGN KEY (empresa_id, pallet_id) REFERENCES agr_pallet(empresa_id, id),
  FOREIGN KEY (empresa_id, proceso_id) REFERENCES agr_proceso(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, presentacion) REFERENCES agr_presentacion(empresa_id, codigo)
);
CREATE TABLE agr_despacho (                                                 -- despacho en contenedor (DPA)
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  fecha date NOT NULL,
  contenedor text NOT NULL CHECK (contenedor ~ '^[A-Z]{4}[0-9]{7}$'),       -- ISO 6346
  precinto text NOT NULL CHECK (precinto ~ '^[A-Z0-9-]{3,20}$'),
  termografo text CHECK (termografo ~ '^[A-Z0-9-]{3,30}$'),
  certificado_fitosanitario text CHECK (length(certificado_fitosanitario) BETWEEN 3 AND 30),
  certificado_origen text CHECK (length(certificado_origen) BETWEEN 3 AND 30),
  cliente_id uuid,
  puerto_destino text NOT NULL CHECK (length(puerto_destino) BETWEEN 2 AND 60),
  observacion text CHECK (length(observacion) BETWEEN 2 AND 200),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)
);
CREATE TABLE agr_despacho_pallet (
  empresa_id uuid NOT NULL,
  despacho_id uuid NOT NULL,
  pallet_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, despacho_id, pallet_id),
  UNIQUE (empresa_id, pallet_id),                                            -- un pallet sale una sola vez
  FOREIGN KEY (empresa_id, despacho_id) REFERENCES agr_despacho(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, pallet_id) REFERENCES agr_pallet(empresa_id, id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['agr_pallet','agr_pallet_caja','agr_despacho','agr_despacho_pallet'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''agro'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=agro');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT ON agr_pallet, agr_pallet_caja, agr_despacho, agr_despacho_pallet TO nexia_app;
