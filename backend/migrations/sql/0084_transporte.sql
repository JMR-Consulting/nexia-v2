-- ============================================================================================================
-- v0.92 · Migración 0084 · NEXIA Transporte T.1: unidades, viajes y costo por kilómetro (D-207)
-- Pablo, 11/12: el sistema de costos de la empresa de transporte (costo por kilómetro, flota, depreciación) sobre el
-- activo fijo; «dale». Sin tablas por sector en el núcleo (D-005): el viaje es un objeto de costo del motor genérico al
-- que Compras y Almacén cargan lo directo (peajes, viáticos, combustible del viaje). Cada unidad tiene su propio centro de
-- costos indirectos (CIF): lo que se contabiliza con ese centro (depreciación, seguros, SOAT, mantenimiento, combustible a
-- granel) llega al pool de CIF del mes desde Contabilidad y se reparte al cierre entre los viajes cerrados de la unidad por
-- kilómetro recorrido; sin recorrido, sale como gasto del periodo. El odómetro del viaje llega a Activo fijo por evento como
-- lectura de uso de la unidad (método de unidades de producción en km), sin leer sus tablas (D-013).
-- ============================================================================================================
INSERT INTO modulo (codigo, nombre, capa) VALUES ('transporte', 'Transporte', 'modulo');
INSERT INTO edicion_modulo SELECT e.codigo, 'transporte', e.codigo = 'enterprise' FROM edicion e;
INSERT INTO permiso VALUES ('transporte.unidad.administrar','transporte','Administrar las unidades de la flota',false),
                           ('transporte.viaje.registrar','transporte','Registrar viajes y la liquidación del costo por kilómetro',false);
INSERT INTO tipo_objeto_costo (empresa_id, codigo, modulo, puede_tener_padre, puede_ser_padre, recibe_transferencias, controla_inventario, transitorio)
VALUES (NULL, 'viaje_transporte', 'transporte', false, false, true, false, false);

CREATE TABLE trp_unidad (                                                  -- vehículo de la flota
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  placa text NOT NULL CHECK (placa ~ '^[A-Z0-9-]{3,10}$'),
  tipo text NOT NULL CHECK (tipo IN ('tracto','camion','furgon','semirremolque','camioneta','otro')),
  descripcion text NOT NULL CHECK (length(descripcion) BETWEEN 2 AND 120),
  capacidad_t numeric(8,2) CHECK (capacidad_t > 0),                         -- toneladas de carga útil
  centro_costo_id uuid NOT NULL,                                            -- centro CIF: su depreciación, seguros y mantenimiento
  odometro numeric(12,1) NOT NULL CHECK (odometro >= 0),                    -- última lectura conocida
  activa boolean NOT NULL DEFAULT true,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, placa),
  UNIQUE (empresa_id, centro_costo_id),                                     -- un centro por unidad: el costo por km no se mezcla
  FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id)
);

CREATE TABLE trp_viaje (                                                   -- viaje (documento VTR) y su objeto de costo
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  unidad_id uuid NOT NULL,
  cliente_id uuid,                                                          -- tercero al que se factura el flete
  conductor text NOT NULL CHECK (length(conductor) BETWEEN 3 AND 120),
  origen text NOT NULL CHECK (length(origen) BETWEEN 2 AND 80),
  destino text NOT NULL CHECK (length(destino) BETWEEN 2 AND 80),
  carga text CHECK (length(carga) BETWEEN 2 AND 120),
  toneladas numeric(8,2) CHECK (toneladas > 0),
  flete numeric(14,2) NOT NULL CHECK (flete >= 0),                          -- pactado, sin IGV, en soles
  salida date NOT NULL,
  odometro_salida numeric(12,1) NOT NULL CHECK (odometro_salida >= 0),
  llegada date,
  odometro_llegada numeric(12,1),
  estado text NOT NULL DEFAULT 'en_ruta' CHECK (estado IN ('en_ruta','cerrado','anulado')),
  objeto_costo_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, unidad_id) REFERENCES trp_unidad(empresa_id, id),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id),
  CHECK ((estado = 'cerrado') = (llegada IS NOT NULL AND odometro_llegada IS NOT NULL)),
  CHECK (llegada IS NULL OR llegada >= salida),
  CHECK (odometro_llegada IS NULL OR odometro_llegada > odometro_salida),
  CHECK (toneladas IS NULL OR carga IS NOT NULL)
);
CREATE INDEX trp_viaje_unidad ON trp_viaje (empresa_id, unidad_id, llegada);
CREATE UNIQUE INDEX trp_viaje_en_ruta ON trp_viaje (empresa_id, unidad_id) WHERE estado = 'en_ruta';   -- una unidad, un viaje a la vez

CREATE TABLE trp_liquidacion (                                             -- liquidación del costo por km del mes (documento LTR)
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  periodo char(7) NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, periodo),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);

CREATE TABLE trp_liquidacion_unidad (                                      -- costo de cada unidad en el mes y su costo por km
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  unidad_id uuid NOT NULL,
  km numeric(12,1) NOT NULL CHECK (km >= 0),
  viajes int NOT NULL CHECK (viajes >= 0),
  costo_centro numeric(18,2) NOT NULL CHECK (costo_centro >= 0),            -- CIF de su centro: depreciación, seguros, mantenimiento
  costo_directo numeric(18,2) NOT NULL CHECK (costo_directo >= 0),          -- cargado a sus viajes del mes
  no_absorbido numeric(18,2) NOT NULL CHECK (no_absorbido >= 0),            -- unidad sin recorrido: gasto del periodo
  PRIMARY KEY (empresa_id, documento_id, unidad_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES trp_liquidacion(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, unidad_id) REFERENCES trp_unidad(empresa_id, id),
  CHECK ((km = 0) = (viajes = 0)),
  CHECK (no_absorbido = 0 OR km = 0)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['trp_unidad','trp_viaje','trp_liquidacion','trp_liquidacion_unidad'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''transporte'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS ''capa=modulo;modulo=transporte''', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON trp_unidad, trp_viaje TO nexia_app;
GRANT SELECT, INSERT ON trp_liquidacion, trp_liquidacion_unidad TO nexia_app;
