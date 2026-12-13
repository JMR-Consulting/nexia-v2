-- ============================================================================================================
-- v0.99 · Migración 0091 · Estudio contable (D-216, Pablo 12/12: «el módulo Contable tiene que hacer todo eso»)
-- La cartera de clientes del estudio con sus obligaciones mensuales, el control de declaraciones contra el cronograma de SUNAT por
-- último dígito del RUC, las tareas del equipo y el calendario. El cronograma es de referencia (núcleo), como las tasas tributarias.
-- ============================================================================================================
INSERT INTO modulo (codigo, nombre, capa) VALUES ('estudio', 'Estudio contable', 'modulo');
INSERT INTO edicion_modulo SELECT e.codigo, 'estudio', e.codigo IN ('contable','enterprise') FROM edicion e;
INSERT INTO permiso VALUES ('estudio.cartera.administrar','estudio','Administrar los clientes del estudio, sus obligaciones y las tareas',false),
                           ('estudio.declaracion.registrar','estudio','Registrar la presentación de las declaraciones de los clientes',false);

CREATE TABLE cronograma_tributario (                                     -- vencimiento de las obligaciones mensuales por último dígito del RUC
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  grupo text NOT NULL CHECK (grupo IN ('0','1','2-3','4-5','6-7','8-9','buc')),   -- buc: buenos contribuyentes
  vence date NOT NULL,
  PRIMARY KEY (periodo, grupo)
);
COMMENT ON TABLE cronograma_tributario IS 'capa=nucleo;modulo=nucleo';
GRANT SELECT ON cronograma_tributario TO nexia_app;
-- Anexo I de la R.S. 281-2022/SUNAT, publicado por SUNAT para el ejercicio 2026 (incluye el ITF)
INSERT INTO cronograma_tributario (periodo, grupo, vence) VALUES
  ('2026-01','0','2026-02-16'), ('2026-01','1','2026-02-17'), ('2026-01','2-3','2026-02-18'), ('2026-01','4-5','2026-02-19'), ('2026-01','6-7','2026-02-20'), ('2026-01','8-9','2026-02-23'), ('2026-01','buc','2026-02-24'),
  ('2026-02','0','2026-03-16'), ('2026-02','1','2026-03-17'), ('2026-02','2-3','2026-03-18'), ('2026-02','4-5','2026-03-19'), ('2026-02','6-7','2026-03-20'), ('2026-02','8-9','2026-03-23'), ('2026-02','buc','2026-03-24'),
  ('2026-03','0','2026-04-17'), ('2026-03','1','2026-04-20'), ('2026-03','2-3','2026-04-21'), ('2026-03','4-5','2026-04-22'), ('2026-03','6-7','2026-04-23'), ('2026-03','8-9','2026-04-24'), ('2026-03','buc','2026-04-27'),
  ('2026-04','0','2026-05-18'), ('2026-04','1','2026-05-19'), ('2026-04','2-3','2026-05-20'), ('2026-04','4-5','2026-05-21'), ('2026-04','6-7','2026-05-22'), ('2026-04','8-9','2026-05-25'), ('2026-04','buc','2026-05-26'),
  ('2026-05','0','2026-06-15'), ('2026-05','1','2026-06-16'), ('2026-05','2-3','2026-06-17'), ('2026-05','4-5','2026-06-18'), ('2026-05','6-7','2026-06-19'), ('2026-05','8-9','2026-06-22'), ('2026-05','buc','2026-06-23'),
  ('2026-06','0','2026-07-15'), ('2026-06','1','2026-07-16'), ('2026-06','2-3','2026-07-17'), ('2026-06','4-5','2026-07-20'), ('2026-06','6-7','2026-07-21'), ('2026-06','8-9','2026-07-22'), ('2026-06','buc','2026-07-24'),
  ('2026-07','0','2026-08-18'), ('2026-07','1','2026-08-19'), ('2026-07','2-3','2026-08-20'), ('2026-07','4-5','2026-08-21'), ('2026-07','6-7','2026-08-24'), ('2026-07','8-9','2026-08-25'), ('2026-07','buc','2026-08-26'),
  ('2026-08','0','2026-09-15'), ('2026-08','1','2026-09-16'), ('2026-08','2-3','2026-09-17'), ('2026-08','4-5','2026-09-18'), ('2026-08','6-7','2026-09-21'), ('2026-08','8-9','2026-09-22'), ('2026-08','buc','2026-09-23'),
  ('2026-09','0','2026-10-16'), ('2026-09','1','2026-10-19'), ('2026-09','2-3','2026-10-20'), ('2026-09','4-5','2026-10-21'), ('2026-09','6-7','2026-10-22'), ('2026-09','8-9','2026-10-23'), ('2026-09','buc','2026-10-26'),
  ('2026-10','0','2026-11-16'), ('2026-10','1','2026-11-17'), ('2026-10','2-3','2026-11-18'), ('2026-10','4-5','2026-11-19'), ('2026-10','6-7','2026-11-20'), ('2026-10','8-9','2026-11-23'), ('2026-10','buc','2026-11-24'),
  ('2026-11','0','2026-12-17'), ('2026-11','1','2026-12-18'), ('2026-11','2-3','2026-12-21'), ('2026-11','4-5','2026-12-22'), ('2026-11','6-7','2026-12-23'), ('2026-11','8-9','2026-12-24'), ('2026-11','buc','2026-12-28'),
  ('2026-12','0','2027-01-18'), ('2026-12','1','2027-01-19'), ('2026-12','2-3','2027-01-20'), ('2026-12','4-5','2027-01-21'), ('2026-12','6-7','2027-01-22'), ('2026-12','8-9','2027-01-25'), ('2026-12','buc','2027-01-26');

