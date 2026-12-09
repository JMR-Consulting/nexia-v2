-- ============================================================================================================
-- v0.87 · Migración 0079 · Almacenes: toma de inventario físico (D-197)
-- Se abre el inventario de un almacén a una fecha con lo que dice el kárdex (cantidad y costo de cada ítem), se registra lo contado
-- (y los ítems encontrados que el kárdex no tenía, con su costo unitario) y al cerrarlo la diferencia entra al kárdex como ajuste:
-- el sobrante al costo promedio del ítem y el faltante sale a su costo. Asiento (plantilla almacenes.inventario, por confirmar con
-- Pablo, P-97): faltante a 659901 contra la existencia del rubro; sobrante de la existencia contra 759902.
-- ============================================================================================================
CREATE TABLE alm_inventario (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,                                               -- documento TIF; el ajuste se publica con él
  ubicacion_id uuid NOT NULL,
  fecha date NOT NULL,
  estado text NOT NULL DEFAULT 'conteo' CHECK (estado IN ('conteo','cerrado')),
  cerrado_en timestamptz,
  CHECK ((estado = 'cerrado') = (cerrado_en IS NOT NULL)),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id)
);
CREATE UNIQUE INDEX alm_inventario_un_conteo ON alm_inventario (empresa_id, ubicacion_id) WHERE estado = 'conteo';   -- un conteo abierto por almacén
CREATE TABLE alm_inventario_linea (
  empresa_id uuid NOT NULL,
  inventario_id uuid NOT NULL,
  item_id uuid NOT NULL,
  teorico numeric(20,6) NOT NULL CHECK (teorico >= 0),                      -- según el kárdex a la fecha
  costo_teorico numeric(18,2) NOT NULL CHECK (costo_teorico >= 0),
  contado numeric(20,6) CHECK (contado >= 0),
  costo_unitario numeric(24,10) CHECK (costo_unitario > 0),                 -- solo del ítem encontrado sin saldo en el kárdex
  PRIMARY KEY (empresa_id, inventario_id, item_id),
  FOREIGN KEY (empresa_id, inventario_id) REFERENCES alm_inventario(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  CHECK (teorico > 0 OR costo_unitario IS NOT NULL)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['alm_inventario','alm_inventario_linea'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''almacenes'')', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=almacenes');
  END LOOP;
END $$;
CREATE TRIGGER auditar_alm_inventario AFTER INSERT OR UPDATE ON alm_inventario FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_alm_inventario_linea AFTER INSERT OR UPDATE ON alm_inventario_linea FOR EACH ROW EXECUTE FUNCTION tg_auditar();
