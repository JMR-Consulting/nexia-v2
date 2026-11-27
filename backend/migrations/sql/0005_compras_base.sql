-- ============================================================================================================
-- v0.13 · Migración 0005 · Base de Compras (fase 3, bloque 3.1; D-100, D-101)
-- 1. Tasas tributarias con vigencia y catálogos SUNAT: datos nacionales comunes a todas las empresas (sin RLS);
--    la aplicación solo los lee. Valores iniciales validados por Pablo el 27/11/2026 (P-55).
-- 2. Guarda genérica de módulo contratado (tg_modulo_activo), como la de Contabilidad (377) pero por argumento.
-- 3. Tablas del módulo compras: comprobante de compra y sus líneas, ligados 1 a 1 al documento de la plataforma.
--    Compras no lee tablas de otros módulos (D-013): publica eventos con sus importes (D-089).
-- ============================================================================================================

CREATE TABLE tasa_tributaria (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  concepto text NOT NULL CHECK (concepto IN ('igv','detraccion','retencion_igv','percepcion','retencion_cuarta')),
  codigo text NOT NULL CHECK (codigo ~ '^[a-z0-9_]{1,20}$'),       -- detracción: código del catálogo 54 de SUNAT
  descripcion text NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 200),
  tasa numeric(7,4) NOT NULL CHECK (tasa > 0 AND tasa < 1),
  monto_minimo numeric(14,2) CHECK (monto_minimo >= 0),               -- se aplica cuando el importe lo SUPERA
  vigencia daterange NOT NULL CHECK (NOT isempty(vigencia) AND lower(vigencia) IS NOT NULL),
  base_legal text NOT NULL CHECK (length(base_legal) BETWEEN 1 AND 300),
  EXCLUDE USING gist (concepto WITH =, codigo WITH =, vigencia WITH &&)
);

CREATE TABLE catalogo_sunat (
  catalogo text NOT NULL CHECK (catalogo ~ '^[a-z0-9_]{2,20}$'),      -- tabla10 (tipo de comprobante PLE), cat07, cat09, cat10, cat54
  codigo text NOT NULL CHECK (codigo ~ '^[0-9A-Z]{1,4}$'),
  descripcion text NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 200),
  PRIMARY KEY (catalogo, codigo)
);

INSERT INTO tasa_tributaria (concepto, codigo, descripcion, tasa, monto_minimo, vigencia, base_legal) VALUES
 ('igv','general','IGV más IPM, régimen general',0.18,NULL,'[2011-03-01,)','TUO de la Ley del IGV (D.S. 055-99-EF), art. 17; Ley 29666'),
 ('detraccion','012','Intermediación laboral y tercerización',0.12,700,'[2018-04-01,)','R.S. 183-2004/SUNAT, Anexo 3 num. 1; R.S. 071-2018/SUNAT'),
 ('detraccion','019','Arrendamiento de bienes',0.10,700,'[2018-04-01,)','R.S. 183-2004/SUNAT, Anexo 3 num. 2'),
 ('detraccion','020','Mantenimiento y reparación de bienes muebles',0.12,700,'[2018-04-01,)','R.S. 183-2004/SUNAT, Anexo 3 num. 3; R.S. 071-2018/SUNAT'),
 ('detraccion','021','Movimiento de carga',0.10,700,'[2018-04-01,)','R.S. 183-2004/SUNAT, Anexo 3 num. 4'),
 ('detraccion','022','Otros servicios empresariales',0.12,700,'[2018-04-01,)','R.S. 183-2004/SUNAT, Anexo 3 num. 5; R.S. 071-2018/SUNAT'),
 ('detraccion','024','Comisión mercantil',0.10,700,'[2018-04-01,)','R.S. 183-2004/SUNAT, Anexo 3 num. 6'),
 ('detraccion','025','Fabricación de bienes por encargo',0.10,700,'[2018-04-01,)','R.S. 183-2004/SUNAT, Anexo 3 num. 7'),
 ('detraccion','037','Demás servicios gravados con el IGV',0.12,700,'[2018-04-01,)','R.S. 183-2004/SUNAT, Anexo 3 num. 10; R.S. 071-2018/SUNAT'),
 ('retencion_igv','general','Retención del IGV por agente de retención',0.03,700,'[2014-03-01,)','R.S. 037-2002/SUNAT; R.S. 033-2014/SUNAT'),
 ('percepcion','general','Percepción del IGV, venta interna',0.02,NULL,'[2014-03-01,)','Ley 29173, apéndice 1'),
 ('percepcion','agente','Percepción del IGV, cliente agente de percepción con comprobante con derecho a crédito fiscal',0.005,NULL,'[2014-03-01,)','Ley 29173'),
 ('retencion_cuarta','general','Retención de renta de cuarta categoría',0.08,1500,'[2010-01-01,)','TUO de la Ley del Impuesto a la Renta, art. 74');

