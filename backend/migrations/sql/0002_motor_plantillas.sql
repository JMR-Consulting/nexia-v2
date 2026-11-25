-- =====================================================================================
-- NEX.IA v2 · DDL v0.10 · Migración 0002 · Motor de plantillas (observación 382)
--
-- El asiento automático ya no se escribe línea por línea: lo genera asiento_proyectar a partir de los hechos que el
-- evento dejó en el sistema y de la plantilla vigente para su tipo.
--   · dato            importes del documento publicados por el módulo dueño en evento.datos (base, IGV, planilla…)
--   · kardex          movimientos de kárdex valorizado del evento (lote propio con valoración en kárdex)
--   · costo           movimientos del libro de costos del evento (acumulación, transferencia, venta, baja…)
--   · reclasificacion cambios de cuenta contable de un objeto de costo hechos por el evento (tela cruda → acabada…)
--   · reexpresion     saldos en moneda extranjera de las cuentas 1x y 4x revaluados al tipo de cambio del documento
--   · calculo         gastos (cargos a la clase 6 sin la 69) y diferencia (cuadre), calculados sobre lo ya generado
-- Cada línea de la plantilla elige su cuenta, importe, anexo y centro de costo con reglas de un DSL cerrado (205).
-- =====================================================================================

-- -------------------------------------------------------------------------------------
-- 1. Configuración contable de la operación
-- -------------------------------------------------------------------------------------
ALTER TABLE rubro_cuenta
  ADD COLUMN cuenta_compra varchar(6),
  ADD COLUMN cuenta_variacion varchar(6),
  ADD FOREIGN KEY (empresa_id, cuenta_compra) REFERENCES cuenta(empresa_id, codigo),
  ADD FOREIGN KEY (empresa_id, cuenta_variacion) REFERENCES cuenta(empresa_id, codigo);
COMMENT ON COLUMN rubro_cuenta.cuenta_compra IS 'Cuenta 60 de la compra del rubro (602101, 603101…)';
COMMENT ON COLUMN rubro_cuenta.cuenta_variacion IS 'Cuenta 61 de variación de existencias del rubro (612101, 613101…)';

-- Destino de la clase 9 por centro de costo (amarre 9x / 79)
ALTER TABLE centro_costo
  ADD COLUMN cuenta_destino varchar(6),
  ADD FOREIGN KEY (empresa_id, cuenta_destino) REFERENCES cuenta(empresa_id, codigo);

-- Variación de la producción de una cuenta de existencias producidas (21 → 711, 22 → 712, 23 → 713)
ALTER TABLE cuenta
  ADD COLUMN cuenta_variacion varchar(6),
  ADD FOREIGN KEY (empresa_id, cuenta_variacion) REFERENCES cuenta(empresa_id, codigo),
  ADD CHECK (cuenta_variacion IS NULL OR cuenta_variacion <> codigo);

-- Centro de costo al que se imputa el gasto que entra al objeto (servicio de tejido → TEJ)
ALTER TABLE objeto_costo
  ADD COLUMN centro_costo_id uuid,
  ADD FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id);

-- -------------------------------------------------------------------------------------
-- 2. Cuenta contable de un objeto de costo: historia inmutable; un cambio con saldo es una reclasificación del evento
-- -------------------------------------------------------------------------------------
CREATE TABLE objeto_costo_cuenta (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresa(id),
  objeto_costo_id uuid NOT NULL,
  cuenta varchar(6) NOT NULL,
  cuenta_anterior varchar(6),
  saldo numeric(18,2) NOT NULL DEFAULT 0,          -- saldo del libro de costos que pasa de una cuenta a la otra
  evento_id uuid,
  registrado_por uuid NOT NULL REFERENCES usuario(id),
  registrado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE (empresa_id, id),
  FOREIGN KEY (empresa_id, objeto_costo_id) REFERENCES objeto_costo(empresa_id, id),
  FOREIGN KEY (empresa_id, cuenta) REFERENCES cuenta(empresa_id, codigo),
  FOREIGN KEY (empresa_id, cuenta_anterior) REFERENCES cuenta(empresa_id, codigo),
  FOREIGN KEY (empresa_id, evento_id) REFERENCES evento(empresa_id, id),
  CHECK (cuenta_anterior IS NULL OR (cuenta_anterior <> cuenta AND evento_id IS NOT NULL)),
  CHECK (cuenta_anterior IS NOT NULL OR saldo = 0)
);
CREATE INDEX objeto_costo_cuenta_ix ON objeto_costo_cuenta (empresa_id, objeto_costo_id, registrado_en);
COMMENT ON TABLE objeto_costo_cuenta IS 'capa=plataforma;modulo=costos';

