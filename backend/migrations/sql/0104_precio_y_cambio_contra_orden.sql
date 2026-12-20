-- 0104 · P-109 / D-237: tratamiento de la factura contra la orden de compra conforme a NIC 2, NIC 21, LIR y PCGE (DDL v1.12)
--   1. Ajuste de precio en el kárdex (NIC 2 párr. 10-11; LIR art. 20; formato 13.1): la diferencia entre el precio de la factura y el de la
--      orden ajusta el valor de lo que sigue en el almacén (movimientos solo de valor, cantidad 0: precio_mas / precio_menos) y lo que ya
--      salió va a costo de ventas (precio_costo / precio_costo_menos, sin efecto en la existencia).
--   2. asiento_proyectar: un evento puede fijar datos.documento_referencia; la recepción referencia su orden de compra en la 421101, y la
--      factura la cancela a su valor en libros (TC histórico); la diferencia de cambio va a 676101 / 776101 (NIC 21 párr. 28; LIR art. 61).

ALTER TABLE movimiento_inventario DROP CONSTRAINT movimiento_inventario_tipo_check;
ALTER TABLE movimiento_inventario ADD CONSTRAINT movimiento_inventario_tipo_check CHECK (tipo IN ('ingreso','consumo','transferencia','devolucion',
  'perdida','venta','ajuste_mas','ajuste_menos','custodia','compensacion','precio_mas','precio_menos','precio_costo','precio_costo_menos'));
ALTER TABLE movimiento_inventario DROP CONSTRAINT movimiento_inventario_cantidad_check;
ALTER TABLE movimiento_inventario ADD CONSTRAINT movimiento_inventario_cantidad_check
  CHECK (cantidad > 0 OR (cantidad = 0 AND tipo IN ('precio_mas','precio_menos','precio_costo','precio_costo_menos')));
ALTER TABLE movimiento_inventario DROP CONSTRAINT movimiento_inventario_cantidad_base_check;
ALTER TABLE movimiento_inventario ADD CONSTRAINT movimiento_inventario_cantidad_base_check
  CHECK (cantidad_base > 0 OR (cantidad_base = 0 AND tipo IN ('precio_mas','precio_menos','precio_costo','precio_costo_menos')));
ALTER TABLE movimiento_inventario ADD CONSTRAINT movimiento_inventario_precio_check
  CHECK (tipo NOT IN ('precio_mas','precio_menos','precio_costo','precio_costo_menos') OR (cantidad = 0 AND costo_total > 0));
ALTER TABLE movimiento_inventario DROP CONSTRAINT movimiento_inventario_check;
ALTER TABLE movimiento_inventario ADD CONSTRAINT movimiento_inventario_check CHECK (CASE tipo
          WHEN 'ingreso'      THEN ubicacion_origen_id IS NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'ajuste_mas'   THEN ubicacion_origen_id IS NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'consumo'      THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL AND objeto_costo_id IS NOT NULL
          WHEN 'perdida'      THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'venta'        THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'ajuste_menos' THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'devolucion'   THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'transferencia' THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'custodia'     THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'compensacion' THEN compensa_movimiento_id IS NOT NULL
          WHEN 'precio_mas'   THEN ubicacion_origen_id IS NULL AND ubicacion_destino_id IS NOT NULL
          WHEN 'precio_menos' THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'precio_costo' THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
          WHEN 'precio_costo_menos' THEN ubicacion_origen_id IS NOT NULL AND ubicacion_destino_id IS NULL
         END);
-- el costo unitario de un movimiento solo de valor no existe (cantidad 0)
ALTER TABLE movimiento_inventario DROP COLUMN costo_unitario;
ALTER TABLE movimiento_inventario ADD COLUMN costo_unitario numeric(24,10)
  GENERATED ALWAYS AS (CASE WHEN cantidad_base > 0 THEN round(costo_total / cantidad_base, 10) END) STORED;

-- Ajuste de precio de lo comprado (D-237). p_importe con signo (soles); p_linea: línea de la factura (claves precio:<documento>:<línea×100+n>); p_cantidad: unidades base que liquida la factura; p_documentos:
-- recepciones de la orden (para ubicar los lotes de identificación específica). Lo que sigue en el almacén toma la diferencia en
-- proporción a la cantidad facturada; el resto va a costo de ventas si p_con_costo, si no queda en la compra del periodo (NIC 2 párr. 34).
CREATE FUNCTION inv_ajustar_precio(p_linea integer, p_documento uuid, p_evento uuid, p_item uuid, p_ubicacion uuid, p_importe numeric,
                                   p_cantidad numeric, p_documentos uuid[], p_con_costo boolean, p_fecha date) RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE v_prom boolean; v_alm uuid; v_gen uuid; v_q numeric := 0; v_c numeric := 0; v_p numeric; v_r numeric; v_abs numeric;
        b record; v_n int := 0; v_parte numeric; v_resto numeric; v_tipo text; v_clave text; v_lote uuid; v_ult int;
