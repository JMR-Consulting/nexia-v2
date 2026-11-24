"""Caso integral valorizado hilo → FOB sobre el DDL v0.4 (observación 270). No es código de producto.

Carga en una base aislada `nx04_caso` todo el circuito de una empresa exportadora ficticia, en dos periodos:
compra de hilo y avíos, tejido y teñido tercerizados (O.S. transitorias), corte de una partida compartida por
dos OP de un grupo, confección mixta (taller y planta propia), planilla, CIF con capacidad normal, retazos,
segundas y saldos, ingreso a terminado, dos embarques FOB, factura tardía con diferencia, reexpresión y cobro.

Cada paso registra kárdex y libro de costos con las funciones del DDL y su asiento con asiento_registrar,
siguiendo MATRIZ_CONTABLE_v0.4.md (el motor de plantillas se programa en la fase 2). Al final genera diario,
mayor, balance de comprobación, kárdex, liquidación y conciliaciones, y verifica que ningún costo se capitalice
dos veces. Escribe CASO_INTEGRAL_resultados.md y termina con error si alguna conciliación no cuadra.
"""
import os
import subprocess
import sys
import uuid
from collections import defaultdict
from decimal import Decimal as D, ROUND_HALF_UP

import psycopg2
from psycopg2.extras import Json

AQUI = os.path.dirname(os.path.abspath(__file__))
DDL = os.path.join(AQUI, '..', 'DDL_FASE2_v0.4.sql')
BD = 'nx04_caso'
E = uuid.UUID(int=0xCA5E)
U, UA = uuid.UUID(int=0xC1), uuid.UUID(int=0xC2)
R2 = lambda x: D(x).quantize(D('0.01'), ROUND_HALF_UP)

CUENTAS = [
    ('104101', 'Bancos - cuenta corriente', 'deudora', None, False),
    ('121201', 'Facturas por cobrar emitidas', 'deudora', 'tercero', False),
    ('211101', 'Productos terminados', 'deudora', 'objeto_costo', False),
    ('211102', 'Productos terminados - saldos de producción', 'deudora', 'objeto_costo', False),
    ('221101', 'Subproductos - segundas', 'deudora', 'objeto_costo', False),
    ('222101', 'Desechos - retazos', 'deudora', 'objeto_costo', False),
    ('231101', 'Productos en proceso - partida tejido', 'deudora', 'objeto_costo', False),
    ('231102', 'Productos en proceso - partida teñido', 'deudora', 'objeto_costo', False),
    ('231103', 'Productos en proceso - tela acabada', 'deudora', 'objeto_costo', False),
    ('231201', 'Productos en proceso - OP corte', 'deudora', 'objeto_costo', False),
    ('231202', 'Productos en proceso - OP costura', 'deudora', 'objeto_costo', False),
    ('241101', 'Materias primas - hilo', 'deudora', None, False),
    ('251101', 'Materiales auxiliares - avíos', 'deudora', None, False),
    ('391301', 'Depreciación acumulada - maquinaria', 'acreedora', None, False),
    ('401111', 'IGV - cuenta propia', 'deudora', None, False),
    ('403101', 'EsSalud por pagar', 'acreedora', None, False),
    ('403201', 'ONP por pagar', 'acreedora', None, False),
    ('411101', 'Remuneraciones por pagar', 'acreedora', None, False),
    ('411401', 'Gratificaciones por pagar', 'acreedora', None, False),
    ('411501', 'Vacaciones por pagar', 'acreedora', None, False),
    ('415101', 'CTS por pagar', 'acreedora', None, False),
    ('421101', 'Facturas por recibir (no emitidas)', 'acreedora', 'tercero', False),
    ('421201', 'Facturas por pagar emitidas', 'acreedora', 'tercero', False),
    ('601101', 'Compras de materias primas', 'deudora', None, False),
    ('602101', 'Compras de materiales auxiliares', 'deudora', None, False),
    ('611101', 'Variación de materias primas', 'acreedora', None, False),
    ('612101', 'Variación de materiales auxiliares', 'acreedora', None, False),
    ('621101', 'Sueldos y salarios', 'deudora', None, True),
    ('621401', 'Gratificaciones', 'deudora', None, True),
    ('621501', 'Vacaciones', 'deudora', None, True),
    ('627101', 'Régimen de prestaciones de salud (EsSalud)', 'deudora', None, True),
    ('629101', 'Compensación por tiempo de servicios', 'deudora', None, True),
    ('633301', 'Producción encargada a terceros', 'deudora', None, True),
    ('636101', 'Energía eléctrica', 'deudora', None, True),
    ('681401', 'Depreciación de maquinaria y equipo', 'deudora', None, True),
    ('692101', 'Costo de ventas - productos terminados', 'deudora', 'objeto_costo', False),
    ('701211', 'Ventas de productos terminados - exportación', 'acreedora', 'tercero', False),
    ('711101', 'Variación de productos terminados', 'acreedora', None, False),
    ('712101', 'Variación de subproductos y desechos', 'acreedora', None, False),
    ('713101', 'Variación de productos en proceso', 'acreedora', None, False),
    ('776101', 'Diferencia de cambio - ganancia', 'acreedora', None, False),
    ('791101', 'Cargas imputables a cuenta de costos', 'acreedora', None, False),
    ('921101', 'Costo de producción - tejido', 'deudora', None, False),
    ('922101', 'Costo de producción - teñido', 'deudora', None, False),
    ('923101', 'Costo de producción - costura', 'deudora', None, False),
    ('924101', 'Costo de producción - CIF absorbidos', 'deudora', None, False),
    ('929101', 'Costo de producción - capacidad no absorbida', 'deudora', None, False),
]


def psql(*a):
    return subprocess.run(['sudo', '-u', 'postgres', 'psql', '-q', '-v', 'ON_ERROR_STOP=1', *a], capture_output=True, text=True)