CREATE FUNCTION tg_objeto_costo_cuenta_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'NX133 la cuenta contable de un objeto no se modifica ni se elimina: se reclasifica con un evento';
END $$;
CREATE TRIGGER objeto_costo_cuenta_inmutable BEFORE UPDATE OR DELETE ON objeto_costo_cuenta
  FOR EACH ROW EXECUTE FUNCTION tg_objeto_costo_cuenta_inmutable();
CREATE TRIGGER auditar_objeto_costo_cuenta AFTER INSERT OR UPDATE OR DELETE ON objeto_costo_cuenta
  FOR EACH ROW EXECUTE FUNCTION tg_auditar();

-- Asigna la cuenta del objeto. La primera asignación no mueve nada; un cambio posterior reclasifica el saldo del
-- libro de costos y exige el evento que lo origina, para que el motor lo contabilice en ese evento.
CREATE FUNCTION objeto_costo_cuenta_asignar(p_objeto uuid, p_cuenta text, p_evento uuid) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE v_prev text; v_id uuid;
BEGIN
  PERFORM 1 FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_objeto FOR UPDATE;   -- serializa los cambios del objeto
  IF NOT FOUND THEN RAISE EXCEPTION 'NX134 objeto de costo inexistente'; END IF;
  IF NOT EXISTS (SELECT 1 FROM cuenta WHERE empresa_id = app_empresa_id() AND codigo = p_cuenta AND activa AND imputable
                 AND pide_anexo = 'objeto_costo') THEN
    RAISE EXCEPTION 'NX135 la cuenta % no es imputable con anexo de objeto de costo', p_cuenta;
  END IF;
  SELECT cuenta, id INTO v_prev, v_id FROM objeto_costo_cuenta WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_objeto
  ORDER BY registrado_en DESC LIMIT 1;
  IF v_prev = p_cuenta THEN RETURN v_id; END IF;                                   -- idempotente
  IF v_prev IS NOT NULL AND p_evento IS NULL THEN
    RAISE EXCEPTION 'NX136 la reclasificación de % a % exige el evento que la origina', v_prev, p_cuenta;
  END IF;
  IF p_evento IS NOT NULL AND NOT EXISTS (SELECT 1 FROM evento WHERE empresa_id = app_empresa_id() AND id = p_evento) THEN
    RAISE EXCEPTION 'NX137 evento inexistente';
  END IF;
  INSERT INTO objeto_costo_cuenta (empresa_id, objeto_costo_id, cuenta, cuenta_anterior, saldo, evento_id, registrado_por)
  VALUES (app_empresa_id(), p_objeto, p_cuenta, v_prev,
          CASE WHEN v_prev IS NULL THEN 0 ELSE costo_saldo(p_objeto) END, p_evento,
          app_usuario_id())
  RETURNING id INTO v_id;
  RETURN v_id;
END $$;

-- Cuenta del objeto a un instante (la vigente cuando ocurrió el hecho)
CREATE FUNCTION _objeto_cuenta(p_objeto uuid, p_momento timestamptz) RETURNS text
LANGUAGE plpgsql STABLE AS $$
DECLARE v text;
BEGIN
  SELECT cuenta INTO v FROM objeto_costo_cuenta WHERE empresa_id = app_empresa_id() AND objeto_costo_id = p_objeto
    AND registrado_en <= p_momento ORDER BY registrado_en DESC LIMIT 1;
  IF v IS NULL THEN
    RAISE EXCEPTION 'NX138 el objeto de costo % no tiene cuenta contable asignada', (SELECT codigo FROM objeto_costo WHERE empresa_id = app_empresa_id() AND id = p_objeto);
  END IF;
  RETURN v;
END $$;

