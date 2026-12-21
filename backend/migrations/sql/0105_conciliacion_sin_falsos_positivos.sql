-- 0105 · D-241: control de conciliación sin falsos positivos (DDL v1.13)
--   1. Por objeto: solo los objetos de inventario (tipo con controla_inventario) que la empresa lleva en cuentas de existencia (tienen
--      líneas en 2x con su anexo). Los que se costean por naturaleza y destino (partidas, proyectos) no tienen 2x; la campaña agrícola guarda
--      en el libro su costo real hasta el cierre para su resultado (NIC 41, D-190) mientras la cosecha lo traslada en la contabilidad.
--   2. Por fuente: el detalle por evento solo se muestra para un objeto que no cuadra, para ubicar la causa; las OP pasan a la 23 en el
--      cierre de mes (D-171), así que evento por evento el libro y la 23 difieren aunque la OP cuadre.
--   3. Por cuenta: el kárdex se suma por cuenta de existencia (varios rubros pueden compartir la misma cuenta).
CREATE OR REPLACE FUNCTION conciliacion(p_periodo text)
RETURNS TABLE (control text, clave text, libro numeric, contabilidad numeric, kardex numeric, diferencia numeric)
LANGUAGE sql STABLE AS $$
  WITH lib AS (SELECT m.objeto_costo_id oid, sum(m.importe) s FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
               WHERE m.empresa_id = app_empresa_id() AND oc.periodo <= p_periodo GROUP BY 1),
       con AS (SELECT l.anexo_id oid, sum(l.cargo - l.abono) s FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
               JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
               WHERE l.empresa_id = app_empresa_id() AND a.estado IN ('contabilizado','extornado') AND a.periodo <= p_periodo
                 AND l.anexo_tipo = 'objeto_costo' AND c.codigo LIKE '2%' GROUP BY 1),
       obj AS (SELECT o.id, o.codigo, coalesce(lib.s, 0) lib, con.s con FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id
               JOIN con ON con.oid = o.id LEFT JOIN lib ON lib.oid = o.id
               WHERE o.empresa_id = app_empresa_id() AND t.controla_inventario),
       kar AS (SELECT rc.cuenta_existencia cuenta,
                      coalesce(sum(CASE WHEN mi.tipo IN ('ingreso','ajuste_mas','precio_mas') THEN mi.costo_total
                                        WHEN mi.tipo IN ('consumo','venta','perdida','ajuste_menos','devolucion','precio_menos') THEN -mi.costo_total
                                        WHEN mi.tipo = 'compensacion' THEN CASE WHEN mi.ubicacion_destino_id IS NULL THEN -mi.costo_total ELSE mi.costo_total END
                                        ELSE 0 END), 0) v
               FROM rubro_cuenta rc
               LEFT JOIN item i ON i.empresa_id = rc.empresa_id AND i.rubro_id = rc.rubro_id
               LEFT JOIN lote l ON l.empresa_id = i.empresa_id AND l.item_id = i.id AND l.valoracion = 'kardex'
               LEFT JOIN movimiento_inventario mi ON mi.empresa_id = l.empresa_id AND mi.lote_id = l.id AND to_char(mi.fecha, 'YYYY-MM') <= p_periodo
               WHERE rc.empresa_id = app_empresa_id() AND rc.cuenta_existencia IS NOT NULL GROUP BY 1)
  -- 1. Por objeto llevado en cuentas de existencia: saldo del libro de costos = saldo de las 2x con su anexo
  SELECT 'objeto', obj.codigo, obj.lib, obj.con, NULL::numeric, obj.lib - obj.con FROM obj
  UNION ALL
  -- 2. Por fuente, solo para el objeto que no cuadra: lo que cada evento movió en el libro y en las 2x
  SELECT 'fuente', e.tipo || ' ' || left(e.id::text, 8) || ' ' || o.codigo, coalesce(x.lib, 0), coalesce(x.con, 0), NULL, coalesce(x.lib, 0) - coalesce(x.con, 0)
  FROM (SELECT coalesce(a.ev, b.ev) ev, coalesce(a.oid, b.oid) oid, a.s lib, b.s con FROM
          (SELECT oc.evento_id ev, m.objeto_costo_id oid, sum(m.importe) s FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
           WHERE m.empresa_id = app_empresa_id() AND oc.periodo <= p_periodo AND oc.evento_id IS NOT NULL GROUP BY 1, 2) a
        FULL JOIN
          (SELECT a.evento_id ev, l.anexo_id oid, sum(l.cargo - l.abono) s FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
           JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
           WHERE l.empresa_id = app_empresa_id() AND a.estado IN ('contabilizado','extornado') AND a.periodo <= p_periodo AND a.evento_id IS NOT NULL
             AND l.anexo_tipo = 'objeto_costo' AND c.codigo LIKE '2%' GROUP BY 1, 2) b
        ON a.ev = b.ev AND a.oid = b.oid) x
  JOIN evento e ON e.empresa_id = app_empresa_id() AND e.id = x.ev JOIN objeto_costo o ON o.empresa_id = app_empresa_id() AND o.id = x.oid
  WHERE x.oid IN (SELECT id FROM obj WHERE lib <> con)
  UNION ALL
  -- 3. Por cuenta de existencia: kárdex valorizado de todos sus rubros = saldo de la cuenta
  SELECT 'cuenta', kar.cuenta, NULL, coalesce(s.s, 0), kar.v, kar.v - coalesce(s.s, 0)
  FROM kar LEFT JOIN LATERAL (SELECT sum(l.cargo - l.abono) s FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
                              JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                              WHERE l.empresa_id = app_empresa_id() AND a.estado IN ('contabilizado','extornado') AND a.periodo <= p_periodo
                                AND c.codigo = kar.cuenta) s ON true $$;