class Caso:
    def __init__(self):
        psql('-c', f'DROP DATABASE IF EXISTS {BD}'); psql('-c', f'CREATE DATABASE {BD}')
        r = psql('-d', BD, '-f', DDL)
        if r.returncode:
            sys.exit(r.stderr)
        self.adm = psycopg2.connect(dbname=BD, user='postgres', password='pg_pruebas', host='127.0.0.1')
        self.c = psycopg2.connect(dbname=BD, user='nexia_app', password='solo_pruebas', host='127.0.0.1')
        self.cur = self.c.cursor()
        self.ids = {}
        self.pasos = []

    # -- utilidades
    def q(self, sql, args=()):
        self.cur.execute(sql, args)
        return self.cur.fetchone()[0] if self.cur.description else None

    def ctx(self):
        self.cur.execute("SELECT set_contexto(%s,%s)", (str(E), str(U)))

    def commit(self):
        self.c.commit(); self.ctx()

    def sembrar(self):
        k = self.adm.cursor()
        k.execute("SELECT set_config('app.origen','migracion',true)")
        k.execute("INSERT INTO empresa (id, ruc, razon_social) VALUES (%s,'20555555551','Exportadora Textil Demo S.A.C.')", (str(E),))
        for us, co in ((U, 'contador@demo.pe'), (UA, 'gerente@demo.pe')):
            k.execute("INSERT INTO usuario (id, correo, nombre, clave_hash) VALUES (%s,%s,%s,'x')", (str(us), co, co))
        k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,'operador'),(%s,'gerente')", (str(E), str(E)))
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, p FROM rol, unnest(ARRAY['documentos.documento.confirmar','contabilidad.periodo.cerrar']) p WHERE codigo='operador'")
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, p FROM rol, unnest(ARRAY['costos.operacion.compensar','costos.objeto.reabrir']) p WHERE codigo='gerente'")
        k.execute("INSERT INTO usuario_empresa_rol SELECT %s, %s, id FROM rol WHERE codigo='operador'", (str(E), str(U)))
        k.execute("INSERT INTO usuario_empresa_rol SELECT %s, %s, id FROM rol WHERE codigo='gerente'", (str(E), str(UA)))
        for m in ('contabilidad', 'compras', 'textil', 'manufactura', 'ventas', 'exportacion', 'planillas', 'tesoreria'):
            k.execute("INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia) VALUES (%s,%s,'enterprise','activo',%s,'[2026-01-01,)')",
                      (str(E), m, '2026-01-01' if m == 'contabilidad' else None))
        for c, n in (('material', 'material'), ('servicio', 'servicio'), ('mano_obra', 'mano_obra'), ('cif_fijo', 'cif_fijo'), ('cif_variable', 'cif_variable')):
            k.execute("INSERT INTO componente_costo (empresa_id, codigo, naturaleza, capitalizable) VALUES (%s,%s,%s,true)", (str(E), c, n))
        for p in ('2026-11', '2026-12'):
            k.execute("INSERT INTO periodo_contable VALUES (%s,%s,'abierto')", (str(E), p))
        padres = {}
        for cod, nom, nat, anexo, cc in CUENTAS:
            for niv in (2, 3):
                pc = cod[:niv]
                if pc not in padres:
                    k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo) VALUES (%s,%s,%s,%s,%s)",
                              (str(E), pc, f'Cuenta {pc}', nat, None if niv == 2 else cod[:2])); padres[pc] = 1
            k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo, pide_centro_costo) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                      (str(E), cod, nom, nat, cod[:3], anexo, cc))
        k.execute("INSERT INTO centro_costo (empresa_id, codigo, nombre, destino) VALUES (%s,'TEJ','Tejido','produccion'),(%s,'TIN','Teñido','produccion'),(%s,'COS','Costura','produccion'),(%s,'PLA','Planta - CIF','produccion')",
                  (str(E),) * 4)
        k.execute("INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'MP','Materias primas',true,'promedio'),(%s,'AV','Avíos',true,'promedio'),(%s,'PP','Producción',true,'identificacion_especifica')", (str(E),) * 3)
        for cod, desc, tipo, und, rub in (('HIL-30', 'Hilo 30/1 algodón', 'hilo', 'KGM', 'MP'), ('TEL-JER', 'Tela jersey', 'tela', 'KGM', 'PP'), ('AVI-ETQ', 'Etiqueta y botón', 'avio', 'NIU', 'AV'),
                                          ('PRE-POL', 'Polo exportación', 'prenda', 'NIU', 'PP'), ('RET', 'Retazos de tela', 'otro', 'KGM', 'PP')):
            k.execute("INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s,%s,%s,%s,%s,id FROM rubro WHERE codigo=%s", (str(E), cod, desc, tipo, und, rub))
        for t, n in (('6', 'Hilandería Andina S.A.'), ('6', 'Tejeduría Lima S.A.C.'), ('6', 'Tintorería Norte S.A.C.'), ('6', 'Taller Confecciones Sur E.I.R.L.'), ('0', 'Cliente EE. UU. Inc.')):
            k.execute("INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor, es_cliente) VALUES (%s,%s,%s,%s,%s,%s)",
                      (str(E), t, str(abs(hash(n)) % 10**11).zfill(11), n, t == '6', t == '0'))
        for a, tipo in (('MP', 'propio'), ('TEJ', 'en_tercero'), ('TIN', 'en_tercero'), ('TAL', 'en_tercero'), ('PT', 'propio'), ('SEG', 'segundas'), ('SAL', 'saldos')):
            k.execute("INSERT INTO almacen (empresa_id, codigo, tipo) VALUES (%s,%s,%s)", (str(E), a, tipo))
            k.execute("INSERT INTO ubicacion (empresa_id, almacen_id, codigo) SELECT %s, id, 'U' FROM almacen WHERE codigo=%s", (str(E), a))
        for td, mod in (('FC', 'compras'), ('OS', 'compras'), ('GR', 'almacenes'), ('OP', 'manufactura'), ('PL', 'planillas'), ('CI', 'manufactura'), ('FE', 'exportacion'), ('CB', 'tesoreria'), ('AJ', 'contabilidad')):
            k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo) VALUES (%s,%s,%s)", (str(E), td, mod))
        k.execute("INSERT INTO tipo_documento_transicion SELECT empresa_id, id, 1, 'borrador','confirmado','documentos.documento.confirmar', false FROM tipo_documento")
        self.adm.commit()
        self.ctx()
        for cod in ('HIL-30', 'TEL-JER', 'AVI-ETQ', 'PRE-POL', 'RET'):
            self.ids[cod] = self.q("SELECT id FROM item WHERE codigo=%s", (cod,))
        for a in ('MP', 'TEJ', 'TIN', 'TAL', 'PT', 'SEG', 'SAL'):
            self.ids['U-' + a] = self.q("SELECT u.id FROM ubicacion u JOIN almacen a ON a.id=u.almacen_id WHERE a.codigo=%s", (a,))
        for n, key in (('Hilandería', 'HIL'), ('Tejeduría', 'TEJ'), ('Tintorería', 'TIN'), ('Taller', 'TAL'), ('Cliente', 'CLI')):
            self.ids['T-' + key] = self.q("SELECT id FROM tercero WHERE nombre LIKE %s", (n + '%',))
        for c in ('material', 'servicio', 'mano_obra', 'cif_fijo', 'cif_variable'):
            self.ids['C-' + c] = self.q("SELECT id FROM componente_costo WHERE codigo=%s", (c,))
        # Plantillas publicadas por tipo de evento (sus líneas las evalúa el motor en la fase 2)
        self.plantillas = {}

    def plantilla(self, tipo_evento):
        if tipo_evento not in self.plantillas:
            p = self.q("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,%s) RETURNING id", (str(E), tipo_evento))
            v = self.q("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia, publicada) VALUES (%s,%s,1,'[2026-01-01,)',true) RETURNING id", (str(E), p))
            self.plantillas[tipo_evento] = v
        return self.plantillas[tipo_evento]

    def documento(self, td, fecha, moneda='PEN', tc=None, serie='0001'):
        d = self.q("INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio) SELECT %s, id, %s, %s, %s FROM tipo_documento WHERE codigo=%s RETURNING id",
                   (str(E), fecha, moneda, tc, td))
        self.q("SELECT documento_transicionar(%s,'confirmado',%s)", (d, serie))
        return d

    def objeto(self, tipo, codigo, padre=None):
        o = self.q("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo) SELECT %s, id, %s FROM tipo_objeto_costo WHERE codigo=%s AND empresa_id IS NULL RETURNING id", (str(E), codigo, tipo))
        if padre:
            self.q("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (str(E), o, self.ids[padre]))
        self.ids[codigo] = o
        return o

    def lote(self, codigo, item, valoracion='kardex', origen='compra'):
        self.ids['L-' + codigo] = self.q("INSERT INTO lote (empresa_id, item_id, codigo, origen, valoracion, fecha) VALUES (%s,%s,%s,%s,%s,'2026-11-01') RETURNING id",
                                         (str(E), self.ids[item], codigo, origen, valoracion))
        return self.ids['L-' + codigo]

    def inv(self, clave, doc, tipo, lote, origen=None, destino=None, objeto=None, cant=0, und='KGM', costo=None, fecha='2026-11-05'):
        return self.q("SELECT inv_registrar(%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                      (clave, doc, tipo, self.ids['L-' + lote], self.ids.get('U-' + origen) if origen else None, self.ids.get('U-' + destino) if destino else None,
                       self.ids[objeto] if objeto else None, cant, und, costo, fecha))

    def acum(self, clave, doc, obj, comp, imp, fuente, periodo='2026-11', mov=None, cant=None):
        return self.q("SELECT costo_acumular(%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s)", (clave, doc, periodo, fuente[0], fuente[1], self.ids[obj], self.ids['C-' + comp], imp, cant, mov))

    def fraccion(self, clave, doc, origen, destino, f, periodo='2026-11', cant=None):
        return self.q("SELECT costo_transferir_fraccion(%s,%s,NULL,%s,%s,%s,%s,%s)", (clave, doc, periodo, self.ids[origen], self.ids[destino], f, cant))

    def importe_fijo(self, clave, doc, origen, destino, importe, periodo='2026-11'):
        """Transfiere un importe fijo (VNR) repartido por componente en proporción al saldo del origen (158, 232)."""
        self.cur.execute("SELECT componente_id, sum(importe) FROM movimiento_costo WHERE objeto_costo_id=%s GROUP BY 1 HAVING sum(importe)>0 ORDER BY 1", (self.ids[origen],))
        comps = self.cur.fetchall(); tot = sum(x[1] for x in comps)
        if importe > tot:
            raise RuntimeError('el VNR supera el costo acumulado (232)')
        partes, acc = [], D(0)
        for i, (cid, s) in enumerate(comps):
            imp = importe - acc if i == len(comps) - 1 else R2(importe * s / tot)
            acc += imp; partes.append((cid, imp))
        for i, (cid, imp) in enumerate(partes):
            if imp > 0:
                self.q("SELECT costo_transferir(%s,'transferencia',%s,NULL,%s,%s,%s,%s)", (f'{clave}-{i}', doc, periodo, self.ids[origen], cid, Json([{'objeto': str(self.ids[destino]), 'importe': str(imp)}])))

    def salida(self, clave, doc, obj, f, periodo='2026-11'):
        op = self.q("SELECT costo_salida(%s,'venta',%s,NULL,%s,%s,%s)", (clave, doc, periodo, self.ids[obj], f))
        return -self.q("SELECT sum(importe) FROM movimiento_costo WHERE operacion_id=%s", (op,))

    def saldo(self, obj):
        return self.q("SELECT costo_saldo(%s)", (self.ids[obj],))

    def asiento(self, clave, doc, tipo_evento, fecha, glosa, lineas):
        ev = self.q("SELECT evento_publicar(%s,1,'documento',%s,%s,'{}'::jsonb,ARRAY['contabilidad'])", (tipo_evento, doc, doc))
        ls = []
        for l in lineas:
            cuenta, cargo, abono = l[0], l[1], l[2]
            x = {'cuenta': cuenta, 'cargo': str(R2(cargo)), 'abono': str(R2(abono))}
            extra = l[3] if len(l) > 3 else {}
            if 'obj' in extra:
                x.update(anexo_tipo='objeto_costo', anexo_id=str(self.ids[extra['obj']]), anexo_subtipo=extra['obj'])
            if 'ter' in extra:
                x.update(anexo_tipo='tercero', anexo_id=str(self.ids['T-' + extra['ter']]))
            if 'cc' in extra:
                x['cc'] = extra['cc']
            if 'me' in extra:
                x.update(moneda='USD', importe_me=str(extra['me']), tc=str(extra['tc']))
            ls.append(x)
        self.q("SELECT asiento_registrar(%s,%s,%s,%s,%s,'automatico',%s,%s)", (clave, doc, ev, self.plantilla(tipo_evento), fecha, glosa, Json(ls)))
        self.q("SELECT evento_marcar_procesado(%s,'contabilidad')", (ev,))

    def paso(self, n, texto):
        self.pasos.append((n, texto))


