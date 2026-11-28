-- ============================================================================================================
-- v0.22 · Migración 0014 · NEXIA Confección: tramos, cupones, horas y destajo (fase 4, bloque 4.4; D-116)
-- Decisiones de Pablo (28/11): el cupón desprendible del ticket es el registro principal de la producción, con el parte
-- diario en papel como alternativa (C-10); tres sistemas de costura, línea, prenda completa y modular, elegidos por orden
-- con valor por defecto de la línea (C-12); en el modular el destajo del módulo se reparte por horas trabajadas (C-11).
-- Fichas numéricas para escanear o teclear: operario 1 a 8999, línea o módulo 9001 a 9999. La ruta del modelo se copia
-- a la orden al registrarla y se agrupa en tramos: cada tramo es un cupón del ticket, con la suma de minutos y tarifas.
-- Código del cupón (10 dígitos): orden (4) + paquete (3) + tramo (2) + verificador (Luhn).
-- ============================================================================================================

ALTER TABLE conf_linea ADD COLUMN ficha smallint CHECK (ficha BETWEEN 9001 AND 9999),
  ADD COLUMN sistema text NOT NULL DEFAULT 'linea' CHECK (sistema IN ('linea','prenda_completa','modular'));
UPDATE conf_linea l SET ficha = 9000 + x.n FROM (SELECT id, row_number() OVER (PARTITION BY empresa_id ORDER BY codigo) AS n FROM conf_linea) x WHERE x.id = l.id;
ALTER TABLE conf_linea ALTER COLUMN ficha SET NOT NULL, ADD CONSTRAINT conf_linea_ficha_uq UNIQUE (empresa_id, ficha);

ALTER TABLE conf_operario ADD COLUMN ficha smallint CHECK (ficha BETWEEN 1 AND 8999);
UPDATE conf_operario o SET ficha = x.n FROM (SELECT id, row_number() OVER (PARTITION BY empresa_id ORDER BY codigo) AS n FROM conf_operario) x WHERE x.id = o.id;
ALTER TABLE conf_operario ALTER COLUMN ficha SET NOT NULL, ADD CONSTRAINT conf_operario_ficha_uq UNIQUE (empresa_id, ficha);

ALTER TABLE conf_orden ADD COLUMN sistema text NOT NULL DEFAULT 'linea' CHECK (sistema IN ('linea','prenda_completa','modular'));
ALTER TABLE conf_paquete ADD CONSTRAINT conf_paquete_numero_max CHECK (numero <= 999);

CREATE TABLE conf_orden_operacion (
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  secuencia smallint NOT NULL CHECK (secuencia BETWEEN 1 AND 200),
  operacion_id uuid NOT NULL,
  minutos numeric(8,3) NOT NULL CHECK (minutos > 0),
  tarifa numeric(10,4) NOT NULL CHECK (tarifa >= 0),
  PRIMARY KEY (empresa_id, orden_id, secuencia),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, operacion_id) REFERENCES conf_operacion(empresa_id, id)
);

CREATE TABLE conf_tramo (
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  numero smallint NOT NULL CHECK (numero BETWEEN 1 AND 99),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 60),
  secuencias smallint[] NOT NULL CHECK (cardinality(secuencias) >= 1),
  minutos numeric(10,3) NOT NULL CHECK (minutos > 0),
  tarifa numeric(12,4) NOT NULL CHECK (tarifa >= 0),
  PRIMARY KEY (empresa_id, orden_id, numero),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES conf_orden(empresa_id, documento_id)
);

CREATE TABLE conf_avance (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL,
  orden_id uuid NOT NULL,
  paquete_id uuid NOT NULL,
  tramo smallint NOT NULL,
  operario_id uuid,
  linea_id uuid,                                                      -- módulo que cobra el cupón (sistema modular)
  cantidad integer NOT NULL CHECK (cantidad > 0),
  fecha date NOT NULL,
  origen text NOT NULL CHECK (origen IN ('cupon','parte')),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK ((operario_id IS NULL) <> (linea_id IS NULL)),
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, paquete_id) REFERENCES conf_paquete(empresa_id, id),
  FOREIGN KEY (empresa_id, orden_id, tramo) REFERENCES conf_tramo(empresa_id, orden_id, numero),
  FOREIGN KEY (empresa_id, operario_id) REFERENCES conf_operario(empresa_id, id),
  FOREIGN KEY (empresa_id, linea_id) REFERENCES conf_linea(empresa_id, id)
);
CREATE INDEX conf_avance_fecha ON conf_avance (empresa_id, fecha);

CREATE TABLE conf_asistencia (
  empresa_id uuid NOT NULL,
  operario_id uuid NOT NULL,
  fecha date NOT NULL,
  horas numeric(4,2) NOT NULL CHECK (horas > 0 AND horas <= 24),
  PRIMARY KEY (empresa_id, operario_id, fecha),
  FOREIGN KEY (empresa_id, operario_id) REFERENCES conf_operario(empresa_id, id)
);

-- Órdenes ya registradas: copia de la ruta del modelo y un tramo por operación (sistema línea)
INSERT INTO conf_orden_operacion (empresa_id, orden_id, secuencia, operacion_id, minutos, tarifa)
SELECT o.empresa_id, o.documento_id, r.secuencia, r.operacion_id, r.minutos, r.tarifa
FROM conf_orden o JOIN conf_modelo_operacion r ON r.empresa_id = o.empresa_id AND r.modelo_id = o.modelo_id;
INSERT INTO conf_tramo (empresa_id, orden_id, numero, nombre, secuencias, minutos, tarifa)
SELECT x.empresa_id, x.orden_id, row_number() OVER (PARTITION BY x.orden_id ORDER BY x.secuencia), left(p.nombre, 60), ARRAY[x.secuencia], x.minutos, x.tarifa
FROM conf_orden_operacion x JOIN conf_operacion p ON p.empresa_id = x.empresa_id AND p.id = x.operacion_id;

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['conf_orden_operacion','conf_tramo','conf_avance','conf_asistencia'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''confeccion'')', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=confeccion');
  END LOOP;
END $$;
GRANT DELETE ON conf_tramo, conf_asistencia TO nexia_app;
CREATE TRIGGER auditar_conf_tramo AFTER INSERT OR UPDATE OR DELETE ON conf_tramo FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_conf_avance AFTER INSERT OR UPDATE ON conf_avance FOR EACH ROW EXECUTE FUNCTION tg_auditar();
CREATE TRIGGER auditar_conf_asistencia AFTER INSERT OR UPDATE OR DELETE ON conf_asistencia FOR EACH ROW EXECUTE FUNCTION tg_auditar();
