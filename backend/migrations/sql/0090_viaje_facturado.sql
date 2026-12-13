-- ============================================================================================================
-- v0.98 · Migración 0090 · Margen del viaje contra el flete facturado (D-215)
-- La línea del comprobante de venta puede señalar el objeto de costo del servicio prestado (el viaje). Ventas lo informa en su evento y
-- Transporte, suscrito, guarda lo facturado por viaje y comprobante (la nota de crédito resta), sin leer las tablas de Ventas.
-- ============================================================================================================
ALTER TABLE venta_linea ADD COLUMN objeto_costo_id uuid;                 -- servicio prestado para el objeto de costo (viaje, orden)
ALTER TABLE venta_linea ADD CONSTRAINT venta_linea_objeto_fk FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id);

CREATE TABLE trp_viaje_factura (                                          -- flete facturado del viaje por comprobante, en soles sin IGV
  empresa_id uuid NOT NULL,
  viaje_id uuid NOT NULL,
  comprobante_id uuid NOT NULL,                                          -- documento de Ventas
  comprobante text NOT NULL CHECK (length(comprobante) BETWEEN 3 AND 20),
  fecha date NOT NULL,
  importe numeric(14,2) NOT NULL CHECK (importe <> 0),                   -- negativo: nota de crédito
  PRIMARY KEY (empresa_id, viaje_id, comprobante_id),
  FOREIGN KEY (empresa_id, viaje_id) REFERENCES trp_viaje(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, comprobante_id) REFERENCES documento(empresa_id, id)
);
ALTER TABLE trp_viaje_factura ENABLE ROW LEVEL SECURITY;
ALTER TABLE trp_viaje_factura FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON trp_viaje_factura USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON trp_viaje_factura FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('transporte');
CREATE TRIGGER auditar_trp_viaje_factura AFTER INSERT OR UPDATE OR DELETE ON trp_viaje_factura FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE trp_viaje_factura IS 'capa=modulo;modulo=transporte';
GRANT SELECT, INSERT ON trp_viaje_factura TO nexia_app;
GRANT SELECT ON trp_viaje_factura TO nexia_motor;
