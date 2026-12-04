-- ============================================================================================================
-- v0.78 · Migración 0070 · NEXIA Agroexportación A.4: orden de proceso (packing) y su costo (D-184)
-- Contrato de alcance (docs/fase-6), aprobado por Pablo (03/12: «el costeo será por lote cuando es agricultor y por proceso también, debemos
-- saber cuánto nos cuesta»). La orden de proceso toma producto de uno o varios lotes de recepción (vale desde el kárdex al costo promedio,
-- cargado a su objeto de costo), produce cajas por presentación, calibre y categoría, y deja descarte (mercado nacional o desecho) y merma.
-- Al cerrarla Costos devuelve su costo real (producto, mano de obra, materiales de empaque, servicios y CIF); el descarte vendible entra al
-- kárdex a su valor neto de realización y el resto del costo va a las cajas en proporción a sus kilos (NIC 2, párrafo 14).
-- ============================================================================================================
INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo, puede_tener_padre, puede_ser_padre, recibe_transferencias, controla_inventario, transitorio)
VALUES (NULL, 'proceso_agro', 'agro', false, false, true, true, false);

CREATE TABLE agr_presentacion (                                             -- caja o envase de venta
  empresa_id uuid NOT NULL,
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9-]{1,12}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),
  item_id uuid NOT NULL,                                                     -- el producto terminado que entra al kárdex, por caja
  kilos_caja numeric(10,3) NOT NULL CHECK (kilos_caja > 0),
  PRIMARY KEY (empresa_id, codigo),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)
);
CREATE TABLE agr_proceso (                                                  -- orden de proceso (OPA)
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  fecha date NOT NULL,
  item_id uuid NOT NULL,                                                     -- el producto agrícola que se procesa
  objeto_costo_id uuid NOT NULL,
  observacion text CHECK (length(observacion) BETWEEN 2 AND 200),
  estado text NOT NULL DEFAULT 'abierta' CHECK (estado IN ('abierta','cerrada','anulada')),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)
);
CREATE TABLE agr_proceso_lote (                                             -- vale del lote de recepción al proceso
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,                                                -- el vale (VFA)
  proceso_id uuid NOT NULL,
  recepcion_id uuid NOT NULL,
  fecha date NOT NULL,
  almacen text NOT NULL,
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0),
  costo numeric(14,2) NOT NULL CHECK (costo >= 0),                           -- lo que el kárdex cargó al proceso
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, proceso_id) REFERENCES agr_proceso(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_recepcion(empresa_id, documento_id)
);
CREATE TABLE agr_proceso_caja (                                             -- parte de producción: cajas por presentación, calibre y categoría
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  proceso_id uuid NOT NULL,
  fecha date NOT NULL,
  presentacion text NOT NULL,
  calibre text,
  categoria text,
  cajas integer NOT NULL CHECK (cajas > 0),
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0),                            -- cajas × kilos por caja
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, proceso_id) REFERENCES agr_proceso(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, presentacion) REFERENCES agr_presentacion(empresa_id, codigo)
);
CREATE TABLE agr_proceso_descarte (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  proceso_id uuid NOT NULL,
  fecha date NOT NULL,
  destino text NOT NULL CHECK (destino IN ('nacional','desecho')),
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, proceso_id) REFERENCES agr_proceso(empresa_id, documento_id)
);
CREATE TABLE agr_proceso_cierre (                                           -- el costo real de la orden y cómo se repartió
  empresa_id uuid NOT NULL,
  proceso_id uuid NOT NULL,
  documento_id uuid NOT NULL,                                                -- el cierre (CPA)
  fecha date NOT NULL,
  kilos_entrada numeric(12,3) NOT NULL,
  kilos_cajas numeric(12,3) NOT NULL,
  kilos_nacional numeric(12,3) NOT NULL,
  kilos_desecho numeric(12,3) NOT NULL,
  merma numeric(12,3) NOT NULL CHECK (merma >= 0),
  material numeric(14,2) NOT NULL, mano_obra numeric(14,2) NOT NULL, servicio numeric(14,2) NOT NULL,
  cif_variable numeric(14,2) NOT NULL, cif_fijo numeric(14,2) NOT NULL,
  valor_kilo_nacional numeric(12,4),                                         -- valor neto de realización del descarte vendible
  costo_descarte numeric(14,2) NOT NULL CHECK (costo_descarte >= 0),
  costo_cajas numeric(14,2) NOT NULL CHECK (costo_cajas >= 0),
  almacen text NOT NULL,
  descarte_item_id uuid,
  PRIMARY KEY (empresa_id, proceso_id),
  FOREIGN KEY (empresa_id, proceso_id) REFERENCES agr_proceso(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, descarte_item_id) REFERENCES item(empresa_id, id),
  CHECK ((costo_descarte > 0) = (descarte_item_id IS NOT NULL))
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['agr_presentacion','agr_proceso','agr_proceso_lote','agr_proceso_caja','agr_proceso_descarte','agr_proceso_cierre'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''agro'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=agro');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE, DELETE ON agr_presentacion TO nexia_app;
GRANT SELECT, INSERT, UPDATE ON agr_proceso TO nexia_app;
GRANT SELECT, INSERT ON agr_proceso_lote, agr_proceso_caja, agr_proceso_descarte, agr_proceso_cierre TO nexia_app;
