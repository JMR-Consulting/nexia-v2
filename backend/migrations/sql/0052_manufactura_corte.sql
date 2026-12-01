-- ============================================================================================================
-- v0.60 · Migración 0052 · NEXIA Manufactura M.3: la orden de corte (D-162)
-- La orden de corte nace de la OP con su número de tizado. Por cada componente (cuerpo, manga, cuello…) lleva la tela, la partida de donde
-- viene y los kilos programados; el almacén atiende la tela con un vale que la carga a la OP (kárdex y libro de costos). En el corte se
-- registran los tendidos (kilos, paños, largo, ancho y piezas por paño) y las mermas por tipo: retazos, puntas, entrecortes, tela fallada y
-- la devolución de primera y de segunda. Lo atendido que no queda explicado por tendidos y mermas es la merma invisible del corte.
-- ============================================================================================================
CREATE TABLE mfg_corte (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  op_id uuid NOT NULL,
  tizado text NOT NULL CHECK (tizado ~ '^[0-9]{3}$'),                        -- 001, 002… dentro de la OP
  fecha date NOT NULL,
  prendas integer CHECK (prendas > 0),                                       -- prendas programadas en el tizado
  estado text NOT NULL DEFAULT 'abierta' CHECK (estado IN ('abierta','cerrada')),
  cierre date,
  observacion text CHECK (length(observacion) BETWEEN 2 AND 200),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, op_id, tizado),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, op_id) REFERENCES mfg_op(empresa_id, documento_id),
  CHECK ((estado = 'cerrada') = (cierre IS NOT NULL)),
  CHECK (cierre IS NULL OR cierre >= fecha)
);
CREATE TABLE mfg_corte_tela (                                                -- tela requerida por componente
  empresa_id uuid NOT NULL,
  corte_id uuid NOT NULL,
  linea integer NOT NULL CHECK (linea BETWEEN 1 AND 20),
  componente text NOT NULL CHECK (componente ~ '^[A-Z0-9 ]{2,20}$'),
  item_id uuid NOT NULL,                                                     -- la tela
  partida text CHECK (partida ~ '^[A-Z0-9-]{1,20}$'),                       -- partida de tela (Textil o del proveedor), por su número
  programado numeric(12,3) NOT NULL CHECK (programado > 0),                  -- kilos
  PRIMARY KEY (empresa_id, corte_id, linea),
  UNIQUE (empresa_id, corte_id, componente),
  FOREIGN KEY (empresa_id, corte_id) REFERENCES mfg_corte(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)
);
CREATE TABLE mfg_corte_atencion (                                            -- vale de tela del almacén al corte
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  corte_id uuid NOT NULL,
  linea integer NOT NULL,
  fecha date NOT NULL,
  almacen text NOT NULL,
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0),
  bultos integer CHECK (bultos > 0),
  costo numeric(14,2) NOT NULL CHECK (costo >= 0),                           -- lo que el kárdex cargó a la OP
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, corte_id, linea) REFERENCES mfg_corte_tela(empresa_id, corte_id, linea)
);
CREATE TABLE mfg_tendido (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  corte_id uuid NOT NULL,
  linea integer NOT NULL,
  fecha date NOT NULL,
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0),
  panos integer NOT NULL CHECK (panos BETWEEN 1 AND 2000),
  largo numeric(6,2) NOT NULL CHECK (largo > 0),                             -- metros
  ancho numeric(4,2) NOT NULL CHECK (ancho > 0),                             -- metros
  piezas_pano integer NOT NULL CHECK (piezas_pano BETWEEN 1 AND 500),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, corte_id, linea) REFERENCES mfg_corte_tela(empresa_id, corte_id, linea)
);
CREATE TABLE mfg_corte_merma (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  corte_id uuid NOT NULL,
  linea integer NOT NULL,
  fecha date NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('retazo','punta','entrecorte','fallada','devolucion_primera','devolucion_segunda')),
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, corte_id, linea) REFERENCES mfg_corte_tela(empresa_id, corte_id, linea)
);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['mfg_corte','mfg_corte_tela','mfg_corte_atencion','mfg_tendido','mfg_corte_merma'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''manufactura'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=manufactura');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON mfg_corte TO nexia_app;
GRANT SELECT, INSERT ON mfg_corte_tela, mfg_corte_atencion, mfg_tendido, mfg_corte_merma TO nexia_app;
