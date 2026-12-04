-- ============================================================================================================
-- v0.76 · Migración 0068 · NEXIA Manufactura: paquetes por color y talla y su envío al taller (D-182)
-- Levantamiento del 03/12 en el ERP de referencia (O/P 25405): la orden se habilita en paquetes de unas 30 prendas por talla, con la
-- numeración inicial y final de las prendas, la fecha de habilitado y la partida de tela; cada paquete viaja al taller con la orden de
-- servicio y vuelve con sus prendas buenas, de segunda y la merma. Avanza P-86 (numeración de paquetes) y P-92 (b). Los totales siguen en el
-- parte de avance de la etapa (D-161): el envío y la devolución de paquetes generan ese parte, no lo duplican.
-- ============================================================================================================
CREATE TABLE mfg_paquete (                                                  -- paquete habilitado de la OP
  empresa_id uuid NOT NULL,
  op_id uuid NOT NULL,
  numero integer NOT NULL CHECK (numero BETWEEN 1 AND 9999),
  color text NOT NULL,
  talla text NOT NULL,
  desde integer NOT NULL CHECK (desde >= 1),                                 -- numeración de las prendas dentro de la OP
  hasta integer NOT NULL,
  cantidad integer NOT NULL,
  partida text CHECK (partida ~ '^[A-Z0-9-]{1,20}$'),                       -- partida de la tela
  fecha date NOT NULL,                                                       -- habilitado
  PRIMARY KEY (empresa_id, op_id, numero),
  UNIQUE (empresa_id, op_id, desde),
  FOREIGN KEY (empresa_id, op_id, color, talla) REFERENCES mfg_op_talla(empresa_id, op_id, color, talla),
  CHECK (hasta >= desde AND cantidad = hasta - desde + 1)
);
CREATE TABLE mfg_paquete_taller (                                           -- el paquete en el taller de una orden de servicio
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  op_id uuid NOT NULL,
  numero integer NOT NULL,
  envio_id uuid NOT NULL,                                                    -- el parte de avance que lo hizo entrar a la etapa
  devolucion_id uuid,                                                        -- el parte de avance de su vuelta
  buenas integer CHECK (buenas >= 0),
  segunda integer CHECK (segunda >= 0),
  merma integer CHECK (merma >= 0),
  PRIMARY KEY (empresa_id, orden_id, numero),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES mfg_orden_servicio(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, op_id, numero) REFERENCES mfg_paquete(empresa_id, op_id, numero),
  FOREIGN KEY (empresa_id, envio_id) REFERENCES mfg_avance(empresa_id, id),
  FOREIGN KEY (empresa_id, devolucion_id) REFERENCES mfg_avance(empresa_id, id),
  CHECK ((devolucion_id IS NULL) = (buenas IS NULL) AND (buenas IS NULL) = (segunda IS NULL) AND (segunda IS NULL) = (merma IS NULL))
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['mfg_paquete','mfg_paquete_taller'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''manufactura'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=manufactura');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, DELETE ON mfg_paquete TO nexia_app;
GRANT SELECT, INSERT, UPDATE ON mfg_paquete_taller TO nexia_app;