-- -------------------------------------------------------------------------------------
-- 3. DSL de plantillas por hechos (205: cerrado; las listas solo crecen)
-- -------------------------------------------------------------------------------------
ALTER TABLE plantilla_linea
  ADD COLUMN hecho text NOT NULL DEFAULT 'dato' CHECK (hecho IN ('dato','kardex','costo','reclasificacion','reexpresion','calculo')),
  ADD COLUMN dato text CHECK (dato ~ '^[a-z_]{1,40}$'),                  -- clave de evento.datos
  ADD COLUMN filtro_tipo text[],                                         -- tipo de movimiento de kárdex o de operación de costo
  ADD COLUMN filtro_naturaleza text[],                                   -- naturaleza del componente de costo
  ADD COLUMN filtro_fuente text[],                                       -- fuente de la acumulación
  ADD COLUMN filtro_signo text CHECK (filtro_signo IN ('positivo','negativo')),
  ADD COLUMN filtro_entre_clases boolean,                                -- la operación mueve costo entre clases (23 → 21, 23 → 22)
  ADD COLUMN centro_costo_codigo text;                                   -- para regla_centro_costo = 'fijo'
ALTER TABLE plantilla_linea
  DROP CONSTRAINT plantilla_linea_regla_cuenta_check,
  ADD CONSTRAINT plantilla_linea_regla_cuenta_check CHECK (regla_cuenta IN ('fija','rubro_existencia','rubro_consumo','rubro_compra',
    'rubro_variacion','centro_costo_destino','proceso_objeto','objeto_variacion','cuenta_anterior','cuenta_hecho')),
  DROP CONSTRAINT plantilla_linea_regla_importe_check,
  ADD CONSTRAINT plantilla_linea_regla_importe_check CHECK (regla_importe IN ('base','igv','total','costo','diferencia','costo_unidades',
    'tc_diferencia','dato','gastos','valor_libros')),
  DROP CONSTRAINT plantilla_linea_regla_anexo_check,
  ADD CONSTRAINT plantilla_linea_regla_anexo_check CHECK (regla_anexo IN ('tercero','objeto_costo','objeto_costo_destino','trabajador',
    'documento','hecho')),
  ADD CHECK (regla_importe NOT IN ('dato','valor_libros') OR (hecho = 'dato' AND dato IS NOT NULL)),
  ADD CHECK ((hecho = 'calculo') = (regla_importe IN ('gastos','diferencia'))),
  ADD CHECK (regla_importe <> 'tc_diferencia' OR hecho = 'reexpresion'),
  ADD CHECK (regla_cuenta NOT IN ('rubro_existencia','rubro_consumo','rubro_compra','rubro_variacion') OR hecho = 'kardex'),
  ADD CHECK (regla_cuenta NOT IN ('proceso_objeto','objeto_variacion') OR hecho IN ('kardex','costo','reclasificacion')),
  ADD CHECK (regla_cuenta <> 'cuenta_anterior' OR hecho = 'reclasificacion'),
  ADD CHECK (regla_cuenta <> 'cuenta_hecho' OR hecho = 'reexpresion'),
  ADD CHECK (regla_importe <> 'valor_libros' OR regla_cuenta = 'fija'),
  ADD CHECK ((regla_centro_costo = 'fijo') = (centro_costo_codigo IS NOT NULL));

-- Libro en moneda extranjera de una cuenta y anexo: el importe ME se cancela por orden de antigüedad (FIFO) al valor
-- en libros de cada partida, que es su tipo de cambio de origen o el de la última reexpresión posterior a ella.
CREATE FUNCTION _valor_libros_me(p_cuenta text, p_anexo uuid, p_moneda text, p_me numeric, p_fecha date) RETURNS numeric
LANGUAGE plpgsql STABLE AS $$
DECLARE r record; v_cancelado numeric; v_toma numeric; v_resta numeric := p_me; v_pen numeric := 0; v_tasa numeric;
BEGIN
  SELECT coalesce(sum(l.importe_me), 0) INTO v_cancelado FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
  JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
  WHERE l.empresa_id = app_empresa_id() AND c.codigo = p_cuenta AND l.anexo_id IS NOT DISTINCT FROM p_anexo AND l.moneda = p_moneda
    AND l.abono > 0 AND a.estado IN ('contabilizado','extornado') AND a.fecha <= p_fecha;
  FOR r IN SELECT l.importe_me me, l.tipo_cambio tc, a.fecha FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
           JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
           WHERE l.empresa_id = app_empresa_id() AND c.codigo = p_cuenta AND l.anexo_id IS NOT DISTINCT FROM p_anexo AND l.moneda = p_moneda
             AND l.cargo > 0 AND a.estado IN ('contabilizado','extornado') AND a.fecha <= p_fecha
           ORDER BY a.fecha, a.id, l.orden LOOP
    v_toma := least(r.me, greatest(v_cancelado, 0));
    v_cancelado := v_cancelado - v_toma;
    v_toma := least(r.me - v_toma, v_resta);
    CONTINUE WHEN v_toma <= 0;
    -- última reexpresión (ajuste en moneda funcional de esa cuenta y anexo, con documento en la moneda) posterior a la partida
    SELECT d.tipo_cambio INTO v_tasa FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
    JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id JOIN documento d ON d.empresa_id = a.empresa_id AND d.id = a.documento_id
    WHERE l.empresa_id = app_empresa_id() AND c.codigo = p_cuenta AND l.anexo_id IS NOT DISTINCT FROM p_anexo AND l.importe_me IS NULL
      AND d.moneda = p_moneda AND d.tipo_cambio IS NOT NULL AND a.estado IN ('contabilizado','extornado') AND a.fecha >= r.fecha AND a.fecha <= p_fecha
    ORDER BY a.fecha DESC LIMIT 1;
    v_pen := v_pen + v_toma * coalesce(v_tasa, r.tc);
    v_resta := v_resta - v_toma;
    EXIT WHEN v_resta = 0;
  END LOOP;
  IF v_resta > 0 THEN
    RAISE EXCEPTION 'NX139 la cuenta % no tiene % % pendientes para cancelar', p_cuenta, p_me, p_moneda;
  END IF;
  RETURN round(v_pen, 2);
