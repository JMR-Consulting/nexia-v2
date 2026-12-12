-- ============================================================================================================
-- v0.96 · Migración 0088 · Todos los asientos son configurables (D-213, Pablo 12/12)
-- La empresa sale con una plantilla, pero cada contador la cambia a su estilo: ningún módulo fija una cuenta en su código. Productos en
-- proceso de Manufactura y de las campañas de Agro guardaban la cuenta (231201/231202, 231101/352201); ahora guardan la etapa de la OP
-- (corte o proceso) o la clase de cultivo de la campaña (transitorio o permanente), y la cuenta de cada una la pone la plantilla.
-- ============================================================================================================
ALTER TABLE mfg_proceso DROP CONSTRAINT mfg_proceso_cuenta_check;
ALTER TABLE mfg_proceso RENAME COLUMN cuenta TO etapa;
ALTER TABLE mfg_proceso ALTER COLUMN etapa TYPE text;
UPDATE mfg_proceso SET etapa = CASE etapa WHEN '231201' THEN 'corte' ELSE 'proceso' END;
ALTER TABLE mfg_proceso ADD CONSTRAINT mfg_proceso_etapa_check CHECK (etapa IN ('corte','proceso'));

ALTER TABLE agr_campana_proceso DROP CONSTRAINT agr_campana_proceso_cuenta_check;
ALTER TABLE agr_campana_proceso RENAME COLUMN cuenta TO clase;
UPDATE agr_campana_proceso SET clase = CASE clase WHEN '352201' THEN 'permanente' ELSE 'transitorio' END;
ALTER TABLE agr_campana_proceso ADD CONSTRAINT agr_campana_proceso_clase_check CHECK (clase IN ('transitorio','permanente'));