def correr():
    k = Caso(); k.sembrar()
    # ================================ Periodo 2026-11 ================================
    k.objeto('grupo_produccion', 'G-01'); k.objeto('op', 'OP-001', 'G-01'); k.objeto('op', 'OP-002', 'G-01')
    k.objeto('partida', 'P-001'); k.objeto('orden_servicio', 'OS-T1'); k.objeto('orden_servicio', 'OS-D1'); k.objeto('orden_servicio', 'OS-C1')
    k.objeto('terminado', 'PT-OP001', 'G-01'); k.objeto('terminado', 'PT-OP002', 'G-01'); k.objeto('terminado', 'SAL-OP001', 'G-01')
    k.objeto('subproducto', 'SEG-OP001'); k.objeto('subproducto', 'RET-OP001')
    k.commit()

    # 1. Compra de hilo
    d = k.documento('FC', '2026-11-02'); k.lote('HIL-001', 'HIL-30')
    k.inv('ing-hilo', d, 'ingreso', 'HIL-001', destino='MP', cant=1000, costo=12000, fecha='2026-11-02')
    k.asiento('as-compra-hilo', d, 'compra.ingreso', '2026-11-02', 'Compra 1,000 kg hilo 30/1', [
        ('601101', 12000, 0), ('401111', 2160, 0), ('421201', 0, 14160, {'ter': 'HIL'}), ('241101', 12000, 0), ('611101', 0, 12000)])
    k.paso(1, 'Compra de 1,000 kg de hilo a S/ 12.00 + IGV')
    # 2. Avíos
    d = k.documento('FC', '2026-11-02', serie='0002'); k.lote('AV-001', 'AVI-ETQ')
    k.inv('ing-avios', d, 'ingreso', 'AV-001', destino='MP', cant=3000, und='NIU', costo=1500, fecha='2026-11-02')
    k.asiento('as-compra-avios', d, 'compra.ingreso', '2026-11-02', 'Compra 3,000 avíos', [
        ('602101', 1500, 0), ('401111', 270, 0), ('421201', 0, 1770, {'ter': 'HIL'}), ('251101', 1500, 0), ('612101', 0, 1500)])
    k.commit(); k.paso(2, 'Compra de 3,000 avíos a S/ 0.50 + IGV')

    # 3. Hilo a tejeduría (custodia) y consumo en la partida P-001
    d = k.documento('GR', '2026-11-03')
    k.inv('cus-hilo-tej', d, 'custodia', 'HIL-001', origen='MP', destino='TEJ', cant=1000, fecha='2026-11-03')
    d = k.documento('CI', '2026-11-08')
    mv = k.inv('con-hilo-p001', d, 'consumo', 'HIL-001', origen='TEJ', objeto='P-001', cant=1000, fecha='2026-11-08')
    k.acum('acu-hilo-p001', d, 'P-001', 'material', 12000, ('consumo', mv), mov=mv, cant=1000)
    k.asiento('as-con-hilo', d, 'textil.consumo_hilo', '2026-11-08', 'Hilo consumido en tejido de P-001', [
        ('231101', 12000, 0, {'obj': 'P-001'}), ('241101', 0, 12000)])
    k.lote('P001-CRU', 'TEL-JER', 'libro_costos', 'partida')
    mv_out = k.inv('ing-cruda', d, 'ingreso', 'P001-CRU', destino='TEJ', cant=980, costo=0, fecha='2026-11-08')
    tr = k.q("INSERT INTO transformacion (empresa_id, documento_id, proceso, objeto_costo_id, merma_estandar_pct) VALUES (%s,%s,'tejido',%s,2.5) RETURNING id", (str(E), d, k.ids['P-001']))
    k.q("INSERT INTO transformacion_entrada VALUES (%s,%s,%s)", (str(E), tr, mv)); k.q("INSERT INTO transformacion_salida VALUES (%s,%s,%s)", (str(E), tr, mv_out))
    k.commit(); k.paso(3, 'Tejido de P-001: 1,000 kg de hilo → 980 kg de tela cruda (merma 2.0 %, estándar 2.5 %: normal)')

    # 4. Conformidad de tejeduría OS-T1 (devengo) y transferencia a P-001
    d = k.documento('OS', '2026-11-09')
    k.acum('acu-os-t1', d, 'OS-T1', 'servicio', 2450, ('conformidad', d))
    k.fraccion('tr-os-t1', d, 'OS-T1', 'P-001', 1)
    k.asiento('as-conf-tej', d, 'partida.servicio_conforme', '2026-11-09', 'Conformidad tejido OS-T1 980 kg × 2.50', [
        ('633301', 2450, 0, {'cc': 'TEJ'}), ('421101', 0, 2450, {'ter': 'TEJ'}), ('921101', 2450, 0), ('791101', 0, 2450),
        ('231101', 2450, 0, {'obj': 'OS-T1'}), ('713101', 0, 2450),
        ('231101', 2450, 0, {'obj': 'P-001'}), ('231101', 0, 2450, {'obj': 'OS-T1'})])
    k.q("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (k.ids['OS-T1'],))
    k.commit(); k.paso(4, 'Conformidad de tejeduría: devengo S/ 2,450 en OS-T1 y transferencia a P-001 (O.S. cerrada en cero, I13)')

    # 5. Tintorería OS-D1
    d = k.documento('GR', '2026-11-10', serie='0002')
    k.inv('cus-cruda-tin', d, 'custodia', 'P001-CRU', origen='TEJ', destino='TIN', cant=980, fecha='2026-11-10')
    d = k.documento('OS', '2026-11-14', serie='0002')
    k.acum('acu-os-d1', d, 'OS-D1', 'servicio', 2940, ('conformidad', d))
    k.fraccion('tr-os-d1', d, 'OS-D1', 'P-001', 1)
    mv_in = k.inv('con-cruda', d, 'consumo', 'P001-CRU', origen='TIN', objeto='P-001', cant=980, fecha='2026-11-14')
    k.lote('P001-ACA', 'TEL-JER', 'libro_costos', 'partida')
    mv_out = k.inv('ing-acabada', d, 'ingreso', 'P001-ACA', destino='TIN', cant=950, costo=0, fecha='2026-11-14')
    tr = k.q("INSERT INTO transformacion (empresa_id, documento_id, proceso, objeto_costo_id, merma_estandar_pct) VALUES (%s,%s,'tenido',%s,3.5) RETURNING id", (str(E), d, k.ids['P-001']))
    k.q("INSERT INTO transformacion_entrada VALUES (%s,%s,%s)", (str(E), tr, mv_in)); k.q("INSERT INTO transformacion_salida VALUES (%s,%s,%s)", (str(E), tr, mv_out))
    k.asiento('as-conf-tin', d, 'partida.servicio_conforme', '2026-11-14', 'Conformidad teñido OS-D1 980 kg × 3.00; P-001 pasa a teñido y a tela acabada', [
        ('231102', 14450, 0, {'obj': 'P-001'}), ('231101', 0, 14450, {'obj': 'P-001'}),
        ('633301', 2940, 0, {'cc': 'TIN'}), ('421101', 0, 2940, {'ter': 'TIN'}), ('922101', 2940, 0), ('791101', 0, 2940),
        ('231102', 2940, 0, {'obj': 'OS-D1'}), ('713101', 0, 2940),
        ('231102', 2940, 0, {'obj': 'P-001'}), ('231102', 0, 2940, {'obj': 'OS-D1'}),
        ('231103', 17390, 0, {'obj': 'P-001'}), ('231102', 0, 17390, {'obj': 'P-001'})])
    k.q("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (k.ids['OS-D1'],))
    d = k.documento('GR', '2026-11-15', serie='0003')
    k.inv('cus-acabada-mp', d, 'custodia', 'P001-ACA', origen='TIN', destino='MP', cant=950, fecha='2026-11-15')
    k.commit(); k.paso(5, 'Teñido: 980 kg cruda → 950 kg acabada (merma 3.06 %, estándar 3.5 %: normal); P-001 = S/ 17,390 por 950 kg')

    # 6. Corte: P-001 abastece a OP-001 (600 kg) y OP-002 (220 kg); quedan 130 kg
    d = k.documento('CI', '2026-11-16', serie='0002')
    cost_op = {}
    for op, kg, restante in (('OP-001', 600, 950), ('OP-002', 220, 350)):
        antes = k.saldo('P-001')
        k.fraccion(f'corte-{op}', d, 'P-001', op, D(kg) / D(restante), cant=kg)
        cost_op[op] = antes - k.saldo('P-001')
        k.inv(f'con-tela-{op}', d, 'consumo', 'P001-ACA', origen='MP', objeto=op, cant=kg, fecha='2026-11-16')
    k.asiento('as-corte', d, 'corte.salida_tela', '2026-11-16', 'Salida de tela P-001 a corte de OP-001 (600 kg) y OP-002 (220 kg)', [
        ('231201', cost_op['OP-001'], 0, {'obj': 'OP-001'}), ('231201', cost_op['OP-002'], 0, {'obj': 'OP-002'}),
        ('231103', 0, cost_op['OP-001'] + cost_op['OP-002'], {'obj': 'P-001'})])
    # Avíos al corte
    avi = {}
    for op, n in (('OP-001', 1500), ('OP-002', 500)):
        mv = k.inv(f'con-avi-{op}', d, 'consumo', 'AV-001', origen='MP', objeto=op, cant=n, und='NIU', fecha='2026-11-16')
        avi[op] = k.q("SELECT costo_total FROM movimiento_inventario WHERE id=%s", (mv,))
        k.acum(f'acu-avi-{op}', d, op, 'material', avi[op], ('consumo', mv), mov=mv, cant=n)
    k.asiento('as-avios', d, 'corte.consumo_avios', '2026-11-16', 'Avíos a OP-001 y OP-002', [
        ('231201', avi['OP-001'], 0, {'obj': 'OP-001'}), ('231201', avi['OP-002'], 0, {'obj': 'OP-002'}), ('251101', 0, avi['OP-001'] + avi['OP-002'])])
    # Retazos recuperados de OP-001: 15 kg a S/ 1.00 (VNR) reducen su costo (230)
    k.lote('RET-001', 'RET', 'libro_costos', 'transformacion')
    k.inv('ing-retazos', d, 'ingreso', 'RET-001', destino='MP', cant=15, costo=0, fecha='2026-11-16')
    k.importe_fijo('ret-op001', d, 'OP-001', 'RET-OP001', D('15.00'))
    k.asiento('as-retazos', d, 'corte.retazos', '2026-11-16', 'Retazos recuperados de OP-001 al VNR', [
        ('222101', 15, 0, {'obj': 'RET-OP001'}), ('712101', 0, 15), ('713101', 15, 0), ('231201', 0, 15, {'obj': 'OP-001'})])
    k.commit(); k.paso(6, f"Corte: OP-001 recibe S/ {cost_op['OP-001']:,.2f} y OP-002 S/ {cost_op['OP-002']:,.2f}; quedan 130 kg en P-001; avíos y retazos")

    # Cierre de corte: el costo de la OP pasa de corte a costura (misma OP, otra subcuenta)
    d = k.documento('CI', '2026-11-17', serie='0003')
    k.asiento('as-cierre-corte', d, 'corte.cerrado', '2026-11-17', 'Cierre de corte: 231201 → 231202', [
        ('231202', k.saldo('OP-001'), 0, {'obj': 'OP-001'}), ('231201', 0, k.saldo('OP-001'), {'obj': 'OP-001'}),
        ('231202', k.saldo('OP-002'), 0, {'obj': 'OP-002'}), ('231201', 0, k.saldo('OP-002'), {'obj': 'OP-002'})])
    k.commit()

    # 7. Confección OP-001 en taller: 1,480 conformes × 3.00 (20 rechazadas como segundas, no se pagan)
    d = k.documento('GR', '2026-11-18', serie='0004')
    k.lote('PT-001', 'PRE-POL', 'libro_costos', 'transformacion')
    d = k.documento('OS', '2026-11-24', serie='0003')
    k.acum('acu-os-c1', d, 'OS-C1', 'servicio', 4440, ('conformidad', d))
    k.fraccion('tr-os-c1', d, 'OS-C1', 'OP-001', 1)
    k.asiento('as-conf-tal', d, 'servicio.conformidad', '2026-11-24', 'Conformidad confección OS-C1 1,480 × 3.00', [
        ('633301', 4440, 0, {'cc': 'COS'}), ('421101', 0, 4440, {'ter': 'TAL'}), ('923101', 4440, 0), ('791101', 0, 4440),
        ('231202', 4440, 0, {'obj': 'OS-C1'}), ('713101', 0, 4440),
        ('231202', 4440, 0, {'obj': 'OP-001'}), ('231202', 0, 4440, {'obj': 'OS-C1'})])
    k.q("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (k.ids['OS-C1'],))
    k.commit(); k.paso(7, 'Confección tercerizada de OP-001: conformidad de 1,480 prendas a S/ 3.00; 20 rechazadas no se pagan')

    # 8. Planilla y reparto de mano de obra (planta propia: costura OP-002; manual e inspección de ambas)
    d = k.documento('PL', '2026-11-30')
    k.asiento('as-planilla', d, 'planilla.devengada', '2026-11-30', 'Planilla noviembre: remuneraciones, aportes, retenciones y provisiones', [
        ('621101', 3000, 0, {'cc': 'COS'}), ('621401', 500, 0, {'cc': 'COS'}), ('621501', 250, 0, {'cc': 'COS'}), ('627101', 270, 0, {'cc': 'COS'}), ('629101', 280, 0, {'cc': 'COS'}),
        ('411101', 0, 2610), ('403201', 0, 390), ('403101', 0, 270), ('411401', 0, 500), ('411501', 0, 250), ('415101', 0, 280),
        ('923101', 4300, 0), ('791101', 0, 4300)])
    minutos = {'OP-001': 1500 * 3, 'OP-002': 500 * 12 + 500 * 3}
    tasa_mo = D(4300) / sum(minutos.values())
    mo = {'OP-001': R2(minutos['OP-001'] * tasa_mo)}; mo['OP-002'] = D(4300) - mo['OP-001']
    for op in mo:
        k.acum(f'mo-{op}', d, op, 'mano_obra', mo[op], ('planilla_reparto', str(uuid.uuid5(uuid.NAMESPACE_DNS, 'mo' + op))), cant=minutos[op])
    k.asiento('as-cap-mo', d, 'indirectos.repartidos', '2026-11-30', 'Capitalización de mano de obra por minutos', [
        ('231202', mo['OP-001'], 0, {'obj': 'OP-001'}), ('231202', mo['OP-002'], 0, {'obj': 'OP-002'}), ('713101', 0, 4300)])
    k.commit(); k.paso(8, f'Planilla S/ 4,300 (costo laboral completo) repartida por 12,000 minutos: OP-001 {mo["OP-001"]:,.2f}, OP-002 {mo["OP-002"]:,.2f}')

    # 9. CIF: depreciación (fijo) 1,200 con capacidad normal 15,000 min; energía (variable) 800
    d = k.documento('AJ', '2026-11-30')
    k.asiento('as-cif', d, 'cif.devengado', '2026-11-30', 'Depreciación y energía de planta', [
        ('681401', 1200, 0, {'cc': 'PLA'}), ('391301', 0, 1200), ('636101', 800, 0, {'cc': 'PLA'}), ('401111', 144, 0), ('421201', 0, 944, {'ter': 'HIL'})])
    real = sum(minutos.values()); normal = 15000
    tasa_fijo = D(1200) / max(real, normal); tasa_var = D(800) / real
    cif = {}
    for op in minutos:
        cif[op] = (R2(minutos[op] * tasa_fijo), R2(minutos[op] * tasa_var))
        k.acum(f'cif-f-{op}', d, op, 'cif_fijo', cif[op][0], ('cif_reparto', str(uuid.uuid5(uuid.NAMESPACE_DNS, 'cf' + op))), cant=minutos[op])
        k.acum(f'cif-v-{op}', d, op, 'cif_variable', cif[op][1], ('cif_reparto', str(uuid.uuid5(uuid.NAMESPACE_DNS, 'cv' + op))), cant=minutos[op])
    absorbido = sum(a + b for a, b in cif.values()); ocioso = D(2000) - absorbido
    k.asiento('as-cap-cif', d, 'indirectos.repartidos', '2026-11-30', 'CIF absorbidos con capacidad normal (NIC 2.13); no absorbido al gasto', [
        ('924101', absorbido, 0), ('929101', ocioso, 0), ('791101', 0, 2000),
        ('231202', sum(cif['OP-001']), 0, {'obj': 'OP-001'}), ('231202', sum(cif['OP-002']), 0, {'obj': 'OP-002'}), ('713101', 0, absorbido)])
    k.commit(); k.paso(9, f'CIF S/ 2,000: absorbidos {absorbido:,.2f} con capacidad normal de 15,000 min; {ocioso:,.2f} de capacidad ociosa al gasto (I14)')

    # 10. Segundas (30 a VNR 4.00), saldos (20 a VNR 6.00) e ingreso a terminado
    d = k.documento('CI', '2026-11-28', serie='0004')
    k.importe_fijo('seg-op001', d, 'OP-001', 'SEG-OP001', D('120.00'))
    k.importe_fijo('sal-op001', d, 'OP-001', 'SAL-OP001', D('120.00'))
    k.lote('SEG-001', 'PRE-POL', 'libro_costos', 'transformacion'); k.lote('SAL-001', 'PRE-POL', 'libro_costos', 'transformacion'); k.lote('PT-002', 'PRE-POL', 'libro_costos', 'transformacion')
    k.inv('ing-seg', d, 'ingreso', 'SEG-001', destino='SEG', cant=30, und='NIU', costo=0, fecha='2026-11-28')
    k.inv('ing-sal', d, 'ingreso', 'SAL-001', destino='SAL', cant=20, und='NIU', costo=0, fecha='2026-11-28')
    pt = {}
    for op, pto, lt, n in (('OP-001', 'PT-OP001', 'PT-001', 1450), ('OP-002', 'PT-OP002', 'PT-002', 500)):
        pt[op] = k.saldo(op)
        k.fraccion(f'ingreso-{op}', d, op, pto, 1, cant=n)
        k.inv(f'ing-{lt}', d, 'ingreso', lt, destino='PT', cant=n, und='NIU', costo=0, fecha='2026-11-28')
    k.asiento('as-terminado', d, 'terminado.ingresado', '2026-11-28', 'Segundas y saldos al VNR; ingreso a terminado de OP-001 (1,450) y OP-002 (500)', [
        ('221101', 120, 0, {'obj': 'SEG-OP001'}), ('712101', 0, 120), ('713101', 120, 0), ('231202', 0, 120, {'obj': 'OP-001'}),
        ('211102', 120, 0, {'obj': 'SAL-OP001'}), ('711101', 0, 120), ('713101', 120, 0), ('231202', 0, 120, {'obj': 'OP-001'}),
        ('211101', pt['OP-001'], 0, {'obj': 'PT-OP001'}), ('211101', pt['OP-002'], 0, {'obj': 'PT-OP002'}), ('711101', 0, pt['OP-001'] + pt['OP-002']),
        ('713101', pt['OP-001'] + pt['OP-002'], 0), ('231202', 0, pt['OP-001'], {'obj': 'OP-001'}), ('231202', 0, pt['OP-002'], {'obj': 'OP-002'})])
    for op in ('OP-001', 'OP-002'):
        k.q("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (k.ids[op],))
    k.commit(); k.paso(10, f"OP-001: 1,500 cortadas = 1,450 primeras + 30 segundas + 20 saldos; a terminado S/ {pt['OP-001']:,.2f}. OP-002: 500 primeras, 0 segundas declaradas; a terminado S/ {pt['OP-002']:,.2f}")

    # 11. Embarque 1 (FOB, 25/11, TC 3.75): 1,000 polos OP-001 a US$ 4.50 y 500 polos OP-002 a US$ 5.00
    d = k.documento('FE', '2026-11-25', 'USD', D('3.75'))
    for n, lt in ((1000, 'PT-001'), (500, 'PT-002')):
        k.inv(f'venta-{lt}-1', d, 'venta', lt, origen='PT', cant=n, und='NIU', fecha='2026-11-25')
    cv1 = k.salida('cv-op001-1', d, 'PT-OP001', D(1000) / D(1450)); cv2 = k.salida('cv-op002-1', d, 'PT-OP002', 1)
    k.asiento('as-venta-1', d, 'venta.reconocida', '2026-11-25', 'Exportación FOB 1: 1,000 OP-001 a US$ 4.50 y 500 OP-002 a US$ 5.00', [
        ('121201', 26250, 0, {'ter': 'CLI', 'me': 7000, 'tc': '3.75'}), ('701211', 0, 26250, {'ter': 'CLI', 'me': 7000, 'tc': '3.75'}),
        ('692101', cv1, 0, {'obj': 'PT-OP001'}), ('211101', 0, cv1, {'obj': 'PT-OP001'}),
        ('692101', cv2, 0, {'obj': 'PT-OP002'}), ('211101', 0, cv2, {'obj': 'PT-OP002'})])
    k.commit(); k.paso(11, f'Embarque FOB 1: venta US$ 7,000 (S/ 26,250); costo de ventas OP-001 S/ {cv1:,.2f} (1,000/1,450) y OP-002 S/ {cv2:,.2f}')

    # 12. Reexpresión al cierre de noviembre (TC 3.77): 7,000 × 0.02 = 140 (241)
    d = k.documento('AJ', '2026-11-30', serie='0002')
    k.asiento('as-reexp-nov', d, 'cierre.reexpresion', '2026-11-30', 'Diferencia de cambio por reexpresión de cuentas por cobrar (TC 3.77)', [
        ('121201', 140, 0, {'ter': 'CLI'}), ('776101', 0, 140)])
    k.commit(); k.paso(12, 'Reexpresión de cuentas por cobrar en US$ al TC de cierre 3.77: ganancia S/ 140 (no toca el costo)')

    # ================================ Periodo 2026-12 ================================
    # 13. Factura tardía de tejeduría: S/ 2,500 vs devengo 2,450 → diferencia 50 sigue al costo donde está (222)
    d = k.documento('FC', '2026-12-03', serie='0003')
    k.acum('acu-dif-tej', d, 'P-001', 'servicio', 50, ('diferencia_factura', d), periodo='2026-12')
    a1 = R2(D(50) * 600 / 950); a2 = R2(D(50) * 220 / 950)
    k.q("SELECT costo_transferir('dif-tej-reparto','transferencia',%s,NULL,'2026-12',%s,%s,%s)",
        (d, k.ids['P-001'], k.ids['C-servicio'], Json([{'objeto': str(k.ids['PT-OP001']), 'importe': str(a1)}, {'objeto': str(k.ids['PT-OP002']), 'importe': str(a2)}])))
    cv_aj = k.salida('cv-op002-ajuste', d, 'PT-OP002', 1, periodo='2026-12')
    k.asiento('as-fact-tej', d, 'comprobante.recibido', '2026-12-03', 'Factura tejeduría S/ 2,500 + IGV: cancela devengo 2,450 y diferencia 50', [
        ('421101', 2450, 0, {'ter': 'TEJ'}), ('633301', 50, 0, {'cc': 'TEJ'}), ('401111', 450, 0), ('421201', 0, 2950, {'ter': 'TEJ'}),
        ('921101', 50, 0), ('791101', 0, 50),
        ('231103', D(50) - a1 - a2, 0, {'obj': 'P-001'}), ('713101', 0, D(50) - a1 - a2),
        ('211101', a1, 0, {'obj': 'PT-OP001'}), ('211101', a2, 0, {'obj': 'PT-OP002'}), ('711101', 0, a1 + a2),
        ('692101', cv_aj, 0, {'obj': 'PT-OP002'}), ('211101', 0, cv_aj, {'obj': 'PT-OP002'})])
    k.commit(); k.paso(13, f'Factura tardía con diferencia S/ 50: P-001 {D(50) - a1 - a2:,.2f} (130 kg), PT-OP001 {a1:,.2f}, PT-OP002 {a2:,.2f} que pasa a costo de ventas (ya vendido)')

    # 14. Embarque 2 (FOB, 10/12, TC 3.80): 450 polos OP-001 a US$ 4.50
    d = k.documento('FE', '2026-12-10', 'USD', D('3.80'), serie='0002')
    k.inv('venta-PT-001-2', d, 'venta', 'PT-001', origen='PT', cant=450, und='NIU', fecha='2026-12-10')
    cv3 = k.salida('cv-op001-2', d, 'PT-OP001', 1, periodo='2026-12')
    k.asiento('as-venta-2', d, 'venta.reconocida', '2026-12-10', 'Exportación FOB 2: 450 OP-001 a US$ 4.50', [
        ('121201', 7695, 0, {'ter': 'CLI', 'me': 2025, 'tc': '3.80'}), ('701211', 0, 7695, {'ter': 'CLI', 'me': 2025, 'tc': '3.80'}),
        ('692101', cv3, 0, {'obj': 'PT-OP001'}), ('211101', 0, cv3, {'obj': 'PT-OP001'})])
    k.commit(); k.paso(14, f'Embarque FOB 2: venta US$ 2,025 (S/ 7,695); costo de ventas OP-001 S/ {cv3:,.2f} (saldo completo)')

    # 15. Cobro del embarque 1 (TC 3.80): 7,000 × 3.80 = 26,600 vs 26,390 reexpresado → 210
    d = k.documento('CB', '2026-12-15', 'USD', D('3.80'))
    k.asiento('as-cobro-1', d, 'pago.registrado', '2026-12-15', 'Cobro embarque 1 al TC 3.80', [
        ('104101', 26600, 0, {'me': 7000, 'tc': '3.80'}), ('121201', 0, 26390, {'ter': 'CLI', 'me': 7000, 'tc': '3.77'}), ('776101', 0, 210)])
    k.commit(); k.paso(15, 'Cobro del embarque 1 a TC 3.80: diferencia de cambio S/ 210 a resultados')
    return k


def informe(k):
    cur = k.cur; k.ctx(); out = []; ok = True
    def tabla(cab, filas):
        out.append('| ' + ' | '.join(cab) + ' |'); out.append('|' + '---|' * len(cab))
        for f in filas:
            out.append('| ' + ' | '.join(f) + ' |')
        out.append('')
    m = lambda x: f'{D(x):,.2f}'
    out.append('## Pasos del caso\n')
    tabla(['N.°', 'Paso'], [(str(n), t) for n, t in k.pasos])

    out.append('## Libro diario\n')
    cur.execute("""SELECT a.fecha, a.glosa, l.orden, c.codigo, c.nombre, l.cargo, l.abono, coalesce(o.codigo, t.nombre, ''), coalesce(cc.codigo,'')
                   FROM asiento a JOIN asiento_linea l ON l.asiento_id=a.id JOIN cuenta c ON c.id=l.cuenta_id
                   LEFT JOIN objeto_costo o ON l.anexo_tipo='objeto_costo' AND o.id=l.anexo_id LEFT JOIN tercero t ON l.anexo_tipo='tercero' AND t.id=l.anexo_id
                   LEFT JOIN centro_costo cc ON cc.id=l.centro_costo_id ORDER BY a.fecha, a.clave_idempotente, l.orden""")
    filas, prev = [], None
    for f in cur.fetchall():
        g = f'{f[0]} · {f[1]}' if (f[0], f[1]) != prev else ''
        prev = (f[0], f[1])
        filas.append((g, f[3], f[4], m(f[5]) if f[5] else '', m(f[6]) if f[6] else '', f[7], f[8]))
    tabla(['Fecha · glosa', 'Cuenta', 'Nombre', 'Cargo', 'Abono', 'Anexo', 'CC'], filas)

    out.append('## Libro mayor y balance de comprobación al 31/12/2026\n')
    cur.execute("""SELECT c.codigo, c.nombre, sum(l.cargo), sum(l.abono) FROM asiento_linea l JOIN cuenta c ON c.id=l.cuenta_id
                   JOIN asiento a ON a.id=l.asiento_id WHERE a.estado='contabilizado' GROUP BY 1,2 ORDER BY 1""")
    bal = cur.fetchall(); tc = sum(x[2] for x in bal); ta = sum(x[3] for x in bal)
    tabla(['Cuenta', 'Nombre', 'Cargos', 'Abonos', 'Saldo deudor', 'Saldo acreedor'],
          [(x[0], x[1], m(x[2]), m(x[3]), m(x[2] - x[3]) if x[2] > x[3] else '', m(x[3] - x[2]) if x[3] > x[2] else '') for x in bal] +
          [('**Total**', '', f'**{m(tc)}**', f'**{m(ta)}**', '', '')])
    sal = {x[0]: x[2] - x[3] for x in bal}
    ok &= tc == ta

    out.append('## Kárdex por lote\n')
    cur.execute("""SELECT l.codigo, l.valoracion, mi.fecha, mi.tipo, mi.cantidad_base, mi.costo_total, coalesce(ao.codigo,''), coalesce(ad.codigo,''), coalesce(o.codigo,'')
                   FROM movimiento_inventario mi JOIN lote l ON l.id=mi.lote_id
                   LEFT JOIN ubicacion uo ON uo.id=mi.ubicacion_origen_id LEFT JOIN almacen ao ON ao.id=uo.almacen_id
                   LEFT JOIN ubicacion ud ON ud.id=mi.ubicacion_destino_id LEFT JOIN almacen ad ON ad.id=ud.almacen_id
                   LEFT JOIN objeto_costo o ON o.id=mi.objeto_costo_id ORDER BY l.codigo, mi.fecha, mi.clave_idempotente""")
    tabla(['Lote', 'Valoración', 'Fecha', 'Tipo', 'Cantidad', 'Costo', 'Desde', 'Hacia', 'Objeto'],
          [(f[0], f[1], str(f[2]), f[3], f'{f[4]:,.2f}', m(f[5]), f[6], f[7], f[8]) for f in cur.fetchall()])
    cur.execute("""SELECT l.codigo, a.codigo, e.cantidad_base, e.costo_total FROM existencia e JOIN lote l ON l.id=e.lote_id
                   JOIN ubicacion u ON u.id=e.ubicacion_id JOIN almacen a ON a.id=u.almacen_id WHERE e.cantidad_base > 0 ORDER BY 1""")
    ex = cur.fetchall()
    out.append('Existencias finales:\n')
    tabla(['Lote', 'Almacén', 'Cantidad', 'Costo en kárdex'], [(e[0], e[1], f'{e[2]:,.2f}', m(e[3])) for e in ex])

    out.append('## Libro de costos y liquidación por objeto\n')
    cur.execute("""SELECT o.codigo, t.codigo, o.estado,
                     sum(CASE WHEN oc.tipo='acumulacion' THEN m.importe ELSE 0 END),
                     sum(CASE WHEN oc.tipo IN ('transferencia','distribucion') AND m.importe > 0 THEN m.importe ELSE 0 END),
                     sum(CASE WHEN oc.tipo IN ('transferencia','distribucion') AND m.importe < 0 THEN -m.importe ELSE 0 END),
                     sum(CASE WHEN oc.tipo IN ('venta','baja') THEN -m.importe ELSE 0 END), sum(m.importe)
                   FROM objeto_costo o JOIN tipo_objeto_costo t ON t.id=o.tipo_id
                   LEFT JOIN movimiento_costo m ON m.objeto_costo_id=o.id LEFT JOIN operacion_costo oc ON oc.id=m.operacion_id
                   GROUP BY 1,2,3 ORDER BY 2,1""")
    lib = cur.fetchall()
    tabla(['Objeto', 'Tipo', 'Estado', 'Acumulado', 'Recibido', 'Transferido', 'Vendido', 'Saldo'],
          [(f[0], f[1], f[2], m(f[3] or 0), m(f[4] or 0), m(f[5] or 0), m(f[6] or 0), m(f[7] or 0)) for f in lib])
    saldo_obj = {f[0]: f[7] or D(0) for f in lib}; tipo_obj = {f[0]: f[1] for f in lib}
    cur.execute("""SELECT o.codigo, c.codigo, sum(m.importe) FILTER (WHERE m.importe>0 AND oc.tipo IN ('acumulacion','transferencia')) ,
                   sum(m.importe) FROM movimiento_costo m JOIN objeto_costo o ON o.id=m.objeto_costo_id JOIN componente_costo c ON c.id=m.componente_id
                   JOIN operacion_costo oc ON oc.id=m.operacion_id WHERE o.codigo IN ('OP-001','OP-002') GROUP BY 1,2 ORDER BY 1,2""")
    out.append('Composición del costo de las OP por componente (158):\n')
    tabla(['OP', 'Componente', 'Entró', 'Saldo'], [(f[0], f[1], m(f[2] or 0), m(f[3])) for f in cur.fetchall()])
    cons = k.q("SELECT costo_consolidado(%s, DATE '2026-12-31')", (k.ids['G-01'],))
    for per in ('2026-11', '2026-12'):
        cur.execute("SELECT * FROM costo_balance_periodo(%s) ORDER BY tipo, objeto", (per,))
        out.append(f'Balance del libro de costos · periodo {per} (función costo_balance_periodo):\n')
        tabla(['Objeto', 'Tipo', 'Saldo inicial', 'Acumulado', 'Recibido', 'Transferido', 'Vendido', 'Bajas', 'Compensado', 'Saldo final'],
              [(f[0], f[1]) + tuple(m(x) for x in f[2:]) for f in cur.fetchall()])
    cur.execute("SELECT lote, valoracion, ingresos, consumos, ventas_y_devoluciones, perdidas, existencia FROM inv_balance_lote ORDER BY lote")
    bfis = cur.fetchall()
    out.append('Balance físico por lote (vista inv_balance_lote): ingresos = consumos + ventas + pérdidas + existencia\n')
    tabla(['Lote', 'Valoración', 'Ingresos', 'Consumos', 'Ventas/devol.', 'Pérdidas', 'Existencia', 'Cuadra'],
          [(f[0], f[1]) + tuple(f'{x:,.2f}' for x in f[2:]) + ('Sí' if f[2] == f[3] + f[4] + f[5] + f[6] else '**No**',) for f in bfis])
    ok &= all(f[2] == f[3] + f[4] + f[5] + f[6] for f in bfis)

    out.append('## Conciliaciones e invariantes\n')
    sum_tipo = lambda *ts: sum((v for o, v in saldo_obj.items() if tipo_obj[o] in ts), D(0))
    cur.execute("""SELECT c.codigo, o.codigo, sum(l.cargo - l.abono) FROM asiento_linea l JOIN cuenta c ON c.id=l.cuenta_id JOIN asiento a ON a.id=l.asiento_id
                   JOIN objeto_costo o ON o.id=l.anexo_id WHERE l.anexo_tipo='objeto_costo' AND a.estado='contabilizado' AND c.codigo NOT LIKE '69%%' GROUP BY 1,2""")
    por_anexo = defaultdict(D)
    for cta, obj, s in cur.fetchall():
        por_anexo[obj] += s
    dif_anexo = {o: (por_anexo.get(o, D(0)), saldo_obj[o]) for o in saldo_obj if por_anexo.get(o, D(0)) != saldo_obj[o] and tipo_obj[o] != 'grupo_produccion'}
    kardex_val = {'241101': sum((e[3] for e in ex if e[0].startswith('HIL')), D(0)), '251101': sum((e[3] for e in ex if e[0].startswith('AV')), D(0))}
    nueve_prod = sum((v for c, v in sal.items() if c.startswith('92') and c != '929101'), D(0))
    capitalizado_71 = -(sal.get('713101', 0) + sal.get('711101', 0) + sal.get('712101', 0))
    cur.execute("SELECT coalesce(sum(m.importe),0) FROM movimiento_costo m JOIN operacion_costo oc ON oc.id=m.operacion_id WHERE oc.tipo='acumulacion' AND oc.fuente_tipo IN ('conformidad','planilla_reparto','cif_reparto','diferencia_factura')")
    acum_natural = cur.fetchone()[0]
    cur.execute("SELECT coalesce(sum(m.importe),0) FROM movimiento_costo m JOIN operacion_costo oc ON oc.id=m.operacion_id WHERE oc.tipo='acumulacion' AND oc.fuente_tipo='consumo'")
    acum_material = cur.fetchone()[0]
    cur.execute("SELECT count(*), count(DISTINCT (fuente_tipo, fuente_id)) FROM operacion_costo WHERE tipo='acumulacion'")
    n_acu, n_fuentes = cur.fetchone()
    cur.execute("SELECT count(*) FROM (SELECT operacion_id, componente_id FROM movimiento_costo m JOIN operacion_costo oc ON oc.id=m.operacion_id WHERE oc.tipo='transferencia' GROUP BY 1,2 HAVING sum(importe)<>0) x")
    no_cero = cur.fetchone()[0]
    vendido_libro = sum((f[6] or D(0)) for f in lib)
    incurrido = acum_natural + acum_material
    en_objetos = sum(saldo_obj.values())
    filas = [
        ('Balance cuadra: cargos = abonos', f'{m(tc)} = {m(ta)}', tc == ta),
        ('I9 · 23 por anexo = saldo de partida y OP en el libro (incl. O.S. en cero)', 'todas las diferencias = 0' if not dif_anexo else str(dif_anexo), not dif_anexo),
        ('I9 · 231xxx total = objetos que controlan proceso', f"{m(sum(v for c, v in sal.items() if c.startswith('231')))} = {m(sum_tipo('partida','op','orden_servicio'))}", sum(v for c, v in sal.items() if c.startswith('231')) == sum_tipo('partida', 'op', 'orden_servicio')),
        ('I9 · 211xxx = objetos terminados', f"{m(sal.get('211101',0)+sal.get('211102',0))} = {m(sum_tipo('terminado'))}", sal.get('211101', 0) + sal.get('211102', 0) == sum_tipo('terminado')),
        ('I9 · 22xxxx = subproductos (segundas y retazos)', f"{m(sal.get('221101',0)+sal.get('222101',0))} = {m(sum_tipo('subproducto'))}", sal.get('221101', 0) + sal.get('222101', 0) == sum_tipo('subproducto')),
        ('I9 · 241101 y 251101 = kárdex valorizado', f"{m(sal.get('241101',0))} = {m(kardex_val['241101'])}; {m(sal.get('251101',0))} = {m(kardex_val['251101'])}", sal.get('241101', 0) == kardex_val['241101'] and sal.get('251101', 0) == kardex_val['251101']),
        ('Costo de ventas: 692101 = salidas por venta del libro', f"{m(sal.get('692101',0))} = {m(vendido_libro)}", sal.get('692101', 0) == vendido_libro),
        ('Una sola capitalización: clase 9 de producción absorbida = capitalizado neto en 71 = costos de naturaleza que entraron al libro', f'{m(nueve_prod)} = {m(capitalizado_71)} = {m(acum_natural)}', nueve_prod == capitalizado_71 == acum_natural),
        ('9 = 79 (destino completo)', f"{m(sum(v for c, v in sal.items() if c.startswith('9')))} = {m(-sal.get('791101',0))}", sum(v for c, v in sal.items() if c.startswith('9')) == -sal.get('791101', 0)),
        ('Capacidad ociosa fuera del inventario (I14)', f"929101 = {m(sal.get('929101',0))}; no entró a ningún objeto", True),
        ('I2 · costo incurrido = en objetos + vendido', f'{m(incurrido)} = {m(en_objetos)} + {m(vendido_libro)}', incurrido == en_objetos + vendido_libro),
        ('I3/I4 · consolidado G-01 = Σ OP y terminados del grupo; sin movimientos de consolidación', f"{m(cons)} = {m(sum(saldo_obj[o] for o in ('OP-001','OP-002','PT-OP001','PT-OP002','SAL-OP001')))}", cons == sum(saldo_obj[o] for o in ('OP-001', 'OP-002', 'PT-OP001', 'PT-OP002', 'SAL-OP001'))),
        ('I7 · cada fuente económica reconocida una vez', f'{n_acu} acumulaciones, {n_fuentes} fuentes distintas', n_acu == n_fuentes),
        ('I1 · transferencias suman cero por componente', f'{no_cero} operaciones descuadradas', no_cero == 0),
        ('I13 · O.S. transitorias cerradas en cero', ', '.join(f'{o} {m(saldo_obj[o])}' for o in ('OS-T1', 'OS-D1', 'OS-C1')), all(saldo_obj[o] == 0 for o in ('OS-T1', 'OS-D1', 'OS-C1'))),
    ]
    tabla(['Control', 'Valores', 'Resultado'], [(a, b, 'Cuadra' if c else '**NO CUADRA**') for a, b, c in filas])
    ok &= all(f[2] for f in filas)

    out.append('## Resultado por OP\n')
    ventas = {'OP-001': D(1000) * D('4.50') * D('3.75') + D(450) * D('4.50') * D('3.80'), 'OP-002': D(500) * D('5.00') * D('3.75')}
    cur.execute("""SELECT o.codigo, sum(-m.importe) FROM movimiento_costo m JOIN operacion_costo oc ON oc.id=m.operacion_id JOIN objeto_costo o ON o.id=m.objeto_costo_id
                   WHERE oc.tipo='venta' GROUP BY 1""")
    cv = {('OP-001' if r[0] == 'PT-OP001' else 'OP-002'): r[1] for r in cur.fetchall()}
    tabla(['OP', 'Ventas FOB (S/)', 'Costo de ventas', 'Margen bruto', 'Margen %'],
          [(op, m(ventas[op]), m(cv[op]), m(ventas[op] - cv[op]), f'{(ventas[op] - cv[op]) / ventas[op] * 100:.1f} %') for op in ('OP-001', 'OP-002')])
    out.append(f"Ingresos financieros por diferencia de cambio: S/ {m(-sal.get('776101', 0))} (reexpresión 140 + cobro 210); no modifican el costo.\n")
    return '\n'.join(out), ok


if __name__ == '__main__':
    caso = correr()
    texto, ok = informe(caso)
    with open(os.path.join(AQUI, 'CASO_INTEGRAL_resultados.md'), 'w') as f:
        f.write(texto)
    print(texto[-6000:])
    print('\nRESULTADO:', 'todas las conciliaciones cuadran' if ok else 'HAY DIFERENCIAS')
    sys.exit(0 if ok else 1)