END $$;

-- -------------------------------------------------------------------------------------
-- 4. Motor: proyecta el evento con la plantilla vigente y registra el asiento automático
-- -------------------------------------------------------------------------------------
CREATE FUNCTION asiento_proyectar(p_evento uuid, p_glosa text DEFAULT NULL) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE
  e evento%ROWTYPE; d documento%ROWTYPE; v_func char(3); v_pv uuid; v_cond text[]; pl record; f record;
  v_cta text; v_imp numeric; v_me numeric; v_tc numeric; v_mon char(3); v_anexo uuid; v_anexo_tipo text; v_sub text;
  v_cc uuid; v_cc_cuenta uuid; cta record; v_ext boolean; v_n int; v_lineas jsonb;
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
  IF v_ext AND d.tipo_cambio IS NULL OR NOT v_ext AND EXISTS (SELECT 1 FROM plantilla_linea WHERE empresa_id = e.empresa_id
                                                               AND plantilla_version_id = v_pv AND hecho = 'reexpresion') THEN
    RAISE EXCEPTION 'NX140 el documento debe estar en moneda extranjera y con tipo de cambio (reexpresión y datos en ME)';
  END IF;

  CREATE TEMP TABLE IF NOT EXISTS _proyeccion (orden int, n int, cuenta text, lado text, importe numeric, me numeric, tc numeric,
    moneda char(3), anexo_tipo text, anexo_subtipo text, anexo_id uuid, cc uuid) ON COMMIT DROP;
  TRUNCATE _proyeccion;
  v_n := 0;

  FOR pl IN SELECT * FROM plantilla_linea WHERE empresa_id = e.empresa_id AND plantilla_version_id = v_pv ORDER BY orden LOOP
    FOR f IN SELECT * FROM (
      -- dato: importe publicado por el módulo en el evento
      SELECT 'dato'::text h, (e.datos ->> pl.dato)::numeric imp, NULL::uuid obj, NULL::uuid rubro, NULL::text cta_f, NULL::text cta_ant,
             NULL::uuid anexo, clock_timestamp() ts
      WHERE pl.hecho = 'dato' AND coalesce((e.datos ->> pl.dato)::numeric, 0) <> 0
      UNION ALL
      -- kárdex valorizado del evento
      SELECT 'kardex', mi.costo_total, mi.objeto_costo_id, i.rubro_id, NULL, NULL, NULL,
             coalesce((SELECT min(oc.registrado_en) FROM movimiento_costo m JOIN operacion_costo oc ON oc.empresa_id = m.empresa_id AND oc.id = m.operacion_id
                       WHERE m.empresa_id = mi.empresa_id AND m.movimiento_inventario_id = mi.id), clock_timestamp())
      FROM movimiento_inventario mi JOIN lote lo ON lo.empresa_id = mi.empresa_id AND lo.id = mi.lote_id
      JOIN item i ON i.empresa_id = lo.empresa_id AND i.id = lo.item_id
      WHERE pl.hecho = 'kardex' AND mi.empresa_id = e.empresa_id AND mi.evento_id = e.id AND lo.valoracion = 'kardex'
        AND lo.propietario_tercero_id IS NULL AND mi.compensa_movimiento_id IS NULL AND mi.costo_total > 0
        AND (pl.filtro_tipo IS NULL OR mi.tipo = ANY (pl.filtro_tipo))
      UNION ALL
      -- libro de costos del evento
      SELECT 'costo', m.importe, m.objeto_costo_id, NULL, NULL, NULL, NULL, oc.registrado_en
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
      SELECT 'reclasificacion', r.saldo, r.objeto_costo_id, NULL, r.cuenta, r.cuenta_anterior, NULL, r.registrado_en
      FROM objeto_costo_cuenta r
      WHERE pl.hecho = 'reclasificacion' AND r.empresa_id = e.empresa_id AND r.evento_id = e.id AND r.cuenta_anterior IS NOT NULL AND r.saldo <> 0
      UNION ALL
      -- reexpresión: saldo ME de las cuentas monetarias (1x, 4x) al tipo de cambio del documento
      SELECT 'reexpresion', x.dif, NULL, NULL, x.codigo, NULL, x.anexo_id, clock_timestamp() FROM (
        SELECT c.codigo, l.anexo_id,
               round(sum(CASE WHEN l.moneda = d.moneda THEN CASE WHEN l.cargo > 0 THEN l.importe_me ELSE -l.importe_me END ELSE 0 END) * d.tipo_cambio, 2)
               - sum(l.cargo - l.abono) dif
        FROM asiento_linea l JOIN asiento a ON a.empresa_id = l.empresa_id AND a.id = l.asiento_id
        JOIN cuenta c ON c.empresa_id = l.empresa_id AND c.id = l.cuenta_id
        WHERE pl.hecho = 'reexpresion' AND l.empresa_id = e.empresa_id AND a.estado IN ('contabilizado','extornado') AND a.fecha <= d.fecha_operativa
          AND (c.codigo LIKE '1%' OR c.codigo LIKE '4%')
          AND EXISTS (SELECT 1 FROM asiento_linea l2 WHERE l2.empresa_id = l.empresa_id AND l2.cuenta_id = l.cuenta_id
                        AND l2.anexo_id IS NOT DISTINCT FROM l.anexo_id AND l2.moneda = d.moneda)
        GROUP BY c.codigo, l.anexo_id) x
      WHERE x.dif <> 0 AND (pl.filtro_signo IS NULL OR (pl.filtro_signo = 'positivo') = (x.dif > 0))
      UNION ALL
      -- cálculo sobre lo ya generado
      SELECT 'calculo', CASE pl.regla_importe
               WHEN 'gastos' THEN (SELECT coalesce(sum(importe), 0) FROM _proyeccion WHERE lado = 'cargo' AND cuenta LIKE '6%' AND cuenta NOT LIKE '69%')
               ELSE (SELECT coalesce(sum(CASE WHEN lado = 'abono' THEN importe ELSE -importe END), 0) FROM _proyeccion)
                    * CASE WHEN pl.lado = 'cargo' THEN 1 ELSE -1 END END,
             NULL, NULL, NULL, NULL, NULL, clock_timestamp()
      WHERE pl.hecho = 'calculo') hechos
      ORDER BY ts, imp                                  -- orden cronológico de los hechos: líneas estables
    LOOP
      CONTINUE WHEN f.imp IS NULL OR f.imp = 0 OR (f.h = 'calculo' AND f.imp < 0);
      -- centro de costo (también para elegir la cuenta de destino 9x)
      v_cc := CASE pl.regla_centro_costo
                WHEN 'objeto_costo' THEN (SELECT centro_costo_id FROM objeto_costo WHERE empresa_id = e.empresa_id AND id = f.obj)
                WHEN 'fijo' THEN (SELECT id FROM centro_costo WHERE empresa_id = e.empresa_id AND codigo = pl.centro_costo_codigo) END;
      -- cuenta
      v_cta := CASE pl.regla_cuenta
                 WHEN 'fija' THEN pl.cuenta_fija
                 WHEN 'rubro_existencia' THEN (SELECT cuenta_existencia FROM rubro_cuenta WHERE empresa_id = e.empresa_id AND rubro_id = f.rubro)
                 WHEN 'rubro_consumo' THEN (SELECT cuenta_consumo FROM rubro_cuenta WHERE empresa_id = e.empresa_id AND rubro_id = f.rubro)
                 WHEN 'rubro_compra' THEN (SELECT cuenta_compra FROM rubro_cuenta WHERE empresa_id = e.empresa_id AND rubro_id = f.rubro)
                 WHEN 'rubro_variacion' THEN (SELECT cuenta_variacion FROM rubro_cuenta WHERE empresa_id = e.empresa_id AND rubro_id = f.rubro)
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
      IF f.h = 'dato' AND v_ext THEN
        v_me := v_imp; v_mon := d.moneda;
        IF pl.regla_importe = 'valor_libros' THEN
          v_imp := _valor_libros_me(v_cta, d.tercero_id, d.moneda, v_me, d.fecha_operativa);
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
        AND cc IS NOT DISTINCT FROM v_cc_cuenta AND moneda = v_mon AND tc IS NOT DISTINCT FROM v_tc;
      IF NOT FOUND THEN
        v_n := v_n + 1;
        INSERT INTO _proyeccion VALUES (pl.orden, v_n, v_cta, pl.lado, v_imp, v_me, v_tc, v_mon,
                                        CASE WHEN v_anexo IS NOT NULL THEN v_anexo_tipo END, v_sub, v_anexo, v_cc_cuenta);
      END IF;
    END LOOP;
  END LOOP;

  SELECT jsonb_agg(jsonb_strip_nulls(jsonb_build_object(
           'cuenta', p.cuenta,
           'cargo', CASE WHEN p.lado = 'cargo' THEN p.importe ELSE 0 END,
           'abono', CASE WHEN p.lado = 'abono' THEN p.importe ELSE 0 END,
           'moneda', p.moneda, 'importe_me', p.me, 'tc', p.tc,
           'anexo_tipo', p.anexo_tipo, 'anexo_subtipo', p.anexo_subtipo, 'anexo_id', p.anexo_id,
           'cc', (SELECT codigo FROM centro_costo WHERE empresa_id = e.empresa_id AND id = p.cc))) ORDER BY p.orden, p.n)
  INTO v_lineas FROM _proyeccion p WHERE p.importe <> 0;
  IF v_lineas IS NULL THEN RETURN NULL; END IF;
  RETURN asiento_registrar('proyeccion:' || e.id || ':' || v_pv, d.id, e.id, v_pv, d.fecha_operativa, 'automatico',
                           coalesce(p_glosa, 'Asiento de ' || replace(e.tipo, '_', ' ')), v_lineas);
