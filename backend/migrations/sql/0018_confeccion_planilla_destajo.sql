-- ============================================================================================================
-- v0.26 · Migración 0018 · NEXIA Confección: planilla semanal del destajo (fase 4, bloque 4.6; D-120)
-- Pablo (28/11, P-67): los descuentos del cliente por defectos se trasladan al costurero que los originó; el reproceso y
-- la segunda que detecta el propio taller también se descuentan, a la tarifa del tramo.
-- La planilla (documento PLD) liquida por costurero a destajo lo pendiente hasta su fecha final: cupones propios, parte del
-- módulo por horas, descuentos por defectos, otros descuentos y adelantos. Cada cupón, defecto y ajuste se paga una sola
-- vez (planilla_id). Un neto negativo pasa como descuento a la planilla siguiente. Es la liquidación de la producción, no
-- la planilla legal (EsSalud, AFP/ONP, PLAME), que corresponde al módulo Planillas.
-- ============================================================================================================

CREATE TABLE conf_planilla (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  desde date NOT NULL,
  hasta date NOT NULL CHECK (hasta >= desde),
  total numeric(14,2) NOT NULL,
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);

CREATE TABLE conf_planilla_linea (
  empresa_id uuid NOT NULL,
  planilla_id uuid NOT NULL,
  operario_id uuid NOT NULL,
  horas numeric(8,2) NOT NULL,
  cupones integer NOT NULL,
  prendas integer NOT NULL,
  minutos numeric(14,3) NOT NULL,
  destajo numeric(14,2) NOT NULL,
  parte_modulo numeric(14,2) NOT NULL,
  descuento_defectos numeric(14,2) NOT NULL,
  descuentos numeric(14,2) NOT NULL,
  adelantos numeric(14,2) NOT NULL,
  neto numeric(14,2) NOT NULL,
  eficiencia numeric(6,1),
  PRIMARY KEY (empresa_id, planilla_id, operario_id),
  FOREIGN KEY (empresa_id, planilla_id) REFERENCES conf_planilla(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, operario_id) REFERENCES conf_operario(empresa_id, id)
);

CREATE TABLE conf_ajuste (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  operario_id uuid NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('adelanto','descuento')),
  motivo text NOT NULL CHECK (motivo IN ('adelanto','cliente','saldo','otro')),
  fecha date NOT NULL,
  importe numeric(12,2) NOT NULL CHECK (importe > 0),
  detalle text CHECK (length(detalle) BETWEEN 1 AND 200),
  planilla_id uuid,
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK ((tipo = 'adelanto') = (motivo = 'adelanto')),
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, operario_id) REFERENCES conf_operario(empresa_id, id),
  FOREIGN KEY (empresa_id, planilla_id) REFERENCES conf_planilla(empresa_id, documento_id)
);

ALTER TABLE conf_avance ADD COLUMN planilla_id uuid,
  ADD CONSTRAINT conf_avance_planilla_fk FOREIGN KEY (empresa_id, planilla_id) REFERENCES conf_planilla(empresa_id, documento_id);
ALTER TABLE conf_defecto ADD COLUMN planilla_id uuid,
  ADD CONSTRAINT conf_defecto_planilla_fk FOREIGN KEY (empresa_id, planilla_id) REFERENCES conf_planilla(empresa_id, documento_id);

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['conf_planilla','conf_planilla_linea','conf_ajuste'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''confeccion'')', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=confeccion');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  END LOOP;
END $$;

INSERT INTO permiso VALUES ('confeccion.planilla.cerrar','confeccion','Registrar adelantos y descuentos y cerrar la planilla del destajo',false);
