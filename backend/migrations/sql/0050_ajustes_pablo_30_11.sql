-- ============================================================================================================
-- v0.58 · Migración 0050 · Ajustes con las respuestas de Pablo del 30/11 (D-156 a D-158)
-- P-85: tolerancia de embarque acordada con cada cliente: se puede exportar más de lo pedido, hasta 103 % o hasta 105 %.
-- P-83: la guía de remisión del remitente no siempre llega: falta en el expediente como alerta, y se distingue por el rubro del ítem
--       (los rubros de servicios no la exigen).
-- P-87: la mayor merma de un proceso se reclama al taller y se acuerda un descuento; de la nota de crédito basta su número.
-- ============================================================================================================
-- P-85 · Comercial y exportación
CREATE TABLE com_tolerancia_cliente (
  empresa_id uuid NOT NULL,
  cliente_id uuid NOT NULL,
  porcentaje numeric(4,2) NOT NULL CHECK (porcentaje > 0 AND porcentaje <= 5),   -- exceso sobre lo pedido por estilo, color y talla
  PRIMARY KEY (empresa_id, cliente_id),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id)
);
-- P-83 · Contabilidad (control tributario)
ALTER TABLE ctb_comprobante ADD COLUMN rubros uuid[];                       -- rubros de sus líneas, como llegan en el evento
UPDATE ctb_comprobante c SET rubros = (SELECT array_agg(DISTINCT CAST(l ->> 'rubro_id' AS uuid)) FROM evento e, jsonb_array_elements(e.datos -> 'lineas') l
                                       WHERE e.empresa_id = c.empresa_id AND e.documento_id = c.documento_id AND l ? 'rubro_id');
CREATE TABLE ctb_rubro_sin_guia (                                          -- rubros cuyo comprobante no lleva guía del remitente (servicios)
  empresa_id uuid NOT NULL,
  rubro_id uuid NOT NULL,
  PRIMARY KEY (empresa_id, rubro_id),
  FOREIGN KEY (empresa_id, rubro_id) REFERENCES rubro(empresa_id, id)
);
-- P-87 · Textil
CREATE TABLE tex_reclamo_merma (
  empresa_id uuid NOT NULL,
  id uuid NOT NULL DEFAULT gen_random_uuid(),
  partida_id uuid NOT NULL,
  etapa text NOT NULL CHECK (etapa IN ('tejido','tenido','lavado')),
  tercero_id uuid NOT NULL,
  kilos numeric(12,3) NOT NULL CHECK (kilos > 0),                            -- exceso de merma sobre la tolerancia al cerrar
  fecha date NOT NULL,
  nota_credito text CHECK (nota_credito ~ '^[A-Z0-9]{4}-[0-9]{1,8}$'),
  descuento numeric(12,2) CHECK (descuento >= 0),
  PRIMARY KEY (empresa_id, id),
  UNIQUE (empresa_id, partida_id, etapa, tercero_id),
  FOREIGN KEY (empresa_id, partida_id) REFERENCES tex_partida(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id),
  CHECK ((nota_credito IS NULL) = (descuento IS NULL))
);
DO $$ DECLARE t text; m text; BEGIN
  FOREACH t IN ARRAY ARRAY['com_tolerancia_cliente','ctb_rubro_sin_guia','tex_reclamo_merma'] LOOP
    m := CASE left(t, 3) WHEN 'com' THEN 'comercial' WHEN 'ctb' THEN 'contabilidad' ELSE 'textil' END;
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(%L)', t, m);
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=' || m);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
  END LOOP;
END $$;
GRANT SELECT, INSERT, DELETE ON com_tolerancia_cliente, ctb_rubro_sin_guia TO nexia_app;
GRANT SELECT, INSERT, UPDATE ON tex_reclamo_merma TO nexia_app;
