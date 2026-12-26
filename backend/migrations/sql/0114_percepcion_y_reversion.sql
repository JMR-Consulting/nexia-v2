-- 0114 · D-255: comprobante de percepción electrónico (CPE, tipo 40) y reversión de los comprobantes de retención y de percepción.
-- 1. tes_movimiento.percepcion: el agente de percepción cobra al cliente, además del comprobante, la percepción del IGV (Ley 29173). El
--    importe del cobro es lo que entra a la cuenta, percepción incluida; lo que cancela el comprobante es el importe menos la percepción.
--    Solo en cobros de comprobantes en soles.
-- 2. tasa_tributaria: percepción del 1 % en la venta de combustible (catálogo 22 de SUNAT, código 02), junto a la general (2 %, código
--    01) y la del cliente agente de percepción (0.5 %, código 03), que ya estaban.
-- 3. venta_percepcion_cobro: cada cobro con percepción que Tesorería informa por el evento tesoreria.percepcion_igv (D-013).
-- 4. venta_percepcion: el comprobante de percepción (serie P###) que agrupa cobros del mismo cliente y la misma fecha; XML UBL 2.0
--    firmado y enviado por sendBill al servicio de otros comprobantes de SUNAT o a la OSE.
-- 5. venta_reversion y venta_reversion_linea: resumen diario de reversiones (RR-AAAAMMDD-correlativo, VoidedDocuments) de
--    comprobantes de retención (20) y de percepción (40) emitidos el mismo día, enviado por sendSummary con ticket. Con la constancia
--    de aceptación, el comprobante queda revertido y sus pagos o cobros vuelven a estar pendientes de comprobante.
ALTER TABLE tes_movimiento ADD COLUMN percepcion numeric(14,2);
ALTER TABLE tes_movimiento ADD CONSTRAINT tes_movimiento_percepcion_check CHECK (percepcion > 0);
ALTER TABLE tes_movimiento ADD CONSTRAINT tes_movimiento_percepcion_cobro CHECK (tipo = 'cobro' OR percepcion IS NULL);
ALTER TABLE tes_movimiento ADD CONSTRAINT tes_movimiento_percepcion_importe CHECK (percepcion IS NULL OR percepcion < importe);

INSERT INTO tasa_tributaria (concepto, codigo, descripcion, tasa, monto_minimo, vigencia, base_legal) VALUES
 ('percepcion','combustible','Percepción del IGV, venta de combustible líquido',0.01,NULL,'[2014-03-01,)','Catálogo 22 de SUNAT (código 02)');

ALTER TABLE venta_retencion DROP CONSTRAINT venta_retencion_estado_check;
ALTER TABLE venta_retencion ADD CONSTRAINT venta_retencion_estado_check CHECK (estado IN ('firmado','aceptado','observado','rechazado','excepcion','error','revertido'));

CREATE TABLE venta_percepcion (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  serie text NOT NULL CHECK (serie ~ '^P[A-Z0-9]{3}$'),
  numero integer NOT NULL CHECK (numero BETWEEN 1 AND 99999999),
  fecha date NOT NULL,
  cliente_id uuid NOT NULL,
  regimen char(2) NOT NULL CHECK (regimen IN ('01','02','03')),       -- catálogo 22: venta interna, combustible, cliente agente
  tasa numeric(6,4) NOT NULL CHECK (tasa > 0 AND tasa < 1),
  total_percibido numeric(14,2) NOT NULL CHECK (total_percibido > 0),
  total_cobrado numeric(14,2) NOT NULL CHECK (total_cobrado > 0),          -- cobrado más la percepción, en soles
  observacion text CHECK (length(observacion) <= 250),
  nombre text NOT NULL CHECK (nombre ~ '^[0-9]{11}-40-P[A-Z0-9]{3}-[0-9]{1,8}$'),
  xml bytea NOT NULL,
  resumen text NOT NULL CHECK (length(resumen) BETWEEN 20 AND 100),
  estado text NOT NULL CHECK (estado IN ('firmado','aceptado','observado','rechazado','excepcion','error','revertido')),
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
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id),
  CHECK (estado NOT IN ('aceptado','observado') OR cdr IS NOT NULL)
);