INSERT INTO catalogo_sunat (catalogo, codigo, descripcion) VALUES
 ('tabla10','01','Factura'), ('tabla10','02','Recibo por honorarios'), ('tabla10','03','Boleta de venta'),
 ('tabla10','07','Nota de crédito'), ('tabla10','08','Nota de débito'), ('tabla10','50','Declaración aduanera de mercancías (DAM)'),
 ('cat07','10','Gravado - operación onerosa'), ('cat07','20','Exonerado - operación onerosa'), ('cat07','30','Inafecto - operación onerosa'),
 ('cat07','40','Exportación de bienes o servicios'),
 ('cat09','01','Anulación de la operación'), ('cat09','02','Anulación por error en el RUC'), ('cat09','03','Corrección por error en la descripción'),
 ('cat09','04','Descuento global'), ('cat09','05','Descuento por ítem'), ('cat09','06','Devolución total'), ('cat09','07','Devolución por ítem'),
 ('cat09','08','Bonificación'), ('cat09','09','Disminución en el valor'), ('cat09','13','Ajustes - montos y/o fechas de pago'),
 ('cat10','01','Intereses por mora'), ('cat10','02','Aumento en el valor'), ('cat10','03','Penalidades / otros conceptos'),
 ('cat54','012','Intermediación laboral y tercerización'), ('cat54','019','Arrendamiento de bienes'),
 ('cat54','020','Mantenimiento y reparación de bienes muebles'), ('cat54','021','Movimiento de carga'),
 ('cat54','022','Otros servicios empresariales'), ('cat54','024','Comisión mercantil'), ('cat54','025','Fabricación de bienes por encargo'),
 ('cat54','037','Demás servicios gravados con el IGV');

GRANT SELECT ON tasa_tributaria, catalogo_sunat TO nexia_app;
COMMENT ON TABLE tasa_tributaria IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE catalogo_sunat IS 'capa=nucleo;modulo=nucleo';

-- Guarda genérica: el módulo del argumento debe estar contratado y activo (o en cierre) hoy para escribir sus tablas
CREATE FUNCTION tg_modulo_activo() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_emp uuid := app_empresa_id(); v_estado text;
BEGIN
  IF v_emp IS NOT NULL THEN
    SELECT estado INTO v_estado FROM modulo_empresa
    WHERE empresa_id = v_emp AND modulo = TG_ARGV[0] AND vigencia @> current_date FOR SHARE;
    IF v_estado IS NULL OR v_estado NOT IN ('activo','en_cierre') THEN
      RAISE EXCEPTION 'NX145 el módulo % está % para la empresa: no se escribe en %', TG_ARGV[0], coalesce(v_estado, 'no contratado'), TG_TABLE_NAME;
    END IF;
  END IF;
  RETURN CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
END $$;

