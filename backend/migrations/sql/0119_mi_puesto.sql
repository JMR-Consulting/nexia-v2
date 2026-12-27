-- ============================================================================================================
-- v1.27 · Migración 0119 · Mi Puesto, tercera microapp (D-264)
-- El puesto de mercado (pollería, carnes, verduras, frutas, abarrotes, especería, menú o juguería, bazar) cierra el día con tres números:
-- lo que vendió en efectivo, lo que vendió por Yape o Plin y lo que compró o gastó; según el rubro anota además la merma (kilos o soles) o
-- los platos vendidos. Cada cierre es un documento MPT: la venta publica mi_puesto.cierre y Contabilidad, si está contratada, arma el
-- asiento con la plantilla vigente (D-213). Corregir el cierre anula el anterior (asiento espejo, mi_puesto.cierre_anulado) y registra el
-- nuevo: nada se borra. Además lleva el fiado de sus clientes y lo que debe a sus proveedores (control propio, sin asiento) y la lista de
-- productos que se acaban para ir al mayorista.
-- ============================================================================================================
INSERT INTO modulo (codigo, nombre, capa) VALUES ('mi_puesto', 'Mi Puesto', 'modulo');
INSERT INTO edicion_modulo SELECT e.codigo, 'mi_puesto', e.codigo IN ('micro','enterprise') FROM edicion e;
INSERT INTO permiso VALUES ('mi_puesto.cierre.registrar','mi_puesto','Cerrar el día del puesto, anotar fiado y pagos y llevar clientes, proveedores y productos',false),
                           ('mi_puesto.cierre.anular','mi_puesto','Anular el cierre del día o un movimiento de deuda con su motivo',false),
                           ('mi_puesto.maestro.administrar','mi_puesto','Configurar el nombre y el rubro del puesto',false);

CREATE TABLE mpt_config (                                                   -- datos del puesto
  empresa_id uuid NOT NULL REFERENCES empresa(id) PRIMARY KEY,
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),
  rubro text NOT NULL CHECK (rubro IN ('polleria','carnes','verduras','frutas','abarrotes','especeria','menu','bazar'))
);

CREATE TABLE mpt_cierre (                                                   -- cierre del día (documento MPT); uno vigente por día
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  fecha date NOT NULL,
  efectivo numeric(12,2) NOT NULL CHECK (efectivo >= 0),                      -- vendido en efectivo
  billetera numeric(12,2) NOT NULL CHECK (billetera >= 0),                    -- vendido por Yape o Plin
  compras numeric(12,2) NOT NULL CHECK (compras >= 0),                        -- comprado y gastado en el día
  kg_comprados numeric(10,2) CHECK (kg_comprados > 0),                        -- pollería y carnes
  precio_kg numeric(10,2) CHECK (precio_kg > 0),
  kg_merma numeric(10,2) CHECK (kg_merma >= 0),                               -- pellejo, grasa, hueso
  subproductos numeric(12,2) CHECK (subproductos >= 0),                       -- menudencia, patas, recortes vendidos
  merma_soles numeric(12,2) CHECK (merma_soles >= 0),                         -- verduras, frutas, especería: lo botado o rematado
  platos integer CHECK (platos > 0),                                          -- menú y juguería
  anulado boolean NOT NULL DEFAULT false,
  motivo_anulacion text CHECK (length(motivo_anulacion) BETWEEN 5 AND 200),
  creado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  CHECK (kg_merma IS NULL OR kg_merma < kg_comprados),
  CHECK (anulado = (motivo_anulacion IS NOT NULL))
);
CREATE UNIQUE INDEX mpt_cierre_vigente ON mpt_cierre (empresa_id, fecha) WHERE NOT anulado;

CREATE TABLE mpt_persona (                                                  -- cliente con fiado o proveedor al que se debe
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  tipo text NOT NULL CHECK (tipo IN ('cliente','proveedor')),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 60),
  telefono text CHECK (telefono ~ '^[1-9][0-9]{7,14}$'),                      -- WhatsApp con código de país (51…)
  activo boolean NOT NULL DEFAULT true,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, tipo, nombre)
);

CREATE TABLE mpt_deuda (                                                    -- fió o compré fiado (deuda) y pagó o le pagué (pago)
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  persona_id uuid NOT NULL,
  fecha date NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('deuda','pago')),
  importe numeric(12,2) NOT NULL CHECK (importe > 0),
  nota text CHECK (length(nota) BETWEEN 1 AND 120),
  anulado boolean NOT NULL DEFAULT false,
  motivo_anulacion text CHECK (length(motivo_anulacion) BETWEEN 5 AND 200),
  creado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, id),
  FOREIGN KEY (empresa_id, persona_id) REFERENCES mpt_persona(empresa_id, id),
  CHECK (anulado = (motivo_anulacion IS NOT NULL))
);
CREATE INDEX mpt_deuda_persona ON mpt_deuda (empresa_id, persona_id);

CREATE TABLE mpt_producto (                                                 -- lo que se acaba: hay, queda poco, se acabó
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 60),
  estado text NOT NULL DEFAULT 'hay' CHECK (estado IN ('hay','poco','acabo')),
  activo boolean NOT NULL DEFAULT true,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, nombre)
);

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['mpt_config','mpt_cierre','mpt_persona','mpt_deuda','mpt_producto'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(%L)', t, 'mi_puesto');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=mi_puesto');
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON mpt_config, mpt_persona, mpt_producto TO nexia_app;
GRANT SELECT, INSERT ON mpt_cierre, mpt_deuda TO nexia_app;
GRANT UPDATE (anulado, motivo_anulacion) ON mpt_cierre, mpt_deuda TO nexia_app;
