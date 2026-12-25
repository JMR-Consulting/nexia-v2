-- 0112 · D-253: datos del Libro de Inventarios y Balances que no salen de los asientos.
-- 1. ctb_cuenta_efectivo: para el 3.2 (detalle de la cuenta 10), la entidad financiera (tabla 3 del Anexo 3), el número de la cuenta y su
--    moneda (tabla 4) de cada cuenta contable de efectivo. La caja, los fondos fijos y el efectivo en tránsito van con la entidad 99 y «-».
-- 2. ctb_rubro_flujo: para el Estado de Flujos de Efectivo por el método directo (3.18), el rubro de la tabla 34 que toma cada contrapartida
--    del efectivo, por prefijo de cuenta, según entre o salga efectivo. Sin filas, rige la asignación por defecto del PCGE de NEX.IA; el
--    contador la cambia a su criterio (como las plantillas, D-213, y los rubros de los estados financieros, D-249).
CREATE TABLE ctb_cuenta_efectivo (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  cuenta text NOT NULL CHECK (cuenta ~ '^10[0-9]{1,22}$'),
  entidad char(2) NOT NULL CHECK (entidad ~ '^[0-9]{2}$'),
  numero text NOT NULL CHECK (numero ~ '^[0-9A-Za-z-]{1,30}$'),
  moneda char(3) NOT NULL CHECK (moneda IN ('PEN','USD','EUR')),
  PRIMARY KEY (empresa_id, cuenta),
  CHECK ((entidad = '99') = (numero = '-'))
);

CREATE TABLE ctb_rubro_flujo (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  prefijo text NOT NULL CHECK (prefijo ~ '^[1-9][0-9]{0,5}$' AND prefijo !~ '^10'),
  cobro text NOT NULL CHECK (cobro ~ '^3D0[1-4][0-9]{2}$'),      -- rubro cuando entra efectivo
  pago text NOT NULL CHECK (pago ~ '^3D0[1-4][0-9]{2}$'),        -- rubro cuando sale efectivo
  PRIMARY KEY (empresa_id, prefijo)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['ctb_cuenta_efectivo','ctb_rubro_flujo'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''contabilidad'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=contabilidad');
    EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
