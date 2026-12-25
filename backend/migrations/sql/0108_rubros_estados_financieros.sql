-- 0108 · D-249: rubros de los estados financieros para el Libro de Inventarios y Balances (PLE 3.1 y 3.20, tabla 34 del Anexo 3,
-- catálogo 01 SMV Sector Diversas). Cada empresa asigna sus cuentas, por prefijo, a un rubro del Estado de Situación Financiera o del
-- Estado de Resultados; NEX.IA siembra una asignación por defecto del PCGE que el contador cambia a su criterio (como las plantillas, D-213).
-- codigo_contrario: rubro que toma la cuenta cuando su saldo es de naturaleza contraria (p. ej. el IGV a favor en la 40 va al activo).
CREATE TABLE ctb_rubro_eeff (
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  prefijo text NOT NULL CHECK (prefijo ~ '^[1-9][0-9]{0,5}$'),
  codigo text NOT NULL CHECK (codigo ~ '^[12]D0[1-7][0-9]{2}$|^2D01ST$'),
  codigo_contrario text CHECK (codigo_contrario ~ '^1D0[1-7][0-9]{2}$'),
  PRIMARY KEY (empresa_id, prefijo),
  CHECK ((left(prefijo, 1) BETWEEN '1' AND '5') = (left(codigo, 2) = '1D')),
  CHECK (codigo_contrario IS NULL OR left(codigo, 2) = '1D')
);
ALTER TABLE ctb_rubro_eeff ENABLE ROW LEVEL SECURITY;
ALTER TABLE ctb_rubro_eeff FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON ctb_rubro_eeff USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON ctb_rubro_eeff FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('contabilidad');
GRANT SELECT, INSERT, UPDATE, DELETE ON ctb_rubro_eeff TO nexia_app;
GRANT SELECT ON ctb_rubro_eeff TO nexia_motor;
COMMENT ON TABLE ctb_rubro_eeff IS 'capa=modulo;modulo=contabilidad';
CREATE TRIGGER auditar_ctb_rubro_eeff AFTER INSERT OR UPDATE OR DELETE ON ctb_rubro_eeff FOR EACH ROW EXECUTE FUNCTION tg_auditar();
