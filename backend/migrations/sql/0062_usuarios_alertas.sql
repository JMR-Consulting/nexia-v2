-- ============================================================================================================
-- v0.70 · Migración 0062 · Usuario en varias empresas y doble aviso de vencimiento (Pablo, 03/12; D-173)
-- (1) P-53: un usuario que ya está en NEX.IA (p. ej. el contador externo o el consultor de JMR) se suma a otra empresa con un rol, por
--     su correo y sin invitación; entra con su misma clave y elige la empresa al ingresar.
-- (2) El vencimiento del contrato se avisa faltando 3 días y, si no se atendió, el mismo día con un aviso más fuerte («vence_hoy»).
-- ============================================================================================================
CREATE FUNCTION usuario_sumar(p_correo text, p_rol uuid, p_aprobacion uuid DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v uuid;
BEGIN
  PERFORM _exigir_permiso('seguridad.rol.administrar');
  SELECT id INTO v FROM usuario WHERE lower(correo) = lower(p_correo);
  IF NOT FOUND THEN RAISE EXCEPTION 'NX013 no hay un usuario con ese correo en NEX.IA: créelo con el alta de usuario'; END IF;
  IF EXISTS (SELECT 1 FROM usuario_empresa_rol WHERE empresa_id = app_empresa_id() AND usuario_id = v) THEN
    RAISE EXCEPTION 'NX161 el usuario ya pertenece a la empresa: asígnele el rol desde la lista de usuarios';
  END IF;
  PERFORM usuario_rol_asignar(v, p_rol, p_aprobacion);
  RETURN v;
END $$;
ALTER FUNCTION usuario_sumar(text,uuid,uuid) OWNER TO nexia_motor;
ALTER FUNCTION usuario_sumar(text,uuid,uuid) SECURITY DEFINER SET search_path = public, pg_temp;
REVOKE ALL ON FUNCTION usuario_sumar(text,uuid,uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION usuario_sumar(text,uuid,uuid) TO nexia_app;

ALTER TABLE pla_aviso_enviado DROP CONSTRAINT pla_aviso_enviado_tipo_check,
  ADD CONSTRAINT pla_aviso_enviado_tipo_check CHECK (tipo IN ('vencido','por_vencer','vence_hoy','sin_registro','fin_prueba','tope_cinco_anios'));
