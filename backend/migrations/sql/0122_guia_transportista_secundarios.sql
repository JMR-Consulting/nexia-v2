-- ============================================================================================================
-- v1.30 · Migración 0122 · Guía del transportista: vehículos y conductores secundarios y transporte subcontratado (D-268)
-- Anexo 14 b de la R.S. 097-2012/SUNAT (R.S. 000123-2022/SUNAT, campos 38 a 40, 45 a 48, 57, 58, 60 y 61; los campos 36, 39, 60 y 61
-- según la R.S. 000108-2026/SUNAT, vigente desde el 01/06/2026): hasta dos vehículos secundarios con su TUC o certificado de
-- habilitación vehicular especial, hasta dos conductores secundarios y, cuando el transporte es subcontratado, la empresa que
-- subcontrata (RUC y razón social), que también puede ser la que paga el flete.
-- ============================================================================================================
CREATE TABLE venta_guia_vehiculo (                                          -- vehículos secundarios de la guía del transportista
  empresa_id uuid NOT NULL,
  guia_id uuid NOT NULL,
  orden smallint NOT NULL CHECK (orden BETWEEN 1 AND 2),
  placa text NOT NULL CHECK (placa ~ '^[A-Z0-9]{6,8}$'),
  tuce text CHECK (tuce ~ '^[0-9A-Z-]{1,15}$'),                             -- TUC o certificado de habilitación vehicular especial
  PRIMARY KEY (empresa_id, guia_id, orden),
  UNIQUE (empresa_id, guia_id, placa),
  FOREIGN KEY (empresa_id, guia_id) REFERENCES venta_guia(empresa_id, id)
);

CREATE TABLE venta_guia_conductor (                                         -- conductores secundarios de la guía del transportista
  empresa_id uuid NOT NULL,
  guia_id uuid NOT NULL,
  orden smallint NOT NULL CHECK (orden BETWEEN 1 AND 2),
  tipo text NOT NULL CHECK (tipo IN ('1','4','7','A')),                     -- catálogo 06
  numero text NOT NULL CHECK (numero ~ '^[0-9A-Z]{8,15}$'),
  nombres text NOT NULL CHECK (length(nombres) BETWEEN 2 AND 250),
  apellidos text NOT NULL CHECK (length(apellidos) BETWEEN 2 AND 250),
  licencia text NOT NULL CHECK (licencia ~ '^[0-9A-Z]{9,10}$'),
  PRIMARY KEY (empresa_id, guia_id, orden),
  UNIQUE (empresa_id, guia_id, tipo, numero),
  FOREIGN KEY (empresa_id, guia_id) REFERENCES venta_guia(empresa_id, id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['venta_guia_vehiculo','venta_guia_conductor'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''ventas'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=ventas');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT ON venta_guia_vehiculo, venta_guia_conductor TO nexia_app;

-- La empresa que subcontrata y su indicador; el pagador del flete admite al subcontratador (campo 58).
ALTER TABLE venta_guia ADD COLUMN subcontratador_id uuid;
ALTER TABLE venta_guia ADD FOREIGN KEY (empresa_id, subcontratador_id) REFERENCES tercero(empresa_id, id);
DO $$ DECLARE c record; BEGIN
  FOR c IN SELECT conname FROM pg_constraint
           WHERE conrelid = 'venta_guia'::regclass AND contype = 'c'
             AND (pg_get_constraintdef(oid) LIKE '%indicadores <@%' OR pg_get_constraintdef(oid) LIKE '%pagador = ANY%') LOOP
    EXECUTE format('ALTER TABLE venta_guia DROP CONSTRAINT %I', c.conname);
  END LOOP;
END $$;
ALTER TABLE venta_guia
  ADD CONSTRAINT venta_guia_indicadores CHECK (indicadores <@ ARRAY['TrasladoTotal','RetornoVehiculoEnvaseVacio','RetornoVehiculoVacio','TransbordoProgramado',
                                                                   'TrasporteSubcontratado']::text[]),
  ADD CONSTRAINT venta_guia_pagador_valor CHECK (pagador IN ('remitente','tercero','subcontratador')),
  ADD CONSTRAINT venta_guia_subcontratador CHECK ((subcontratador_id IS NOT NULL) = ('TrasporteSubcontratado' = ANY(indicadores))
                                                  AND (pagador IS DISTINCT FROM 'subcontratador' OR subcontratador_id IS NOT NULL));
