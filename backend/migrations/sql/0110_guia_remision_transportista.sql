-- 0110 · D-251: guía de remisión electrónica transportista (GRE, tipo 31) y factura del transporte de carga (tipo de operación 1004).
-- 1. venta_guia admite el tipo 31 (serie V###): la emite la empresa de transporte por el servicio que presta; lleva remitente y
--    destinatario (terceros), vehículo con su TUCE o certificado de habilitación, conductor, quién paga el flete (el remitente o un
--    tercero), indicadores del envío (anexo 14 de la R.S. 097-2012/SUNAT, modificado por la R.S. 000123-2022/SUNAT) y, como mínimo,
--    un documento relacionado del catálogo 61. No lleva motivo de traslado ni modalidad, que son de la guía del remitente.
-- 2. venta_guia_linea: en la guía del transportista los bienes son del cliente y van con su descripción y unidad, sin ítem propio.
-- 3. venta_guia_documento: documentos relacionados de la guía del transportista (catálogo 61).
ALTER TABLE venta_guia
  ADD COLUMN tipo char(2) NOT NULL DEFAULT '09' CHECK (tipo IN ('09','31')),
  ADD COLUMN remitente_id uuid,
  ADD COLUMN tuce text CHECK (tuce ~ '^[0-9A-Z-]{1,15}$'),                -- TUCE o certificado de habilitación vehicular
  ADD COLUMN pagador text CHECK (pagador IN ('remitente','tercero')),    -- quién paga el flete
  ADD COLUMN pagador_id uuid,
  ADD COLUMN indicadores text[] NOT NULL DEFAULT '{}'
    CHECK (indicadores <@ ARRAY['TrasladoTotal','RetornoVehiculoEnvaseVacio','RetornoVehiculoVacio','TransbordoProgramado']::text[]),
  ADD FOREIGN KEY (empresa_id, remitente_id) REFERENCES tercero(empresa_id, id),
  ADD FOREIGN KEY (empresa_id, pagador_id) REFERENCES tercero(empresa_id, id),
  ALTER COLUMN motivo DROP NOT NULL,
  ALTER COLUMN modalidad DROP NOT NULL;

-- Reglas de la 0109 que ahora dependen del tipo: serie, nombre del archivo y destinatario obligatorio salvo el motivo 04.
DO $$ DECLARE c record; BEGIN
  FOR c IN SELECT conname FROM pg_constraint
           WHERE conrelid = 'venta_guia'::regclass AND contype = 'c'
             AND (pg_get_constraintdef(oid) LIKE '%serie ~%' OR pg_get_constraintdef(oid) LIKE '%nombre ~%'
                  OR pg_get_constraintdef(oid) LIKE '%destinatario_id IS NOT NULL%') LOOP
    EXECUTE format('ALTER TABLE venta_guia DROP CONSTRAINT %I', c.conname);
  END LOOP;
END $$;

ALTER TABLE venta_guia
  ADD CONSTRAINT venta_guia_serie_tipo CHECK ((tipo = '09' AND serie ~ '^T[A-Z0-9]{3}$') OR (tipo = '31' AND serie ~ '^V[A-Z0-9]{3}$')),
  ADD CONSTRAINT venta_guia_nombre_tipo CHECK (nombre ~ '^[0-9]{11}-(09-T|31-V)[A-Z0-9]{3}-[0-9]{1,8}$' AND substr(nombre, 13, 2) = tipo),
  ADD CONSTRAINT venta_guia_remitente CHECK (tipo = '31' OR (motivo IS NOT NULL AND modalidad IS NOT NULL AND (motivo = '04' OR destinatario_id IS NOT NULL)
                                                             AND remitente_id IS NULL AND pagador IS NULL AND tuce IS NULL AND indicadores = '{}')),
  ADD CONSTRAINT venta_guia_transportista CHECK (tipo = '09' OR (motivo IS NULL AND modalidad IS NULL AND descripcion_motivo IS NULL AND venta_id IS NULL
                                                                 AND remitente_id IS NOT NULL AND destinatario_id IS NOT NULL AND pagador IS NOT NULL
                                                                 AND transportista_ruc IS NULL AND transportista_nombre IS NULL AND placa IS NOT NULL
                                                                 AND conductor_tipo IS NOT NULL AND conductor_numero IS NOT NULL AND conductor_nombres IS NOT NULL
                                                                 AND conductor_apellidos IS NOT NULL AND conductor_licencia IS NOT NULL)),
  ADD CONSTRAINT venta_guia_pagador CHECK ((pagador_id IS NULL) = (pagador IS DISTINCT FROM 'tercero'));

ALTER TABLE venta_guia_linea ALTER COLUMN item_id DROP NOT NULL;          -- NULL solo en la guía del transportista (lo valida Ventas)

CREATE TABLE venta_guia_documento (
  empresa_id uuid NOT NULL,
  guia_id uuid NOT NULL,
  linea smallint NOT NULL CHECK (linea BETWEEN 1 AND 20),
  tipo char(2) NOT NULL CHECK (tipo IN ('01','03','04','09','12','31','48','49','50','52','80','81')),   -- catálogo 61
  numero text NOT NULL CHECK (numero ~ '^[0-9A-Z-]{1,30}$'),
  emisor_ruc text CHECK (emisor_ruc ~ '^(10|15|17|20)[0-9]{9}$'),
  PRIMARY KEY (empresa_id, guia_id, linea),
  UNIQUE (empresa_id, guia_id, tipo, numero),
  FOREIGN KEY (empresa_id, guia_id) REFERENCES venta_guia(empresa_id, id)
);

DO $$ DECLARE t text := 'venta_guia_documento'; BEGIN
  EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
  EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
  EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
  EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''ventas'')', t);
  EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=ventas');
  EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
END $$;
GRANT SELECT, INSERT ON venta_guia_documento TO nexia_app;
