-- 0113 · D-254: datos del Libro de Inventarios y Balances que no salen de los asientos (segunda parte).
-- 1. ctb_titulo: para el 3.8 (detalle de la cuenta 30 - inversiones mobiliarias), cada título por cuenta y emisor: tipo de título (tabla
--    15 del Anexo 3), valor nominal unitario, cantidad y, si la empresa la lleva, la cuenta de su desvalorización. El costo y la
--    desvalorización salen de los saldos de esas cuentas con el emisor en el anexo del asiento.
-- 2. ctb_capital: para el 3.16.1 (detalle de la cuenta 50), el valor nominal por acción o participación y las acciones suscritas y
--    pagadas; el importe del capital es el saldo acreedor de la cuenta 50.
-- 3. ctb_accionista: para el 3.16.2 (estructura de la participación accionaria), cada accionista o socio (tercero del núcleo), el tipo de
--    acción o participación (tabla 16) y su número de acciones; el porcentaje se calcula sobre las suscritas.
CREATE TABLE ctb_titulo (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  cuenta text NOT NULL CHECK (cuenta ~ '^30[0-9]{4}$'),
  emisor_id uuid NOT NULL,
  tipo char(2) NOT NULL CHECK (tipo IN ('01','02','03','04','05','06','07','08','09','10','99')),
  valor_nominal numeric(14,2) NOT NULL CHECK (valor_nominal > 0),
  cantidad numeric(12,0) NOT NULL CHECK (cantidad > 0),
  cuenta_desvalorizacion text CHECK (cuenta_desvalorizacion ~ '^[0-9]{6}$'),
  PRIMARY KEY (empresa_id, cuenta, emisor_id),
  FOREIGN KEY (empresa_id, emisor_id) REFERENCES tercero(empresa_id, id)
);

CREATE TABLE ctb_capital (
  empresa_id uuid NOT NULL REFERENCES empresa(id) PRIMARY KEY,
  valor_nominal numeric(14,2) NOT NULL CHECK (valor_nominal > 0),
  suscritas numeric(12,0) NOT NULL CHECK (suscritas > 0),
  pagadas numeric(12,0) NOT NULL CHECK (pagadas >= 0),
  CHECK (pagadas <= suscritas)
);

CREATE TABLE ctb_accionista (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  tercero_id uuid NOT NULL,
  tipo char(2) NOT NULL CHECK (tipo IN ('01','02','03','04')),
  acciones numeric(12,0) NOT NULL CHECK (acciones > 0),
  PRIMARY KEY (empresa_id, tercero_id, tipo),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['ctb_titulo','ctb_capital','ctb_accionista'] LOOP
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
