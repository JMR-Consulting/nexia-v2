-- ============================================================================================================
-- v0.75 · Migración 0067 · NEXIA Manufactura: orden de servicio al taller y tabla de descuentos (D-181)
-- Levantamiento del 03/12 en el ERP de referencia: al taller se le emite una orden de servicio (proveedor con RUC, servicio, precio por
-- prenda en soles o dólares, condición de pago, lugar y fechas de entrega, detalle por color y talla) con cláusulas impresas y una tabla de
-- descuentos: faltantes al precio FOB, montos por prenda (manchas leves, de aceite o grasa) y tolerancia de prendas falladas (1 %), cuyo
-- exceso se cobra. Pablo, 03/12: el descuento se aplica rebajando la factura del taller; la tabla de la orden es la genérica y la empresa
-- puede tener más tipos. La factura del taller llega de Compras por evento (D-013) y se controla contra lo liquidado.
-- ============================================================================================================
CREATE TABLE mfg_descuento_taller (                                         -- tabla de descuentos al taller de la empresa
  empresa_id uuid NOT NULL,
  codigo text NOT NULL CHECK (codigo ~ '^[A-Z0-9_]{2,15}$'),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),
  base text NOT NULL CHECK (base IN ('prenda','fob')),                       -- monto fijo por prenda o el precio FOB de la orden
  valor numeric(12,4) CHECK (valor > 0),
  moneda char(3) CHECK (moneda IN ('PEN','USD')),
  con_tolerancia boolean NOT NULL DEFAULT false,                             -- solo se cobra lo que pasa la tolerancia de la orden
  PRIMARY KEY (empresa_id, codigo),
  CHECK ((base = 'prenda') = (valor IS NOT NULL AND moneda IS NOT NULL))
);
CREATE TABLE mfg_clausula_taller (                                          -- cláusulas que se imprimen en la orden de servicio
  empresa_id uuid NOT NULL,
  orden integer NOT NULL CHECK (orden BETWEEN 1 AND 30),
  texto text NOT NULL CHECK (length(texto) BETWEEN 5 AND 300),
  PRIMARY KEY (empresa_id, orden)
);
CREATE TABLE mfg_orden_servicio (                                           -- la orden de servicio al taller de una etapa de la OP
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  op_id uuid NOT NULL,
  etapa text NOT NULL,
  tercero_id uuid NOT NULL,                                                  -- el taller de la ruta de la OP
  fecha date NOT NULL,
  servicio text NOT NULL CHECK (length(servicio) BETWEEN 3 AND 80),
  moneda char(3) NOT NULL CHECK (moneda IN ('PEN','USD')),
  precio numeric(12,4) NOT NULL CHECK (precio > 0),                        -- por prenda, sin IGV
  precio_fob numeric(12,4) CHECK (precio_fob > 0),                         -- por prenda, para cobrar faltantes
  tolerancia numeric(5,2) NOT NULL DEFAULT 1 CHECK (tolerancia >= 0 AND tolerancia < 100),   -- % de prendas falladas que no se cobran
  condicion_pago text NOT NULL CHECK (length(condicion_pago) BETWEEN 3 AND 60),
  lugar_entrega text NOT NULL CHECK (length(lugar_entrega) BETWEEN 3 AND 120),
  entrega_desde date NOT NULL,
  entrega_hasta date NOT NULL,
  observacion text CHECK (length(observacion) BETWEEN 2 AND 200),
  estado text NOT NULL DEFAULT 'emitida' CHECK (estado IN ('emitida','liquidada','anulada')),
  motivo_anulacion text CHECK (length(motivo_anulacion) BETWEEN 3 AND 300),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, op_id, etapa) REFERENCES mfg_op_etapa(empresa_id, op_id, etapa),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK (entrega_hasta >= entrega_desde AND entrega_desde >= fecha),
  CHECK ((estado = 'anulada') = (motivo_anulacion IS NOT NULL))
);
CREATE UNIQUE INDEX mfg_orden_servicio_vigente ON mfg_orden_servicio (empresa_id, op_id, etapa) WHERE estado <> 'anulada';
CREATE TABLE mfg_orden_servicio_liquidacion (                               -- lo que se le paga al taller: la factura viene rebajada
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  fecha date NOT NULL,
  enviadas numeric(14,3) NOT NULL CHECK (enviadas > 0),
  recibidas numeric(14,3) NOT NULL CHECK (recibidas >= 0),                  -- buenas y de segunda
  bruto numeric(14,2) NOT NULL CHECK (bruto >= 0),
  descuentos numeric(14,2) NOT NULL CHECK (descuentos >= 0),
  neto numeric(14,2) NOT NULL CHECK (neto >= 0),
  PRIMARY KEY (empresa_id, orden_id),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES mfg_orden_servicio(empresa_id, documento_id),
  CHECK (neto = bruto - descuentos)
);
CREATE TABLE mfg_orden_servicio_descuento (                                 -- cada descuento aplicado en la liquidación
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  codigo text NOT NULL,
  nombre text NOT NULL,
  cantidad integer NOT NULL CHECK (cantidad > 0),                            -- prendas observadas
  cobradas integer NOT NULL CHECK (cobradas >= 0 AND cobradas <= cantidad), -- las que pasan la tolerancia
  valor numeric(12,4) NOT NULL CHECK (valor > 0),                           -- por prenda, en la moneda de la orden
  importe numeric(14,2) NOT NULL CHECK (importe >= 0),
  PRIMARY KEY (empresa_id, orden_id, codigo),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES mfg_orden_servicio_liquidacion(empresa_id, orden_id)
);
CREATE TABLE mfg_orden_servicio_factura (                                   -- la factura del taller, como llegó de Compras
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,                                                -- el comprobante de compra
  linea integer NOT NULL,
  orden_id uuid NOT NULL,
  comprobante text NOT NULL,
  fecha date NOT NULL,
  moneda char(3) NOT NULL CHECK (moneda IN ('PEN','USD')),
  importe numeric(14,2) NOT NULL,                                            -- en la moneda del comprobante, sin IGV
  PRIMARY KEY (empresa_id, documento_id, linea),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES mfg_orden_servicio(empresa_id, documento_id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['mfg_descuento_taller','mfg_clausula_taller','mfg_orden_servicio','mfg_orden_servicio_liquidacion','mfg_orden_servicio_descuento',
                           'mfg_orden_servicio_factura'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''manufactura'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=manufactura');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE, DELETE ON mfg_descuento_taller, mfg_clausula_taller TO nexia_app;
GRANT SELECT, INSERT, UPDATE ON mfg_orden_servicio TO nexia_app;
GRANT SELECT, INSERT ON mfg_orden_servicio_liquidacion, mfg_orden_servicio_descuento, mfg_orden_servicio_factura TO nexia_app;
