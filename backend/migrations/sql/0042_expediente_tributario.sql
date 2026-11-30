-- ============================================================================================================
-- v0.50 · Migración 0042 · Contabilidad: control tributario, bloque T.1 — expediente de sustento por comprobante (Pablo, 30/11; D-146)
-- Cada comprobante de compra o de venta tiene su expediente: OC, guías de remisión del remitente y del transportista, contrato,
-- conformidad, correos, XML del comprobante, constancia de pago y de detracción. Se busca por el número del comprobante, el RUC,
-- el periodo o el número del sustento, y se descarga como un paquete por periodo o por lista de comprobantes cuando SUNAT lo pide.
-- Contabilidad arma su índice de comprobantes con los eventos de Compras y Ventas (datos.cartera), sin leer sus tablas (D-013).
-- ============================================================================================================
INSERT INTO permiso VALUES ('contabilidad.expediente.registrar','contabilidad','Adjuntar sustentos de comprobantes y descargar el paquete para SUNAT',false);

CREATE TABLE ctb_comprobante (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  lado text NOT NULL CHECK (lado IN ('compra','venta')),
  tipo char(2) NOT NULL CHECK (tipo IN ('01','02','03','07','08')),         -- catálogo 01 de SUNAT
  comprobante text NOT NULL CHECK (length(comprobante) BETWEEN 3 AND 30),   -- serie-número
  tercero_id uuid NOT NULL,
  fecha date NOT NULL,                                                       -- emisión
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),  -- periodo contable del registro
  moneda char(3) NOT NULL,
  total numeric(14,2) NOT NULL,
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)
);
CREATE INDEX ctb_comprobante_periodo ON ctb_comprobante (empresa_id, periodo, lado);
CREATE INDEX ctb_comprobante_numero ON ctb_comprobante (empresa_id, comprobante);

CREATE TABLE ctb_archivo (                                                    -- el mismo archivo ampara varios comprobantes (una OC, varias facturas)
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
CREATE TABLE ctb_sustento (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  documento_id uuid NOT NULL,
  clase text NOT NULL CHECK (clase IN ('orden_compra','guia_remitente','guia_transportista','contrato','cotizacion','conformidad','correo',
                                       'comprobante_xml','constancia_pago','detraccion','otro')),
  numero text CHECK (length(numero) BETWEEN 1 AND 40),                     -- de la OC, de la guía (serie-número), del contrato
  fecha date,
  descripcion text CHECK (length(descripcion) BETWEEN 1 AND 300),
  archivo_id uuid NOT NULL,
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  usuario_id uuid NOT NULL DEFAULT app_usuario_id(),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, documento_id, archivo_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES ctb_comprobante(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, archivo_id) REFERENCES ctb_archivo(empresa_id, id)
);
CREATE INDEX ctb_sustento_numero ON ctb_sustento (empresa_id, numero);
CREATE TABLE ctb_sustento_exigido (                                          -- lo que debe tener el expediente de cada tipo de comprobante
  empresa_id uuid NOT NULL,
  lado text NOT NULL CHECK (lado IN ('compra','venta')),
  tipo char(2) NOT NULL CHECK (tipo IN ('01','02','03','07','08')),
  clase text NOT NULL CHECK (clase IN ('orden_compra','guia_remitente','guia_transportista','contrato','cotizacion','conformidad','correo',
                                       'comprobante_xml','constancia_pago','detraccion','otro')),
  PRIMARY KEY (empresa_id, lado, tipo, clase)
);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['ctb_comprobante','ctb_archivo','ctb_sustento','ctb_sustento_exigido'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''contabilidad'')', t);
    IF t <> 'ctb_archivo' THEN   -- el contenido no se copia a la auditoría: el archivo guarda su huella SHA-256
      EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    END IF;
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=contabilidad');
  END LOOP;
END $$;
GRANT SELECT, INSERT ON ctb_comprobante TO nexia_app;
GRANT SELECT, INSERT, DELETE ON ctb_archivo, ctb_sustento, ctb_sustento_exigido TO nexia_app;

-- Comprobantes ya registrados: el índice se arma con sus eventos (lo mismo que hará el consumidor de aquí en adelante)
INSERT INTO ctb_comprobante (empresa_id, documento_id, lado, tipo, comprobante, tercero_id, fecha, periodo, moneda, total)
SELECT DISTINCT ON (e.empresa_id, e.documento_id) e.empresa_id, e.documento_id,
       CASE WHEN e.tipo LIKE 'compras.%' THEN 'compra' ELSE 'venta' END,
       CASE split_part(e.tipo, '.', 2) WHEN 'factura' THEN '01' WHEN 'honorarios' THEN '02' WHEN 'boleta' THEN '03' WHEN 'nota_credito' THEN '07' ELSE '08' END,
       e.datos -> 'cartera' ->> 'comprobante', (e.datos -> 'cartera' ->> 'tercero_id')::uuid, (e.datos -> 'cartera' ->> 'fecha')::date,
       to_char(d.fecha_operativa, 'YYYY-MM'), e.datos -> 'cartera' ->> 'moneda', coalesce(e.datos ->> 'total', e.datos -> 'cartera' ->> 'total')::numeric
FROM evento e JOIN documento d ON d.empresa_id = e.empresa_id AND d.id = e.documento_id
WHERE split_part(e.tipo, '.', 1) IN ('compras','ventas') AND split_part(e.tipo, '.', 2) IN ('factura','honorarios','boleta','nota_credito','nota_debito')
  AND e.datos ? 'cartera' AND e.compensa_evento_id IS NULL
ORDER BY e.empresa_id, e.documento_id, e.secuencia;

-- Sustento que se espera por omisión (editable por empresa; por validar con la dirección, P-83)
INSERT INTO ctb_sustento_exigido (empresa_id, lado, tipo, clase)
SELECT e.id, x.lado, x.tipo, x.clase FROM empresa e
CROSS JOIN (VALUES ('compra','01','orden_compra'), ('compra','01','guia_remitente'), ('compra','01','constancia_pago'), ('compra','02','conformidad'),
                   ('venta','01','orden_compra'), ('venta','01','guia_remitente')) AS x(lado, tipo, clase);
