-- ============================================================================================================
-- v0.30 · Migración 0022 · Destino mensual del costo de las órdenes (P-69, opción B; Pablo, 28/11; D-124)
-- La MOD imputada (documento LMO) va a 923101 y el CIF repartido (documento DCI) a 924101, ambos con la orden como anexo; el
-- CIF fijo no absorbido a 925101; todo contra 791101. Las plantillas y las cuentas las pone la configuración de la empresa.
-- Para que el destino no se duplique, un centro CIF no lleva cuenta de destino: su gasto entra al CIF por naturaleza y su
-- destino lo da la distribución.
-- ============================================================================================================
ALTER TABLE centro_costo ADD CONSTRAINT centro_costo_cif_sin_destino CHECK (NOT cif OR cuenta_destino IS NULL);
