-- ============================================================================================================
-- v1.00 · Migración 0092 · Clave SOL de los clientes del estudio (D-217, Pablo 12/12: P-102 «sí, se guarda en Railway»)
-- Para leer el buzón SOL y la casilla de SUNAFIL de cada cliente, el estudio guarda su usuario y clave SOL cifrados con la llave del
-- servidor (NEXIA_CLAVE_CIFRADO, solo en el panel de Railway), como las credenciales SIRE (D-106). La clave nunca se devuelve.
-- ============================================================================================================
INSERT INTO permiso VALUES ('estudio.clave_sol.administrar','estudio','Registrar y usar la clave SOL de los clientes del estudio',true);

CREATE TABLE est_clave_sol (
  empresa_id uuid NOT NULL,
  tercero_id uuid NOT NULL,
  usuario_sol text NOT NULL CHECK (usuario_sol ~ '^[A-Z0-9]{3,20}$'),
  clave_sol bytea NOT NULL,
  actualizado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  actualizado_por uuid NOT NULL REFERENCES usuario(id),
  PRIMARY KEY (empresa_id, tercero_id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES est_cliente(empresa_id, tercero_id)
);
ALTER TABLE est_clave_sol ENABLE ROW LEVEL SECURITY;
ALTER TABLE est_clave_sol FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON est_clave_sol USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON est_clave_sol FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('estudio');
GRANT SELECT, INSERT, UPDATE ON est_clave_sol TO nexia_motor;
COMMENT ON TABLE est_clave_sol IS 'capa=modulo;modulo=estudio';

CREATE FUNCTION est_clave_sol_guardar(p_tercero uuid, p_usuario_sol text, p_clave_sol text, p_llave text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM _exigir_permiso('estudio.clave_sol.administrar');
  IF p_llave IS NULL OR length(p_llave) < 32 THEN RAISE EXCEPTION 'NX148 el servidor no tiene la llave de cifrado (NEXIA_CLAVE_CIFRADO)'; END IF;
  INSERT INTO est_clave_sol (empresa_id, tercero_id, usuario_sol, clave_sol, actualizado_por)
  VALUES (app_empresa_id(), p_tercero, upper(p_usuario_sol), pgp_sym_encrypt(p_clave_sol, p_llave), app_usuario_id())
  ON CONFLICT (empresa_id, tercero_id) DO UPDATE SET usuario_sol = EXCLUDED.usuario_sol, clave_sol = EXCLUDED.clave_sol,
    actualizado_en = clock_timestamp(), actualizado_por = EXCLUDED.actualizado_por;
END $$;

-- Estado sin secretos, para la pantalla
CREATE FUNCTION est_clave_sol_estado() RETURNS TABLE (tercero_id uuid, usuario_sol text, actualizado_en timestamptz)
LANGUAGE sql STABLE AS $$
  SELECT tercero_id, usuario_sol, actualizado_en FROM est_clave_sol WHERE empresa_id = app_empresa_id() $$;

-- Descifra para el lector del buzón (exige el mismo permiso sensible)
CREATE FUNCTION est_clave_sol_usar(p_tercero uuid, p_llave text) RETURNS TABLE (ruc text, usuario_sol text, clave_sol text)
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM _exigir_permiso('estudio.clave_sol.administrar');
  RETURN QUERY SELECT t.numero_documento::text, c.usuario_sol, pgp_sym_decrypt(c.clave_sol, p_llave)
               FROM est_clave_sol c JOIN tercero t ON t.empresa_id = c.empresa_id AND t.id = c.tercero_id
               WHERE c.empresa_id = app_empresa_id() AND c.tercero_id = p_tercero;
EXCEPTION WHEN external_routine_invocation_exception OR data_exception THEN
  RAISE EXCEPTION 'NX149 la llave del servidor no descifra la clave SOL del cliente: vuelva a registrarla';
END $$;

DO $$ DECLARE f text; BEGIN
  FOREACH f IN ARRAY ARRAY['est_clave_sol_guardar(uuid,text,text,text)', 'est_clave_sol_estado()', 'est_clave_sol_usar(uuid,text)'] LOOP
    EXECUTE format('ALTER FUNCTION %s OWNER TO nexia_motor', f);
    EXECUTE format('ALTER FUNCTION %s SECURITY DEFINER SET search_path = public, pg_temp', f);
    EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC', f);
    EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO nexia_app', f);
  END LOOP;
END $$;
