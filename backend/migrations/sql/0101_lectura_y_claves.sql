-- ============================================================================================================
-- v1.09 · Migración 0101 · Permiso para consultar y cambio de clave (D-229; Pablo 18/12: P-105 y P-106 «procede»)
-- P-105: planillas (remuneraciones), seguridad (usuarios y roles) y auditoría dejan de ser visibles para cualquier usuario de la
-- empresa. Planillas y auditoría tienen su permiso de consulta; usuarios y roles los ve quien administra la seguridad.
-- P-106: cada usuario cambia su clave con la actual, y el administrador la restablece a un usuario de su empresa. En ambos casos se
-- cierran todas las sesiones del usuario. El administrador no puede restablecer la clave de quien también entra a otra empresa: esa
-- clave abre datos que no administra.
-- ============================================================================================================
INSERT INTO permiso VALUES ('planillas.planilla.consultar','planillas','Consultar planillas, remuneraciones, contratos, liquidaciones y beneficios',true),
                           ('nucleo.auditoria.consultar','nucleo','Consultar el registro de auditoría',true);

-- quienes ya trabajan planillas o administran la seguridad conservan lo que veían
INSERT INTO rol_permiso (empresa_id, rol_id, permiso)
SELECT DISTINCT empresa_id, rol_id, 'planillas.planilla.consultar' FROM rol_permiso
WHERE permiso IN ('planillas.trabajador.administrar', 'planillas.planilla.cerrar')
ON CONFLICT DO NOTHING;
INSERT INTO rol_permiso (empresa_id, rol_id, permiso)
SELECT DISTINCT empresa_id, rol_id, 'nucleo.auditoria.consultar' FROM rol_permiso WHERE permiso = 'seguridad.rol.administrar'
ON CONFLICT DO NOTHING;

-- todas las sesiones del usuario quedan cerradas
CREATE FUNCTION _sesiones_revocar(p_usuario uuid) RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path = public, pg_temp AS $$
  UPDATE sesion SET revocada = true WHERE usuario_id = p_usuario AND NOT revocada $$;
ALTER FUNCTION _sesiones_revocar(uuid) OWNER TO nexia_seguridad;
REVOKE ALL ON FUNCTION _sesiones_revocar(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION _sesiones_revocar(uuid) TO nexia_motor;

-- ¿entra también a otra empresa? La membresía de otras empresas no es visible con RLS: la responde el rol de seguridad
CREATE FUNCTION _usuario_en_otra_empresa(p_usuario uuid, p_empresa uuid) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
  SELECT EXISTS (SELECT 1 FROM usuario_empresa_rol WHERE usuario_id = p_usuario AND empresa_id <> p_empresa) $$;
ALTER FUNCTION _usuario_en_otra_empresa(uuid, uuid) OWNER TO nexia_seguridad;
REVOKE ALL ON FUNCTION _usuario_en_otra_empresa(uuid, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION _usuario_en_otra_empresa(uuid, uuid) TO nexia_motor;

CREATE FUNCTION usuario_cambiar_clave(p_actual text, p_nueva text) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE u usuario%ROWTYPE;
BEGIN
  IF app_usuario_id() IS NULL THEN RAISE EXCEPTION 'NX008 sin contexto de seguridad'; END IF;
  SELECT * INTO u FROM usuario WHERE id = app_usuario_id() AND activo;
  IF NOT FOUND OR u.clave_hash IS DISTINCT FROM crypt(coalesce(p_actual, ''), u.clave_hash) THEN
    PERFORM pg_sleep(0.2);
    RAISE EXCEPTION 'NX162 la clave actual no es correcta';
  END IF;
  IF p_nueva IS NULL OR length(p_nueva) < 10 THEN RAISE EXCEPTION 'NX143 la clave debe tener al menos 10 caracteres'; END IF;
  IF p_nueva = p_actual THEN RAISE EXCEPTION 'NX163 la clave nueva debe ser distinta de la actual'; END IF;
  UPDATE usuario SET clave_hash = crypt(p_nueva, gen_salt('bf', 10)) WHERE id = u.id;
  INSERT INTO auditoria (empresa_id, origen, usuario_id, tabla, registro_id, operacion, despues)
  VALUES (app_empresa_id(), 'usuario', u.id, 'usuario', u.id::text, 'UPDATE', '{"accion": "cambio de clave"}');
  PERFORM _sesiones_revocar(u.id);
END $$;
ALTER FUNCTION usuario_cambiar_clave(text, text) OWNER TO nexia_motor;
ALTER FUNCTION usuario_cambiar_clave(text, text) SECURITY DEFINER SET search_path = public, pg_temp;
REVOKE ALL ON FUNCTION usuario_cambiar_clave(text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION usuario_cambiar_clave(text, text) TO nexia_app;

CREATE FUNCTION usuario_restablecer_clave(p_usuario uuid, p_nueva text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM _exigir_permiso('seguridad.rol.administrar');
  IF NOT EXISTS (SELECT 1 FROM usuario_empresa_rol WHERE empresa_id = app_empresa_id() AND usuario_id = p_usuario) THEN
    RAISE EXCEPTION 'NX164 el usuario no pertenece a la empresa';
  END IF;
  IF p_usuario = app_usuario_id() THEN RAISE EXCEPTION 'NX165 su propia clave se cambia con la clave actual'; END IF;
  IF _usuario_en_otra_empresa(p_usuario, app_empresa_id()) THEN
    RAISE EXCEPTION 'NX166 el usuario también entra a otra empresa: su clave la cambia él mismo';
  END IF;
  IF p_nueva IS NULL OR length(p_nueva) < 10 THEN RAISE EXCEPTION 'NX143 la clave debe tener al menos 10 caracteres'; END IF;
  UPDATE usuario SET clave_hash = crypt(p_nueva, gen_salt('bf', 10)) WHERE id = p_usuario;
  INSERT INTO auditoria (empresa_id, origen, usuario_id, tabla, registro_id, operacion, despues)
  VALUES (app_empresa_id(), 'usuario', app_usuario_id(), 'usuario', p_usuario::text, 'UPDATE', '{"accion": "clave restablecida por el administrador"}');
  PERFORM _sesiones_revocar(p_usuario);
END $$;
ALTER FUNCTION usuario_restablecer_clave(uuid, text) OWNER TO nexia_motor;
ALTER FUNCTION usuario_restablecer_clave(uuid, text) SECURITY DEFINER SET search_path = public, pg_temp;
REVOKE ALL ON FUNCTION usuario_restablecer_clave(uuid, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION usuario_restablecer_clave(uuid, text) TO nexia_app;
