-- ============================================================================================================
-- v0.24 · Migración 0016 · Seguridad operativa antes del despliegue (D-118)
-- 1. Límite de intentos de ingreso en la base (P-45): compartido por todas las réplicas y persistente. La clave
--    (IP + correo) se guarda solo como huella SHA-256. Tabla y función de nexia_seguridad; la aplicación solo ejecuta.
-- 2. Permiso de producción del taller (cupones, horas, defectos) separado del de órdenes, para el rol de digitador.
-- ============================================================================================================

CREATE TABLE intento_ingreso (
  clave bytea NOT NULL CHECK (length(clave) = 32),
  en timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX intento_ingreso_clave_en ON intento_ingreso (clave, en);
REVOKE ALL ON intento_ingreso FROM PUBLIC, nexia_app, nexia_motor;
GRANT SELECT, INSERT, DELETE ON intento_ingreso TO nexia_seguridad;
COMMENT ON TABLE intento_ingreso IS 'capa=nucleo;modulo=seguridad';

-- Registra un intento y devuelve false si la clave ya tiene p_maximo intentos dentro de la ventana
CREATE FUNCTION ingreso_intento(p_clave text, p_maximo int, p_ventana_s int DEFAULT 60) RETURNS boolean LANGUAGE plpgsql AS $$
DECLARE h bytea := digest(p_clave, 'sha256'); n int;
BEGIN
  IF p_maximo < 1 OR p_ventana_s < 0 THEN RAISE EXCEPTION 'NX160 límite de intentos inválido'; END IF;
  PERFORM pg_advisory_xact_lock(hashtextextended(encode(h, 'hex'), 0));
  DELETE FROM intento_ingreso WHERE en < clock_timestamp() - interval '1 day';
  SELECT count(*) INTO n FROM intento_ingreso WHERE clave = h AND en > clock_timestamp() - make_interval(secs => p_ventana_s);
  IF n >= p_maximo THEN RETURN false; END IF;
  INSERT INTO intento_ingreso (clave) VALUES (h);
  RETURN true;
END $$;
ALTER FUNCTION ingreso_intento(text, int, int) OWNER TO nexia_seguridad;
ALTER FUNCTION ingreso_intento(text, int, int) SECURITY DEFINER SET search_path = public, pg_temp;
REVOKE ALL ON FUNCTION ingreso_intento(text, int, int) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION ingreso_intento(text, int, int) TO nexia_app;

INSERT INTO permiso VALUES ('confeccion.produccion.registrar','confeccion','Registrar cupones, horas y defectos de calidad del taller',false);