CREATE TABLE compra (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  proveedor_id uuid NOT NULL,                                          -- igual al tercero del documento (tg_compra_coherente)
  tipo_comprobante text NOT NULL CHECK (tipo_comprobante IN ('01','02','03','07','08','50')),
  serie text NOT NULL CHECK (serie ~ '^[A-Z0-9]{1,4}$'),
  numero text NOT NULL CHECK (numero ~ '^[0-9]{1,10}$'),
  fecha_emision date NOT NULL,
  fecha_vencimiento date CHECK (fecha_vencimiento >= fecha_emision),
  base_gravada numeric(18,2) NOT NULL DEFAULT 0 CHECK (base_gravada >= 0),
  base_no_gravada numeric(18,2) NOT NULL DEFAULT 0 CHECK (base_no_gravada >= 0),
  igv numeric(18,2) NOT NULL DEFAULT 0 CHECK (igv >= 0),
  isc numeric(18,2) NOT NULL DEFAULT 0 CHECK (isc >= 0),
  otros numeric(18,2) NOT NULL DEFAULT 0 CHECK (otros >= 0),
  total numeric(18,2) NOT NULL CHECK (total > 0),
  detraccion_codigo text,
  detraccion_importe numeric(18,2) CHECK (detraccion_importe > 0),
  percepcion_importe numeric(18,2) CHECK (percepcion_importe > 0),
  retencion_cuarta numeric(18,2) CHECK (retencion_cuarta > 0),
  referencia_documento_id uuid,                                        -- NC y ND: el comprobante que modifican
  motivo text,                                                         -- NC: catálogo 09; ND: catálogo 10
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, proveedor_id, tipo_comprobante, serie, numero),  -- un comprobante del proveedor se registra una sola vez
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, proveedor_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (empresa_id, referencia_documento_id) REFERENCES compra(empresa_id, documento_id),
  CHECK (total = base_gravada + base_no_gravada + igv + isc + otros),
  CHECK ((detraccion_codigo IS NULL) = (detraccion_importe IS NULL)),
  CHECK ((tipo_comprobante IN ('07','08')) = (referencia_documento_id IS NOT NULL AND motivo IS NOT NULL)),
  CHECK (tipo_comprobante <> '02' OR (igv = 0 AND base_gravada = 0)),  -- recibo por honorarios: sin IGV
  CHECK (retencion_cuarta IS NULL OR tipo_comprobante = '02'),
  CHECK (tipo_comprobante <> '03' OR igv = 0 OR base_gravada > 0)
);

CREATE TABLE compra_linea (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  linea integer NOT NULL CHECK (linea BETWEEN 1 AND 9999),
  item_id uuid NOT NULL,
  descripcion text NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 250),
  cantidad numeric(20,6) NOT NULL CHECK (cantidad > 0),
  afectacion text NOT NULL CHECK (afectacion IN ('10','20','30')),
  base numeric(18,2) NOT NULL CHECK (base >= 0),
  igv numeric(18,2) NOT NULL DEFAULT 0 CHECK (igv >= 0),
  centro_costo_id uuid,
  PRIMARY KEY (empresa_id, documento_id, linea),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES compra(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id),
  CHECK (afectacion = '10' OR igv = 0)
);

-- El proveedor de la compra es el tercero del documento de la plataforma
CREATE FUNCTION tg_compra_coherente() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM documento d WHERE d.empresa_id = NEW.empresa_id AND d.id = NEW.documento_id AND d.tercero_id = NEW.proveedor_id) THEN
    RAISE EXCEPTION 'NX146 el proveedor de la compra no es el tercero del documento';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER compra_coherente BEFORE INSERT OR UPDATE ON compra FOR EACH ROW EXECUTE FUNCTION tg_compra_coherente();

ALTER TABLE compra ENABLE ROW LEVEL SECURITY;
ALTER TABLE compra FORCE ROW LEVEL SECURITY;
ALTER TABLE compra_linea ENABLE ROW LEVEL SECURITY;
ALTER TABLE compra_linea FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON compra USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE POLICY empresa ON compra_linea USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON compra FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('compras');
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON compra_linea FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('compras');
-- Auditoría (187): las tablas de módulo con clave (empresa_id, documento_id) se registran con el id del documento
CREATE OR REPLACE FUNCTION tg_auditar() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE r jsonb := to_jsonb(coalesce(NEW, OLD));
BEGIN
  INSERT INTO auditoria (empresa_id, origen, usuario_id, tabla, registro_id, operacion, antes, despues)
  VALUES ((r->>'empresa_id')::uuid, coalesce(app_origen(), 'migracion'),
          app_usuario_id(), TG_TABLE_NAME, coalesce(r->>'id', r->>'rol_id', r->>'usuario_id', r->>'documento_id', '?'), TG_OP,
          CASE WHEN TG_OP <> 'INSERT' THEN to_jsonb(OLD) END, CASE WHEN TG_OP <> 'DELETE' THEN to_jsonb(NEW) END);
  RETURN coalesce(NEW, OLD);
END $$;
CREATE TRIGGER auditar_compra AFTER INSERT OR UPDATE OR DELETE ON compra FOR EACH ROW EXECUTE FUNCTION tg_auditar();
GRANT SELECT, INSERT, UPDATE ON compra, compra_linea TO nexia_app;
GRANT SELECT ON compra, compra_linea TO nexia_motor;
COMMENT ON TABLE compra IS 'capa=modulo;modulo=compras';
COMMENT ON TABLE compra_linea IS 'capa=modulo;modulo=compras';
