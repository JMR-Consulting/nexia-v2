-- ============================================================================================================
-- v0.17 · Migración 0009 · Registro de Ventas con asiento automático (fase 3, bloque 3.5 con alcance registro; D-107)
-- 1. Cuenta de venta del rubro (70x) y regla «rubro_venta» del motor: el ingreso de cada línea se imputa a la cuenta de
--    venta del rubro del ítem (701111 mercaderías, 702111 productos terminados, 704101 servicios…). asiento_proyectar
--    es igual a v0.14 salvo esa regla.
-- 2. Tablas del módulo ventas: comprobante emitido (factura, boleta, NC y ND) y sus líneas, ligados 1 a 1 al documento
--    de la plataforma; mismas guardas que compras (módulo activo, coherencia con el documento, origen según alcance).
--    Ventas no lee tablas de otros módulos (D-013): publica eventos con sus importes (D-089).
-- 3. Propuesta SIRE: la exportación se guarda aparte del monto no gravado para registrar el borrador con su afectación.
-- ============================================================================================================

ALTER TABLE rubro_cuenta
  ADD COLUMN cuenta_venta varchar(6),
  ADD FOREIGN KEY (empresa_id, cuenta_venta) REFERENCES cuenta(empresa_id, codigo);
COMMENT ON COLUMN rubro_cuenta.cuenta_venta IS 'Cuenta 70 de la venta del rubro (701111, 702111, 704101…)';

ALTER TABLE plantilla_linea
  DROP CONSTRAINT plantilla_linea_regla_cuenta_check,
  ADD CONSTRAINT plantilla_linea_regla_cuenta_check CHECK (regla_cuenta IN ('fija','rubro_existencia','rubro_consumo','rubro_compra',
    'rubro_variacion','rubro_venta','centro_costo_destino','proceso_objeto','objeto_variacion','cuenta_anterior','cuenta_hecho')),
  DROP CONSTRAINT plantilla_linea_rubro_check,
  ADD CONSTRAINT plantilla_linea_rubro_check CHECK (regla_cuenta NOT IN ('rubro_existencia','rubro_consumo','rubro_compra','rubro_variacion','rubro_venta')
                                                    OR hecho IN ('kardex','linea'));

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

CREATE TABLE venta (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  cliente_id uuid NOT NULL,                                            -- igual al tercero del documento (tg_venta_coherente)
  tipo_comprobante text NOT NULL CHECK (tipo_comprobante IN ('01','03','07','08')),
  serie text NOT NULL CHECK (serie ~ '^[A-Z0-9]{4}$'),
  numero text NOT NULL CHECK (numero ~ '^[1-9][0-9]{0,7}$'),
  fecha_emision date NOT NULL,
  fecha_vencimiento date CHECK (fecha_vencimiento >= fecha_emision),
  base_gravada numeric(18,2) NOT NULL DEFAULT 0 CHECK (base_gravada >= 0),
  base_exonerada numeric(18,2) NOT NULL DEFAULT 0 CHECK (base_exonerada >= 0),
  base_inafecta numeric(18,2) NOT NULL DEFAULT 0 CHECK (base_inafecta >= 0),
  base_exportacion numeric(18,2) NOT NULL DEFAULT 0 CHECK (base_exportacion >= 0),
  igv numeric(18,2) NOT NULL DEFAULT 0 CHECK (igv >= 0),
  total numeric(18,2) NOT NULL CHECK (total > 0),
  detraccion_codigo text,
  detraccion_importe numeric(18,2) CHECK (detraccion_importe > 0),
  referencia_documento_id uuid,                                        -- NC y ND: el comprobante que modifican
  motivo text,                                                         -- NC: catálogo 09; ND: catálogo 10
  origen text NOT NULL DEFAULT 'registro' CHECK (origen IN ('registro','operacion','sire')),
  PRIMARY KEY (empresa_id, documento_id),
  UNIQUE (empresa_id, tipo_comprobante, serie, numero),                -- la serie-número emitida es única en la empresa
  FOREIGN KEY (empresa_id, documento_id) REFERENCES documento(empresa_id, id),
  FOREIGN KEY (empresa_id, cliente_id) REFERENCES tercero(empresa_id, id),
  FOREIGN KEY (empresa_id, referencia_documento_id) REFERENCES venta(empresa_id, documento_id),
  CHECK (total = base_gravada + base_exonerada + base_inafecta + base_exportacion + igv),
  CHECK ((detraccion_codigo IS NULL) = (detraccion_importe IS NULL)),
  CHECK ((tipo_comprobante IN ('07','08')) = (referencia_documento_id IS NOT NULL AND motivo IS NOT NULL)),
  CHECK (base_exportacion = 0 OR tipo_comprobante IN ('01','07','08'))
);

