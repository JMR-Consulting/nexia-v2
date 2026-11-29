-- ============================================================================================================
-- v0.35 · Migración 0027 · Planillas P.3: destajo de Confección en la planilla y pago del neto desde Tesorería (Pablo, 29/11; D-130)
-- El destajo de la semana es adelanto: la planilla mensual toma el destajo del mes como remuneración (computable del mes),
-- registra como recupero (759901) los descuentos por defectos ya hechos en el taller y aplica lo liquidado a cuenta (141201);
-- si falta retener, el saldo pasa como descuento a la siguiente planilla de destajo. Tesorería paga el neto de la planilla
-- (411101) y el neto de la planilla de destajo (141201): su cartera pasa a tener una fila por trabajador del documento.
-- Modalidades del mercado (D-130): cada operario a destajo es de planilla, a domicilio, con recibo por honorarios o con recibo
-- simple. Honorarios: el RH se registra tras el cierre (639101 contra 401721, 141201 y 424101). Recibo simple: 639101 contra
-- 141201 y 469901, marcado sin sustento. Los adelantos del taller salen por Tesorería (documento ADC).
-- Motor: la cuenta con anexo trabajador toma el de la línea o, si no lo trae, el tercero del documento.
-- ============================================================================================================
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
      SELECT 'linea', (x.l ->> pl.dato)::numeric, NULL, (x.l ->> 'rubro_id')::uuid, NULL, NULL, (x.l ->> 'anexo')::uuid, NULL, clock_timestamp() + x.n * interval '1 microsecond',   -- v0.33: anexo de la línea (trabajador)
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


-- Tesorería: identificador propio de la fila de cartera (igual al documento en los comprobantes) y su clase
ALTER TABLE tes_movimiento DROP CONSTRAINT tes_movimiento_empresa_id_cancelado_id_fkey;
ALTER TABLE tes_documento DROP CONSTRAINT tes_documento_empresa_id_referencia_id_fkey;
ALTER TABLE tes_documento ADD COLUMN id uuid, ADD COLUMN clase text NOT NULL DEFAULT 'comprobante' CHECK (clase IN ('comprobante','remuneracion','destajo','recibo_simple'));
UPDATE tes_documento SET id = documento_id;
ALTER TABLE tes_documento ALTER COLUMN id SET NOT NULL, ALTER COLUMN id SET DEFAULT gen_random_uuid(),
  DROP CONSTRAINT tes_documento_pkey, ADD PRIMARY KEY (empresa_id, id),
  ADD CONSTRAINT tes_documento_unico UNIQUE (empresa_id, documento_id, tercero_id),
  ADD CONSTRAINT tes_documento_referencia_fkey FOREIGN KEY (empresa_id, referencia_id) REFERENCES tes_documento(empresa_id, id),
  ADD CONSTRAINT tes_documento_clase_coherente CHECK (clase = 'comprobante' OR (signo = 1 AND referencia_id IS NULL AND NOT honorarios));
ALTER TABLE tes_movimiento ADD CONSTRAINT tes_movimiento_cancelado_fkey FOREIGN KEY (empresa_id, cancelado_id) REFERENCES tes_documento(empresa_id, id);

-- Planillas: contrato a destajo, destajo del mes por trabajador y su efecto en la línea de planilla
ALTER TABLE pla_contrato ADD COLUMN pago text NOT NULL DEFAULT 'mensual' CHECK (pago IN ('mensual','destajo','domicilio')),
  DROP CONSTRAINT pla_contrato_remuneracion_check,
  ADD CONSTRAINT pla_contrato_remuneracion_check CHECK (remuneracion > 0 OR (pago <> 'mensual' AND remuneracion = 0));

CREATE TABLE pla_destajo (                                                -- lo que trae cada planilla de destajo de Confección
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,                                             -- planilla de destajo (PLD)
  contrato_id uuid NOT NULL,
  periodo text NOT NULL CHECK (periodo ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),   -- mes del último día de la planilla de destajo
  remuneracion numeric(12,2) NOT NULL CHECK (remuneracion >= 0),          -- destajo y parte del módulo
  defectos numeric(12,2) NOT NULL CHECK (defectos >= 0),                  -- descuentos por defectos y por el cliente
  PRIMARY KEY (empresa_id, documento_id, contrato_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, contrato_id) REFERENCES pla_contrato(empresa_id, id)
);
ALTER TABLE pla_planilla_linea ADD COLUMN destajo numeric(12,2) NOT NULL DEFAULT 0, ADD COLUMN defectos numeric(12,2) NOT NULL DEFAULT 0,
  ADD COLUMN a_cuenta numeric(12,2) NOT NULL DEFAULT 0, ADD COLUMN por_retener numeric(12,2) NOT NULL DEFAULT 0;

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['pla_destajo'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''planillas'')', t);
    EXECUTE format('GRANT SELECT, INSERT ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=planillas');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  END LOOP;
