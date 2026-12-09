-- ============================================================================================================
-- v0.85 · Migración 0077 · Ventas: emisión electrónica de comprobantes en UBL 2.1 (D-194)
-- 1. Datos del emisor para el comprobante electrónico: código del establecimiento (anexo SUNAT, 0000 el domicilio fiscal),
--    nombre comercial y cuenta de detracciones del Banco de la Nación. El certificado digital (llave y certificado en PEM) y la
--    clave del usuario SOL o de la OSE se guardan cifrados con la llave del servidor (NEXIA_CLAVE_CIFRADO, como las credenciales
--    SIRE, D-106): nexia_app no lee esas columnas; las funciones venta_cpe_emisor_guardar y venta_cpe_emisor_usar las cifran y
--    descifran con su permiso.
-- 2. Comprobante electrónico de cada venta: XML firmado tal cual se envía, su valor resumen, el estado del envío y la constancia
--    de recepción (CDR). Aceptado u observado ya no se regenera.
-- ============================================================================================================
INSERT INTO permiso VALUES ('ventas.cpe.administrar','ventas','Registrar el certificado digital y el proveedor de emisión electrónica de la empresa',true);

CREATE TABLE venta_cpe_emisor (
  empresa_id uuid PRIMARY KEY REFERENCES empresa(id),
  establecimiento char(4) NOT NULL DEFAULT '0000' CHECK (establecimiento ~ '^[0-9]{4}$'),
  nombre_comercial text CHECK (length(nombre_comercial) BETWEEN 1 AND 150),
  cuenta_detracciones text CHECK (cuenta_detracciones ~ '^[0-9-]{6,20}$'),   -- cuenta del Banco de la Nación
  url text CHECK (url ~ '^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/?=&%-]*)?$' AND length(url) <= 300),
  usuario text CHECK (usuario ~ '^[A-Z0-9]{3,30}$'),                         -- usuario SOL secundario o el que da la OSE (sin el RUC)
  clave bytea,
  certificado bytea,                                                         -- llave privada y certificado en PEM, cifrados
  certificado_titular text CHECK (length(certificado_titular) BETWEEN 1 AND 200),
  certificado_vence date,
  actualizado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  actualizado_por uuid NOT NULL REFERENCES usuario(id),
  CHECK ((certificado IS NULL) = (certificado_vence IS NULL) AND (certificado IS NULL) = (certificado_titular IS NULL))
);

CREATE TABLE venta_cpe (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  nombre text NOT NULL CHECK (nombre ~ '^[0-9]{11}-(01|03|07|08)-[A-Z0-9]{4}-[0-9]{1,8}$'),   -- RUC-TIPO-SERIE-NÚMERO
  xml bytea NOT NULL,
  resumen text NOT NULL CHECK (length(resumen) BETWEEN 20 AND 100),        -- DigestValue de la firma
  estado text NOT NULL CHECK (estado IN ('firmado','aceptado','observado','rechazado','excepcion','error')),
  codigo text CHECK (codigo ~ '^[0-9]{1,4}$'),
  descripcion text CHECK (length(descripcion) <= 500),
  observaciones text[] NOT NULL DEFAULT '{}',
  cdr bytea,
  intentos integer NOT NULL DEFAULT 0 CHECK (intentos >= 0),
  generado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  generado_por uuid NOT NULL REFERENCES usuario(id),
  enviado_en timestamptz,
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES venta(empresa_id, documento_id),
  CHECK (estado NOT IN ('aceptado','observado') OR cdr IS NOT NULL)
);

ALTER TABLE venta_cpe_emisor ENABLE ROW LEVEL SECURITY;
ALTER TABLE venta_cpe_emisor FORCE ROW LEVEL SECURITY;
ALTER TABLE venta_cpe ENABLE ROW LEVEL SECURITY;
ALTER TABLE venta_cpe FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON venta_cpe_emisor USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE POLICY empresa ON venta_cpe USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON venta_cpe_emisor FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('ventas');
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON venta_cpe FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('ventas');
-- nexia_app lee el emisor sin los secretos; solo las funciones con su permiso escriben el emisor
GRANT SELECT (empresa_id, establecimiento, nombre_comercial, cuenta_detracciones, url, usuario, certificado_titular, certificado_vence, actualizado_en,
              actualizado_por) ON venta_cpe_emisor TO nexia_app;
GRANT SELECT, INSERT, UPDATE ON venta_cpe_emisor TO nexia_motor;
GRANT SELECT, INSERT, UPDATE ON venta_cpe TO nexia_app;
GRANT SELECT ON venta_cpe TO nexia_motor;
COMMENT ON TABLE venta_cpe_emisor IS 'capa=modulo;modulo=ventas';
COMMENT ON TABLE venta_cpe IS 'capa=modulo;modulo=ventas';
CREATE TRIGGER auditar_venta_cpe AFTER INSERT OR UPDATE ON venta_cpe FOR EACH ROW EXECUTE FUNCTION tg_auditar();

