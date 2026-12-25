-- 0109 · D-250: guía de remisión electrónica remitente (GRE, tipo 09) emitida desde NEX.IA por la plataforma nueva GRE de SUNAT
-- (API REST: token OAuth con las credenciales de API generadas en el menú SOL, envío del ZIP con su hash SHA-256, ticket y CDR).
-- 1. venta_gre_credencial: client_id y client_secret (cifrado con la llave del servidor) y las direcciones del servicio.
-- 2. venta_guia y venta_guia_linea: la guía (serie T###), traslado (motivo del catálogo 20, modalidad pública o privada, partida y
--    llegada con ubigeo), bienes, XML firmado, ticket y CDR. Aceptada, el documento GRR publica la guía para el cruce de Contabilidad
--    (ctb_guia, D-223).
CREATE TABLE venta_gre_credencial (
  empresa_id uuid PRIMARY KEY REFERENCES empresa(id),
  client_id text NOT NULL CHECK (client_id ~ '^[0-9A-Za-z-]{8,64}$'),
  client_secret bytea NOT NULL,
  url_token text NOT NULL CHECK (url_token ~ '^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$' AND length(url_token) <= 300),
  url_api text NOT NULL CHECK (url_api ~ '^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$' AND length(url_api) <= 300),
  actualizado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  actualizado_por uuid NOT NULL REFERENCES usuario(id)
);

