-- ============================================================================================================
-- v0.65 · Migración 0057 · NEXIA Manufactura: la OP desde el pedido de Comercial (D-167)
-- Lo que Comercial manda a producir de un pedido llega a Manufactura por evento como requerimiento por estilo, con sus colores, tallas y
-- cantidades (como en Costura, D-147). Desde el requerimiento se abre la OP con la cantidad, la entrega y la distribución por color y talla del
-- pedido. Sin leer tablas de Comercial (D-013): el pedido se guarda por su id y número.
-- ============================================================================================================
CREATE TABLE mfg_requerimiento (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  evento_id uuid NOT NULL,
  pedido_id uuid NOT NULL,                                                  -- documento del pedido en Comercial
  pedido text NOT NULL,
  po text,
  cliente_id uuid,
  estilo text NOT NULL,
  descripcion text NOT NULL,
  destino text NOT NULL CHECK (destino IN ('planta','tercero')),
  entrega date NOT NULL,
  lineas jsonb NOT NULL,                                                    -- [{color, talla, cantidad}]
  op_id uuid,
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, evento_id),
  UNIQUE (empresa_id, op_id),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id)
);
ALTER TABLE mfg_requerimiento ENABLE ROW LEVEL SECURITY;
ALTER TABLE mfg_requerimiento FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON mfg_requerimiento USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON mfg_requerimiento FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('manufactura');
CREATE TRIGGER auditar_mfg_requerimiento AFTER INSERT OR UPDATE OR DELETE ON mfg_requerimiento FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE mfg_requerimiento IS 'capa=modulo;modulo=manufactura';
GRANT SELECT ON mfg_requerimiento TO nexia_motor;
GRANT SELECT, INSERT, UPDATE ON mfg_requerimiento TO nexia_app;
