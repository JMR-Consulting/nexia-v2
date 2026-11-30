-- ============================================================================================================
-- v0.53 · Migración 0045 · NEXIA Textil X.1 y X.2: ingreso de hilo por lote, partida y envío a tejeduría (D-151)
-- El hilo entra con guía de remisión por lote y en kilos (bruto, tara y neto), del dueño propio o del cliente. La partida es la
-- unidad de control y de costo (D-044): sabe de qué lotes salió y cuántos kilos tomó de cada uno. El hilo sale a tejer, en planta o
-- con un tercero, con su guía. Tolerancias de merma por etapa en tabla (Pablo: tejido hasta 1.5 %, teñido de 6 % a 15 %).
-- ============================================================================================================
INSERT INTO permiso VALUES ('textil.partida.registrar','textil','Registrar ingresos de hilo, partidas y sus envíos y recepciones',false);

CREATE TABLE tex_tolerancia (                                               -- merma admitida por etapa y clase (p. ej. color oscuro)
  empresa_id uuid NOT NULL,
  etapa text NOT NULL CHECK (etapa IN ('tejido','tenido','lavado')),
  clase text NOT NULL DEFAULT 'general' CHECK (length(clase) BETWEEN 2 AND 30),
  minima numeric(5,2) NOT NULL CHECK (minima >= 0),
  maxima numeric(5,2) NOT NULL CHECK (maxima >= minima AND maxima < 50),
  PRIMARY KEY (empresa_id, etapa, clase)
);
CREATE TABLE tex_lote_hilo (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  item_id uuid NOT NULL,                                                     -- el hilo (ítem del núcleo)
  dueno text NOT NULL CHECK (dueno IN ('propio','cliente')),
  tercero_id uuid NOT NULL,                                                  -- quien lo entrega: proveedor o cliente dueño
  lote text NOT NULL CHECK (length(lote) BETWEEN 1 AND 40),                 -- lote del proveedor o del cliente
  guia text NOT NULL CHECK (guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'),
  fecha date NOT NULL,
  bultos integer NOT NULL CHECK (bultos > 0),
  conos integer CHECK (conos > 0),
  peso_bruto numeric(12,3) NOT NULL CHECK (peso_bruto > 0),
  tara numeric(12,3) NOT NULL DEFAULT 0 CHECK (tara >= 0),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, tercero_id, guia, lote),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK (tara < peso_bruto)
);
CREATE TABLE tex_partida (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  dueno text NOT NULL CHECK (dueno IN ('propio','cliente')),
  cliente_id uuid,                                                           -- si la tela es del cliente
  descripcion text NOT NULL CHECK (length(descripcion) BETWEEN 2 AND 120),
  tipo_tejido text NOT NULL CHECK (length(tipo_tejido) BETWEEN 2 AND 40),  -- jersey, rib, piqué, interlock...
  galga integer CHECK (galga BETWEEN 5 AND 60),
  diametro integer CHECK (diametro BETWEEN 5 AND 60),                       -- pulgadas
  densidad numeric(7,2) CHECK (densidad > 0),                                -- g/m²
  ancho numeric(7,2) CHECK (ancho > 0),                                      -- cm
  prenda text CHECK (length(prenda) BETWEEN 2 AND 80),
  color text CHECK (length(color) BETWEEN 2 AND 60),
  fecha date NOT NULL,
  estado text NOT NULL DEFAULT 'abierta' CHECK (estado IN ('abierta','en_proceso','liquidada','anulada')),
  objeto_costo_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id),
  CHECK ((dueno = 'cliente') = (cliente_id IS NOT NULL))
);
CREATE TABLE tex_partida_hilo (                                             -- de qué lotes salió la partida
  empresa_id uuid NOT NULL,
  partida_id uuid NOT NULL,
  lote_id uuid NOT NULL,
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0),
  PRIMARY KEY (empresa_id, partida_id, lote_id),
  FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, lote_id) REFERENCES tex_lote_hilo(empresa_id, documento_id)
);
CREATE TABLE tex_movimiento (                                               -- cada salto de la partida, con su guía
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  partida_id uuid NOT NULL,
  etapa text NOT NULL CHECK (etapa IN ('tejido','tenido','lavado')),
  tipo text NOT NULL CHECK (tipo IN ('envio','recepcion')),
  fecha date NOT NULL,
  guia text NOT NULL CHECK (guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'),
  destino text NOT NULL CHECK (destino IN ('planta','tercero')),
  tercero_id uuid,                                                           -- el taller, si es tercero
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0),
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, partida_id, tipo, guia),
  FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK ((destino = 'tercero') = (tercero_id IS NOT NULL))
);
DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['tex_tolerancia','tex_lote_hilo','tex_partida','tex_partida_hilo','tex_movimiento'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''textil'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=textil');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON tex_lote_hilo, tex_partida, tex_movimiento TO nexia_app;
GRANT SELECT, INSERT ON tex_partida_hilo TO nexia_app;
GRANT SELECT, INSERT, DELETE ON tex_tolerancia TO nexia_app;

-- Tolerancias que dio Pablo (D-151); el lavado queda por definir por la empresa
INSERT INTO tex_tolerancia (empresa_id, etapa, clase, minima, maxima)
SELECT e.id, x.etapa, 'general', x.minima, x.maxima FROM empresa e CROSS JOIN (VALUES ('tejido', 0, 1.5), ('tenido', 6, 15)) AS x(etapa, minima, maxima);
