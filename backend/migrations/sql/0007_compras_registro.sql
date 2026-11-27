-- ============================================================================================================
-- v0.15 · Migración 0007 · Alcance de Compras y Ventas y permisos de registro (fase 3, bloques 3.2 y 3.8; D-103)
-- Contabilidad trae Compras y Ventas con alcance «registro» (comprobantes con su asiento, sin flujo operativo); al
-- contratar el módulo completo el alcance pasa a «completo» y el registro manual de ese lado se desactiva (NX147).
-- La regla la valida la base por el origen de cada comprobante.
-- ============================================================================================================

INSERT INTO permiso VALUES
 ('compras.comprobante.registrar','compras','Registrar y confirmar comprobantes de compra',false),
 ('ventas.comprobante.registrar','ventas','Registrar y confirmar comprobantes de venta',false);

ALTER TABLE modulo_empresa
  ADD COLUMN alcance text NOT NULL DEFAULT 'completo' CONSTRAINT modulo_empresa_alcance_valor_check CHECK (alcance IN ('registro','completo')),
  ADD CONSTRAINT modulo_empresa_alcance_modulo_check CHECK (alcance = 'completo' OR modulo IN ('compras','ventas'));

CREATE FUNCTION modulo_alcance(p_modulo text, p_fecha date DEFAULT current_date) RETURNS text
LANGUAGE sql STABLE AS $$
  SELECT alcance FROM modulo_empresa WHERE empresa_id = app_empresa_id() AND modulo = p_modulo
     AND estado IN ('activo','en_cierre') AND vigencia @> p_fecha $$;
GRANT EXECUTE ON FUNCTION modulo_alcance(text, date) TO nexia_app, nexia_motor;

ALTER TABLE compra ADD COLUMN origen text NOT NULL DEFAULT 'registro' CHECK (origen IN ('registro','operacion','sire'));

-- registro: solo con alcance registro; operacion: solo con el módulo completo; sire: en ambos (bandeja de revisión)
CREATE FUNCTION tg_compra_origen() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_alc text := modulo_alcance('compras');
BEGIN
  IF NEW.origen = 'registro' AND v_alc = 'completo' THEN
    RAISE EXCEPTION 'NX147 el registro contable de compras está desactivado: la empresa tiene el módulo completo de Compras';
  ELSIF NEW.origen = 'operacion' AND v_alc = 'registro' THEN
    RAISE EXCEPTION 'NX147 las compras operativas exigen el módulo completo de Compras';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER compra_origen BEFORE INSERT ON compra FOR EACH ROW EXECUTE FUNCTION tg_compra_origen();

-- Las guardas de módulo y de compras corren como el motor (como tg_contabilidad_activa): FOR SHARE sobre modulo_empresa
-- exige un privilegio que la aplicación no tiene.
ALTER FUNCTION tg_modulo_activo() OWNER TO nexia_motor;
ALTER FUNCTION tg_modulo_activo() SECURITY DEFINER SET search_path = public, pg_temp;
ALTER FUNCTION tg_compra_coherente() OWNER TO nexia_motor;
ALTER FUNCTION tg_compra_coherente() SECURITY DEFINER SET search_path = public, pg_temp;
ALTER FUNCTION tg_compra_origen() OWNER TO nexia_motor;
ALTER FUNCTION tg_compra_origen() SECURITY DEFINER SET search_path = public, pg_temp;