BEGIN
  IF app_empresa_id() IS NULL THEN RAISE EXCEPTION 'NX008 sin contexto de seguridad'; END IF;
  IF p_importe = 0 THEN RETURN 0; END IF;
  IF p_cantidad <= 0 THEN RAISE EXCEPTION 'NX082 cantidad facturada inválida'; END IF;
  PERFORM pg_advisory_xact_lock(hashtextextended('nexia:valoracion:' || app_empresa_id() || ':' || p_item, 0));
  SELECT r.metodo_valuacion = 'promedio' INTO v_prom FROM item i JOIN rubro r ON r.empresa_id = i.empresa_id AND r.id = i.rubro_id
  WHERE i.empresa_id = app_empresa_id() AND i.id = p_item;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX083 ítem inexistente'; END IF;
  IF EXISTS (SELECT 1 FROM movimiento_inventario m JOIN lote x ON x.empresa_id = m.empresa_id AND x.id = m.lote_id
             WHERE m.empresa_id = app_empresa_id() AND x.item_id = p_item AND m.fecha > p_fecha) THEN
    RAISE EXCEPTION 'NX094 hay movimientos posteriores al %: no se registra con fecha anterior (315)', p_fecha;
  END IF;
  SELECT almacen_id INTO v_alm FROM ubicacion WHERE empresa_id = app_empresa_id() AND id = p_ubicacion;
  CREATE TEMP TABLE IF NOT EXISTS _precio_bucket (n int, lote uuid, ubicacion uuid, q numeric, c numeric) ON COMMIT DROP;
  TRUNCATE _precio_bucket;
  IF v_prom THEN
    SELECT id INTO v_gen FROM lote WHERE empresa_id = app_empresa_id() AND item_id = p_item AND codigo = 'GENERAL';
    INSERT INTO _precio_bucket SELECT 1, v_gen, p_ubicacion, coalesce(p.cantidad_base, 0), coalesce(p.costo_total, 0)
    FROM (SELECT 1) u LEFT JOIN item_promedio p ON p.empresa_id = app_empresa_id() AND p.item_id = p_item AND p.almacen_id = v_alm;
  ELSE
    INSERT INTO _precio_bucket SELECT row_number() OVER (ORDER BY l.fecha, l.codigo, x.ubicacion_id), x.lote_id, x.ubicacion_id, x.cantidad_base, x.costo_total
    FROM existencia x JOIN lote l ON l.empresa_id = x.empresa_id AND l.id = x.lote_id
    WHERE x.empresa_id = app_empresa_id() AND x.cantidad_base > 0 AND x.lote_id IN (
      SELECT m.lote_id FROM movimiento_inventario m WHERE m.empresa_id = app_empresa_id() AND m.tipo = 'ingreso' AND m.documento_id = ANY (p_documentos));
    IF NOT FOUND THEN
      INSERT INTO _precio_bucket SELECT 1, m.lote_id, p_ubicacion, 0, 0 FROM movimiento_inventario m
      WHERE m.empresa_id = app_empresa_id() AND m.tipo = 'ingreso' AND m.documento_id = ANY (p_documentos) LIMIT 1;
    END IF;
  END IF;
  SELECT coalesce(sum(q), 0), coalesce(sum(c), 0) INTO v_q, v_c FROM _precio_bucket;
  SELECT lote INTO v_lote FROM _precio_bucket ORDER BY n LIMIT 1;
  IF v_lote IS NULL THEN RAISE EXCEPTION 'NX083 el ítem no tiene lote en el kárdex para ajustar su precio'; END IF;
  v_abs := abs(p_importe);
  v_p := round(v_abs * least(1, v_q / p_cantidad), 2);
  IF p_importe < 0 AND v_p > v_c THEN v_p := v_c; END IF;                 -- el valor del inventario no queda negativo
  v_r := CASE WHEN p_con_costo THEN v_abs - v_p ELSE 0 END;
  v_tipo := CASE WHEN p_importe > 0 THEN 'precio_mas' ELSE 'precio_menos' END;
  IF v_p > 0 THEN
    v_resto := v_p;
    SELECT max(n) INTO v_ult FROM _precio_bucket WHERE q > 0;
    FOR b IN SELECT * FROM _precio_bucket WHERE q > 0 ORDER BY n LOOP
      v_parte := CASE WHEN b.n = v_ult THEN v_resto ELSE round(v_p * b.q / v_q, 2) END;
      IF p_importe < 0 AND NOT v_prom THEN v_parte := least(v_parte, b.c); END IF;
      CONTINUE WHEN v_parte <= 0;
      v_resto := v_resto - v_parte; v_n := v_n + 1;
      v_clave := 'precio:' || p_documento || ':' || (p_linea * 100 + v_n);
      INSERT INTO movimiento_inventario (empresa_id, clave_idempotente, huella, documento_id, evento_id, tipo, lote_id, ubicacion_origen_id,
                                         ubicacion_destino_id, cantidad, unidad, factor_aplicado, cantidad_base, costo_total, fecha)
      SELECT app_empresa_id(), v_clave, _huella(jsonb_build_object('documento', p_documento, 'tipo', v_tipo, 'lote', b.lote, 'ubicacion', b.ubicacion,
               'costo_total', trim_scale(v_parte), 'fecha', p_fecha)), p_documento, p_evento, v_tipo, b.lote,
             CASE WHEN p_importe < 0 THEN b.ubicacion END, CASE WHEN p_importe > 0 THEN b.ubicacion END, 0, i.unidad_base, 1, 0, v_parte, p_fecha
      FROM item i WHERE i.empresa_id = app_empresa_id() AND i.id = p_item
      ON CONFLICT (empresa_id, clave_idempotente) DO NOTHING;
      IF v_prom THEN
        UPDATE item_promedio SET costo_total = costo_total + sign(p_importe) * v_parte
        WHERE empresa_id = app_empresa_id() AND item_id = p_item AND almacen_id = v_alm;
      ELSE
        UPDATE existencia SET costo_total = costo_total + sign(p_importe) * v_parte
        WHERE empresa_id = app_empresa_id() AND lote_id = b.lote AND ubicacion_id = b.ubicacion;
      END IF;
    END LOOP;
  END IF;
  IF v_r > 0 THEN                                                          -- lo que ya salió del almacén: costo de ventas, sin tocar la existencia
    v_n := v_n + 1;
    v_tipo := CASE WHEN p_importe > 0 THEN 'precio_costo' ELSE 'precio_costo_menos' END;
    v_clave := 'precio:' || p_documento || ':' || (p_linea * 100 + v_n);
    INSERT INTO movimiento_inventario (empresa_id, clave_idempotente, huella, documento_id, evento_id, tipo, lote_id, ubicacion_origen_id,
                                       cantidad, unidad, factor_aplicado, cantidad_base, costo_total, fecha)
    SELECT app_empresa_id(), v_clave, _huella(jsonb_build_object('documento', p_documento, 'tipo', v_tipo, 'lote', v_lote, 'costo_total', trim_scale(v_r),
             'fecha', p_fecha)), p_documento, p_evento, v_tipo, v_lote, p_ubicacion, 0, i.unidad_base, 1, 0, v_r, p_fecha
    FROM item i WHERE i.empresa_id = app_empresa_id() AND i.id = p_item
    ON CONFLICT (empresa_id, clave_idempotente) DO NOTHING;
  END IF;
  RETURN v_n;
