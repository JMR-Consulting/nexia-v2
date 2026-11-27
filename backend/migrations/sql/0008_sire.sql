-- ============================================================================================================
-- v0.16 · Migración 0008 · Conexión con SUNAT SIRE (fase 3, bloque 3.9; D-104, D-106)
-- 1. Credenciales SOL y de API por empresa, cifradas con pgp_sym_encrypt y la llave del servidor (variable
--    NEXIA_CLAVE_CIFRADO, nunca en la base ni en el repositorio). La aplicación no lee la tabla: guarda y descifra
--    solo por funciones del motor; la consulta devuelve si están configuradas, nunca las claves.
-- 2. Propuesta SUNAT cargada: cada comprobante del RCE (compras) o del RVIE (ventas) una sola vez por empresa.
--    Son datos tributarios del núcleo; Compras y Ventas los concilian con lo registrado.
-- ============================================================================================================

CREATE TABLE sire_credencial (
  empresa_id uuid PRIMARY KEY REFERENCES empresa(id),
  usuario_sol text NOT NULL CHECK (usuario_sol ~ '^[A-Z0-9]{3,20}$'),
  client_id text NOT NULL CHECK (length(client_id) BETWEEN 8 AND 100),
  clave_sol bytea NOT NULL,
  client_secret bytea NOT NULL,
  actualizado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  actualizado_por uuid NOT NULL REFERENCES usuario(id)
);

CREATE TABLE sire_comprobante (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  libro text NOT NULL CHECK (libro IN ('compras','ventas')),
  periodo text NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  tipo_documento_contraparte text NOT NULL CHECK (tipo_documento_contraparte ~ '^[0-9A-Z]{1,2}$'),
  documento_contraparte text NOT NULL CHECK (documento_contraparte ~ '^[0-9A-Z-]{1,15}$'),
  nombre_contraparte text NOT NULL CHECK (length(nombre_contraparte) BETWEEN 1 AND 250),
  tipo_comprobante text NOT NULL CHECK (tipo_comprobante ~ '^[0-9]{2}$'),
  serie text NOT NULL CHECK (serie ~ '^[A-Z0-9-]{1,20}$'),
  numero text NOT NULL CHECK (numero ~ '^[0-9]{1,20}$'),
  fecha_emision date NOT NULL,
  moneda char(3) NOT NULL CHECK (moneda ~ '^[A-Z]{3}$'),
  tipo_cambio numeric(12,6) CHECK (tipo_cambio > 0),
  base_gravada numeric(18,2) NOT NULL,
  igv numeric(18,2) NOT NULL,
  no_gravado numeric(18,2) NOT NULL,
  otros numeric(18,2) NOT NULL,
  total numeric(18,2) NOT NULL,
  cargado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  origen text NOT NULL CHECK (length(origen) BETWEEN 1 AND 300),   -- descarga del SIRE o archivo subido
  UNIQUE (empresa_id, libro, documento_contraparte, tipo_comprobante, serie, numero),
  UNIQUE (empresa_id, id)
);
CREATE INDEX sire_comprobante_periodo ON sire_comprobante (empresa_id, libro, periodo);

ALTER TABLE sire_credencial ENABLE ROW LEVEL SECURITY;
ALTER TABLE sire_credencial FORCE ROW LEVEL SECURITY;
ALTER TABLE sire_comprobante ENABLE ROW LEVEL SECURITY;
ALTER TABLE sire_comprobante FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON sire_credencial USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE POLICY empresa ON sire_comprobante USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
GRANT SELECT, INSERT, UPDATE ON sire_comprobante TO nexia_app;
GRANT SELECT, INSERT, UPDATE ON sire_credencial TO nexia_motor;
COMMENT ON TABLE sire_credencial IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE sire_comprobante IS 'capa=nucleo;modulo=nucleo';

INSERT INTO permiso VALUES ('nucleo.sire.administrar','nucleo','Registrar las credenciales SIRE de la empresa y descargar sus propuestas',true);

-- Guarda las credenciales cifradas (permiso sensible: lo otorga un administrador con la aprobación de otro usuario)
CREATE FUNCTION sire_credencial_guardar(p_usuario_sol text, p_clave_sol text, p_client_id text, p_client_secret text, p_llave text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM _exigir_permiso('nucleo.sire.administrar');
  IF p_llave IS NULL OR length(p_llave) < 32 THEN RAISE EXCEPTION 'NX148 el servidor no tiene la llave de cifrado (NEXIA_CLAVE_CIFRADO)'; END IF;
  INSERT INTO sire_credencial (empresa_id, usuario_sol, client_id, clave_sol, client_secret, actualizado_por)
  VALUES (app_empresa_id(), upper(p_usuario_sol), p_client_id, pgp_sym_encrypt(p_clave_sol, p_llave), pgp_sym_encrypt(p_client_secret, p_llave), app_usuario_id())
  ON CONFLICT (empresa_id) DO UPDATE SET usuario_sol = EXCLUDED.usuario_sol, client_id = EXCLUDED.client_id, clave_sol = EXCLUDED.clave_sol,
    client_secret = EXCLUDED.client_secret, actualizado_en = clock_timestamp(), actualizado_por = EXCLUDED.actualizado_por;
END $$;

-- Estado sin secretos, para la pantalla
CREATE FUNCTION sire_credencial_estado() RETURNS TABLE (usuario_sol text, client_id text, actualizado_en timestamptz)
LANGUAGE sql STABLE AS $$
  SELECT usuario_sol, client_id, actualizado_en FROM sire_credencial WHERE empresa_id = app_empresa_id() $$;

-- Descifra para el proceso de descarga (exige el mismo permiso sensible)
CREATE FUNCTION sire_credencial_usar(p_llave text) RETURNS TABLE (ruc text, usuario_sol text, clave_sol text, client_id text, client_secret text)
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM _exigir_permiso('nucleo.sire.administrar');
  RETURN QUERY SELECT e.ruc::text, c.usuario_sol, pgp_sym_decrypt(c.clave_sol, p_llave), c.client_id, pgp_sym_decrypt(c.client_secret, p_llave)
               FROM sire_credencial c JOIN empresa e ON e.id = c.empresa_id WHERE c.empresa_id = app_empresa_id();
EXCEPTION WHEN external_routine_invocation_exception OR data_exception THEN
  RAISE EXCEPTION 'NX149 la llave del servidor no descifra las credenciales SIRE: vuelva a registrarlas';
END $$;

DO $$ DECLARE f text; BEGIN
  FOREACH f IN ARRAY ARRAY['sire_credencial_guardar(text,text,text,text,text)', 'sire_credencial_estado()', 'sire_credencial_usar(text)'] LOOP
    EXECUTE format('ALTER FUNCTION %s OWNER TO nexia_motor', f);
    EXECUTE format('ALTER FUNCTION %s SECURITY DEFINER SET search_path = public, pg_temp', f);
    EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC', f);
    EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO nexia_app', f);
  END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION pgp_sym_encrypt(text, text), pgp_sym_decrypt(bytea, text) TO nexia_motor;