CREATE TABLE venta_percepcion_cobro (
  empresa_id uuid NOT NULL,
  movimiento_id uuid NOT NULL,                                       -- documento COB del cobro en Tesorería
  evento_id uuid NOT NULL,
  cliente_id uuid NOT NULL,
  tipo char(2) NOT NULL CHECK (tipo IN ('01','03','08')),            -- factura, boleta o nota de débito
  comprobante text NOT NULL CHECK (length(comprobante) BETWEEN 1 AND 40),
  fecha_emision date NOT NULL,
  total numeric(14,2) NOT NULL CHECK (total > 0),                    -- importe total del comprobante, en soles
  numero_cobro smallint NOT NULL CHECK (numero_cobro BETWEEN 1 AND 999),
  cobrado numeric(14,2) NOT NULL CHECK (cobrado > 0),                -- lo que cancela el comprobante, sin la percepción
  fecha_cobro date NOT NULL,
  percibido numeric(14,2) NOT NULL CHECK (percibido > 0),
  percepcion_id uuid,                                                -- comprobante de percepción que lo incluye
  PRIMARY KEY (empresa_id, movimiento_id),
  FOREIGN KEY (empresa_id, movimiento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (empresa_id, percepcion_id) REFERENCES venta_percepcion(empresa_id, id)
);

CREATE TABLE venta_reversion (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  fecha_generacion date NOT NULL,
  correlativo integer NOT NULL CHECK (correlativo BETWEEN 1 AND 99999),
  fecha_referencia date NOT NULL CHECK (fecha_referencia <= fecha_generacion),   -- fecha de emisión de los comprobantes
  nombre text NOT NULL CHECK (nombre ~ '^[0-9]{11}-RR-[0-9]{8}-[0-9]{1,5}$'),
  xml bytea NOT NULL,
  resumen text NOT NULL CHECK (length(resumen) BETWEEN 20 AND 100),
  estado text NOT NULL CHECK (estado IN ('firmado','enviado','aceptado','observado','rechazado','excepcion','error')),
  ticket text CHECK (ticket ~ '^[0-9A-Za-z-]{1,40}$'),
  codigo text CHECK (codigo ~ '^[0-9]{1,4}$'),
  descripcion text CHECK (length(descripcion) <= 500),
  observaciones text[] NOT NULL DEFAULT '{}',
  cdr bytea,
  aplicada boolean NOT NULL DEFAULT false,
  intentos integer NOT NULL DEFAULT 0 CHECK (intentos >= 0),
  generado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  generado_por uuid NOT NULL REFERENCES usuario(id),
  enviado_en timestamptz,
  consultado_en timestamptz,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, fecha_generacion, correlativo),
  CHECK (estado <> 'enviado' OR ticket IS NOT NULL),
  CHECK (estado NOT IN ('aceptado','observado') OR cdr IS NOT NULL),
  CHECK (NOT aplicada OR estado IN ('aceptado','observado'))
);

CREATE TABLE venta_reversion_linea (
  empresa_id uuid NOT NULL,
  reversion_id uuid NOT NULL,
  linea smallint NOT NULL CHECK (linea BETWEEN 1 AND 500),
  retencion_id uuid,
  percepcion_id uuid,
  motivo text NOT NULL CHECK (length(btrim(motivo)) BETWEEN 1 AND 100),
  PRIMARY KEY (empresa_id, reversion_id, linea),
  UNIQUE (empresa_id, reversion_id, retencion_id),
  UNIQUE (empresa_id, reversion_id, percepcion_id),
  FOREIGN KEY (empresa_id, reversion_id) REFERENCES venta_reversion(empresa_id, id),
  FOREIGN KEY (empresa_id, retencion_id) REFERENCES venta_retencion(empresa_id, id),
  FOREIGN KEY (empresa_id, percepcion_id) REFERENCES venta_percepcion(empresa_id, id),
  CHECK ((retencion_id IS NULL) <> (percepcion_id IS NULL))
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['venta_percepcion','venta_percepcion_cobro','venta_reversion','venta_reversion_linea'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''ventas'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=ventas');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON venta_percepcion, venta_percepcion_cobro, venta_reversion, venta_reversion_linea TO nexia_app;