END $$;

-- -------------------------------------------------------------------------------------
-- 5. Seguridad: la cuenta del objeto se escribe solo por su función (dueño nexia_motor), con RLS como el resto
-- -------------------------------------------------------------------------------------
ALTER TABLE objeto_costo_cuenta ENABLE ROW LEVEL SECURITY;
ALTER TABLE objeto_costo_cuenta FORCE ROW LEVEL SECURITY;
CREATE POLICY aislamiento ON objeto_costo_cuenta USING (empresa_id = (SELECT app_empresa_id())) WITH CHECK (empresa_id = (SELECT app_empresa_id()));
GRANT SELECT ON objeto_costo_cuenta TO nexia_app;
GRANT SELECT, INSERT ON objeto_costo_cuenta TO nexia_motor;
ALTER FUNCTION objeto_costo_cuenta_asignar(uuid,text,uuid) OWNER TO nexia_motor;
ALTER FUNCTION objeto_costo_cuenta_asignar(uuid,text,uuid) SECURITY DEFINER SET search_path = public, pg_temp;
ALTER FUNCTION tg_objeto_costo_cuenta_inmutable() OWNER TO nexia_motor;
REVOKE ALL ON FUNCTION objeto_costo_cuenta_asignar(uuid,text,uuid), _objeto_cuenta(uuid,timestamptz), tg_objeto_costo_cuenta_inmutable(),
  _valor_libros_me(text,uuid,text,numeric,date), asiento_proyectar(uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION objeto_costo_cuenta_asignar(uuid,text,uuid), _objeto_cuenta(uuid,timestamptz),
  _valor_libros_me(text,uuid,text,numeric,date), asiento_proyectar(uuid,text) TO nexia_app;
GRANT EXECUTE ON FUNCTION objeto_costo_cuenta_asignar(uuid,text,uuid), _objeto_cuenta(uuid,timestamptz), tg_objeto_costo_cuenta_inmutable(),
  _valor_libros_me(text,uuid,text,numeric,date), asiento_proyectar(uuid,text) TO nexia_motor;
