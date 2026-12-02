-- ============================================================================================================
-- v0.66 · Migración 0058 · Catálogo: Corte, Acabado y Calidad como submódulos de Manufactura (D-168; D-155, M-3)
-- Con M.3, M.5 y M.6 completos entran al catálogo. Cada uno se contrata y se desmonta por separado y exige el núcleo de OP de Manufactura.
-- La distribución de la OP por color y talla queda en el núcleo, porque la OP desde el pedido la carga (D-167). La edición NEXIA Manufactura
-- los incluye; en las demás son adicionales; Enterprise incluye todo.
-- ============================================================================================================
INSERT INTO modulo (codigo, nombre, capa, padre) VALUES
 ('corte', 'Corte', 'modulo', 'manufactura'), ('acabado', 'Acabado', 'modulo', 'manufactura'), ('calidad', 'Calidad', 'modulo', 'manufactura');
INSERT INTO modulo_dependencia VALUES ('corte', 'manufactura', true), ('acabado', 'manufactura', true), ('calidad', 'manufactura', true);
INSERT INTO edicion_modulo
SELECT e.codigo, m.codigo, e.codigo IN ('manufactura', 'enterprise') FROM edicion e CROSS JOIN modulo m
WHERE m.codigo IN ('corte', 'acabado', 'calidad') AND e.codigo IN (SELECT DISTINCT edicion FROM edicion_modulo);
DO $$ DECLARE t text; m text; BEGIN
  FOR t, m IN SELECT * FROM (VALUES ('mfg_corte','corte'), ('mfg_corte_tela','corte'), ('mfg_corte_atencion','corte'), ('mfg_tendido','corte'),
                                    ('mfg_corte_merma','corte'), ('mfg_caja','acabado'), ('mfg_saldo','acabado'), ('mfg_defecto','calidad'),
                                    ('mfg_inspeccion','calidad'), ('mfg_inspeccion_defecto','calidad')) x LOOP
    EXECUTE format('DROP TRIGGER modulo_activo ON %I', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(%L)', t, m);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=' || m);
  END LOOP;
END $$;
