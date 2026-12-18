-- NEX.IA v2 · migración 0100 (DDL v1.08, D-228): revisión de seguridad antes de salir a internet.
-- El ingreso tardaba unos 50 ms menos con un correo inexistente (no calculaba el hash): el tiempo revelaba qué correos existen.

ALTER FUNCTION sesion_abrir(text, text, text, integer) OWNER TO CURRENT_USER;
CREATE OR REPLACE FUNCTION sesion_abrir(p_correo text, p_clave text, p_ruc_empresa text, p_horas int DEFAULT 12) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE u usuario%ROWTYPE; v_emp uuid; v_token text;
BEGIN
  -- 369: la duración de la sesión la fija la política (1 a 12 horas), no quien la pide
  IF p_horas IS NULL OR p_horas < 1 OR p_horas > 12 THEN
    RAISE EXCEPTION 'NX009 duración de sesión fuera de política: entre 1 y 12 horas (369)';
  END IF;
  -- 368: credenciales nulas o vacías nunca autentican (NULL <> x es NULL, no verdadero: se compara con IS DISTINCT FROM)
  IF p_correo IS NULL OR p_clave IS NULL OR length(p_clave) < 8 OR p_ruc_empresa IS NULL THEN
    PERFORM pg_sleep(0.2);
    RAISE EXCEPTION 'NX004 credenciales inválidas';
  END IF;
  SELECT * INTO u FROM usuario WHERE correo = p_correo AND activo;
  -- v1.08 (D-228): sin usuario también se calcula un hash bcrypt, para que el tiempo de respuesta no revele qué correos existen
  IF NOT FOUND OR u.clave_hash IS NULL OR length(u.clave_hash) < 20 THEN
    PERFORM crypt(p_clave, '$2a$10$NEXIAiguala.eltiempo.0');
    PERFORM pg_sleep(0.2);
    RAISE EXCEPTION 'NX004 credenciales inválidas';
  END IF;
  IF u.clave_hash IS DISTINCT FROM crypt(p_clave, u.clave_hash) THEN
    PERFORM pg_sleep(0.2);                                    -- atenúa fuerza bruta; el límite de intentos es de la API
    RAISE EXCEPTION 'NX004 credenciales inválidas';
  END IF;
  SELECT id INTO v_emp FROM empresa WHERE ruc = p_ruc_empresa AND activa;
  IF v_emp IS NULL OR NOT EXISTS (SELECT 1 FROM usuario_empresa_rol WHERE empresa_id = v_emp AND usuario_id = u.id) THEN
    RAISE EXCEPTION 'NX001 el usuario no pertenece a la empresa';
  END IF;
  v_token := encode(gen_random_bytes(32), 'hex');
  INSERT INTO sesion (usuario_id, empresa_id, token_hash, expira_en)
  VALUES (u.id, v_emp, digest(v_token, 'sha256'), clock_timestamp() + make_interval(hours => p_horas));
  RETURN v_token;
END $$;
ALTER FUNCTION sesion_abrir(text, text, text, integer) OWNER TO nexia_seguridad;
