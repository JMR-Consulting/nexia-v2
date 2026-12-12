-- ============================================================================================================
-- v0.93 · Migración 0085 · Comercial y exportación C.5: drawback (D-208)
-- Restitución simplificada de derechos arancelarios: tasa vigente a la fecha de numeración de la solicitud (3 % del FOB en 2026),
-- tope del 50 % del costo de producción, US$ 20 millones de FOB por subpartida al año y 180 días hábiles desde el término del embarque.
-- Pablo (30/11 y 03/12): se reconoce al provisionarlo, cargo a la 16 y abono a la 75; la provisión nace con la solicitud numerada (propuesta
-- del 11/12, P-81). Las cuentas son las de la plantilla, editables por la empresa. La cuenta por cobrar a SUNAT pasa a la cartera de Tesorería,
-- que registra el abono en cuenta; la resolución que aprueba menos o rechaza ajusta la provisión y la cartera.
-- ============================================================================================================
CREATE TABLE com_drawback_tasa (                                         -- configuración: tasa de restitución por vigencia
  empresa_id uuid NOT NULL,
  desde date NOT NULL,
  tasa numeric(5,2) NOT NULL CHECK (tasa >= 0 AND tasa <= 100),
  norma text NOT NULL CHECK (length(norma) BETWEEN 3 AND 120),
  PRIMARY KEY (empresa_id, desde),
  FOREIGN KEY (empresa_id) REFERENCES empresa(id)
);

CREATE TABLE com_drawback (                                              -- solicitud de restitución numerada (documento SDR)
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  solicitud text NOT NULL CHECK (solicitud ~ '^[0-9A-Z-]{6,30}$'),       -- número de la solicitud en SUNAT
  fecha date NOT NULL,                                                   -- numeración de la solicitud: fija la tasa
  tasa numeric(5,2) NOT NULL,
  tipo_cambio numeric(8,4) NOT NULL CHECK (tipo_cambio > 0),
  estado text NOT NULL DEFAULT 'numerada' CHECK (estado IN ('numerada','aprobada','rechazada')),
  resolucion text CHECK (length(resolucion) BETWEEN 3 AND 60),
  fecha_resolucion date,
  aprobado numeric(14,2) CHECK (aprobado >= 0),                          -- US$ aprobados
  ajuste_id uuid,                                                        -- documento RDB del ajuste, si aprobó menos o rechazó
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, solicitud),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, ajuste_id) REFERENCES documento(empresa_id, id),
  CHECK ((estado = 'numerada') = (fecha_resolucion IS NULL AND resolucion IS NULL AND aprobado IS NULL)),
  CHECK (fecha_resolucion IS NULL OR fecha_resolucion >= fecha)
);

CREATE TABLE com_drawback_linea (                                        -- un embarque por línea
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  embarque_id uuid NOT NULL,
  subpartida char(10) NOT NULL CHECK (subpartida ~ '^[0-9]{10}$'),
  fob numeric(14,2) NOT NULL CHECK (fob > 0),                            -- US$
  costo_produccion numeric(14,2) NOT NULL CHECK (costo_produccion > 0),  -- US$, para el tope del 50 %
  insumo text NOT NULL CHECK (length(insumo) BETWEEN 6 AND 120),         -- sustento del insumo importado (DAM de importación, factura)
  restitucion numeric(14,2) NOT NULL CHECK (restitucion >= 0),           -- US$
  PRIMARY KEY (empresa_id, documento_id, embarque_id),
  UNIQUE (empresa_id, embarque_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES com_drawback(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, embarque_id) REFERENCES com_embarque(empresa_id, documento_id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['com_drawback_tasa','com_drawback','com_drawback_linea'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    IF t <> 'com_drawback_tasa' THEN
      EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''comercial'')', t);
    END IF;
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS ''capa=modulo;modulo=comercial''', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
CREATE TRIGGER config_sensible BEFORE INSERT OR UPDATE OR DELETE ON com_drawback_tasa FOR EACH ROW EXECUTE FUNCTION tg_config_sensible('comercial.pedido.registrar');
GRANT SELECT, INSERT ON com_drawback_tasa, com_drawback_linea TO nexia_app;
GRANT SELECT, INSERT, UPDATE ON com_drawback TO nexia_app;

-- la cuenta por cobrar del drawback va a la cartera de Tesorería con el número del documento como identificador (la resolución la referencia)
ALTER TABLE tes_documento DROP CONSTRAINT tes_documento_clase_check;
ALTER TABLE tes_documento ADD CONSTRAINT tes_documento_clase_check CHECK (clase IN ('comprobante','remuneracion','destajo','recibo_simple','gratificacion','cts','drawback'));
ALTER TABLE tes_documento DROP CONSTRAINT tes_documento_clase_coherente,
  ADD CONSTRAINT tes_documento_clase_coherente CHECK (clase IN ('comprobante','drawback') OR (signo = 1 AND referencia_id IS NULL AND NOT honorarios));
