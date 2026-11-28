-- ============================================================================================================
-- v0.20 · Migración 0012 · NEXIA Confección: orden de servicio y cotizador (fase 4, bloque 4.2; D-114)
-- Parámetros del taller para cotizar (costo minuto, eficiencia esperada, margen objetivo). Orden de servicio del cliente:
-- documento de la plataforma (numeración OSC), modelo, precio por prenda sin IGV, fechas, matriz talla × color y una
-- foto de la cotización al registrarla (minutos, destajo y costo por prenda), para comparar luego con el costo real.
-- Cada orden es su objeto de costo (tipo orden_recibida, D-043/D-044): ahí se acumulará su costo (bloque 4.7).
-- ============================================================================================================

CREATE TABLE conf_parametro (
  empresa_id uuid PRIMARY KEY REFERENCES empresa(id),
  costo_minuto numeric(10,4) NOT NULL CHECK (costo_minuto > 0),       -- soles por minuto de la planta (mano de obra + gastos)
  eficiencia numeric(5,2) NOT NULL CHECK (eficiencia > 0 AND eficiencia <= 100),   -- % de los minutos estándar que se logra
  margen numeric(5,2) NOT NULL CHECK (margen >= 0 AND margen < 100),               -- % objetivo sobre el precio
  actualizado_en timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE conf_orden (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  cliente_id uuid NOT NULL,
  modelo_id uuid NOT NULL,
  referencia text CHECK (length(referencia) BETWEEN 1 AND 60),     -- pedido u orden de compra del cliente
  precio numeric(12,4) NOT NULL CHECK (precio > 0),                 -- soles por prenda, sin IGV
  fecha_recepcion date NOT NULL,
  fecha_entrega date NOT NULL CHECK (fecha_entrega >= fecha_recepcion),
  estado text NOT NULL DEFAULT 'registrada' CHECK (estado IN ('registrada','en_proceso','despachada','cerrada','anulada')),
  objeto_costo_id uuid NOT NULL,
  minutos_prenda numeric(10,3) NOT NULL CHECK (minutos_prenda > 0),  -- de la ruta del modelo al registrar
  destajo_prenda numeric(12,4) NOT NULL CHECK (destajo_prenda >= 0),
  costo_minuto numeric(10,4) NOT NULL CHECK (costo_minuto > 0),
  eficiencia numeric(5,2) NOT NULL,
  costo_prenda numeric(12,4) NOT NULL,                               -- minutos ÷ eficiencia × costo minuto
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (empresa_id, modelo_id) REFERENCES conf_modelo(empresa_id, id),
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id)
);

CREATE TABLE conf_orden_linea (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  color text NOT NULL CHECK (length(color) BETWEEN 1 AND 40),
  talla text NOT NULL CHECK (length(talla) BETWEEN 1 AND 8),
  cantidad integer NOT NULL CHECK (cantidad > 0),
  PRIMARY KEY (empresa_id, documento_id, color, talla),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES conf_orden(empresa_id, documento_id)
);

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['conf_parametro','conf_orden','conf_orden_linea'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''confeccion'')', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=confeccion');
  END LOOP;
END $$;
CREATE TRIGGER config_sensible BEFORE INSERT OR UPDATE OR DELETE ON conf_parametro FOR EACH ROW EXECUTE FUNCTION tg_config_sensible('confeccion.maestro.administrar');
CREATE TRIGGER auditar_conf_parametro AFTER INSERT OR UPDATE ON conf_parametro FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_conf_orden AFTER INSERT OR UPDATE ON conf_orden FOR EACH ROW EXECUTE FUNCTION tg_auditar();

INSERT INTO permiso VALUES ('confeccion.orden.registrar','confeccion','Registrar órdenes de servicio del taller',false);
