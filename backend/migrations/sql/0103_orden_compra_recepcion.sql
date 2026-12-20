-- ============================================================================================================
-- v1.11 · Migración 0103 · Compras operativo: orden de compra, recepción y factura contra la orden (D-235)
-- Completa el módulo completo de Compras (D-103, D-234). La orden de compra (OCP) fija proveedor, cantidades y precio; la recepción
-- (RCP) es la nota de ingreso al almacén contra la orden: entra al kárdex al precio de la orden y reconoce la deuda en 421101
-- (facturas no emitidas). La factura se liga a las líneas de la orden: lo recibido sale de la 421101 y no vuelve a entrar al
-- kárdex; la diferencia de precio con la orden va a la cuenta de compra del rubro. Control de tres vías: no se factura más de lo
-- recibido (bienes) ni de lo pedido (servicios).
-- ============================================================================================================
CREATE TABLE orden_compra (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,                                              -- documento OCP (fecha, moneda y proveedor en documento)
  proveedor_id uuid NOT NULL,
  entrega date,                                                            -- fecha de entrega pactada
  condicion_pago text CHECK (length(condicion_pago) BETWEEN 1 AND 120),
  ubicacion_id uuid,                                                       -- almacén donde se reciben los bienes
  observacion text CHECK (length(observacion) BETWEEN 1 AND 500),
  cierre date,                                                             -- cerrada a mano: lo pendiente ya no se recibe ni se factura
  motivo_cierre text CHECK (length(motivo_cierre) BETWEEN 1 AND 250),
  PRIMARY KEY (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento (empresa_id, id),
  FOREIGN KEY (empresa_id, proveedor_id) REFERENCES tercero (empresa_id, id),
  FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion (empresa_id, id),
  CHECK ((cierre IS NULL) = (motivo_cierre IS NULL))
);

CREATE TABLE orden_compra_linea (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  linea integer NOT NULL CHECK (linea BETWEEN 1 AND 9999),
  item_id uuid NOT NULL,
  descripcion text NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 250),
  cantidad numeric(20,6) NOT NULL CHECK (cantidad > 0),
  precio numeric(20,6) NOT NULL CHECK (precio >= 0),                       -- valor unitario sin IGV, en la moneda de la orden
  afectacion text NOT NULL CHECK (afectacion IN ('10','20','30')),
  centro_costo_id uuid,
  objeto_costo_id uuid,
  PRIMARY KEY (empresa_id, documento_id, linea),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES orden_compra (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item (empresa_id, id),
  FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo (empresa_id, id),
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo (empresa_id, id)
);

CREATE TABLE recepcion_compra (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,                                              -- documento RCP (fecha y tipo de cambio en documento)
  orden_id uuid NOT NULL,
  guia text NOT NULL CHECK (guia ~ '^[A-Z0-9]{1,4}-[0-9]{1,8}$'),          -- guía de remisión del proveedor
  ubicacion_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, orden_id, guia),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento (empresa_id, id),
  FOREIGN KEY (empresa_id, orden_id) REFERENCES orden_compra (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion (empresa_id, id)
);

CREATE TABLE recepcion_compra_linea (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  linea integer NOT NULL CHECK (linea BETWEEN 1 AND 9999),
  orden_id uuid NOT NULL,
  orden_linea integer NOT NULL,
  cantidad numeric(20,6) NOT NULL CHECK (cantidad > 0),
  valor numeric(18,2) NOT NULL CHECK (valor >= 0),                         -- en soles: cantidad × precio de la orden × tipo de cambio
  PRIMARY KEY (empresa_id, documento_id, linea),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES recepcion_compra (empresa_id, documento_id),
  FOREIGN KEY (empresa_id, orden_id, orden_linea) REFERENCES orden_compra_linea (empresa_id, documento_id, linea)
);

-- la factura (o su nota) se liga a la línea de la orden; «recibido» es lo que sale de la 421101 por esa línea, en soles
ALTER TABLE compra_linea ADD COLUMN orden_id uuid, ADD COLUMN orden_linea integer, ADD COLUMN recibido numeric(18,2) CHECK (recibido >= 0),
  ADD FOREIGN KEY (empresa_id, orden_id, orden_linea) REFERENCES orden_compra_linea (empresa_id, documento_id, linea),
  ADD CHECK ((orden_id IS NULL) = (orden_linea IS NULL)),
  ADD CHECK (recibido IS NULL OR orden_id IS NOT NULL);
CREATE INDEX compra_linea_orden ON compra_linea (empresa_id, orden_id, orden_linea) WHERE orden_id IS NOT NULL;
CREATE INDEX recepcion_compra_linea_orden ON recepcion_compra_linea (empresa_id, orden_id, orden_linea);

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['orden_compra','orden_compra_linea','recepcion_compra','recepcion_compra_linea'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(%L)', t, 'compras');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=compras');
    EXECUTE format('GRANT SELECT, INSERT ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT UPDATE (cierre, motivo_cierre) ON orden_compra TO nexia_app;

INSERT INTO permiso VALUES ('compras.orden.registrar','compras','Emitir, anular y cerrar órdenes de compra',false),
                           ('compras.recepcion.registrar','compras','Registrar la recepción de bienes contra la orden de compra',false);
-- quien registra compras emite órdenes y recibe; el almacenero recibe
INSERT INTO rol_permiso (empresa_id, rol_id, permiso)
SELECT DISTINCT empresa_id, rol_id, p FROM rol_permiso, unnest(ARRAY['compras.orden.registrar','compras.recepcion.registrar']) p
WHERE permiso = 'compras.comprobante.registrar'
ON CONFLICT DO NOTHING;
INSERT INTO rol_permiso (empresa_id, rol_id, permiso)
SELECT DISTINCT empresa_id, rol_id, 'compras.recepcion.registrar' FROM rol_permiso WHERE permiso = 'almacenes.movimiento.registrar'
ON CONFLICT DO NOTHING;
