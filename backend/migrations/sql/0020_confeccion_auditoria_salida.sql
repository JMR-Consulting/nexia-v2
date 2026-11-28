-- ============================================================================================================
-- v0.28 · Migración 0020 · NEXIA Confección: auditoría del cliente, salida de prendas y factura (fase 4, bloque 4.7; D-122)
-- Pablo (28/11): las prendas se aprueban recién con la auditoría del cliente conforme y después el cliente las recoge;
-- los descuentos del cliente por defectos se trasladan al costurero (P-67).
-- Auditoría: resultado aprobada u observada, con los defectos que encuentra el cliente leídos desde el cupón (quién lo
-- cosió) y, si el cliente descuenta, su importe, que la planilla descuenta al costurero en lugar de la tarifa del tramo.
-- Salida (documento GSC): solo con la auditoría aprobada; guía del taller o del cliente; prendas por color y talla sin
-- pasar de las útiles. Factura: comprobante de Ventas (registro) vinculado a la orden con sus prendas facturadas.
-- ============================================================================================================

CREATE TABLE conf_auditoria (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  numero smallint NOT NULL CHECK (numero >= 1),
  fecha date NOT NULL,
  auditor text NOT NULL CHECK (length(auditor) BETWEEN 1 AND 80),
  muestra integer NOT NULL CHECK (muestra > 0),
  resultado text NOT NULL CHECK (resultado IN ('aprobada','observada')),
  observacion text CHECK (length(observacion) BETWEEN 1 AND 300),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE (empresa_id, id), UNIQUE (empresa_id, orden_id, numero),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)
);

ALTER TABLE conf_defecto ADD COLUMN origen text NOT NULL DEFAULT 'interno' CHECK (origen IN ('interno','cliente')),
  ADD COLUMN importe_cliente numeric(12,2) CHECK (importe_cliente > 0),
  ADD COLUMN auditoria_id uuid,
  ADD CONSTRAINT conf_defecto_auditoria_fk FOREIGN KEY (empresa_id, auditoria_id) REFERENCES conf_auditoria(empresa_id, id),
  ADD CONSTRAINT conf_defecto_origen_coherente CHECK ((origen = 'cliente') = (auditoria_id IS NOT NULL) AND (importe_cliente IS NULL OR origen = 'cliente'));

CREATE TABLE conf_salida (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  guia text NOT NULL CHECK (guia ~ '^[A-Z0-9]{4}-[0-9]{1,8}$'),
  emisor text NOT NULL CHECK (emisor IN ('taller','cliente')),     -- quién emitió la guía de remisión de la salida
  fecha date NOT NULL,
  recibe text CHECK (length(recibe) BETWEEN 1 AND 80),              -- quien recoge por el cliente
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, orden_id, guia),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)
);

CREATE TABLE conf_salida_linea (
  empresa_id uuid NOT NULL,
  salida_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  color text NOT NULL,
  talla text NOT NULL,
  cantidad integer NOT NULL CHECK (cantidad > 0),
  PRIMARY KEY (empresa_id, salida_id, color, talla),
  FOREIGN KEY (empresa_id, salida_id) REFERENCES conf_salida(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, orden_id, color, talla) REFERENCES conf_orden_linea(empresa_id, documento_id, color, talla)
);

CREATE TABLE conf_orden_factura (
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  documento_id uuid NOT NULL,                                        -- comprobante de Ventas (D-013: se vincula por documento)
  prendas integer NOT NULL CHECK (prendas > 0),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['conf_auditoria','conf_salida','conf_salida_linea','conf_orden_factura'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''confeccion'')', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=confeccion');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  END LOOP;
END $$;