CREATE TABLE venta_linea (
  empresa_id uuid NOT NULL,
  documento_id uuid NOT NULL,
  linea integer NOT NULL CHECK (linea BETWEEN 1 AND 9999),
  item_id uuid NOT NULL,
  descripcion text NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 250),
  cantidad numeric(20,6) NOT NULL CHECK (cantidad > 0),
  afectacion text NOT NULL CHECK (afectacion IN ('10','20','30','40')),
  base numeric(18,2) NOT NULL CHECK (base >= 0),
  igv numeric(18,2) NOT NULL DEFAULT 0 CHECK (igv >= 0),
  centro_costo_id uuid,
  PRIMARY KEY (empresa_id, documento_id, linea),
  FOREIGN KEY (empresa_id, documento_id) REFERENCES venta(empresa_id, documento_id),
  FOREIGN KEY (empresa_id, item_id) REFERENCES item(empresa_id, id),
  FOREIGN KEY (empresa_id, centro_costo_id) REFERENCES centro_costo(empresa_id, id),
  CHECK (afectacion = '10' OR igv = 0)
);

-- El cliente de la venta es el tercero del documento de la plataforma
CREATE FUNCTION tg_venta_coherente() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM documento d WHERE d.empresa_id = NEW.empresa_id AND d.id = NEW.documento_id AND d.tercero_id = NEW.cliente_id) THEN
    RAISE EXCEPTION 'NX146 el cliente de la venta no es el tercero del documento';
  END IF;
  RETURN NEW;
END $$;
-- registro: solo con alcance registro; operacion: solo con el módulo completo; sire: en ambos (bandeja de revisión)
CREATE FUNCTION tg_venta_origen() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE v_alc text := modulo_alcance('ventas');
BEGIN
  IF NEW.origen = 'registro' AND v_alc = 'completo' THEN
    RAISE EXCEPTION 'NX147 el registro contable de ventas está desactivado: la empresa tiene el módulo completo de Ventas';
  ELSIF NEW.origen = 'operacion' AND v_alc = 'registro' THEN
    RAISE EXCEPTION 'NX147 las ventas operativas exigen el módulo completo de Ventas';
  END IF;
  RETURN NEW;
END $$;
ALTER FUNCTION tg_venta_coherente() OWNER TO nexia_motor;
ALTER FUNCTION tg_venta_origen() OWNER TO nexia_motor;
CREATE TRIGGER venta_coherente BEFORE INSERT OR UPDATE ON venta FOR EACH ROW EXECUTE FUNCTION tg_venta_coherente();
CREATE TRIGGER venta_origen BEFORE INSERT ON venta FOR EACH ROW EXECUTE FUNCTION tg_venta_origen();

ALTER TABLE venta ENABLE ROW LEVEL SECURITY;
ALTER TABLE venta FORCE ROW LEVEL SECURITY;
ALTER TABLE venta_linea ENABLE ROW LEVEL SECURITY;
ALTER TABLE venta_linea FORCE ROW LEVEL SECURITY;
CREATE POLICY empresa ON venta USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE POLICY empresa ON venta_linea USING (empresa_id = app_empresa_id()) WITH CHECK (empresa_id = app_empresa_id());
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON venta FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('ventas');
CREATE TRIGGER modulo_activo BEFORE INSERT OR UPDATE OR DELETE ON venta_linea FOR EACH ROW EXECUTE FUNCTION tg_modulo_activo('ventas');
CREATE TRIGGER auditar_venta AFTER INSERT OR UPDATE OR DELETE ON venta FOR EACH ROW EXECUTE FUNCTION tg_auditar();
GRANT SELECT, INSERT, UPDATE ON venta, venta_linea TO nexia_app;
GRANT SELECT ON venta, venta_linea TO nexia_motor;
COMMENT ON TABLE venta IS 'capa=modulo;modulo=ventas';
COMMENT ON TABLE venta_linea IS 'capa=modulo;modulo=ventas';

ALTER TABLE sire_comprobante ADD COLUMN exportacion numeric(18,2) NOT NULL DEFAULT 0;
COMMENT ON COLUMN sire_comprobante.exportacion IS 'RVIE: valor facturado de la exportación (fuera de no_gravado)';
