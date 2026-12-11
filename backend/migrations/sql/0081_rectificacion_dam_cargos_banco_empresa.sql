-- ============================================================================================================
-- v0.89 · Migración 0081 · Rectificación de la DAM por notas de exportación (D-201)
-- La nota de crédito o débito sobre una factura de exportación cambia el valor declarado en la DAM del embarque. Ventas avisa por evento;
-- Comercial la anota contra el embarque y controla su rectificación ante Aduanas con un plazo interno, sin leer las tablas de Ventas (D-013).
-- Causa de las multas de SUNAT a exportadores: la nota se emitió y nadie pidió la rectificación de la DAM.
-- ============================================================================================================
CREATE TABLE com_dam_rectificacion (
  empresa_id uuid NOT NULL,
  nota_id uuid NOT NULL,                                                    -- documento de la nota de crédito o débito en Ventas
  embarque_id uuid NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('07','08')),                           -- 07 nota de crédito (baja el valor), 08 nota de débito (lo sube)
  comprobante text NOT NULL CHECK (length(comprobante) BETWEEN 3 AND 30),   -- serie-número de la nota
  factura text NOT NULL CHECK (length(factura) BETWEEN 3 AND 30),           -- serie-número de la factura de exportación que modifica
  fecha date NOT NULL,                                                      -- emisión de la nota
  motivo text NOT NULL CHECK (length(motivo) BETWEEN 1 AND 2),              -- catálogo 09 o 10 de SUNAT
  moneda char(3) NOT NULL,
  importe numeric(18,2) NOT NULL CHECK (importe > 0),
  limite date NOT NULL,                                                     -- plazo interno para pedir la rectificación
  estado text NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente','solicitada','rectificada')),
  solicitada date,                                                          -- Exportaciones pidió la rectificación al agente de aduana
  expediente text CHECK (length(expediente) BETWEEN 3 AND 40),              -- número de la solicitud o del expediente de rectificación
  rectificada date,                                                         -- Aduanas aceptó la rectificación
  PRIMARY KEY (empresa_id, nota_id),
  FOREIGN KEY (empresa_id, nota_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, embarque_id) REFERENCES com_embarque(empresa_id, documento_id),
  CHECK (limite >= fecha),
  CHECK ((estado = 'pendiente') = (solicitada IS NULL AND rectificada IS NULL)),
  CHECK (estado <> 'solicitada' OR (solicitada IS NOT NULL AND rectificada IS NULL)),
  CHECK (estado <> 'rectificada' OR rectificada IS NOT NULL),
  CHECK (solicitada IS NULL OR solicitada >= fecha),
  CHECK (rectificada IS NULL OR rectificada >= coalesce(solicitada, fecha))
);
CREATE INDEX com_dam_rectificacion_embarque ON com_dam_rectificacion (empresa_id, embarque_id);
ALTER TABLE com_dam_rectificacion ENABLE ROW LEVEL SECURITY;
ALTER TABLE com_dam_rectificacion FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON com_dam_rectificacion USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON com_dam_rectificacion FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('comercial');
CREATE TRIGGER auditar_com_dam_rectificacion AFTER INSERT OR UPDATE OR DELETE ON com_dam_rectificacion FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE com_dam_rectificacion IS 'capa=modulo;modulo=comercial';
GRANT SELECT ON com_dam_rectificacion TO nexia_motor;
GRANT SELECT, INSERT, UPDATE ON com_dam_rectificacion TO nexia_app;

