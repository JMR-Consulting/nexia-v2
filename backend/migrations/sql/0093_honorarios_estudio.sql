-- ============================================================================================================
-- v1.01 · Migración 0093 · Cobranzas y detracciones de los honorarios del estudio (D-218)
-- El estudio factura sus honorarios en Ventas y los cobra en Tesorería. Suscrito a sus eventos, el módulo Estudio guarda por comprobante
-- lo facturado a cada cliente, lo cobrado y la detracción (12 % de los servicios contables) esperada y depositada, sin leer sus tablas.
-- ============================================================================================================
CREATE TABLE est_honorario (                                              -- comprobante de honorarios emitido a un cliente del estudio
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,                                            -- documento de Ventas
  tercero_id uuid NOT NULL,
  comprobante text NOT NULL CHECK (length(comprobante) BETWEEN 3 AND 20),
  fecha date NOT NULL,
  vencimiento date,
  moneda char(3) NOT NULL CHECK (moneda IN ('PEN','USD')),
  importe numeric(14,2) NOT NULL CHECK (importe <> 0),                   -- negativo: nota de crédito
  referencia_id uuid,                                                    -- comprobante que modifica la nota de crédito
  detraccion numeric(14,2) NOT NULL DEFAULT 0 CHECK (detraccion >= 0),
  cobrado numeric(14,2) NOT NULL DEFAULT 0 CHECK (cobrado >= 0),         -- lo cancelado en Tesorería, detracción incluida
  detraccion_cobrada numeric(14,2) NOT NULL DEFAULT 0 CHECK (detraccion_cobrada >= 0),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES est_cliente(empresa_id, tercero_id)
);
ALTER TABLE est_honorario ENABLE ROW LEVEL SECURITY;
ALTER TABLE est_honorario FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON est_honorario USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON est_honorario FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('estudio');
CREATE TRIGGER auditar_est_honorario AFTER INSERT OR UPDATE OR DELETE ON est_honorario FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE est_honorario IS 'capa=modulo;modulo=estudio';
GRANT SELECT, INSERT, UPDATE ON est_honorario TO nexia_app;
GRANT SELECT ON est_honorario TO nexia_motor;
