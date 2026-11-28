-- ============================================================================================================
-- v0.18 · Migración 0010 · Kárdex desde Compras y Ventas y objetos de costo con nombre (bloque 3.3; D-108, D-109)
-- 1. Con el módulo Almacenes activo, la línea de compra o venta de un bien lleva su almacén (ubicación): la compra
--    ingresa al kárdex valorizado y la venta lo descarga al costo promedio. Sin Almacenes, nada cambia (D-013).
-- 2. Cuenta de costo de ventas del rubro (69x) y regla «rubro_costo_venta» del motor: el costo de la venta sale del
--    kárdex (hecho kardex, tipo venta) contra la existencia del rubro. asiento_proyectar es igual a v0.17 salvo esa regla.
-- 3. Nombre del almacén y del objeto de costo, para la pantalla. Permisos de movimientos de almacén y de objetos de costo.
-- ============================================================================================================

ALTER TABLE rubro_cuenta
  ADD COLUMN cuenta_costo_venta varchar(6),
  ADD FOREIGN KEY (empresa_id, cuenta_costo_venta) REFERENCES cuenta(empresa_id, codigo);
COMMENT ON COLUMN rubro_cuenta.cuenta_costo_venta IS 'Cuenta 69 del costo de ventas del rubro (691111, 692111…)';

ALTER TABLE plantilla_linea
  DROP CONSTRAINT plantilla_linea_regla_cuenta_check,
  ADD CONSTRAINT plantilla_linea_regla_cuenta_check CHECK (regla_cuenta IN ('fija','rubro_existencia','rubro_consumo','rubro_compra',
    'rubro_variacion','rubro_venta','rubro_costo_venta','centro_costo_destino','proceso_objeto','objeto_variacion','cuenta_anterior','cuenta_hecho')),
  DROP CONSTRAINT plantilla_linea_rubro_check,
  ADD CONSTRAINT plantilla_linea_rubro_check CHECK (regla_cuenta NOT IN ('rubro_existencia','rubro_consumo','rubro_compra','rubro_variacion','rubro_venta',
                                                                         'rubro_costo_venta') OR hecho IN ('kardex','linea'));

CREATE OR REPLACE FUNCTION asiento_proyectar(p_evento uuid, p_glosa text DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE
  e evento%ROWTYPE; d documento%ROWTYPE; v_func char(3); v_pv uuid; v_cond text[]; pl record; f record;
  v_cta text; v_imp numeric; v_me numeric; v_tc numeric; v_mon char(3); v_anexo uuid; v_anexo_tipo text; v_sub text;
  v_cc uuid; v_cc_cuenta uuid; cta record; v_ext boolean; v_n int; v_lineas jsonb; v_ref uuid; v_tcc numeric; v_tcv numeric;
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
      SELECT 'linea', (x.l ->> pl.dato)::numeric, NULL, (x.l ->> 'rubro_id')::uuid, NULL, NULL, NULL, NULL, clock_timestamp() + x.n * interval '1 microsecond',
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
                 WHEN 'cuenta_hecho' THEN f.cta_f END;
      IF v_cta IS NULL THEN
        RAISE EXCEPTION 'NX141 la línea % de la plantilla de % no resuelve su cuenta (%)', pl.orden, e.tipo, pl.regla_cuenta;
      END IF;
      SELECT * INTO cta FROM cuenta WHERE empresa_id = e.empresa_id AND codigo = v_cta;
      -- importe y moneda: los datos del documento van en su moneda; lo demás, en la funcional
      v_imp := abs(f.imp); v_me := NULL; v_tc := NULL; v_mon := v_func;
      -- documento de referencia en las cuentas monetarias con anexo: el propio documento; en la cancelación, el que señala el voucher
      v_ref := CASE WHEN f.h = 'reexpresion' AND cta.monetaria THEN f.ref
                    WHEN cta.monetaria AND cta.pide_anexo IS NOT NULL AND f.h IN ('dato','linea') THEN
                      CASE WHEN pl.regla_importe = 'valor_libros' THEN (e.datos ->> 'documento_cancelado')::uuid ELSE d.id END END;
      IF pl.regla_importe = 'valor_libros' AND v_ref IS NULL THEN
        RAISE EXCEPTION 'NX142 la cancelación exige el documento que señala el voucher (documento_cancelado) en una cuenta monetaria con anexo';
      END IF;
      IF f.h IN ('dato','linea') AND v_ext THEN
        v_me := v_imp; v_mon := d.moneda;
        IF pl.regla_importe = 'valor_libros' THEN
          v_imp := _valor_libros_me(v_cta, d.tercero_id, d.moneda, v_me, d.fecha_operativa, v_ref);
          v_tc := round(v_imp / v_me, 6);
        ELSE
          v_tc := d.tipo_cambio; v_imp := round(v_me * v_tc, 2);
        END IF;
      END IF;
      -- anexo según lo que pide la cuenta
      v_anexo_tipo := cta.pide_anexo; v_sub := NULL;
      v_anexo := CASE cta.pide_anexo
                   WHEN 'tercero' THEN coalesce(f.anexo, d.tercero_id)
                   WHEN 'objeto_costo' THEN f.obj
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

-- Orden de registro del kárdex (dos movimientos del mismo día se listan en el orden en que ocurrieron)
ALTER TABLE movimiento_inventario ADD COLUMN registrado_en timestamptz NOT NULL DEFAULT clock_timestamp();
ALTER TABLE almacen ADD COLUMN nombre text CHECK (length(nombre) BETWEEN 1 AND 120);
ALTER TABLE objeto_costo ADD COLUMN nombre text CHECK (length(nombre) BETWEEN 1 AND 200);

ALTER TABLE compra_linea
  ADD COLUMN ubicacion_id uuid,
  ADD FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id);
ALTER TABLE venta_linea
  ADD COLUMN ubicacion_id uuid,
  ADD FOREIGN KEY (empresa_id, ubicacion_id) REFERENCES ubicacion(empresa_id, id);
ALTER TABLE compra_linea
  ADD COLUMN objeto_costo_id uuid,
  ADD FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id);
COMMENT ON COLUMN compra_linea.objeto_costo_id IS 'Orden o proyecto al que se imputa el costo de la línea (D-109)';
COMMENT ON COLUMN compra_linea.ubicacion_id IS 'Almacén de ingreso del bien (con el módulo Almacenes)';
COMMENT ON COLUMN venta_linea.ubicacion_id IS 'Almacén de salida del bien (con el módulo Almacenes)';

INSERT INTO permiso VALUES
 ('almacenes.movimiento.registrar','almacenes','Registrar saldos iniciales y salidas de almacén',false),
 ('costos.objeto.administrar','costos','Crear y cerrar órdenes y proyectos de costo',false);