END $$;
-- función del motor (185): escribe el kárdex con los privilegios del motor; la aplicación solo la ejecuta
ALTER FUNCTION inv_ajustar_precio(integer,uuid,uuid,uuid,uuid,numeric,numeric,uuid[],boolean,date) OWNER TO nexia_motor;
ALTER FUNCTION inv_ajustar_precio(integer,uuid,uuid,uuid,uuid,numeric,numeric,uuid[],boolean,date) SECURITY DEFINER SET search_path = public, pg_temp;
REVOKE ALL ON FUNCTION inv_ajustar_precio(integer,uuid,uuid,uuid,uuid,numeric,numeric,uuid[],boolean,date) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION inv_ajustar_precio(integer,uuid,uuid,uuid,uuid,numeric,numeric,uuid[],boolean,date) TO nexia_app;

-- conciliación kárdex–contabilidad: el ajuste de precio mueve el valor del inventario (precio_costo no: va a costo de ventas)
CREATE OR REPLACE FUNCTION conciliacion(p_periodo text)
RETURNS TABLE (control text, clave text, libro numeric, contabilidad numeric, kardex numeric, diferencia numeric)
LANGUAGE sql STABLE AS $$
  -- 1. Por objeto: saldo del libro de costos = saldo de las cuentas de existencias (2x) con su anexo
  WITH lib AS (SELECT m.objeto_costo_id oid, sum(m.importe) s FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
               WHERE m.empresa_id = app_empresa_id() AND oc.periodo <= p_periodo GROUP BY 1),
       con AS (SELECT l.anexo_id oid, sum(l.cargo - l.abono) s FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
               JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
               WHERE l.empresa_id = app_empresa_id() AND a.estado IN ('contabilizado','extornado') AND a.periodo <= p_periodo
                 AND l.anexo_tipo = 'objeto_costo' AND c.codigo LIKE '2%' GROUP BY 1)
  SELECT 'objeto', o.codigo, coalesce(lib.s, 0), coalesce(con.s, 0), NULL::numeric, coalesce(lib.s, 0) - coalesce(con.s, 0)
  FROM objeto_costo o LEFT JOIN lib ON lib.oid = o.id LEFT JOIN con ON con.oid = o.id
  WHERE o.empresa_id = app_empresa_id() AND (lib.s IS NOT NULL OR con.s IS NOT NULL)
  UNION ALL
  -- 2. Por fuente: cada evento mueve en el libro lo mismo que en las cuentas de existencias, objeto por objeto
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
  UNION ALL
  -- 3. Por cuenta de material: kárdex valorizado a la fecha de cierre = saldo de la cuenta de existencia del rubro
  SELECT 'cuenta', rc.cuenta_existencia, NULL, coalesce((SELECT sum(l.cargo - l.abono) FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
                     JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                     WHERE l.empresa_id = app_empresa_id() AND a.estado IN ('contabilizado','extornado') AND a.periodo <= p_periodo AND c.codigo = rc.cuenta_existencia), 0),
         k.v, k.v - coalesce((SELECT sum(l.cargo - l.abono) FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
                     JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
                     WHERE l.empresa_id = app_empresa_id() AND a.estado IN ('contabilizado','extornado') AND a.periodo <= p_periodo AND c.codigo = rc.cuenta_existencia), 0)
  FROM rubro_cuenta rc
  CROSS JOIN LATERAL (SELECT coalesce(sum(CASE WHEN mi.tipo IN ('ingreso','ajuste_mas','precio_mas') THEN mi.costo_total
                                              WHEN mi.tipo IN ('consumo','venta','perdida','ajuste_menos','devolucion','precio_menos') THEN -mi.costo_total
                                              WHEN mi.tipo = 'compensacion' THEN CASE WHEN mi.ubicacion_destino_id IS NULL THEN -mi.costo_total ELSE mi.costo_total END
                                              ELSE 0 END), 0) v
                      FROM movimiento_inventario mi JOIN lote l ON l.empresa_id = mi.empresa_id AND l.id = mi.lote_id
                      JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                      WHERE mi.empresa_id = app_empresa_id() AND l.valoracion = 'kardex' AND i.rubro_id = rc.rubro_id
                        AND to_char(mi.fecha, 'YYYY-MM') <= p_periodo) k
  WHERE rc.empresa_id = app_empresa_id() AND rc.cuenta_existencia IS NOT NULL $$;