END $$;

-- Confección: el saldo que la planilla mensual no pudo retener se descuenta en la siguiente planilla de destajo
ALTER TABLE conf_ajuste DROP CONSTRAINT conf_ajuste_motivo_check,
  ADD CONSTRAINT conf_ajuste_motivo_check CHECK (motivo IN ('adelanto','cliente','saldo','otro','planilla'));

ALTER TABLE conf_operario ADD COLUMN modalidad text NOT NULL DEFAULT 'planilla' CHECK (modalidad IN ('planilla','domicilio','honorarios','recibo_simple')),
  ADD COLUMN ruc text CHECK (ruc ~ '^10[0-9]{9}$'),
  ADD COLUMN tercero_id uuid,
  ADD CONSTRAINT conf_operario_modalidad_coherente CHECK ((pago = 'destajo' OR modalidad = 'planilla') AND (modalidad <> 'honorarios' OR ruc IS NOT NULL)),
  ADD CONSTRAINT conf_operario_tercero_fkey FOREIGN KEY (empresa_id, tercero_id) REFERENCES tercero(empresa_id, id);
ALTER TABLE conf_parametro ADD COLUMN centro_costo text CHECK (centro_costo ~ '^[A-Z0-9_.-]{1,20}$');   -- del 639101 de honorarios y recibos simples
ALTER TABLE conf_planilla_linea ADD COLUMN modalidad text NOT NULL DEFAULT 'planilla', ADD COLUMN recuperos numeric(14,2) NOT NULL DEFAULT 0,
  ADD COLUMN servicio numeric(14,2) NOT NULL DEFAULT 0;            -- destajo y parte del módulo menos defectos y descuentos (sin saldos ni retenciones)
ALTER TABLE conf_ajuste ADD COLUMN documento_id uuid,              -- adelanto: su documento ADC, que Tesorería paga
  ADD CONSTRAINT conf_ajuste_documento_fkey FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id);

CREATE TABLE conf_suspension_cuarta (                                     -- constancia de suspensión de retenciones de 4.ª del año
  empresa_id uuid NOT NULL,
  operario_id uuid NOT NULL,
  anio integer NOT NULL CHECK (anio BETWEEN 2000 AND 2100),
  constancia text NOT NULL CHECK (constancia ~ '^[0-9]{1,20}$'),
  PRIMARY KEY (empresa_id, operario_id, anio),
  FOREIGN KEY (empresa_id, operario_id) REFERENCES conf_operario(empresa_id, id)
);
CREATE TABLE conf_recibo (                                                -- recibo por honorarios del destajo de una planilla
  empresa_id uuid NOT NULL,
  planilla_id uuid NOT NULL,
  operario_id uuid NOT NULL,
  documento_id uuid NOT NULL,                                             -- su documento RHD (asiento y cartera)
  serie text NOT NULL CHECK (serie ~ '^E[0-9]{3}$'),
  numero integer NOT NULL CHECK (numero > 0),
  fecha date NOT NULL,
  importe numeric(14,2) NOT NULL CHECK (importe > 0),
  retencion numeric(14,2) NOT NULL CHECK (retencion >= 0),
  PRIMARY KEY (empresa_id, planilla_id, operario_id),
  UNIQUE (empresa_id, operario_id, serie, numero),
  FOREIGN KEY (empresa_id, planilla_id, operario_id) REFERENCES conf_planilla_linea(empresa_id, planilla_id, operario_id),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id)
);
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['conf_suspension_cuarta','conf_recibo'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY empresa ON %I USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id())', t);
    EXECUTE format('CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo(''confeccion'')', t);
    EXECUTE format('GRANT SELECT, INSERT ON %I TO nexia_app', t);
    EXECUTE format('GRANT SELECT ON %I TO nexia_motor', t);
    EXECUTE format('COMMENT ON TABLE %I IS %L', t, 'capa=modulo;modulo=confeccion');
    EXECUTE format('CREATE TRIGGER auditar_%s AFTER INSERT OR UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION tg_auditar()', t, t);
  END LOOP;
END $$;
GRANT UPDATE ON conf_suspension_cuarta TO nexia_app;          -- se corrige la constancia del año
