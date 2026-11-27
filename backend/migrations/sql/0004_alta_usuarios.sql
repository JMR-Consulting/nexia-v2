-- ============================================================================================================
-- v0.12 · Migración 0004 · Alta de usuarios desde la aplicación (D-097)
-- El administrador de la empresa crea un usuario con su primer rol en una sola operación. Corre como nexia_motor
-- (SECURITY DEFINER): la aplicación no escribe la tabla usuario ni ve el hash de la clave. Exige el permiso
-- seguridad.rol.administrar y aplica las reglas de usuario_rol_asignar (aprobación si el rol tiene permisos sensibles).
-- ============================================================================================================

CREATE FUNCTION usuario_crear(p_correo text, p_nombre text, p_clave text, p_rol uuid, p_aprobacion uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v uuid;
BEGIN
  PERFORM _exigir_permiso('seguridad.rol.administrar');
  IF p_clave IS NULL OR length(p_clave) < 10 THEN RAISE EXCEPTION 'NX143 la clave debe tener al menos 10 caracteres'; END IF;
  IF EXISTS (SELECT 1 FROM usuario WHERE lower(correo) = lower(p_correo)) THEN
    RAISE EXCEPTION 'NX144 el correo ya tiene usuario en NEX.IA';
  END IF;
  INSERT INTO usuario (correo, nombre, clave_hash) VALUES (lower(p_correo), p_nombre, crypt(p_clave, gen_salt('bf', 10))) RETURNING id INTO v;
  PERFORM usuario_rol_asignar(v, p_rol, p_aprobacion);
  RETURN v;
END $$;

ALTER FUNCTION usuario_crear(text,text,text,uuid,uuid) OWNER TO nexia_motor;
ALTER FUNCTION usuario_crear(text,text,text,uuid,uuid) SECURITY DEFINER SET search_path = public, pg_temp;
REVOKE ALL ON FUNCTION usuario_crear(text,text,text,uuid,uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION usuario_crear(text,text,text,uuid,uuid) TO nexia_app;
GRANT EXECUTE ON FUNCTION crypt(text, text), gen_salt(text, integer) TO nexia_motor;
