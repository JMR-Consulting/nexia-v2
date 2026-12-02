-- ============================================================================================================
-- v0.67 · Migración 0059 · Comercial: cajas listas de Manufactura para el packing list (D-170)
-- Cuando Acabado de Manufactura empaca la OP de un estilo del pedido, avisa por evento con todas sus cajas (D-167). Comercial las guarda por
-- pedido y estilo, sin leer tablas de Manufactura (D-013), y las propone para el próximo packing list descontando lo ya embarcado.
-- ============================================================================================================
CREATE TABLE com_caja_lista (
  empresa_id uuid NOT NULL,
  pedido_id uuid NOT NULL,
  estilo text NOT NULL,
  orden text,                                                               -- OP de Manufactura que las empacó
  desde integer NOT NULL CHECK (desde >= 1),
  hasta integer NOT NULL CHECK (hasta BETWEEN desde AND 99999),
  color text NOT NULL,
  talla text NOT NULL,
  prendas_caja integer NOT NULL CHECK (prendas_caja BETWEEN 1 AND 10000),
  peso_neto numeric(9,3) NOT NULL CHECK (peso_neto > 0),
  peso_bruto numeric(9,3) NOT NULL CHECK (peso_bruto >= peso_neto),
  largo numeric(6,1) NOT NULL CHECK (largo > 0),
  ancho numeric(6,1) NOT NULL CHECK (ancho > 0),
  alto numeric(6,1) NOT NULL CHECK (alto > 0),
  PRIMARY KEY (empresa_id, pedido_id, estilo, desde),
  FOREIGN KEY (empresa_id, pedido_id) REFERENCES com_pedido(empresa_id, documento_id)
);
ALTER TABLE com_caja_lista ENABLE ROW LEVEL SECURITY;
ALTER TABLE com_caja_lista FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON com_caja_lista USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON com_caja_lista FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('comercial');
CREATE TRIGGER auditar_com_caja_lista AFTER INSERT OR UPDATE OR DELETE ON com_caja_lista FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE com_caja_lista IS 'capa=modulo;modulo=comercial';
GRANT SELECT ON com_caja_lista TO nexia_motor;
GRANT SELECT, INSERT, DELETE ON com_caja_lista TO nexia_app;