CREATE OR REPLACE FUNCTION asiento_proyectar(p_evento uuid, p_glosa text DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE
  e evento%ROWTYPE; d documento%ROWTYPE; v_func char(3); v_pv uuid; v_cond text[]; pl record; f record;
  v_cta text; v_imp numeric; v_me numeric; v_tc numeric; v_mon char(3); v_anexo uuid; v_anexo_tipo text; v_sub text;
  v_cc uuid; v_cc_cuenta uuid; cta record; v_ext boolean; v_n int; v_lineas jsonb; v_ref uuid; v_tcc numeric; v_tcv numeric;
  v_conv int := 0; v_dif numeric;   -- v1.07 (D-227): conversiones redondeadas y su diferencia
BEGIN
  SELECT * INTO e FROM evento WHERE empresa_id = app_empresa_id() AND id = p_evento;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX137 evento inexistente'; END IF;
  SELECT * INTO d FROM documento WHERE empresa_id = e.empresa_id AND id = e.documento_id;
  IF NOT FOUND THEN RAISE EXCEPTION 'NX137 el evento % no pertenece a un documento', e.tipo; END IF;
  SELECT moneda_funcional INTO v_func FROM empresa WHERE id = e.empresa_id;
  v_ext := d.moneda <> v_func;
  -- Sin plantilla publicada y vigente para el tipo, el evento no genera asiento (p. ej. una custodia)
  IF NOT EXISTS (SELECT 1 FROM plantilla_version v JOIN plantilla_asiento p ON p.empresa_id = v.empresa_id AND p.id = v.plantilla_id
                 WHERE v.empresa_id = e.empresa_id AND p.tipo_evento = e.tipo AND v.publicada AND v.vigencia @> d.fecha_operativa) THEN
    RETURN NULL;
  END IF;
  v_cond := coalesce(ARRAY(SELECT jsonb_array_elements_text(e.datos -> 'condiciones')), '{}');
  v_pv := plantilla_seleccionar(e.tipo, v_cond, d.fecha_operativa);
  v_tcc := (e.datos ->> 'tc_compra')::numeric; v_tcv := (e.datos ->> 'tc_venta')::numeric;
  IF v_ext AND d.tipo_cambio IS NULL
     OR EXISTS (SELECT 1 FROM plantilla_linea WHERE empresa_id = e.empresa_id AND plantilla_version_id = v_pv AND hecho = 'reexpresion')
        AND (NOT v_ext OR v_tcc IS NULL OR v_tcv IS NULL) THEN
    RAISE EXCEPTION 'NX140 el documento debe estar en moneda extranjera con tipo de cambio; la reexpresión exige además tc_compra y tc_venta';
  END IF;

  CREATE TEMP TABLE IF NOT EXISTS _proyeccion (orden int, n int, cuenta text, lado text, importe numeric, me numeric, tc numeric,
    moneda char(3), anexo_tipo text, anexo_subtipo text, anexo_id uuid, cc uuid, ref uuid) ON COMMIT DROP;
  TRUNCATE _proyeccion;
  v_n := 0;

  FOR pl IN SELECT * FROM plantilla_linea WHERE empresa_id = e.empresa_id AND plantilla_version_id = v_pv ORDER BY orden LOOP
    FOR f IN SELECT * FROM (
      -- dato: importe publicado por el módulo en el evento
      SELECT 'dato'::text h, (e.datos ->> pl.dato)::numeric imp, NULL::uuid obj, NULL::uuid rubro, NULL::text cta_f, NULL::text cta_ant,
             NULL::uuid anexo, NULL::uuid ref, clock_timestamp() ts, NULL::text cc_cod
      WHERE pl.hecho = 'dato' AND coalesce((e.datos ->> pl.dato)::numeric, 0) <> 0
      UNION ALL
      -- línea del documento publicada por el módulo (v0.14): importe, rubro del ítem y centro de costo de cada línea
      SELECT 'linea', (x.l ->> pl.dato)::numeric, (x.l ->> 'objeto')::uuid, (x.l ->> 'rubro_id')::uuid, x.l ->> 'cuenta', NULL, (x.l ->> 'anexo')::uuid, NULL,   -- v0.68: objeto y cuenta de la línea (productos en proceso)
              clock_timestamp() + x.n * interval '1 microsecond',
             x.l ->> 'cc'
      FROM jsonb_array_elements(CASE WHEN pl.hecho = 'linea' THEN coalesce(e.datos -> 'lineas', '[]') ELSE '[]' END) WITH ORDINALITY x(l, n)
      WHERE coalesce((x.l ->> pl.dato)::numeric, 0) <> 0
      UNION ALL
      -- kárdex valorizado del evento
      SELECT 'kardex', mi.costo_total, mi.objeto_costo_id, i.rubro_id, NULL, NULL, NULL, NULL,
             coalesce((SELECT min(oc.registrado_en) FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
                       WHERE m.empresa_id = mi.empresa_id AND m.movimiento_inventario_id = mi.id), clock_timestamp()), NULL
      FROM movimiento_inventario mi JOIN lote lo ON lo.empresa_id = mi.empresa_id AND lo.id = mi.lote_id
      JOIN item i ON i.empresa_id = lo.empresa_id AND i.id = lo.item_id
      WHERE pl.hecho = 'kardex' AND mi.empresa_id = e.empresa_id AND mi.evento_id = e.id AND lo.valoracion = 'kardex'
        AND lo.propietario_tercero_id IS NULL AND mi.compensa_movimiento_id IS NULL AND mi.costo_total > 0
        AND (pl.filtro_tipo IS NULL OR mi.tipo = ANY (pl.filtro_tipo))
      UNION ALL
      -- libro de costos del evento
      SELECT 'costo', m.importe, m.objeto_costo_id, NULL, NULL, NULL, NULL, NULL, oc.registrado_en, NULL
      FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
      JOIN componente_costo k ON k.empresa_id = m.empresa_id AND k.id = m.componente_id
      WHERE pl.hecho = 'costo' AND m.empresa_id = e.empresa_id AND oc.evento_id = e.id
        AND (pl.filtro_tipo IS NULL OR oc.tipo = ANY (pl.filtro_tipo))
        AND (pl.filtro_naturaleza IS NULL OR k.naturaleza = ANY (pl.filtro_naturaleza))
        AND (pl.filtro_fuente IS NULL OR oc.fuente_tipo = ANY (pl.filtro_fuente))
        AND (pl.filtro_signo IS NULL OR (pl.filtro_signo = 'positivo') = (m.importe > 0))
        AND (pl.filtro_entre_clases IS NULL OR pl.filtro_entre_clases =
             ((SELECT count(DISTINCT left(_objeto_cuenta(m2.objeto_costo_id, oc.registrado_en), 2)) FROM movimiento_costo m2
               WHERE m2.empresa_id = m.empresa_id AND m2.operacion_id = oc.id) > 1))
      UNION ALL
      -- reclasificaciones del evento
      SELECT 'reclasificacion', r.saldo, r.objeto_costo_id, NULL, r.cuenta, r.cuenta_anterior, NULL, NULL, r.registrado_en, NULL
      FROM objeto_costo_cuenta r
      WHERE pl.hecho = 'reclasificacion' AND r.empresa_id = e.empresa_id AND r.evento_id = e.id AND r.cuenta_anterior IS NOT NULL AND r.saldo <> 0
      UNION ALL
      -- reexpresión: saldo ME de las cuentas monetarias por anexo y documento, al TC de compra (deudoras) o de venta (acreedoras)
      SELECT 'reexpresion', x.dif, NULL, NULL, x.codigo, NULL, x.anexo_id, x.ref, clock_timestamp(), NULL FROM (
        SELECT c.codigo, l.anexo_id, l.documento_referencia_id ref,
               round(sum(CASE WHEN l.moneda = d.moneda THEN CASE WHEN l.cargo > 0 THEN l.importe_me ELSE -l.importe_me END ELSE 0 END)
                     * CASE c.naturaleza WHEN 'deudora' THEN v_tcc ELSE v_tcv END, 2) - sum(l.cargo - l.abono) dif
        FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
        JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
        WHERE pl.hecho = 'reexpresion' AND l.empresa_id = e.empresa_id AND a.estado IN ('contabilizado','extornado') AND a.fecha <= d.fecha_operativa
          AND c.monetaria
          AND EXISTS (SELECT 1 FROM asiento_linea l2 WHERE l2.empresa_id = l.empresa_id AND l2.cuenta_id = l.cuenta_id AND l2.moneda = d.moneda
                        AND l2.anexo_id IS NOT DISTINCT FROM l.anexo_id AND l2.documento_referencia_id IS NOT DISTINCT FROM l.documento_referencia_id)
        GROUP BY c.codigo, c.naturaleza, l.anexo_id, l.documento_referencia_id) x
      WHERE x.dif <> 0 AND (pl.filtro_signo IS NULL OR (pl.filtro_signo = 'positivo') = (x.dif > 0))
      UNION ALL
      -- cálculo sobre lo ya generado
      SELECT 'calculo', CASE pl.regla_importe
               WHEN 'gastos' THEN (SELECT coalesce(sum(importe), 0) FROM _proyeccion WHERE lado = 'cargo' AND cuenta LIKE '6%' AND cuenta NOT LIKE '69%')
               ELSE (SELECT coalesce(sum(CASE WHEN lado = 'abono' THEN importe ELSE -importe END), 0) FROM _proyeccion)
                    * CASE WHEN pl.lado = 'cargo' THEN 1 ELSE -1 END END,
             NULL, NULL, NULL, NULL, NULL, NULL, clock_timestamp(), NULL
      WHERE pl.hecho = 'calculo') hechos
      ORDER BY ts, imp                                  -- orden cronológico de los hechos: líneas estables
    LOOP
      CONTINUE WHEN f.imp IS NULL OR f.imp = 0 OR (f.h = 'calculo' AND f.imp < 0);
      -- centro de costo (también para elegir la cuenta de destino 9x)
      v_cc := CASE pl.regla_centro_costo
                WHEN 'objeto_costo' THEN (SELECT centro_costo_id FROM objeto_costo WHERE empresa_id = e.empresa_id AND id = f.obj)
                WHEN 'fijo' THEN (SELECT id FROM centro_costo WHERE empresa_id = e.empresa_id AND codigo = pl.centro_costo_codigo)
                WHEN 'linea' THEN (SELECT id FROM centro_costo WHERE empresa_id = e.empresa_id AND codigo = f.cc_cod) END;
      -- cuenta
      v_cta := CASE pl.regla_cuenta
                 WHEN 'fija' THEN pl.cuenta_fija
                 WHEN 'rubro_existencia' THEN (SELECT cuenta_existencia FROM rubro_cuenta WHERE empresa_id = e.empresa_id AND rubro_id = f.rubro)
                 WHEN 'rubro_consumo' THEN (SELECT cuenta_consumo FROM rubro_cuenta WHERE empresa_id = e.empresa_id AND rubro_id = f.rubro)
                 WHEN 'rubro_compra' THEN (SELECT cuenta_compra FROM rubro_cuenta WHERE empresa_id = e.empresa_id AND rubro_id = f.rubro)
                 WHEN 'rubro_variacion' THEN (SELECT cuenta_variacion FROM rubro_cuenta WHERE empresa_id = e.empresa_id AND rubro_id = f.rubro)
                 WHEN 'rubro_venta' THEN (SELECT cuenta_venta FROM rubro_cuenta WHERE empresa_id = e.empresa_id AND rubro_id = f.rubro)
                 WHEN 'rubro_costo_venta' THEN (SELECT cuenta_costo_venta FROM rubro_cuenta WHERE empresa_id = e.empresa_id AND rubro_id = f.rubro)
                 WHEN 'centro_costo_destino' THEN (SELECT cuenta_destino FROM centro_costo WHERE empresa_id = e.empresa_id AND id = v_cc)
                 WHEN 'proceso_objeto' THEN coalesce(f.cta_f, _objeto_cuenta(f.obj, f.ts))
                 WHEN 'objeto_variacion' THEN (SELECT cuenta_variacion FROM cuenta WHERE empresa_id = e.empresa_id
                                                 AND codigo = coalesce(f.cta_f, _objeto_cuenta(f.obj, f.ts)))
                 WHEN 'cuenta_anterior' THEN f.cta_ant
                 WHEN 'cuenta_hecho' THEN f.cta_f
                 WHEN 'cuenta_dato' THEN e.datos ->> ('cuenta_' || pl.dato) END;   -- v0.32: la cuenta la publica el módulo (caja o banco de Tesorería)
      IF v_cta IS NULL THEN
        RAISE EXCEPTION 'NX141 la línea % de la plantilla de % no resuelve su cuenta (%)', pl.orden, e.tipo, pl.regla_cuenta;
      END IF;
      SELECT * INTO cta FROM cuenta WHERE empresa_id = e.empresa_id AND codigo = v_cta;
      -- importe y moneda: los datos del documento van en su moneda; lo demás, en la funcional
      v_imp := abs(f.imp); v_me := NULL; v_tc := NULL; v_mon := v_func;
      -- documento de referencia en las cuentas monetarias con anexo: el propio documento; en la cancelación, el que señala el voucher
      v_ref := CASE WHEN f.h = 'reexpresion' AND cta.monetaria THEN f.ref
                    WHEN cta.monetaria AND cta.pide_anexo IS NOT NULL AND f.h IN ('dato','linea') THEN
                      CASE WHEN pl.regla_importe = 'valor_libros' THEN (e.datos ->> 'documento_cancelado')::uuid
                           ELSE coalesce((e.datos ->> 'documento_referencia')::uuid, d.id) END END;   -- v1.12 (D-237): la recepción referencia su orden de compra
      IF pl.regla_importe = 'valor_libros' AND v_ref IS NULL THEN
        RAISE EXCEPTION 'NX142 la cancelación exige el documento que señala el voucher (documento_cancelado) en una cuenta monetaria con anexo';
      END IF;
      IF f.h IN ('dato','linea') AND v_ext THEN
        v_me := v_imp; v_mon := d.moneda;
        IF pl.regla_importe = 'valor_libros' THEN
          v_imp := _valor_libros_me(v_cta, d.tercero_id, d.moneda, v_me, d.fecha_operativa, v_ref);
          v_tc := round(v_imp / v_me, 6);
        ELSE
          v_tc := d.tipo_cambio; v_imp := round(v_me * v_tc, 2); v_conv := v_conv + 1;
        END IF;
      END IF;
      -- anexo según lo que pide la cuenta
      v_anexo_tipo := cta.pide_anexo; v_sub := NULL;
      v_anexo := CASE cta.pide_anexo
                   WHEN 'tercero' THEN coalesce(f.anexo, d.tercero_id)
                   WHEN 'objeto_costo' THEN f.obj
                   WHEN 'trabajador' THEN coalesce(f.anexo, d.tercero_id)                -- v0.35: el de la línea de planilla o el del documento (pago)
                   WHEN 'documento' THEN d.id END;
      IF cta.pide_anexo = 'objeto_costo' THEN
        SELECT t.codigo INTO v_sub FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id = o.tipo_id WHERE o.empresa_id = e.empresa_id AND o.id = f.obj;
      END IF;
      v_cc_cuenta := CASE WHEN cta.pide_centro_costo THEN v_cc END;
      -- se acumula por línea de plantilla y llave contable
      UPDATE _proyeccion SET importe = importe + v_imp, me = CASE WHEN me IS NULL THEN NULL ELSE me + v_me END
      WHERE orden = pl.orden AND cuenta = v_cta AND lado = pl.lado AND anexo_id IS NOT DISTINCT FROM v_anexo
        AND cc IS NOT DISTINCT FROM v_cc_cuenta AND moneda = v_mon AND tc IS NOT DISTINCT FROM v_tc AND ref IS NOT DISTINCT FROM v_ref;
      IF NOT FOUND THEN
        v_n := v_n + 1;
        INSERT INTO _proyeccion VALUES (pl.orden, v_n, v_cta, pl.lado, v_imp, v_me, v_tc, v_mon,
                                        CASE WHEN v_anexo IS NOT NULL THEN v_anexo_tipo END, v_sub, v_anexo, v_cc_cuenta, v_ref);
      END IF;
    END LOOP;
  END LOOP;

  -- v1.07 (D-227): cada importe en moneda extranjera se convierte y redondea por separado; la suma de los redondeos puede
  -- diferir del total convertido en céntimos. La diferencia, nunca mayor que medio céntimo por conversión, la absorbe la línea
  -- de ingreso, gasto o existencia de mayor importe: no la cuenta por cobrar o por pagar (monetaria), ni los tributos (40), ni el
  -- destino (9 y 79). Si esa línea tiene centro de costo con destino, su 9x y el 79 se ajustan igual, para que el gasto y su
  -- destino sigan iguales. Una diferencia mayor sigue siendo un descuadre (NX103).
  IF v_ext AND v_conv > 0 THEN
    SELECT coalesce(sum(CASE WHEN lado = 'cargo' THEN importe ELSE -importe END), 0) INTO v_dif FROM _proyeccion;
    IF v_dif <> 0 AND abs(v_dif) <= v_conv * 0.005 THEN
      SELECT p.orden, p.n, p.lado, p.cc INTO f FROM _proyeccion p JOIN cuenta c ON c.empresa_id = e.empresa_id AND c.codigo = p.cuenta
      WHERE p.me IS NOT NULL AND NOT c.monetaria AND p.cuenta !~ '^(40|9|79)' AND p.importe > abs(v_dif)
      ORDER BY p.importe DESC, p.orden, p.n LIMIT 1;
      IF FOUND THEN
        UPDATE _proyeccion SET importe = importe + CASE WHEN lado = 'abono' THEN v_dif ELSE -v_dif END WHERE orden = f.orden AND n = f.n;
        IF f.lado = 'cargo' AND f.cc IS NOT NULL THEN
          SELECT cuenta_destino INTO v_cta FROM centro_costo WHERE empresa_id = e.empresa_id AND id = f.cc;
          SELECT orden, n INTO pl FROM _proyeccion WHERE cuenta = v_cta AND lado = 'cargo' AND importe > abs(v_dif) ORDER BY orden, n LIMIT 1;
          SELECT orden, n INTO cta FROM _proyeccion WHERE cuenta LIKE '79%' AND lado = 'abono' AND importe > abs(v_dif) ORDER BY orden, n LIMIT 1;
          IF pl.orden IS NOT NULL AND cta.orden IS NOT NULL THEN
            UPDATE _proyeccion SET importe = importe - v_dif WHERE (orden = pl.orden AND n = pl.n) OR (orden = cta.orden AND n = cta.n);
          END IF;
        END IF;
      END IF;
    END IF;
  END IF;

  SELECT jsonb_agg(jsonb_strip_nulls(jsonb_build_object(
           'cuenta', p.cuenta,
           'cargo', CASE WHEN p.lado = 'cargo' THEN p.importe ELSE 0 END,
           'abono', CASE WHEN p.lado = 'abono' THEN p.importe ELSE 0 END,
           'moneda', p.moneda, 'importe_me', p.me, 'tc', p.tc,
           'anexo_tipo', p.anexo_tipo, 'anexo_subtipo', p.anexo_subtipo, 'anexo_id', p.anexo_id,
           'cc', (SELECT codigo FROM centro_costo WHERE empresa_id = e.empresa_id AND id = p.cc), 'documento_referencia', p.ref)) ORDER BY p.orden, p.n)
  INTO v_lineas FROM _proyeccion p WHERE p.importe <> 0;
  IF v_lineas IS NULL THEN RETURN NULL; END IF;
  RETURN asiento_registrar('proyeccion:' || e.id || ':' || v_pv, d.id, e.id, v_pv, d.fecha_operativa, 'automatico',
                           coalesce(p_glosa, 'Asiento de ' || replace(e.tipo, '_', ' ')), v_lineas);
END $$;
