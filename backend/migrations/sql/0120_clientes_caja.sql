-- ============================================================================================================
-- v1.28 · Migración 0120 · Clientes de la Caja del negocio y quiénes deben volver (D-265)
-- Pablo, 27/12, sobre el prototipo de la barbería: la app calcula cada cuánto viene cada cliente y arma el mensaje de WhatsApp para
-- invitarlo a volver; el negocio solo toca enviar. La venta puede llevar al cliente (opcional); el cliente tiene nombre y, si quiere,
-- su WhatsApp. Los días entre visitas salen de las ventas vigentes: se cuentan días con venta, no ventas.
-- ============================================================================================================
CREATE TABLE cjn_cliente (                                                  -- cliente del negocio al que se le puede escribir para que vuelva
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 60),
  telefono text CHECK (telefono ~ '^[1-9][0-9]{7,14}$'),                      -- WhatsApp con código de país (51…)
  activo boolean NOT NULL DEFAULT true,                                       -- desactivado no aparece entre los que deben volver
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, nombre)
);

ALTER TABLE cjn_movimiento ADD COLUMN cliente_id uuid;                      -- solo en ventas; opcional
ALTER TABLE cjn_movimiento ADD FOREIGN KEY (empresa_id, cliente_id) REFERENCES cjn_cliente(empresa_id, id);
ALTER TABLE cjn_movimiento ADD CHECK (cliente_id IS NULL OR tipo = 'venta');
CREATE INDEX cjn_movimiento_cliente ON cjn_movimiento (empresa_id, cliente_id, fecha) WHERE cliente_id IS NOT NULL;

ALTER TABLE cjn_cliente ENABLE ROW LEVEL SECURITY;
ALTER TABLE cjn_cliente FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON cjn_cliente USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON cjn_cliente FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('caja_negocio');
CREATE TRIGGER auditar_cjn_cliente AFTER INSERT OR UPDATE OR DELETE ON cjn_cliente FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE cjn_cliente IS 'capa=modulo;modulo=caja_negocio';
GRANT SELECT, INSERT, UPDATE ON cjn_cliente TO nexia_app;
