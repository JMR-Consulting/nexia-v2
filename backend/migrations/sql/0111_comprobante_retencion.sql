-- 0111 · D-252: comprobante de retención electrónico (CRE, tipo 20) del agente de retención del IGV (R.S. 037-2002/SUNAT, tasa del 3 %;
-- emisión electrónica por la R.S. 274-2015/SUNAT). Lo emite la empresa al pagar facturas o notas de débito de sus proveedores.
-- 1. venta_retencion_pago: cada pago con retención que Tesorería informa por el evento tesoreria.retencion_igv (D-013: Ventas no lee
--    las tablas de Tesorería), con el comprobante pagado, el importe del pago sin descontar la retención y la retención en soles.
-- 2. venta_retencion: el comprobante de retención (serie R###) que agrupa pagos del mismo proveedor y la misma fecha; XML UBL 2.0
--    firmado, envío por sendBill al servicio de otros comprobantes de SUNAT o a la OSE y su constancia de recepción.
CREATE TABLE venta_retencion (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  serie text NOT NULL CHECK (serie ~ '^R[A-Z0-9]{3}$'),
  numero integer NOT NULL CHECK (numero BETWEEN 1 AND 99999999),
  fecha date NOT NULL,
  proveedor_id uuid NOT NULL,
  tasa numeric(6,4) NOT NULL CHECK (tasa > 0 AND tasa < 1),
  total_retenido numeric(14,2) NOT NULL CHECK (total_retenido > 0),        -- en soles
  total_pagado numeric(14,2) NOT NULL CHECK (total_pagado > 0),            -- en soles, neto de la retención
  observacion text CHECK (length(observacion) <= 250),
  nombre text NOT NULL CHECK (nombre ~ '^[0-9]{11}-20-R[A-Z0-9]{3}-[0-9]{1,8}$'),
  xml bytea NOT NULL,
  resumen text NOT NULL CHECK (length(resumen) BETWEEN 20 AND 100),
  estado text NOT NULL CHECK (estado IN ('firmado','aceptado','observado','rechazado','excepcion','error')),
  codigo text CHECK (codigo ~ '^[0-9]{1,4}$'),
  descripcion text CHECK (length(descripcion) <= 500),
  observaciones text[] NOT NULL DEFAULT '{}',
  cdr bytea,
  intentos integer NOT NULL DEFAULT 0 CHECK (intentos >= 0),
  generado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  generado_por uuid NOT NULL REFERENCES usuario(id),
  enviado_en timestamptz,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, serie, numero),
  FOREIGN KEY (empresa_id, proveedor_id) REFERENCES tercero(empresa_id, id),
  CHECK (estado NOT IN ('aceptado','observado') OR cdr IS NOT NULL)
);

CREATE TABLE venta_retencion_pago (
  empresa_id uuid NOT NULL,
  movimiento_id uuid NOT NULL,                                       -- documento PAG del pago en Tesorería
  evento_id uuid NOT NULL,
  proveedor_id uuid NOT NULL,
  tipo char(2) NOT NULL CHECK (tipo IN ('01','08')),                -- factura o nota de débito
  comprobante text NOT NULL CHECK (length(comprobante) BETWEEN 1 AND 40),
  fecha_emision date NOT NULL,
  total numeric(14,2) NOT NULL CHECK (total > 0),                    -- importe total del comprobante, en su moneda
  moneda char(3) NOT NULL CHECK (moneda ~ '^[A-Z]{3}$'),
  numero_pago smallint NOT NULL CHECK (numero_pago BETWEEN 1 AND 999),
  pagado numeric(14,2) NOT NULL CHECK (pagado > 0),                  -- importe del pago sin descontar la retención, en la moneda del comprobante
  fecha_pago date NOT NULL,
  retenido numeric(14,2) NOT NULL CHECK (retenido > 0),              -- en soles
  tipo_cambio numeric(12,6) CHECK (tipo_cambio > 0),
  retencion_id uuid,                                                 -- comprobante de retención que lo incluye
  PRIMARY KEY (empresa_id, movimiento_id),
  FOREIGN KEY (empresa_id, movimiento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, proveedor_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (empresa_id, retencion_id) REFERENCES venta_retencion(empresa_id, id),
  CHECK ((moneda = 'PEN') = (tipo_cambio IS NULL))
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['venta_retencion','venta_retencion_pago'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''ventas'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=ventas');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON venta_retencion, venta_retencion_pago TO nexia_app;