-- Guarda el emisor; un secreto en NULL conserva el que había. Cifra con la llave del servidor.
CREATE FUNCTION venta_cpe_emisor_guardar(p_establecimiento text, p_nombre_comercial text, p_cuenta_detracciones text, p_url text, p_usuario text,
                                         p_clave text, p_certificado text, p_titular text, p_vence date, p_llave text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM _exigir_permiso('ventas.cpe.administrar');
  IF (p_clave IS NOT NULL OR p_certificado IS NOT NULL) AND (p_llave IS NULL OR length(p_llave) < 32) THEN
    RAISE EXCEPTION 'NX148 el servidor no tiene la llave de cifrado (NEXIA_CLAVE_CIFRADO)';
  END IF;
  INSERT INTO venta_cpe_emisor (empresa_id, establecimiento, nombre_comercial, cuenta_detracciones, url, usuario, clave, certificado,
                                certificado_titular, certificado_vence, actualizado_por)
  VALUES (app_empresa_id(), p_establecimiento, p_nombre_comercial, p_cuenta_detracciones, p_url, upper(p_usuario),
          CASE WHEN p_clave IS NOT NULL THEN pgp_sym_encrypt(p_clave, p_llave) END,
          CASE WHEN p_certificado IS NOT NULL THEN pgp_sym_encrypt(p_certificado, p_llave) END,
          CASE WHEN p_certificado IS NOT NULL THEN p_titular END, CASE WHEN p_certificado IS NOT NULL THEN p_vence END, app_usuario_id())
  ON CONFLICT (empresa_id) DO UPDATE SET establecimiento = EXCLUDED.establecimiento, nombre_comercial = EXCLUDED.nombre_comercial,
    cuenta_detracciones = EXCLUDED.cuenta_detracciones, url = EXCLUDED.url, usuario = EXCLUDED.usuario,
    clave = coalesce(EXCLUDED.clave, venta_cpe_emisor.clave),
    certificado = coalesce(EXCLUDED.certificado, venta_cpe_emisor.certificado),
    certificado_titular = coalesce(EXCLUDED.certificado_titular, venta_cpe_emisor.certificado_titular),
    certificado_vence = coalesce(EXCLUDED.certificado_vence, venta_cpe_emisor.certificado_vence),
    actualizado_en = clock_timestamp(), actualizado_por = EXCLUDED.actualizado_por;
END $$;

-- Descifra para firmar y enviar (exige el permiso de registrar ventas: quien emite firma con el certificado de la empresa)
CREATE FUNCTION venta_cpe_emisor_usar(p_llave text) RETURNS TABLE (ruc text, razon_social text, url text, usuario text, clave text, certificado text)
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM _exigir_permiso('ventas.comprobante.registrar');
  RETURN QUERY SELECT e.ruc::text, e.razon_social, c.url, c.usuario,
                      CASE WHEN c.clave IS NOT NULL THEN pgp_sym_decrypt(c.clave, p_llave) END,
                      CASE WHEN c.certificado IS NOT NULL THEN pgp_sym_decrypt(c.certificado, p_llave) END
               FROM venta_cpe_emisor c JOIN empresa e ON e.id = c.empresa_id WHERE c.empresa_id = app_empresa_id();
EXCEPTION WHEN external_routine_invocation_exception OR data_exception THEN
  RAISE EXCEPTION 'NX149 la llave del servidor no descifra el certificado de emisión electrónica: vuelva a registrarlo';
END $$;

DO $$ DECLARE f text; BEGIN
  FOREACH f IN ARRAY ARRAY['venta_cpe_emisor_guardar(text,text,text,text,text,text,text,text,date,text)', 'venta_cpe_emisor_usar(text)'] LOOP
    EXECUTE format('ALTER FUNCTION %s OWNER TO nexia_motor', f);
    EXECUTE format('ALTER FUNCTION %s SECURITY DEFINER SET search_path = public, pg_temp', f);
    EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC', f);
    EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO nexia_app', f);
  END LOOP;
END $$;

-- 3. Factura de exportación ligada al embarque de Comercial (D-195): la venta guarda el documento del embarque (de la plataforma,
--    sin leer las tablas de Comercial, D-013). Solo una factura con todas sus líneas de exportación; una factura por embarque.
ALTER TABLE venta ADD COLUMN embarque_id uuid;
ALTER TABLE venta ADD CONSTRAINT venta_embarque_fk FOREIGN KEY (empresa_id, embarque_id) REFERENCES documento(empresa_id, id);
ALTER TABLE venta ADD CONSTRAINT venta_embarque_exportacion CHECK (embarque_id IS NULL OR (tipo_comprobante = '01' AND base_exportacion = total));
CREATE UNIQUE INDEX venta_embarque_unico ON venta (empresa_id, embarque_id) WHERE embarque_id IS NOT NULL;
COMMENT ON COLUMN venta.embarque_id IS 'factura de exportación: documento del embarque de Comercial que factura (D-195)';
