-- ============================================================================================================
-- v0.97 · Migración 0089 · Expediente del drawback (D-214, Pablo 12/12)
-- La empresa importa el insumo con su propia DAM y paga ad valorem e IGV. Por cada embarque de la solicitud se registra el insumo importado
-- que incorpora: la DAM de importación para el consumo (régimen 10), su serie, el ad valorem pagado y el vale de almacén que lo consumió en
-- la producción exportada. El expediente guarda los archivos que se presentan en la revisión documentaria: solicitud, DAM de exportación,
-- factura de exportación, DAM de importación, vale de almacén y, si se produjo por encargo, la factura del taller.
-- ============================================================================================================
ALTER TABLE com_drawback_linea DROP COLUMN insumo;
ALTER TABLE com_drawback_linea ADD COLUMN por_encargo boolean NOT NULL DEFAULT false;   -- producción por encargo: el expediente pide la factura del taller

CREATE TABLE com_drawback_insumo (                                        -- insumo importado incorporado en el embarque
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  embarque_id uuid NOT NULL,
  linea smallint NOT NULL CHECK (linea BETWEEN 1 AND 50),
  dam text NOT NULL CHECK (dam ~ '^[0-9]{3}-[0-9]{4}-10-[0-9]{6}$'),     -- DAM de importación para el consumo
  numeracion date NOT NULL,                                              -- fecha de numeración: hasta 36 meses antes del embarque
  serie smallint NOT NULL CHECK (serie BETWEEN 1 AND 9999),
  descripcion text NOT NULL CHECK (length(descripcion) BETWEEN 3 AND 120),
  ad_valorem numeric(14,2) NOT NULL CHECK (ad_valorem > 0),              -- US$ pagados por la serie: sin derechos pagados no hay restitución
  vale_id uuid NOT NULL,                                                 -- vale de almacén que consumió el insumo en la producción exportada
  PRIMARY KEY (empresa_id, documento_id, embarque_id, linea),
  UNIQUE (empresa_id, documento_id, embarque_id, dam, serie),
  FOREIGN KEY (empresa_id, documento_id, embarque_id) REFERENCES com_drawback_linea(empresa_id, documento_id, embarque_id),
  FOREIGN KEY (empresa_id, vale_id) REFERENCES documento(empresa_id, id)
);

CREATE TABLE com_drawback_archivo (                                       -- el mismo archivo (una DAM de importación) ampara varias solicitudes
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 120),
  mime text NOT NULL CHECK (mime IN ('application/pdf','image/jpeg','image/png','application/xml','message/rfc822','application/vnd.ms-outlook')),
  contenido bytea NOT NULL CHECK (length(contenido) BETWEEN 1 AND 10485760),
  sha256 char(64) NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
  subido_en timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, sha256)
);

CREATE TABLE com_drawback_sustento (                                      -- documento del expediente de la solicitud
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  documento_id uuid NOT NULL,
  clase text NOT NULL CHECK (clase IN ('solicitud','dam_exportacion','factura_exportacion','dam_importacion','vale_almacen','factura_taller')),
  embarque_id uuid,                                                      -- nulo solo para la solicitud
  referencia text CHECK (length(referencia) BETWEEN 1 AND 40),           -- número de la DAM de importación o del vale
  archivo_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, documento_id, archivo_id),
  CHECK ((clase = 'solicitud') = (embarque_id IS NULL)),
  CHECK ((clase IN ('dam_importacion','vale_almacen')) = (referencia IS NOT NULL)),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES com_drawback(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id, embarque_id) REFERENCES com_drawback_linea(empresa_id, documento_id, embarque_id),
  FOREIGN KEY (empresa_id, archivo_id) REFERENCES com_drawback_archivo(empresa_id, id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['com_drawback_insumo','com_drawback_archivo','com_drawback_sustento'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''comercial'')', t);
    IF t <> 'com_drawback_archivo' THEN   -- el contenido no se copia a la auditoría: el archivo guarda su huella SHA-256
      EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    END IF;
    EXECUTE format('COMMENT ON TABLE %I IS ''capa=modulo;modulo=comercial''', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT ON com_drawback_insumo TO nexia_app;
GRANT SELECT, INSERT, DELETE ON com_drawback_archivo, com_drawback_sustento TO nexia_app;
