-- ============================================================================================================
-- v0.74 · Migración 0066 · NEXIA Agroexportación A.3: precios y liquidación al productor (D-180)
-- Pablo, 03/12: al productor se le paga por kilo neto recibido, por calibre y categoría; el descuento por calidad va al precio; se
-- liquida con la factura del acopiador o productor, o con liquidación de compra: en ella la empresa retiene el IGV (cuenta 401113) y lo
-- paga a SUNAT; no se retiene renta; la detracción se calcula siempre sobre el total. Códigos de detracción de bienes del Anexo 2 del
-- SPOT tomados de los Apéndices del Sistema de Detracciones (orientacion.sunat.gob.pe, consulta del 03/12/2026).
-- ============================================================================================================
INSERT INTO tasa_tributaria (concepto, codigo, descripcion, tasa, monto_minimo, vigencia, base_legal) VALUES
 ('detraccion','011','Bienes gravados con el IGV por renuncia a la exoneración',0.10,700,'[2018-04-01,)','R.S. 183-2004/SUNAT, Anexo 2; Apéndices del SPOT'),
 ('detraccion','032','Páprika y otros frutos de los géneros capsicum o pimienta',0.10,700,'[2019-08-01,)','R.S. 183-2004/SUNAT, Anexo 2; Apéndices del SPOT'),
 ('detraccion','035','Bienes exonerados del IGV',0.015,700,'[2026-01-01,)','R.S. 183-2004/SUNAT, Anexo 2; Apéndices del SPOT (vigencia anterior por cargar)');
INSERT INTO permiso VALUES ('agro.liquidacion.registrar','agro','Registrar precios y liquidaciones al productor',false);

CREATE TABLE agr_precio (                                                   -- precio por kilo neto, por calibre y categoría, desde una fecha
  empresa_id uuid NOT NULL,
  item_id uuid NOT NULL,
  calibre text NOT NULL,
  categoria text NOT NULL,
  desde date NOT NULL,
  precio numeric(12,4) NOT NULL CHECK (precio > 0),                        -- soles por kilo, sin IGV
  PRIMARY KEY (empresa_id, item_id, calibre, categoria, desde),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)
);

CREATE TABLE agr_liquidacion (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  fecha date NOT NULL,
  tercero_id uuid NOT NULL,                                                  -- el productor o acopiador
  comprobante char(2) NOT NULL CHECK (comprobante IN ('01','04')),          -- factura o liquidación de compra (tabla 10)
  serie text NOT NULL CHECK (serie ~ '^[A-Z0-9]{4}$'),
  numero text NOT NULL CHECK (numero ~ '^[0-9]{1,8}$'),
  afectacion text NOT NULL CHECK (afectacion IN ('gravado','exonerado')),
  base numeric(14,2) NOT NULL CHECK (base > 0),
  igv numeric(14,2) NOT NULL CHECK (igv >= 0),
  total numeric(14,2) NOT NULL CHECK (total > 0),
  igv_retenido numeric(14,2) NOT NULL DEFAULT 0 CHECK (igv_retenido >= 0),  -- liquidación de compra: la empresa paga el IGV a SUNAT
  detraccion_codigo text CHECK (detraccion_codigo ~ '^[0-9]{3}$'),
  detraccion numeric(14,2) CHECK (detraccion > 0),
  almacen text CHECK (length(almacen) BETWEEN 1 AND 20),                    -- donde ingresa al kárdex, si la empresa lleva Almacenes
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, tercero_id, comprobante, serie, numero),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK (total = base + igv),
  CHECK ((afectacion = 'exonerado') <= (igv = 0)),
  CHECK (igv_retenido = CASE WHEN comprobante = '04' THEN igv ELSE 0 END),
  CHECK ((detraccion_codigo IS NULL) = (detraccion IS NULL))
);
CREATE TABLE agr_liquidacion_linea (                                       -- cada calibre y categoría de cada recepción se liquida una sola vez
  empresa_id uuid NOT NULL,
  recepcion_id uuid NOT NULL,
  calibre text NOT NULL,
  categoria text NOT NULL,
  liquidacion_id uuid NOT NULL,
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0),
  precio numeric(12,4) NOT NULL CHECK (precio > 0),                        -- de la lista, a la fecha de la recepción
  descuento numeric(5,2) CHECK (descuento > 0 AND descuento < 100),        -- de la calidad: rebaja el precio
  importe numeric(14,2) NOT NULL CHECK (importe > 0),
  PRIMARY KEY (empresa_id, recepcion_id, calibre, categoria),
  FOREIGN KEY (empresa_id, recepcion_id) REFERENCES agr_recepcion(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, liquidacion_id) REFERENCES agr_liquidacion(empresa_id, documento_id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['agr_precio','agr_liquidacion','agr_liquidacion_linea'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''agro'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=agro');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, DELETE ON agr_precio TO nexia_app;
GRANT SELECT, INSERT ON agr_liquidacion, agr_liquidacion_linea TO nexia_app;