CREATE TABLE est_cliente (                                                -- cliente del estudio
  empresa_id uuid NOT NULL,
  tercero_id uuid NOT NULL,
  regimen text NOT NULL CHECK (regimen IN ('general','mype','especial','nrus')),
  buen_contribuyente boolean NOT NULL DEFAULT false,
  obligaciones text[] NOT NULL CHECK (cardinality(obligaciones) BETWEEN 1 AND 2 AND obligaciones <@ ARRAY['igv_renta','plame']),
  responsable_id uuid,                                                   -- usuario del estudio a cargo
  honorario numeric(12,2) CHECK (honorario > 0),                         -- mensual, sin IGV
  activo boolean NOT NULL DEFAULT true,
  PRIMARY KEY (empresa_id, tercero_id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (responsable_id) REFERENCES usuario(id),
  CHECK (regimen <> 'nrus' OR NOT ('igv_renta' = ANY(obligaciones)))     -- el Nuevo RUS paga su cuota, no presenta el PDT 621
);

CREATE TABLE est_declaracion (                                            -- presentación de la declaración mensual del cliente
  empresa_id uuid NOT NULL,
  tercero_id uuid NOT NULL,
  obligacion text NOT NULL CHECK (obligacion IN ('igv_renta','plame')),
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  presentada date NOT NULL,
  numero_orden text NOT NULL CHECK (numero_orden ~ '^[0-9]{6,12}$'),    -- número de orden de la constancia de SUNAT
  pagado numeric(14,2) NOT NULL CHECK (pagado >= 0),
  registrado_por uuid NOT NULL REFERENCES usuario(id),
  PRIMARY KEY (empresa_id, tercero_id, obligacion, periodo),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES est_cliente(empresa_id, tercero_id)
);

CREATE TABLE est_tarea (                                                  -- tarea del equipo del estudio, con o sin cliente
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  tercero_id uuid,
  titulo text NOT NULL CHECK (length(titulo) BETWEEN 3 AND 120),
  detalle text CHECK (length(detalle) BETWEEN 1 AND 1000),
  responsable_id uuid NOT NULL REFERENCES usuario(id),
  vence date NOT NULL,
  estado text NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente','hecha')),
  hecha_en date,
  creada_por uuid NOT NULL REFERENCES usuario(id),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES est_cliente(empresa_id, tercero_id),
  CHECK ((estado = 'hecha') = (hecha_en IS NOT NULL))
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['est_cliente','est_declaracion','est_tarea'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''estudio'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS ''capa=modulo;modulo=estudio''', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON est_cliente, est_tarea TO nexia_app;
GRANT SELECT, INSERT ON est_declaracion TO nexia_app;
