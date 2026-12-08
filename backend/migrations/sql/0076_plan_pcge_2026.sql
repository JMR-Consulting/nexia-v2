-- ============================================================================================================
-- v0.84 · Migración 0076 · Plan de cuentas sobre el árbol del PCGE 2026 de Pablo (D-193, 08/12/2026)
-- La plantación permanente en desarrollo es de origen vegetal: 352201 (la 3521 es de origen animal en el plan de Pablo).
-- El plan, sus agrupadores de 2 a 5 dígitos y la reasignación de cuentas viven en scripts/plan_pcge_2026.py y plan_pcge_referencia.py.
-- ============================================================================================================
ALTER TABLE agr_campana_proceso DROP CONSTRAINT agr_campana_proceso_cuenta_check;
UPDATE agr_campana_proceso SET cuenta = '352201' WHERE cuenta = '352101';
ALTER TABLE agr_campana_proceso ADD CONSTRAINT agr_campana_proceso_cuenta_check CHECK (cuenta IN ('231101','352201'));
