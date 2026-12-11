-- ============================================================================================================
-- v0.91 · Migración 0083 · NEXIA Activo fijo AF.2: mejoras, traslados, bajas y ventas del bien (D-206)
-- Pablo, 11/12: «ingresa y avanza». Cada movimiento es un documento MAF con su historial en el bien:
-- - mejora: suma al costo (y puede alargar la vida útil); la depreciación que falta se reparte prospectivamente (NIC 16). La compra de la
--   mejora se registra en Compras con el rubro del activo, así que no lleva asiento aquí.
-- - traslado: cambia el centro de costo o la ubicación; la depreciación siguiente va al nuevo centro.
-- - baja y venta: retiran el bien con asiento: cargo depreciación acumulada (39) y costo neto (655141) contra el costo (33). En la venta
--   el ingreso y el IGV se facturan en Ventas; aquí queda el precio y el comprobante como referencia.
-- ============================================================================================================
CREATE TABLE af_movimiento (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  activo_id uuid NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('mejora','traslado','baja','venta')),
  fecha date NOT NULL,
  importe numeric(18,2) CHECK (importe > 0),                                  -- mejora: su costo; venta: el precio sin IGV
  comprobante text CHECK (length(comprobante) BETWEEN 3 AND 40),
  motivo text NOT NULL CHECK (length(motivo) BETWEEN 3 AND 200),
  vida_util_meses int CHECK (vida_util_meses BETWEEN 1 AND 1200),             -- mejora que alarga la vida útil (total desde el inicio)
  centro_costo_anterior_id uuid,
  centro_costo_id uuid,
  ubicacion_anterior text,
  ubicacion text CHECK (length(ubicacion) BETWEEN 2 AND 80),
  costo numeric(18,2) NOT NULL CHECK (costo > 0),                             -- costo del bien después del movimiento
  acumulada numeric(18,2) NOT NULL CHECK (acumulada >= 0),                    -- depreciación contable acumulada a la fecha
  tributaria_acumulada numeric(18,2) NOT NULL CHECK (tributaria_acumulada >= 0),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, activo_id) REFERENCES af_activo(empresa_id, id),
  FOREIGN KEY (empresa_id, centro_costo_anterior_id) REFERENCES centro_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id),
  CHECK ((tipo IN ('mejora','venta')) = (importe IS NOT NULL)),
  CHECK (tipo = 'mejora' OR vida_util_meses IS NULL),
  CHECK (tipo = 'traslado' OR (centro_costo_id IS NULL AND ubicacion IS NULL AND centro_costo_anterior_id IS NULL AND ubicacion_anterior IS NULL)),
  CHECK (tipo <> 'traslado' OR centro_costo_id IS NOT NULL OR ubicacion IS NOT NULL)
);
CREATE INDEX af_movimiento_activo ON af_movimiento (empresa_id, activo_id, fecha);
ALTER TABLE af_movimiento ENABLE ROW LEVEL SECURITY;
ALTER TABLE af_movimiento FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON af_movimiento USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON af_movimiento FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('activo_fijo');
CREATE TRIGGER auditar_af_movimiento AFTER INSERT OR UPDATE OR DELETE ON af_movimiento FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE af_movimiento IS 'capa=modulo;modulo=activo_fijo';
GRANT SELECT ON af_movimiento TO nexia_motor;
GRANT SELECT, INSERT ON af_movimiento TO nexia_app;
ALTER TABLE af_activo ADD COLUMN retiro date;                                 -- fecha de la baja o la venta
ALTER TABLE af_activo ADD CONSTRAINT af_activo_retiro CHECK ((estado = 'activo') = (retiro IS NULL));
