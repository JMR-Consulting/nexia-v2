-- ============================================================================================================
-- v1.25 · Migración 0117 · Cobranza de cuotas, segunda microapp (D-258, D-260)
-- La junta del mercado cobra cada mes a sus puestos (mantenimiento, luz, agua, vigilancia) y la empresa de taxis cobra una cuota diaria a
-- cada chofer (seis días a la semana, uno libre). Ambas anotaban en cuaderno. Aquí cada asociado (puesto o chofer) pertenece a un grupo
-- (pabellón o paradero); cada cuota tiene su importe y es mensual o diaria con sus días de cobro; al generar el periodo o el día se cargan
-- las cuotas a los asociados activos, y el cobro (documento CBC, efectivo, Yape o Plin) las cancela de la más antigua a la más nueva. El
-- cobro publica su evento solo a Contabilidad: caja o banco contra 759101 (Pablo, 26/12, P-121 a), configurable (D-213). Un cobro mal
-- anotado se anula con motivo, revierte su asiento y devuelve la deuda; nada se borra.
-- ============================================================================================================
INSERT INTO modulo (codigo, nombre, capa) VALUES ('cobranza_cuotas', 'Cobranza de cuotas', 'modulo');
INSERT INTO edicion_modulo SELECT e.codigo, 'cobranza_cuotas', e.codigo IN ('micro','enterprise') FROM edicion e;
INSERT INTO permiso VALUES ('cobranza_cuotas.cobro.registrar','cobranza_cuotas','Cobrar cuotas a los asociados y generar las cuotas del periodo',false),
                           ('cobranza_cuotas.cobro.anular','cobranza_cuotas','Anular un cobro de cuotas con su motivo',false),
                           ('cobranza_cuotas.maestro.administrar','cobranza_cuotas','Configurar la organización, sus grupos, asociados y cuotas',false);

CREATE TABLE cbc_config (                                                   -- la organización que cobra
  empresa_id uuid NOT NULL REFERENCES empresa(id) PRIMARY KEY,
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),
  asociado text NOT NULL CHECK (asociado IN ('puesto','chofer','socio')),     -- cómo llama a quien paga
  grupo text NOT NULL CHECK (grupo IN ('pabellon','paradero','sector'))       -- cómo llama a sus grupos
);

CREATE TABLE cbc_grupo (                                                    -- pabellón del mercado o paradero de taxis
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 60),
  activo boolean NOT NULL DEFAULT true,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, nombre)
);

CREATE TABLE cbc_asociado (                                                 -- puesto o chofer que paga las cuotas
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  codigo text NOT NULL CHECK (length(codigo) BETWEEN 1 AND 20),               -- número del puesto (A-14) o del chofer (07)
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),               -- titular del puesto o nombre del chofer
  grupo_id uuid,
  telefono text CHECK (telefono ~ '^[1-9][0-9]{7,14}$'),                      -- WhatsApp con código de país, sin «+»
  activo boolean NOT NULL DEFAULT true,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, codigo),
  FOREIGN KEY (empresa_id, grupo_id) REFERENCES cbc_grupo(empresa_id, id)
);

CREATE TABLE cbc_cuota (                                                    -- lo que se cobra: mantenimiento, vigilancia, cuota diaria
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 60),
  importe numeric(12,2) NOT NULL CHECK (importe > 0),
  periodicidad text NOT NULL CHECK (periodicidad IN ('mensual','diaria')),
  dias smallint[] CHECK (dias <@ ARRAY[1,2,3,4,5,6,7]::smallint[] AND cardinality(dias) BETWEEN 1 AND 7),   -- días de cobro (ISO: 1 lunes … 7 domingo)
  activo boolean NOT NULL DEFAULT true,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, nombre),
  CHECK ((periodicidad = 'diaria') = (dias IS NOT NULL))
);

CREATE TABLE cbc_cargo (                                                    -- cuota cargada a un asociado por un mes o un día
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  asociado_id uuid NOT NULL,
  cuota_id uuid NOT NULL,
  fecha date NOT NULL,                                                        -- el día cobrado, o el primer día del mes cobrado
  importe numeric(12,2) NOT NULL CHECK (importe > 0),
  pagado numeric(12,2) NOT NULL DEFAULT 0 CHECK (pagado >= 0),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, asociado_id, cuota_id, fecha),                          -- una cuota no se carga dos veces el mismo periodo
  FOREIGN KEY (empresa_id, asociado_id) REFERENCES cbc_asociado(empresa_id, id),
  FOREIGN KEY (empresa_id, cuota_id) REFERENCES cbc_cuota(empresa_id, id),
  CHECK (pagado <= importe)
);
CREATE INDEX cbc_cargo_pendiente ON cbc_cargo (empresa_id, asociado_id, fecha) WHERE pagado < importe;

CREATE TABLE cbc_cobro (                                                    -- cobro a un asociado (documento CBC)
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  asociado_id uuid NOT NULL,
  fecha date NOT NULL,
  medio text NOT NULL CHECK (medio IN ('efectivo','yape','plin')),
  importe numeric(12,2) NOT NULL CHECK (importe > 0),
  anulado boolean NOT NULL DEFAULT false,
  motivo_anulacion text CHECK (length(motivo_anulacion) BETWEEN 5 AND 200),
  creado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, asociado_id) REFERENCES cbc_asociado(empresa_id, id),
  CHECK (anulado = (motivo_anulacion IS NOT NULL))
);
CREATE INDEX cbc_cobro_fecha ON cbc_cobro (empresa_id, fecha);

CREATE TABLE cbc_aplicacion (                                               -- qué cuotas canceló cada cobro y por cuánto
  empresa_id uuid NOT NULL,
  cobro_id uuid NOT NULL,
  cargo_id uuid NOT NULL,
  importe numeric(12,2) NOT NULL CHECK (importe > 0),
  PRIMARY KEY (empresa_id, cobro_id, cargo_id),
  FOREIGN KEY (empresa_id, cobro_id) REFERENCES cbc_cobro(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, cargo_id) REFERENCES cbc_cargo(empresa_id, id)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['cbc_config','cbc_grupo','cbc_asociado','cbc_cuota','cbc_cargo','cbc_cobro','cbc_aplicacion'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''cobranza_cuotas'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=cobranza_cuotas');
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON cbc_config, cbc_grupo, cbc_asociado, cbc_cuota TO nexia_app;
GRANT SELECT, INSERT ON cbc_cargo, cbc_cobro, cbc_aplicacion TO nexia_app;
GRANT UPDATE (pagado) ON cbc_cargo TO nexia_app;
GRANT UPDATE (anulado, motivo_anulacion) ON cbc_cobro TO nexia_app;