CREATE TABLE venta_guia (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  serie text NOT NULL CHECK (serie ~ '^T[A-Z0-9]{3}$'),
  numero integer NOT NULL CHECK (numero BETWEEN 1 AND 99999999),
  fecha_emision date NOT NULL,
  hora_emision time NOT NULL,
  motivo char(2) NOT NULL CHECK (motivo IN ('01','02','03','04','05','06','07','08','09','13','14','17','18','19')),
  descripcion_motivo text CHECK (length(btrim(descripcion_motivo)) BETWEEN 1 AND 100),
  destinatario_id uuid,                                             -- NULL en el traslado entre establecimientos (04): la propia empresa
  venta_id uuid,                                                    -- comprobante relacionado
  peso_bruto numeric(14,3) NOT NULL CHECK (peso_bruto > 0),
  unidad_peso text NOT NULL CHECK (unidad_peso IN ('KGM','TNE')),
  modalidad char(2) NOT NULL CHECK (modalidad IN ('01','02')),        -- catálogo 18: 01 transporte público, 02 privado
  fecha_traslado date NOT NULL,
  transportista_ruc text CHECK (transportista_ruc ~ '^(10|15|17|20)[0-9]{9}$'),
  transportista_nombre text CHECK (length(transportista_nombre) BETWEEN 2 AND 250),
  transportista_mtc text CHECK (transportista_mtc ~ '^[0-9A-Z-]{1,20}$'),
  placa text CHECK (placa ~ '^[A-Z0-9]{6,8}$'),
  conductor_tipo char(1) CHECK (conductor_tipo IN ('1','4','7','A')),
  conductor_numero text CHECK (conductor_numero ~ '^[0-9A-Z]{8,15}$'),
  conductor_nombres text CHECK (length(conductor_nombres) BETWEEN 2 AND 250),
  conductor_apellidos text CHECK (length(conductor_apellidos) BETWEEN 2 AND 250),
  conductor_licencia text CHECK (conductor_licencia ~ '^[0-9A-Z]{9,10}$'),
  partida_ubigeo char(6) NOT NULL CHECK (partida_ubigeo ~ '^[0-9]{6}$'),
  partida_direccion text NOT NULL CHECK (length(btrim(partida_direccion)) BETWEEN 3 AND 500),
  partida_establecimiento char(4) CHECK (partida_establecimiento ~ '^[0-9]{4}$'),
  llegada_ubigeo char(6) NOT NULL CHECK (llegada_ubigeo ~ '^[0-9]{6}$'),
  llegada_direccion text NOT NULL CHECK (length(btrim(llegada_direccion)) BETWEEN 3 AND 500),
  llegada_establecimiento char(4) CHECK (llegada_establecimiento ~ '^[0-9]{4}$'),
  observacion text CHECK (length(observacion) <= 250),
  nombre text NOT NULL CHECK (nombre ~ '^[0-9]{11}-09-T[A-Z0-9]{3}-[0-9]{1,8}$'),
  xml bytea NOT NULL,
  resumen text NOT NULL CHECK (length(resumen) BETWEEN 20 AND 100),
  estado text NOT NULL CHECK (estado IN ('firmado','enviado','aceptado','observado','rechazado','excepcion','error')),
  ticket text CHECK (ticket ~ '^[0-9A-Za-z-]{1,60}$'),
  codigo text CHECK (codigo ~ '^[0-9]{1,4}$'),
  descripcion text CHECK (length(descripcion) <= 500),
  observaciones text[] NOT NULL DEFAULT '{}',
  cdr bytea,
  intentos integer NOT NULL DEFAULT 0 CHECK (intentos >= 0),
  documento_id uuid,                                                -- documento GRR que la publica, al aceptarse
  generado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  generado_por uuid NOT NULL REFERENCES usuario(id),
  enviado_en timestamptz,
  consultado_en timestamptz,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, serie, numero),
  UNIQUE (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, destinatario_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (empresa_id, venta_id) REFERENCES venta(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  CHECK (fecha_traslado >= fecha_emision),
  CHECK (motivo <> '13' OR descripcion_motivo IS NOT NULL),
  CHECK (motivo = '04' OR destinatario_id IS NOT NULL),
  CHECK (modalidad <> '01' OR (transportista_ruc IS NOT NULL AND transportista_nombre IS NOT NULL)),
  CHECK (modalidad <> '02' OR (placa IS NOT NULL AND conductor_tipo IS NOT NULL AND conductor_numero IS NOT NULL AND conductor_nombres IS NOT NULL
                               AND conductor_apellidos IS NOT NULL AND conductor_licencia IS NOT NULL)),
  CHECK (estado <> 'enviado' OR ticket IS NOT NULL),
  CHECK (estado NOT IN ('aceptado','observado') OR cdr IS NOT NULL)
);

CREATE TABLE venta_guia_linea (
  empresa_id uuid NOT NULL,
  guia_id uuid NOT NULL,
  linea smallint NOT NULL CHECK (linea BETWEEN 1 AND 999),
  item_id uuid NOT NULL,
  descripcion text NOT NULL CHECK (length(btrim(descripcion)) BETWEEN 1 AND 500),
  cantidad numeric(18,6) NOT NULL CHECK (cantidad > 0),
  unidad text NOT NULL CHECK (unidad ~ '^[A-Z0-9]{1,3}$'),
  PRIMARY KEY (empresa_id, guia_id, linea),
  FOREIGN KEY (empresa_id, guia_id) REFERENCES venta_guia(empresa_id, id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['venta_gre_credencial','venta_guia','venta_guia_linea'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''ventas'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=ventas');
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON venta_guia, venta_guia_linea TO nexia_app;
GRANT SELECT (empresa_id, client_id, url_token, url_api, actualizado_en, actualizado_por) ON venta_gre_credencial TO nexia_app;
GRANT SELECT, INSERT, UPDATE ON venta_gre_credencial TO nexia_motor;

-- El client_secret se guarda y se descifra solo por funciones del dueño (como la clave SOL y el certificado, D-194)
CREATE FUNCTION venta_gre_credencial_guardar(p_client_id text, p_client_secret text, p_url_token text, p_url_api text, p_llave text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM _exigir_permiso('ventas.cpe.administrar');
  IF p_client_secret IS NOT NULL AND (p_llave IS NULL OR length(p_llave) < 32) THEN
    RAISE EXCEPTION 'NX148 el servidor no tiene la llave de cifrado (NEXIA_CLAVE_CIFRADO)';
  END IF;
  IF p_client_secret IS NULL AND NOT EXISTS (SELECT 1 FROM venta_gre_credencial WHERE empresa_id = app_empresa_id()) THEN
    RAISE EXCEPTION 'NX150 registre el client_secret de las credenciales de API de SUNAT';
  END IF;
  INSERT INTO venta_gre_credencial (empresa_id, client_id, client_secret, url_token, url_api, actualizado_por)
  VALUES (app_empresa_id(), p_client_id, pgp_sym_encrypt(coalesce(p_client_secret, ''), coalesce(p_llave, repeat('x', 32))), p_url_token, p_url_api, app_usuario_id())
  ON CONFLICT (empresa_id) DO UPDATE SET client_id = EXCLUDED.client_id, url_token = EXCLUDED.url_token, url_api = EXCLUDED.url_api,
    client_secret = CASE WHEN p_client_secret IS NOT NULL THEN EXCLUDED.client_secret ELSE venta_gre_credencial.client_secret END,
    actualizado_en = clock_timestamp(), actualizado_por = EXCLUDED.actualizado_por;
END $$;

CREATE FUNCTION venta_gre_credencial_usar(p_llave text) RETURNS TABLE (client_id text, client_secret text, url_token text, url_api text)
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM _exigir_permiso('ventas.comprobante.registrar');
  RETURN QUERY SELECT c.client_id, pgp_sym_decrypt(c.client_secret, p_llave), c.url_token, c.url_api
               FROM venta_gre_credencial c WHERE c.empresa_id = app_empresa_id();
EXCEPTION WHEN external_routine_invocation_exception OR data_exception THEN
  RAISE EXCEPTION 'NX151 la llave del servidor no descifra las credenciales de API de SUNAT: vuelva a registrarlas';
END $$;

DO $$ DECLARE f text; BEGIN
  FOREACH f IN ARRAY ARRAY['venta_gre_credencial_guardar(text,text,text,text,text)', 'venta_gre_credencial_usar(text)'] LOOP
    EXECUTE format('ALTER FUNCTION %s OWNER TO nexia_motor', f);
    EXECUTE format('ALTER FUNCTION %s SECURITY DEFINER SET search_path = public, pg_temp', f);
    EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC', f);
    EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO nexia_app', f);
  END LOOP;
END $$;
