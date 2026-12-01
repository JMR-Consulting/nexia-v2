-- ============================================================================================================
-- v0.55 · Migración 0047 · NEXIA Textil X.4: teñido y lavado (D-153)
-- La tela cruda apta (recibida y no rechazada) va a teñir, a planta o a una tintorería tercero, con su guía y el color aprobado; la
-- tela teñida (o la cruda, si no se tiñe) va a lavar. Cada envío lleva la clase de la tabla de tolerancias (general, claro, oscuro…)
-- con que se mide su merma (teñido de 6 % a 15 %, D-151). Pablo (30/11): tintorería y lavandería cobran sobre los kilos que reciben
-- y entregan con la merma descontada.
-- ============================================================================================================
ALTER TABLE tex_movimiento ADD COLUMN clase text NOT NULL DEFAULT 'general' CHECK (length(clase) BETWEEN 2 AND 30);
ALTER TABLE tex_movimiento ADD COLUMN color text CHECK (length(color) BETWEEN 2 AND 60);  -- color aprobado, en el envío a teñir
ALTER TABLE tex_movimiento ADD CONSTRAINT tex_movimiento_color_tenido CHECK (color IS NULL OR (etapa = 'tenido' AND tipo = 'envio'));
-- Ruta libre (D-150): la tela sale del almacén del dueño (origen vacío) o directo del taller anterior, de taller en taller
ALTER TABLE tex_movimiento ADD COLUMN origen_id uuid;
ALTER TABLE tex_movimiento ADD CONSTRAINT tex_movimiento_origen_fkey FOREIGN KEY (empresa_id, origen_id) REFERENCES tercero(empresa_id, id);
ALTER TABLE tex_movimiento ADD CONSTRAINT tex_movimiento_origen_envio CHECK (origen_id IS NULL OR (tipo = 'envio' AND etapa <> 'tejido'));
