-- ============================================================================================================
-- v1.31 · Migración 0123 · Visitas de campo (D-270)
-- Los auditores de calidad de una confeccionista salen cada día a los talleres y al final entregan una tarjeta con lo que visitaron: no se
-- sabe si fueron ni cuánto tardaron. Aquí cada lugar (taller o cliente) tiene su ubicación y un radio; el supervisor arma la ruta del día de
-- cada visitador; el visitador inicia su jornada en el celular, marca «Llegué» y «Salí» en cada lugar (hora del servidor, ubicación GPS y
-- distancia al lugar) y, mientras la jornada está abierta, el celular envía su posición cada pocos minutos. Fuera de la jornada no se recibe
-- ninguna posición (Ley 29733: solo en horario de trabajo y con la finalidad informada). El módulo no genera asientos ni consulta tablas de
-- otros módulos: usa terceros y usuarios del núcleo (D-013).
-- ============================================================================================================
INSERT INTO modulo (codigo, nombre, capa) VALUES ('visitas_campo', 'Visitas de campo', 'modulo');
INSERT INTO edicion_modulo SELECT e.codigo, 'visitas_campo', e.codigo NOT IN ('micro','confeccion') FROM edicion e;   -- el taller de servicio (Confección) y las microapps no mandan visitadores: ahí es adicional
INSERT INTO permiso VALUES ('visitas_campo.visita.marcar','visitas_campo','Iniciar la jornada, marcar la llegada y la salida en cada lugar y enviar la posición',false),
                           ('visitas_campo.tablero.ver','visitas_campo','Ver el mapa del día, las visitas y el recorrido de los visitadores',true),
                           ('visitas_campo.maestro.administrar','visitas_campo','Registrar los lugares con su ubicación y armar la ruta del día',false);

CREATE TABLE vsc_lugar (                                                    -- taller o cliente que se visita
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),
  tercero_id uuid,                                                            -- el taller o cliente en el núcleo, si está registrado
  direccion text CHECK (length(direccion) BETWEEN 3 AND 200),
  latitud numeric(9,6) NOT NULL CHECK (latitud BETWEEN -90 AND 90),
  longitud numeric(9,6) NOT NULL CHECK (longitud BETWEEN -180 AND 180),
  radio_m smallint NOT NULL DEFAULT 150 CHECK (radio_m BETWEEN 30 AND 2000),  -- a más distancia la marca queda como «lejos del lugar»
  activo boolean NOT NULL DEFAULT true,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, nombre),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id)
);

CREATE TABLE vsc_ruta (                                                     -- lugares que un visitador debe visitar un día, en orden
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  fecha date NOT NULL,
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  lugar_id uuid NOT NULL,
  orden smallint NOT NULL CHECK (orden BETWEEN 1 AND 50),
  PRIMARY KEY (empresa_id, fecha, usuario_id, lugar_id),
  UNIQUE (empresa_id, fecha, usuario_id, orden),
  FOREIGN KEY (empresa_id, lugar_id) REFERENCES vsc_lugar(empresa_id, id)
);

CREATE TABLE vsc_jornada (                                                  -- el tramo del día en que el celular envía su posición
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  fecha date NOT NULL,
  inicio timestamptz NOT NULL DEFAULT clock_timestamp(),
  fin timestamptz,
  PRIMARY KEY (empresa_id, id),
  CHECK (fin IS NULL OR fin >= inicio)
);
CREATE UNIQUE INDEX vsc_jornada_abierta ON vsc_jornada (empresa_id, usuario_id) WHERE fin IS NULL;   -- una sola jornada abierta por visitador

CREATE TABLE vsc_visita (                                                   -- llegada y salida en un lugar, con la hora del servidor
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  usuario_id uuid NOT NULL REFERENCES usuario(id),
  lugar_id uuid NOT NULL,
  fecha date NOT NULL,
  llegada timestamptz NOT NULL DEFAULT clock_timestamp(),
  llegada_latitud numeric(9,6) NOT NULL CHECK (llegada_latitud BETWEEN -90 AND 90),
  llegada_longitud numeric(9,6) NOT NULL CHECK (llegada_longitud BETWEEN -180 AND 180),
  llegada_precision_m integer NOT NULL CHECK (llegada_precision_m BETWEEN 0 AND 100000),
  llegada_distancia_m integer NOT NULL CHECK (llegada_distancia_m >= 0),
  salida timestamptz,
  salida_latitud numeric(9,6) CHECK (salida_latitud BETWEEN -90 AND 90),
  salida_longitud numeric(9,6) CHECK (salida_longitud BETWEEN -180 AND 180),
  salida_precision_m integer CHECK (salida_precision_m BETWEEN 0 AND 100000),
  salida_distancia_m integer CHECK (salida_distancia_m >= 0),
  nota text CHECK (length(nota) BETWEEN 1 AND 300),                           -- lo que anotó el visitador al salir
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, lugar_id) REFERENCES vsc_lugar(empresa_id, id),
  CHECK ((salida IS NULL) = (salida_latitud IS NULL) AND (salida IS NULL) = (salida_longitud IS NULL)
         AND (salida IS NULL) = (salida_precision_m IS NULL) AND (salida IS NULL) = (salida_distancia_m IS NULL)),
  CHECK (salida IS NULL OR salida >= llegada)
);
CREATE UNIQUE INDEX vsc_visita_abierta ON vsc_visita (empresa_id, usuario_id) WHERE salida IS NULL;    -- no está en dos lugares a la vez
CREATE INDEX vsc_visita_fecha ON vsc_visita (empresa_id, fecha);

CREATE TABLE vsc_posicion (                                                 -- punto del recorrido enviado por el celular durante la jornada
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  jornada_id uuid NOT NULL,
  momento timestamptz NOT NULL,                                               -- hora del celular, acotada a la jornada
  latitud numeric(9,6) NOT NULL CHECK (latitud BETWEEN -90 AND 90),
  longitud numeric(9,6) NOT NULL CHECK (longitud BETWEEN -180 AND 180),
  precision_m integer NOT NULL CHECK (precision_m BETWEEN 0 AND 100000),
  recibido timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, jornada_id, momento),                              -- el mismo punto reenviado no se duplica
  FOREIGN KEY (empresa_id, jornada_id) REFERENCES vsc_jornada(empresa_id, id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['vsc_lugar','vsc_ruta','vsc_jornada','vsc_visita','vsc_posicion'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''visitas_campo'')', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=visitas_campo');
  END LOOP;
  FOREACH t IN ARRAY ARRAY['vsc_lugar','vsc_ruta','vsc_jornada','vsc_visita'] LOOP             -- las posiciones no se auditan: son muchas y no cambian
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON vsc_lugar TO nexia_app;
GRANT SELECT, INSERT, DELETE ON vsc_ruta TO nexia_app;
GRANT SELECT, INSERT ON vsc_jornada, vsc_visita, vsc_posicion TO nexia_app;
GRANT UPDATE (fin) ON vsc_jornada TO nexia_app;
GRANT UPDATE (salida, salida_latitud, salida_longitud, salida_precision_m, salida_distancia_m, nota) ON vsc_visita TO nexia_app;
