-- ============================================================================================================
-- v0.29 · Migración 0021 · Edición NEXIA Confección con Ventas (P-70, aprobado por Pablo el 28/11; D-123)
-- El taller factura su servicio con detracción y vincula la factura a la orden (D-122): la edición Confección incluye
-- Ventas, con alcance «registro» (comprobantes emitidos con su asiento si hay Contabilidad, sin flujo operativo).
-- El alcance lo pone la configuración de la empresa; contratar Ventas completo lo pasa a «completo».
-- ============================================================================================================
UPDATE edicion_modulo SET incluido = true WHERE edicion = 'confeccion' AND modulo = 'ventas';
