-- ============================================================================================================
-- v1.24 · Migración 0116 · Caja del negocio, primera microapp sobre el núcleo (D-258, D-259)
-- Pablo, 26/12: las microapps de JMR pasan a NEX.IA 2.1. El pequeño negocio (puesto de mercado, bodega, barbería) anota cada venta y cada
-- gasto con un toque, por medio de pago (efectivo, Yape, Plin) y, si quiere, por colaborador (el barbero que hizo el corte); ve la caja del
-- día y la cierra contando el efectivo. Cada movimiento es un documento CJN; la venta publica su evento y Contabilidad, si está contratada,
-- arma el asiento con la plantilla caja_negocio.venta, configurable (D-213). Una venta mal anotada se anula con motivo: el documento queda
-- anulado, la anulación publica caja_negocio.venta_anulada (asiento espejo) y nada se borra. Un día cerrado no admite movimientos.
-- Edición nueva NEXIA Microapps: solo trae esta microapp (y la cobranza de cuotas cuando esté completa).
-- ============================================================================================================
ALTER TABLE edicion DROP CONSTRAINT edicion_codigo_check;
ALTER TABLE edicion ADD CONSTRAINT edicion_codigo_check CHECK (codigo IN ('confeccion','textil','manufactura','comercial','contable','export','agro','micro','enterprise'));
INSERT INTO edicion VALUES ('micro', 'NEXIA Microapps');
INSERT INTO edicion_modulo SELECT 'micro', m.codigo, false FROM modulo m WHERE m.capa = 'modulo';
INSERT INTO modulo (codigo, nombre, capa) VALUES ('caja_negocio', 'Caja del negocio', 'modulo');
INSERT INTO edicion_modulo SELECT e.codigo, 'caja_negocio', e.codigo IN ('micro','enterprise') FROM edicion e;
INSERT INTO permiso VALUES ('caja_negocio.movimiento.registrar','caja_negocio','Anotar ventas y gastos en la caja del negocio y cerrar el día',false),
                           ('caja_negocio.movimiento.anular','caja_negocio','Anular un movimiento de la caja del negocio con su motivo',false),
                           ('caja_negocio.maestro.administrar','caja_negocio','Configurar el negocio, sus conceptos y sus colaboradores',false);

CREATE TABLE cjn_config (                                                   -- datos del negocio
  empresa_id uuid NOT NULL REFERENCES empresa(id) PRIMARY KEY,
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),               -- nombre con que el dueño conoce su negocio
  giro text NOT NULL CHECK (giro IN ('mercaderia','servicio'))                -- vende mercadería (puesto, bodega) o servicios (barbería)
);

CREATE TABLE cjn_colaborador (                                              -- quien atiende (barbero, vendedor); opcional en cada venta
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 60),
  activo boolean NOT NULL DEFAULT true,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, nombre)
);

CREATE TABLE cjn_concepto (                                                 -- botón de venta o de gasto con su precio sugerido
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  tipo text NOT NULL CHECK (tipo IN ('venta','gasto')),
  nombre text NOT NULL CHECK (length(nombre) BETWEEN 2 AND 60),
  precio numeric(12,2) CHECK (precio > 0),                                    -- importe que se propone al tocar el botón; se puede cambiar
  activo boolean NOT NULL DEFAULT true,
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, tipo, nombre)
);

CREATE TABLE cjn_movimiento (                                               -- venta o gasto anotado (documento CJN)
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('venta','gasto')),
  fecha date NOT NULL,
  concepto_id uuid NOT NULL,
  colaborador_id uuid,
  medio text NOT NULL CHECK (medio IN ('efectivo','yape','plin')),
  importe numeric(12,2) NOT NULL CHECK (importe > 0),
  nota text CHECK (length(nota) BETWEEN 1 AND 120),
  anulado boolean NOT NULL DEFAULT false,
  motivo_anulacion text CHECK (length(motivo_anulacion) BETWEEN 5 AND 200),
  creado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, concepto_id) REFERENCES cjn_concepto(empresa_id, id),
  FOREIGN KEY (empresa_id, colaborador_id) REFERENCES cjn_colaborador(empresa_id, id),
  CHECK (anulado = (motivo_anulacion IS NOT NULL))
);
CREATE INDEX cjn_movimiento_fecha ON cjn_movimiento (empresa_id, fecha);

CREATE TABLE cjn_cierre (                                                   -- cierre del día: lo que el sistema esperaba y lo que se contó
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  fecha date NOT NULL,
  efectivo_esperado numeric(12,2) NOT NULL,                                   -- ventas en efectivo menos gastos en efectivo del día
  efectivo_contado numeric(12,2) NOT NULL CHECK (efectivo_contado >= 0),
  cerrado_por uuid NOT NULL REFERENCES usuario(id),
  cerrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (empresa_id, fecha)
);

DO $$ DECLARE t text; BEGIN
  FOREACH t IN ARRAY ARRAY['cjn_config','cjn_colaborador','cjn_concepto','cjn_movimiento','cjn_cierre'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''caja_negocio'')', t);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=caja_negocio');
  END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON cjn_config, cjn_colaborador, cjn_concepto TO nexia_app;
GRANT SELECT, INSERT ON cjn_movimiento, cjn_cierre TO nexia_app;
GRANT UPDATE (anulado, motivo_anulacion) ON cjn_movimiento TO nexia_app;
