-- ============================================================================================================
-- v0.71 · Migración 0063 · T-Registro: ficha del trabajador (Pablo, 03/12; D-175)
-- Los datos que el T-Registro pide y el contrato no tiene (Anexo 3, estructuras 4, 5 y 11; Anexo 2, tablas paramétricas al 30/11/2026):
-- nombres separados, nacimiento, sexo, celular, correo, dirección con UBIGEO, situación educativa, ocupación, indicadores de la jornada,
-- categoría ocupacional, tipo de pago, SCTR y EPS. Una ficha por trabajador de la empresa. El motivo de fin del vínculo (tabla 17) va en el cese.
-- ============================================================================================================
CREATE TABLE pla_ficha (
  empresa_id uuid NOT NULL,
  trabajador_id uuid NOT NULL,                                               -- el tercero que es trabajador
  apellido_paterno text NOT NULL CHECK (length(apellido_paterno) BETWEEN 1 AND 40),
  apellido_materno text CHECK (length(apellido_materno) BETWEEN 1 AND 40),
  nombres text NOT NULL CHECK (length(nombres) BETWEEN 1 AND 40),
  nacimiento date NOT NULL,
  sexo char(1) NOT NULL CHECK (sexo IN ('1','2')),                          -- 1 masculino, 2 femenino
  nacionalidad varchar(4) CHECK (nacionalidad ~ '^[0-9]{4}$'),              -- tabla 4: solo carné de extranjería o pasaporte
  pais_emisor varchar(3) CHECK (pais_emisor ~ '^[A-Z]{3}$'),                -- tabla 26: solo pasaporte
  celular varchar(9) NOT NULL CHECK (celular ~ '^9[0-9]{8}$'),
  correo text NOT NULL CHECK (length(correo) <= 50 AND correo ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]{2,}$'),
  via_tipo varchar(2) NOT NULL CHECK (via_tipo ~ '^[0-9]{1,2}$'),           -- tabla 5
  via_nombre text NOT NULL CHECK (length(via_nombre) BETWEEN 1 AND 20),
  via_numero varchar(4) CHECK (length(via_numero) >= 1),
  departamento varchar(4) CHECK (length(departamento) >= 1),
  interior varchar(4) CHECK (length(interior) >= 1),
  manzana varchar(4) CHECK (length(manzana) >= 1),
  lote varchar(4) CHECK (length(lote) >= 1),
  kilometro varchar(4) CHECK (length(kilometro) >= 1),
  block varchar(4) CHECK (length(block) >= 1),
  etapa varchar(4) CHECK (length(etapa) >= 1),
  zona_tipo varchar(2) CHECK (zona_tipo ~ '^[0-9]{1,2}$'),                  -- tabla 6
  zona_nombre text CHECK (length(zona_nombre) BETWEEN 1 AND 20),
  referencia text CHECK (length(referencia) BETWEEN 1 AND 40),
  ubigeo char(6) NOT NULL CHECK (ubigeo ~ '^[0-9]{6}$'),                    -- tabla 28
  situacion_educativa char(2) NOT NULL CHECK (situacion_educativa ~ '^[0-9]{2}$'),   -- tabla 9
  ocupacion char(6) NOT NULL CHECK (ocupacion ~ '^[0-9]{6}$'),               -- tabla 30 (sector privado)
  discapacidad boolean NOT NULL DEFAULT false,
  sindicalizado boolean NOT NULL DEFAULT false,
  jornada_atipica boolean NOT NULL DEFAULT false,                            -- régimen alternativo, acumulativo o atípico
  jornada_maxima boolean NOT NULL DEFAULT true,
  nocturno boolean NOT NULL DEFAULT false,
  categoria_ocupacional char(2) NOT NULL CHECK (categoria_ocupacional IN ('01','02','03')),   -- tabla 24: ejecutivo, obrero, empleado
  situacion_especial char(1) NOT NULL DEFAULT '0' CHECK (situacion_especial ~ '^[0-8]$'),   -- tabla 35
  tipo_pago char(1) NOT NULL CHECK (tipo_pago IN ('1','2','3')),            -- tabla 16
  sctr_salud char(1) CHECK (sctr_salud IN ('1','2')),                       -- 1 EsSalud, 2 EPS; sin SCTR, nulo
  sctr_pension char(1) NOT NULL DEFAULT '0' CHECK (sctr_pension IN ('0','1','2')),   -- 0 ninguno, 1 ONP, 2 compañía privada
  eps char(1) CHECK (eps ~ '^[1-7]$'),                                       -- tabla 14: obligatorio si su salud es EPS
  registrado timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, trabajador_id),
  FOREIGN KEY (empresa_id, trabajador_id) REFERENCES tercero(empresa_id, id)
);
ALTER TABLE pla_ficha ENABLE ROW LEVEL SECURITY;
ALTER TABLE pla_ficha FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON pla_ficha USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON pla_ficha FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('planillas');
CREATE TRIGGER auditar_pla_ficha AFTER INSERT OR UPDATE OR DELETE ON pla_ficha FOR EACH ROW EXECUTE FUNCTION tg_auditar();
COMMENT ON TABLE pla_ficha IS 'capa=modulo;modulo=planillas';
GRANT SELECT ON pla_ficha TO nexia_motor;
GRANT SELECT, INSERT, UPDATE ON pla_ficha TO nexia_app;

ALTER TABLE pla_contrato ADD COLUMN motivo_cese char(2) CHECK (motivo_cese ~ '^(0[1-9]|1[0-9]|20|99)$');   -- tabla 17
