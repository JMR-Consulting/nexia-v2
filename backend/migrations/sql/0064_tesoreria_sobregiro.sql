-- ============================================================================================================
-- v0.72 · Migración 0064 · Tesorería: sobregiro del banco y caja en negativo (Pablo, 03/12; D-177)
-- Un pago que deja el banco en negativo se acepta solo si la cuenta tiene sobregiro; por ahora todos los bancos lo tienen.
-- La caja no se bloquea: el pago se registra con la alerta de que la caja cierra en negativo.
-- ============================================================================================================
ALTER TABLE tes_cuenta ADD COLUMN sobregiro boolean NOT NULL DEFAULT false;
ALTER TABLE tes_cuenta ADD CONSTRAINT tes_cuenta_sobregiro_check CHECK (NOT sobregiro OR tipo = 'banco');
UPDATE tes_cuenta SET sobregiro = true WHERE tipo = 'banco';
COMMENT ON COLUMN tes_cuenta.sobregiro IS 'el banco acepta pagos que lo dejan en negativo (D-177); solo cuentas de banco';