-- ============================================================================================================
-- Datos generales de la empresa en el núcleo (D-202)
-- Domicilio fiscal, representante legal, régimen tributario, actividad y contacto se registran una sola vez en «Datos de la empresa» y los
-- usan todos los módulos (contratos de Planillas, documentos impresos). El domicilio y el representante salen del perfil laboral de Planillas
-- (una tabla por concepto): se copian aquí y se quitan de pla_perfil.
-- ============================================================================================================
CREATE TABLE empresa_perfil (
  empresa_id uuid PRIMARY KEY REFERENCES empresa(id),
  nombre_comercial text CHECK (length(nombre_comercial) BETWEEN 1 AND 150),
  domicilio text NOT NULL CHECK (length(domicilio) BETWEEN 5 AND 200),     -- domicilio fiscal
  ubigeo char(6) CHECK (ubigeo ~ '^[0-9]{6}$'),
  regimen_tributario text CHECK (regimen_tributario IN ('general','mype','especial')),   -- régimen del impuesto a la renta
  ciiu char(4) CHECK (ciiu ~ '^[0-9]{4}$'),                                -- actividad económica principal (CIIU rev. 4)
  representante text NOT NULL CHECK (length(representante) BETWEEN 3 AND 150),
  representante_documento text NOT NULL CHECK (representante_documento ~ '^[0-9A-Z]{8,12}$'),
  representante_cargo text NOT NULL CHECK (length(representante_cargo) BETWEEN 3 AND 80),
  telefono text CHECK (telefono ~ '^[0-9+() -]{6,20}$'),
  correo text CHECK (correo ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' AND length(correo) <= 120),
  actualizado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  actualizado_por uuid REFERENCES usuario(id)                              -- nulo en lo copiado del perfil laboral
);
INSERT INTO empresa_perfil (empresa_id, domicilio, representante, representante_documento, representante_cargo, actualizado_en)
  SELECT empresa_id, domicilio, representante, representante_documento, representante_cargo, actualizado_en FROM pla_perfil;
ALTER TABLE pla_perfil DROP COLUMN domicilio, DROP COLUMN representante, DROP COLUMN representante_documento, DROP COLUMN representante_cargo;
ALTER TABLE empresa_perfil ENABLE ROW LEVEL SECURITY;
ALTER TABLE empresa_perfil FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON empresa_perfil USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER config_sensible BEFORE INSERT OR UPDATE OR DELETE ON empresa_perfil FOR EACH ROW EXECUTE FUNCTION tg_config_sensible('nucleo.maestro.administrar');
CREATE TRIGGER auditar_empresa_perfil AFTER INSERT OR UPDATE OR DELETE ON empresa_perfil FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE empresa_perfil IS 'capa=nucleo;modulo=nucleo';
GRANT SELECT ON empresa_perfil TO nexia_motor;
GRANT SELECT, INSERT, UPDATE ON empresa_perfil TO nexia_app;

-- ============================================================================================================
-- Cargos y abonos del banco registrados desde la conciliación (D-203)
-- Las líneas del extracto que la empresa no tiene registradas (comisiones y portes, ITF, intereses) se registran con un clic: generan un
-- movimiento de Tesorería en la cuenta (documento MBA, sin comprobante que cancelar), su asiento y quedan conciliadas («registrada»).
-- ============================================================================================================
ALTER TABLE tes_movimiento ALTER COLUMN cancelado_id DROP NOT NULL;
ALTER TABLE tes_movimiento DROP CONSTRAINT tes_movimiento_concepto_check;
ALTER TABLE tes_movimiento ADD CONSTRAINT tes_movimiento_concepto_check CHECK (concepto IN ('cancelacion','detraccion','comision','itf','interes'));
ALTER TABLE tes_movimiento ADD CONSTRAINT tes_movimiento_cancela_comprobante CHECK ((concepto IN ('cancelacion','detraccion')) = (cancelado_id IS NOT NULL));
ALTER TABLE tes_movimiento ADD CONSTRAINT tes_movimiento_cargo_banco CHECK (concepto NOT IN ('comision','itf') OR tipo = 'pago');
ALTER TABLE tes_extracto_linea DROP CONSTRAINT tes_extracto_linea_forma_check;
ALTER TABLE tes_extracto_linea ADD CONSTRAINT tes_extracto_linea_forma_check CHECK (forma IN ('automatica','manual','registrada'));
COMMENT ON COLUMN tes_movimiento.cancelado_id IS 'comprobante que cancela; nulo en los cargos y abonos del banco (comisión, ITF, interés, D-203)';
