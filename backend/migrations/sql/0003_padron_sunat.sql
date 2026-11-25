-- ============================================================================================================
-- v0.11 · Migración 0003 · Padrón reducido del RUC de SUNAT (D-095)
-- Datos públicos de SUNAT, comunes a todas las empresas: no llevan empresa_id ni RLS. Los carga
-- scripts/importar_padron_sunat.py con el usuario dueño de la base; la aplicación (nexia_app) solo los lee para
-- completar y verificar clientes y proveedores (estado del contribuyente y condición de domicilio).
-- ============================================================================================================

CREATE TABLE padron_sunat (
  ruc char(11) PRIMARY KEY CHECK (ruc ~ '^[0-9]{11}$'),
  razon_social text NOT NULL CHECK (length(razon_social) BETWEEN 1 AND 250),
  estado text NOT NULL CHECK (length(estado) BETWEEN 1 AND 40),          -- ACTIVO, BAJA DE OFICIO, SUSPENSION TEMPORAL...
  condicion text NOT NULL CHECK (length(condicion) BETWEEN 1 AND 40),    -- HABIDO, NO HABIDO, NO HALLADO...
  ubigeo char(6) CHECK (ubigeo ~ '^[0-9]{6}$'),
  direccion text
);

CREATE TABLE padron_sunat_carga (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  cargado_en timestamptz NOT NULL DEFAULT now(),
  registros integer NOT NULL CHECK (registros > 0),
  origen text NOT NULL CHECK (length(origen) BETWEEN 1 AND 300)
);

GRANT SELECT ON padron_sunat, padron_sunat_carga TO nexia_app;

COMMENT ON TABLE padron_sunat IS 'capa=nucleo;modulo=nucleo';
COMMENT ON TABLE padron_sunat_carga IS 'capa=nucleo;modulo=nucleo';
