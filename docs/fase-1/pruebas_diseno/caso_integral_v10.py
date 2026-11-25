"""v0.10 (observación 382): copia de caso_integral_v09.py. Ningún asiento se escribe a mano: al cerrar cada paso,
asiento_proyectar genera el asiento de cada evento con la plantilla vigente de su tipo, a partir de los hechos que dejó
el evento (datos publicados por el módulo, kárdex valorizado, libro de costos, reclasificaciones de cuenta del objeto y
saldos en moneda extranjera). Las líneas que antes se registraban quedan como oráculo contable del paso: el caso
compara automáticamente, paso por paso, cuenta, lado, importe, anexo, centro de costo, moneda e importe ME, y se
detiene ante la primera diferencia. Las demás comprobaciones (conciliación, oráculo de cifras, balance) no cambian.

v0.9: copia de caso_integral_v08.py; cada línea nace de una operación fuente registrada por el módulo dueño con su
rol (385, andamiaje de fuentes_v09.py) y cada acumulación usa la fuente de su línea en tipo e identificador (386).

v0.8: copia de caso_integral_v07.py; las líneas se declaran por documento_linea_declarar con su forma de valorizar y su
operación fuente (383, 384): ingresos propios declarados, salidas y traslados al motor, lotes del libro de costos o
ajenos sin valor en kárdex, acumulaciones con la fuente de la operación de costo.

v0.7: copia de caso_integral_v06.py para el DDL v0.7. Los documentos con efectos obligatorios (OS, FE) declaran sus
líneas económicas antes de cada efecto (370, 374); el resto del caso no cambia.

Caso integral valorizado hilo → FOB sobre el DDL v0.5 (observaciones 320–356 de R3). No es código de producto.

Corrige el caso v0.4: cronología (terminado el 30/11, después de mano de obra y CIF; embarques en diciembre y enero),
recepción de compra separada de la factura, cuentas PCGE 2019 a 6 dígitos, D-049 reformulada (segundas y saldos a
costo unitario y luego al VNR con 695/292), pérdida anormal a 6925, CIF no absorbido a 6924, factura tardía repartida
entre existencias y costo de ventas con referencia a la venta, reapertura de las OP con aprobación de otro usuario.

Cada paso publica su evento; kárdex, libro de costos y asientos llevan ese evento. Al terminar cada paso corre
conciliacion() del periodo (por objeto, por fuente y por cuenta de material) y se detiene si algo no cuadra. Al final
compara las cifras con oraculo_caso_v05.py (cálculo independiente) y escribe CASO_INTEGRAL_resultados_v05.md.
"""
import os
import subprocess
import sys
import uuid

import fuentes_v09
from collections import defaultdict
from decimal import Decimal as D

import psycopg2
from psycopg2.extras import Json

from oraculo_caso_v05 import R2, calcular

AQUI = os.path.dirname(os.path.abspath(__file__))
DDL = os.path.join(AQUI, '..', 'DDL_FASE2_v0.10.sql')
BD = 'nx10_caso'
E = uuid.UUID(int=0xCA5E)
U, UA = uuid.UUID(int=0xC1), uuid.UUID(int=0xC2)
CLAVE = 'clave-caso-{}'

# Plan de referencia PCGE 2019 a 6 dígitos (P-23: lo aprueba Pablo). (código, nombre, naturaleza, anexo, centro de costo)
CUENTAS = [
    ('104101', 'Cuentas corrientes operativas', 'deudora', None, False),
    ('121201', 'Facturas por cobrar emitidas en cartera', 'deudora', 'tercero', False),
    ('211101', 'Productos terminados - primeras', 'deudora', 'objeto_costo', False),
    ('211102', 'Productos terminados - saldos de producción', 'deudora', 'objeto_costo', False),
    ('211103', 'Productos terminados - segundas', 'deudora', 'objeto_costo', False),
    ('222101', 'Desechos y desperdicios - retazos', 'deudora', 'objeto_costo', False),
    ('231101', 'Productos en proceso - partida en tejido', 'deudora', 'objeto_costo', False),
    ('231102', 'Productos en proceso - partida en teñido', 'deudora', 'objeto_costo', False),
    ('231103', 'Productos en proceso - tela acabada', 'deudora', 'objeto_costo', False),
    ('231201', 'Productos en proceso - OP en corte', 'deudora', 'objeto_costo', False),
    ('231202', 'Productos en proceso - OP en costura', 'deudora', 'objeto_costo', False),
    ('241101', 'Materias primas para productos manufacturados - hilo', 'deudora', None, False),
    ('251101', 'Materiales auxiliares - avíos', 'deudora', None, False),
    ('292101', 'Desvalorización de productos terminados - costo', 'acreedora', None, False),
    ('395201', 'Depreciación acumulada - maquinaria y equipo (costo)', 'acreedora', None, False),
    ('401111', 'IGV - cuenta propia', 'deudora', None, False),
    ('403101', 'Instituciones públicas - EsSalud', 'acreedora', None, False),
    ('403201', 'Instituciones públicas - ONP', 'acreedora', None, False),
    ('411101', 'Sueldos y salarios por pagar', 'acreedora', None, False),
    ('411401', 'Gratificaciones por pagar', 'acreedora', None, False),
    ('411501', 'Vacaciones por pagar', 'acreedora', None, False),
    ('415101', 'Compensación por tiempo de servicios', 'acreedora', None, False),
    ('421101', 'Facturas no emitidas (recepción sin comprobante)', 'acreedora', 'tercero', False),
    ('421201', 'Facturas emitidas por pagar', 'acreedora', 'tercero', False),
    ('602101', 'Compras de materias primas - productos manufacturados', 'deudora', None, False),
    ('603101', 'Compras de materiales auxiliares', 'deudora', None, False),
    ('612101', 'Variación de materias primas', 'acreedora', None, False),
    ('613101', 'Variación de materiales auxiliares', 'acreedora', None, False),
    ('621101', 'Sueldos y salarios', 'deudora', None, True),
    ('621401', 'Gratificaciones', 'deudora', None, True),
    ('621501', 'Vacaciones', 'deudora', None, True),
    ('627101', 'Régimen de prestaciones de salud', 'deudora', None, True),
    ('629101', 'Compensación por tiempo de servicios', 'deudora', None, True),
    ('633101', 'Producción encargada a terceros', 'deudora', None, True),
    ('636101', 'Energía eléctrica', 'deudora', None, True),
    ('684121', 'Depreciación de IME - maquinarias y equipos (costo)', 'deudora', None, True),
    ('692111', 'Costo de ventas - productos terminados - terceros', 'deudora', 'objeto_costo', False),
    ('692401', 'Costo de producción no absorbido - productos terminados', 'deudora', None, False),
    ('692501', 'Costo de ineficiencia - pérdida anormal', 'deudora', 'objeto_costo', False),
    ('695201', 'Gastos por desvalorización - productos terminados', 'deudora', None, False),
    ('702111', 'Productos terminados - venta local/exterior - terceros', 'acreedora', 'tercero', False),
    ('711101', 'Variación de productos terminados', 'acreedora', None, False),
    ('712101', 'Variación de subproductos, desechos y desperdicios', 'acreedora', None, False),
    ('713101', 'Variación de productos en proceso', 'acreedora', None, False),
    ('676101', 'Diferencia en cambio - pérdida', 'deudora', None, False),
    ('776101', 'Diferencia en cambio - ganancia', 'acreedora', None, False),
    ('791101', 'Cargas imputables a cuenta de costos y gastos', 'acreedora', None, False),
    ('921101', 'Costo de producción - tejido', 'deudora', None, False),
    ('922101', 'Costo de producción - teñido', 'deudora', None, False),
    ('923101', 'Costo de producción - costura', 'deudora', None, False),
    ('924101', 'Costo de producción - CIF absorbidos', 'deudora', None, False),
]


def psql(*a):
    return subprocess.run(['sudo', '-u', 'postgres', 'psql', '-q', '-v', 'ON_ERROR_STOP=1', *a], capture_output=True, text=True)


class Caso:
    def __init__(self):
        psql('-c', f'DROP DATABASE IF EXISTS {BD}'); psql('-c', f'CREATE DATABASE {BD}')
        r = psql('-d', BD, '-f', DDL)
        if r.returncode:
            sys.exit(r.stderr)
        psql('-d', BD, '-c', "ALTER ROLE nexia_app LOGIN PASSWORD 'solo_pruebas'")
        self.adm = psycopg2.connect(dbname=BD, user='postgres', password='pg_pruebas', host='127.0.0.1')
        fuentes_v09.instalar(self.adm)   # v0.9 (385): módulo de prueba que registra operaciones fuente
        self.c = psycopg2.connect(dbname=BD, user='nexia_app', password='solo_pruebas', host='127.0.0.1')
        self.cur = self.c.cursor()
        self.ids, self.pasos, self.plantillas, self.conc, self.ops = {}, [], {}, [], {}
        self.asientos_doc = {}
        self.ev = None; self.doc = None; self.periodo = '2026-11'
        self.eventos_paso, self.esperado, self.glosas, self.comparacion = [], [], {}, []

    # ---------------------------------------------------------------- utilidades
    def q(self, sql, args=()):
        self.cur.execute(sql, args)
        return self.cur.fetchone()[0] if self.cur.description else None

    def ctx(self):
        self.cur.execute("SELECT set_contexto(%s)", (self.token,))

    def commit(self):
        self.c.commit(); self.ctx()

    def sembrar(self):
        k = self.adm.cursor(); e = str(E)
        k.execute("INSERT INTO empresa (id, ruc, razon_social) VALUES (%s,'20555555551','Exportadora Textil Demo S.A.C.')", (e,))
        for us, co in ((U, 'contador@demo.pe'), (UA, 'gerente@demo.pe')):
            k.execute("INSERT INTO usuario (id, correo, nombre, clave_hash) VALUES (%s,%s,%s,crypt(%s, gen_salt('bf',4)))", (str(us), co, co, CLAVE.format(co)))
        k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,'operador'),(%s,'gerente')", (e, e))
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, p FROM rol, unnest(ARRAY['documentos.documento.confirmar','contabilidad.periodo.cerrar','costos.periodo.cerrar','contabilidad.plantilla.administrar','contabilidad.asiento.registrar']) p WHERE codigo='operador'")
        k.execute("INSERT INTO rol_permiso SELECT empresa_id, id, p FROM rol, unnest(ARRAY['costos.operacion.compensar','costos.objeto.reabrir']) p WHERE codigo='gerente'")
        k.execute("INSERT INTO usuario_empresa_rol SELECT %s, %s, id FROM rol WHERE codigo='operador'", (e, str(U)))
        k.execute("INSERT INTO usuario_empresa_rol SELECT %s, %s, id FROM rol WHERE codigo='gerente'", (e, str(UA)))
        for m in ('contabilidad', 'compras', 'textil', 'manufactura', 'ventas', 'exportacion', 'planillas', 'tesoreria'):
            k.execute("INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia) VALUES (%s,%s,'enterprise','activo',%s,'[2026-01-01,)')",
                      (e, m, '2026-01-01' if m == 'contabilidad' else None))
        for c, n in (('material', 'material'), ('servicio', 'servicio'), ('mano_obra', 'mano_obra'), ('cif_fijo', 'cif_fijo'), ('cif_variable', 'cif_variable')):
            k.execute("INSERT INTO componente_costo (empresa_id, codigo, naturaleza, capitalizable) VALUES (%s,%s,%s,true)", (e, c, n))
        for p in ('2026-11', '2026-12', '2027-01'):
            k.execute("INSERT INTO periodo_contable VALUES (%s,%s,'abierto')", (e, p))
            k.execute("INSERT INTO periodo_operativo VALUES (%s,'costos',%s,'abierto')", (e, p))
        padres = {}
        for cod, nom, nat, anexo, cc in CUENTAS:
            for niv in (2, 3):
                pc = cod[:niv]
                if pc not in padres:
                    k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo) VALUES (%s,%s,%s,%s,%s)",
                              (e, pc, f'Cuenta {pc}', nat, None if niv == 2 else cod[:2])); padres[pc] = 1
            k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo, pide_centro_costo) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                      (e, cod, nom, nat, cod[:3], anexo, cc))
        k.execute("INSERT INTO centro_costo (empresa_id, codigo, nombre, destino) VALUES (%s,'TEJ','Tejido','produccion'),(%s,'TIN','Teñido','produccion'),(%s,'COS','Costura','produccion'),(%s,'PLA','Planta - CIF','produccion')", (e,) * 4)
        k.execute("INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'MP','Materias primas',true,'promedio'),(%s,'AV','Avíos',true,'promedio'),(%s,'PP','Producción',true,'identificacion_especifica')", (e,) * 3)
        k.execute("INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_existencia, cuenta_compra, cuenta_variacion) SELECT %s, id, "
                  "CASE codigo WHEN 'MP' THEN '241101' ELSE '251101' END, CASE codigo WHEN 'MP' THEN '602101' ELSE '603101' END, "
                  "CASE codigo WHEN 'MP' THEN '612101' ELSE '613101' END FROM rubro WHERE codigo IN ('MP','AV')", (e,))
        # v0.10: destino 9x por centro de costo y variación de la producción por cuenta de existencias producidas
        for cc, cta in (('TEJ', '921101'), ('TIN', '922101'), ('COS', '923101'), ('PLA', '924101')):
            k.execute("UPDATE centro_costo SET cuenta_destino=%s WHERE empresa_id=%s AND codigo=%s", (cta, e, cc))
        k.execute("UPDATE cuenta SET monetaria=true WHERE empresa_id=%s AND codigo IN ('104101','121201','401111','403101','403201','411101','411401','411501','415101','421101','421201')", (e,))
        for cta, var in (('211101', '711101'), ('211102', '711101'), ('211103', '711101'), ('222101', '712101'),
                         ('231101', '713101'), ('231102', '713101'), ('231103', '713101'), ('231201', '713101'), ('231202', '713101')):
            k.execute("UPDATE cuenta SET cuenta_variacion=%s WHERE empresa_id=%s AND codigo=%s", (var, e, cta))
        for cod, desc, tipo, und, rub in (('HIL-30', 'Hilo 30/1 algodón', 'hilo', 'KGM', 'MP'), ('TEL-JER', 'Tela jersey', 'tela', 'KGM', 'PP'), ('AVI-ETQ', 'Etiqueta y botón', 'avio', 'NIU', 'AV'),
                                          ('PRE-POL', 'Polo exportación', 'prenda', 'NIU', 'PP'), ('RET', 'Retazos de tela', 'otro', 'KGM', 'PP')):
            k.execute("INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s,%s,%s,%s,%s,id FROM rubro WHERE codigo=%s", (e, cod, desc, tipo, und, rub))
        for i, (t, n) in enumerate((('6', 'Hilandería Andina S.A.'), ('6', 'Tejeduría Lima S.A.C.'), ('6', 'Tintorería Norte S.A.C.'), ('6', 'Taller Confecciones Sur E.I.R.L.'), ('0', 'Cliente EE. UU. Inc.'))):
            k.execute("INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor, es_cliente) VALUES (%s,%s,%s,%s,%s,%s)",
                      (e, t, f'2060000000{i}', n, t == '6', t == '0'))
        for a, tipo in (('MP', 'propio'), ('TEJ', 'en_tercero'), ('TIN', 'en_tercero'), ('TAL', 'en_tercero'), ('PT', 'propio'), ('SEG', 'segundas'), ('SAL', 'saldos')):
            k.execute("INSERT INTO almacen (empresa_id, codigo, tipo) VALUES (%s,%s,%s)", (e, a, tipo))
            k.execute("INSERT INTO ubicacion (empresa_id, almacen_id, codigo) SELECT %s, id, 'U' FROM almacen WHERE codigo=%s", (e, a))
        efectos = {'OS': '{evento,costo,asiento}', 'FE': '{evento,kardex,costo,asiento}'}
        eventos = {'OS': '{partida.servicio_conforme,servicio.conformidad}', 'FE': '{venta.reconocida}'}
        for td, mod in (('FC', 'compras'), ('NI', 'almacenes'), ('OS', 'compras'), ('GR', 'almacenes'), ('OP', 'manufactura'), ('PL', 'planillas'),
                        ('CI', 'manufactura'), ('FE', 'exportacion'), ('CB', 'tesoreria'), ('AJ', 'contabilidad')):
            k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos, eventos_confirmacion) VALUES (%s,%s,%s,%s,%s)", (e, td, mod, efectos.get(td, '{}'), eventos.get(td, '{}')))
        k.execute("INSERT INTO tipo_documento_transicion SELECT empresa_id, id, 1, 'borrador','confirmado','documentos.documento.confirmar', false FROM tipo_documento")
        k.execute("UPDATE tipo_documento SET maquina_publicada = 1")
        self.adm.commit()
        self.token = self.sesion('contador@demo.pe'); self.token_g = self.sesion('gerente@demo.pe')
        self.ctx()
        for cod in ('HIL-30', 'TEL-JER', 'AVI-ETQ', 'PRE-POL', 'RET'):
            self.ids[cod] = self.q("SELECT id FROM item WHERE codigo=%s", (cod,))
        for a in ('MP', 'TEJ', 'TIN', 'TAL', 'PT', 'SEG', 'SAL'):
            self.ids['U-' + a] = self.q("SELECT u.id FROM ubicacion u JOIN almacen a ON a.id=u.almacen_id WHERE a.codigo=%s", (a,))
        for n, key in (('Hilandería', 'HIL'), ('Tejeduría', 'TEJ'), ('Tintorería', 'TIN'), ('Taller', 'TAL'), ('Cliente', 'CLI')):
            self.ids['T-' + key] = self.q("SELECT id FROM tercero WHERE nombre LIKE %s", (n + '%',))
        for c in ('material', 'servicio', 'mano_obra', 'cif_fijo', 'cif_variable'):
            self.ids['C-' + c] = self.q("SELECT id FROM componente_costo WHERE codigo=%s", (c,))
        self.instalar_plantillas()

    def instalar_plantillas(self):
        """v0.10: plantillas publicadas con reglas del DSL cerrado (la configuración contable que el contador mantiene)."""
        for tipo, reglas in PLANTILLAS.items():
            p = self.q("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,%s) RETURNING id", (str(E), tipo))
            v = self.q("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia, publicada) VALUES (%s,%s,1,'[2026-01-01,)',false) RETURNING id", (str(E), p))
            for i, r in enumerate(reglas, 1):
                self.q("""INSERT INTO plantilla_linea (empresa_id, plantilla_version_id, orden, lado, regla_cuenta, cuenta_fija, regla_importe, regla_anexo,
                          regla_centro_costo, hecho, dato, filtro_tipo, filtro_naturaleza, filtro_fuente, filtro_signo, filtro_entre_clases, centro_costo_codigo)
                          VALUES (%s,%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                       (str(E), v, i, r['lado'], r['cuenta'], r.get('fija'), r['importe'], r.get('cc'), r['hecho'], r.get('dato'), r.get('tipo'),
                        r.get('nat'), r.get('fuente'), r.get('signo'), r.get('clases'), r.get('cc_cod')))
            self.q("UPDATE plantilla_version SET publicada=true WHERE id=%s", (v,))
            self.plantillas[tipo] = v
        self.commit()

    def sesion(self, correo):
        k = psycopg2.connect(dbname=BD, user='nexia_app', password='solo_pruebas', host='127.0.0.1'); x = k.cursor()
        x.execute("SELECT sesion_abrir(%s,%s,'20555555551')", (correo, CLAVE.format(correo))); t = x.fetchone()[0]; k.commit(); k.close()
        return t

    def aprobar(self, permiso, objeto, contenido, motivo):
        """El gerente aprueba en su propia sesión; el contador ejecuta (277)."""
        k = psycopg2.connect(dbname=BD, user='nexia_app', password='solo_pruebas', host='127.0.0.1'); x = k.cursor()
        x.execute("SELECT set_contexto(%s)", (self.token_g,))
        x.execute("SELECT aprobacion_emitir(%s,%s,%s,%s)", (permiso, str(objeto), contenido, motivo)); a = x.fetchone()[0]; k.commit(); k.close()
        return a

    def plantilla(self, nombre):
        if nombre not in self.plantillas:
            p = self.q("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,%s) RETURNING id", (str(E), nombre))
            self.plantillas[nombre] = self.q("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia, publicada) VALUES (%s,%s,1,'[2026-01-01,)',true) RETURNING id", (str(E), p))
        return self.plantillas[nombre]

    def documento(self, td, fecha, tipo_evento, moneda='PEN', tc=None, serie='0001', tercero=None, datos=None):
        """v0.10: el documento lleva su tercero y el evento publica los importes del documento (datos), como lo haría el módulo."""
        d = self.q("INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio, tercero_id) "
                   "SELECT %s, id, %s, %s, %s, %s FROM tipo_documento WHERE codigo=%s RETURNING id",
                   (str(E), fecha, moneda, tc, self.ids['T-' + tercero] if tercero else None, td))
        self.q("SELECT documento_transicionar(%s,'confirmado',%s)", (d, serie))
        self.doc = d
        self.ev = self.q("SELECT evento_publicar(%s,1,'documento',%s,%s,%s,ARRAY['contabilidad','costos'])", (tipo_evento, d, d, Json(datos or {})))
        self.eventos_paso.append((self.ev, tipo_evento))
        self.periodo = fecha[:7]
        return d

    def evento(self, tipo_evento, datos):
        """Otro evento del mismo documento (p. ej. la desvalorización al VNR que el módulo calcula después de los traslados)."""
        ev = self.q("SELECT evento_publicar(%s,1,'documento',%s,%s,%s,ARRAY['contabilidad','costos'])", (tipo_evento, self.doc, self.doc, Json(datos)))
        self.eventos_paso.append((ev, tipo_evento))
        return ev

    def reclasificar(self, obj, cuenta):
        """v0.10: el módulo cambia la cuenta del objeto (tela cruda → teñido → acabada, corte → costura) dentro del evento."""
        self.q("SELECT objeto_costo_cuenta_asignar(%s,%s,%s)", (self.ids[obj], cuenta, self.ev))

    def objeto(self, tipo, codigo, padre=None):
        o = self.q("INSERT INTO objeto_costo (empresa_id, tipo_id, codigo, centro_costo_id) SELECT %s, id, %s, (SELECT id FROM centro_costo WHERE codigo=%s) "
                   "FROM tipo_objeto_costo WHERE codigo=%s AND empresa_id IS NULL RETURNING id", (str(E), codigo, CC_OBJETO.get(codigo), tipo))
        if codigo in CUENTA_OBJETO:
            self.q("SELECT objeto_costo_cuenta_asignar(%s,%s,NULL)", (o, CUENTA_OBJETO[codigo]))
        if padre:
            self.q("INSERT INTO objeto_costo_pertenencia (empresa_id, hijo_id, padre_id, vigencia) VALUES (%s,%s,%s,'[2026-11-01,)')", (str(E), o, self.ids[padre]))
        self.ids[codigo] = o
        return o

    def lote(self, codigo, item, valoracion='kardex', origen='compra'):
        self.ids['L-' + codigo] = self.q("INSERT INTO lote (empresa_id, item_id, codigo, origen, valoracion, fecha) VALUES (%s,%s,%s,%s,%s,'2026-11-01') RETURNING id",
                                         (str(E), self.ids[item], codigo, origen, valoracion))

    def declarar(self, doc, efecto, clave, cantidad=None, importe=None, valorizacion=None, fuente=None):
        """Línea económica (370, 374, 383, 384): solo si el tipo del documento declara obligatorio ese efecto."""
        if efecto not in self.q("SELECT t.efectos FROM documento d JOIN tipo_documento t ON t.id=d.tipo_documento_id WHERE d.id=%s", (doc,)):
            return
        p = clave.split(':')
        concepto, linea = (p[0], int(p[-1])) if len(p) in (2, 3) else (clave, 1)
        tipo, referencia = fuente if fuente else ('linea', f'{doc}:{efecto}:{concepto}:{linea}')
        fid = fuentes_v09.registrar_fuente(self.cur, doc, tipo, referencia)
        modulo = fuentes_v09.modulo_de(self.cur, doc)
        self.q("SELECT documento_linea_declarar(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
               (modulo, doc, efecto, concepto, linea, valorizacion or ('declarada' if importe is not None else 'motor'), cantidad, importe, f'{modulo}.{tipo}', fid))
        return fid

    def inv(self, clave, doc, tipo, lote, origen=None, destino=None, objeto=None, cant=0, und='KGM', costo=None, fecha=None):
        propio = self.q("SELECT propietario_tercero_id IS NULL AND valoracion = 'kardex' FROM lote WHERE id=%s", (self.ids['L-' + lote],))
        if not propio:
            self.declarar(doc, 'kardex', clave, cant, None, 'sin_valor')
        elif tipo in ('ingreso', 'ajuste_mas'):
            self.declarar(doc, 'kardex', clave, cant, costo or 0, 'declarada')
        else:
            self.declarar(doc, 'kardex', clave, cant, None, 'motor')
        return self.q("SELECT inv_registrar(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                      (clave, doc, self.ev, tipo, self.ids['L-' + lote], self.ids.get('U-' + origen) if origen else None, self.ids.get('U-' + destino) if destino else None,
                       self.ids[objeto] if objeto else None, cant, und, costo, fecha))

    def acum(self, clave, doc, obj, comp, imp, fuente, mov=None, cant=None):
        fid = self.declarar(doc, 'costo', clave, None, imp, 'declarada', (fuente[0], f'{fuente[0]}:{fuente[1]}'))
        return self.q("SELECT costo_acumular(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", (clave, doc, self.ev, self.periodo, fuente[0], fid or fuente[1], self.ids[obj], self.ids['C-' + comp], imp, cant, mov))

    def fraccion(self, clave, doc, origen, destino, f, cant=None):
        self.declarar(doc, 'costo', clave)
        return self.q("SELECT costo_transferir_fraccion(%s,%s,%s,%s,%s,%s,%s,%s)", (clave, doc, self.ev, self.periodo, self.ids[origen], self.ids[destino], f, cant))

    def importe_fijo(self, clave, doc, origen, destino, importe):
        """Importe fijo (VNR de un subproducto incidental, NIC 2.14) repartido por componente en proporción al saldo."""
        self.cur.execute("SELECT componente_id, sum(importe) FROM movimiento_costo WHERE objeto_costo_id=%s GROUP BY 1 HAVING sum(importe)>0 ORDER BY 1", (self.ids[origen],))
        comps = self.cur.fetchall(); tot = sum(x[1] for x in comps); acc = D(0)
        dest = []
        for i, (cid, s) in enumerate(comps):
            imp = importe - acc if i == len(comps) - 1 else R2(importe * s / tot)
            acc += imp; dest.append((cid, imp))
        for i, (cid, imp) in enumerate(dest):
            self.declarar(doc, 'costo', f'{clave}:{i + 1}', None, imp)
            self.q("SELECT costo_transferir(%s,'transferencia',%s,%s,%s,%s,%s,%s)", (f'{clave}:{i + 1}', doc, self.ev, self.periodo, self.ids[origen], cid, Json([{'objeto': str(self.ids[destino]), 'importe': str(imp)}])))

    def salida(self, clave, doc, obj, f, tipo='venta'):
        self.declarar(doc, 'costo', clave)
        op = self.q("SELECT costo_salida(%s,%s,%s,%s,%s,%s,%s)", (clave, tipo, doc, self.ev, self.periodo, self.ids[obj], f))
        self.ops[clave] = op
        return -self.q("SELECT sum(importe) FROM movimiento_costo WHERE operacion_id=%s", (op,))

    def saldo(self, obj):
        return self.q("SELECT costo_saldo(%s)", (self.ids[obj],))

    def cerrar_objeto(self, *objs):
        for o in objs:
            self.q("UPDATE objeto_costo SET estado='cerrado' WHERE id=%s", (self.ids[o],))

    def reabrir(self, obj, motivo):
        ap = self.aprobar('costos.objeto.reabrir', self.ids[obj], f'reabrir:{self.ids[obj]}:{motivo}', motivo)
        self.q("SELECT objeto_costo_reabrir(%s,%s,%s)", (self.ids[obj], ap, motivo))

    def asiento(self, clave, doc, plantilla, fecha, glosa, lineas):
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
        # v0.10 (382): estas líneas ya no se registran; son el oráculo contable con el que se compara lo que genera el motor
        self.esperado.extend(ls)
        self.glosas.setdefault(plantilla, glosa)
        self.asientos_doc[doc] = self.asientos_doc.get(doc, 0) + 1
        self.declarar(doc, 'asiento', f'asiento:{self.asientos_doc[doc]}', None, sum(R2(l[1]) for l in lineas))

    def fin_paso(self, n, texto):
        """v0.10: proyecta cada evento del paso con su plantilla, compara con el oráculo contable, marca los eventos procesados,
        confirma la transacción y concilia el periodo: nada pasa al siguiente paso descuadrado."""
        for ev, tipo in self.eventos_paso:
            self.q("SELECT asiento_proyectar(%s,%s)", (ev, self.glosas.get(tipo) or next(iter(self.glosas.values()), None)))
        self.comparar(n)
        for ev, _ in self.eventos_paso:
            for s in ('contabilidad', 'costos'):
                self.q("SELECT evento_marcar_procesado(%s,%s)", (ev, s))
        self.eventos_paso, self.esperado, self.glosas = [], [], {}
        self.commit()
        self.conciliar(n, texto)

    @staticmethod
    def _norm(lineas):
        """Llave contable: cuenta, lado, anexo, centro de costo y moneda; suma importe e importe ME."""
        t = defaultdict(lambda: [D(0), D(0)])
        for x in lineas:
            for lado in ('cargo', 'abono'):
                imp = D(str(x.get(lado) or 0))
                if imp:
                    k = (x['cuenta'], lado, x.get('anexo_tipo'), str(x.get('anexo_id')) if x.get('anexo_id') else None, x.get('cc'), x.get('moneda') or 'PEN')
                    t[k][0] += imp; t[k][1] += D(str(x.get('importe_me') or 0))
        return {k: (R2(v[0]), R2(v[1])) for k, v in t.items()}

    def comparar(self, n):
        evs = [str(ev) for ev, _ in self.eventos_paso]
        self.cur.execute("""SELECT c.codigo, l.cargo, l.abono, l.anexo_tipo, l.anexo_id, cc.codigo, l.moneda, l.importe_me
                            FROM asiento_linea l JOIN asiento a ON a.id = l.asiento_id JOIN cuenta c ON c.id = l.cuenta_id
                            LEFT JOIN centro_costo cc ON cc.id = l.centro_costo_id
                            WHERE a.evento_id = ANY (%s::uuid[]) AND a.origen = 'automatico'""", (evs,))
        gen = [dict(cuenta=r[0], cargo=r[1], abono=r[2], anexo_tipo=r[3], anexo_id=r[4], cc=r[5], moneda=r[6], importe_me=r[7]) for r in self.cur.fetchall()]
        self.cur.execute("SELECT count(*) FROM asiento WHERE evento_id = ANY (%s::uuid[]) AND origen = 'automatico'", (evs,))
        n_as = self.cur.fetchone()[0]
        esp, real = self._norm(self.esperado), self._norm(gen)
        dif = sorted((k, esp.get(k), real.get(k)) for k in set(esp) | set(real) if esp.get(k) != real.get(k))
        self.comparacion.append((n, len(self.esperado), len(gen), n_as, len(dif)))
        if dif:
            sys.exit(f'Paso {n}: el motor difiere del oráculo contable en {len(dif)} llaves: {dif}')

    def conciliar(self, n, texto):
        self.cur.execute("SELECT control, clave, diferencia FROM conciliacion(%s) WHERE diferencia <> 0", (self.periodo,))
        malas = self.cur.fetchall()
        self.cur.execute("SELECT count(*) FROM conciliacion(%s)", (self.periodo,)); filas = self.cur.fetchone()[0]
        self.c.commit(); self.ctx()
        self.conc.append((n, self.periodo, filas, len(malas)))
        self.pasos.append((n, texto))
        if malas:
            sys.exit(f'Paso {n}: conciliación descuadrada {malas}')


# v0.10: cuenta contable inicial de cada objeto y centro de costo de imputación (el grupo no lleva cuenta: no recibe costo)
CUENTA_OBJETO = {'OP-001': '231201', 'OP-002': '231201', 'P-001': '231101', 'OS-T1': '231101', 'OS-D1': '231102', 'OS-C1': '231202',
                 'PT-OP001': '211101', 'PT-OP002': '211101', 'SEG-OP001': '211103', 'SAL-OP001': '211102', 'RET-OP001': '222101'}
CC_OBJETO = {'OS-T1': 'TEJ', 'OS-D1': 'TIN', 'OS-C1': 'COS', 'P-001': 'TEJ'}


def R(hecho, lado, cuenta, fija=None, importe='costo', **kw):
    return dict(hecho=hecho, lado=lado, cuenta=cuenta, fija=fija, importe=importe, **kw)


TRANSF = ['transferencia', 'distribucion']
KARDEX_CONSUMO = [R('kardex', 'cargo', 'proceso_objeto', tipo=['consumo']), R('kardex', 'abono', 'rubro_existencia', tipo=['consumo'])]
SERVICIO = [R('costo', 'cargo', 'fija', '633101', tipo=['acumulacion'], nat=['servicio'], cc='objeto_costo'),
            R('costo', 'abono', 'fija', '421101', tipo=['acumulacion'], nat=['servicio'], fuente=['conformidad']),
            R('costo', 'cargo', 'centro_costo_destino', tipo=['acumulacion'], nat=['servicio'], cc='objeto_costo'),
            R('costo', 'abono', 'fija', '791101', tipo=['acumulacion'], nat=['servicio']),
            R('costo', 'cargo', 'proceso_objeto', tipo=['acumulacion'], nat=['servicio']),
            R('costo', 'abono', 'fija', '713101', tipo=['acumulacion'], nat=['servicio'])]
TRASLADO = [R('costo', 'cargo', 'proceso_objeto', tipo=TRANSF, signo='positivo'),
            R('costo', 'abono', 'objeto_variacion', tipo=TRANSF, signo='positivo', clases=True),
            R('costo', 'cargo', 'objeto_variacion', tipo=TRANSF, signo='negativo', clases=True),
            R('costo', 'abono', 'proceso_objeto', tipo=TRANSF, signo='negativo')]
RECLASIFICA = [R('reclasificacion', 'cargo', 'proceso_objeto'), R('reclasificacion', 'abono', 'cuenta_anterior')]
COSTO_VENTA = [R('costo', 'cargo', 'fija', '692111', tipo=['venta']), R('costo', 'abono', 'proceso_objeto', tipo=['venta'])]
VNR = [R('dato', 'cargo', 'fija', '695201', 'dato', dato='desvalorizacion'), R('dato', 'abono', 'fija', '292101', 'dato', dato='desvalorizacion'),
       R('dato', 'cargo', 'fija', '292101', 'dato', dato='reversion'), R('dato', 'abono', 'fija', '695201', 'dato', dato='reversion')]
def D_(lado, cuenta, dato, **kw):
    return R('dato', lado, 'fija', cuenta, 'dato', dato=dato, **kw)
PLANTILLAS = {
    'compra.recepcion': [R('kardex', 'cargo', 'rubro_compra', tipo=['ingreso']), R('kardex', 'abono', 'fija', '421101', tipo=['ingreso']),
                         R('kardex', 'cargo', 'rubro_existencia', tipo=['ingreso']), R('kardex', 'abono', 'rubro_variacion', tipo=['ingreso'])],
    'compra.comprobante': [D_('cargo', '421101', 'devengado'), D_('cargo', '401111', 'igv'), D_('abono', '421201', 'total')] + SERVICIO + TRASLADO + COSTO_VENTA,
    'textil.consumo_hilo': KARDEX_CONSUMO,
    'partida.servicio_conforme': RECLASIFICA + SERVICIO + TRASLADO + KARDEX_CONSUMO,
    'servicio.conformidad': SERVICIO + TRASLADO,
    'corte.salida_tela': TRASLADO + KARDEX_CONSUMO,
    'corte.cerrado': RECLASIFICA,
    'planilla.devengada': [D_('cargo', '621101', 'remuneracion', cc='fijo', cc_cod='COS'), D_('cargo', '621401', 'gratificacion', cc='fijo', cc_cod='COS'),
                           D_('cargo', '621501', 'vacaciones', cc='fijo', cc_cod='COS'), D_('cargo', '627101', 'essalud', cc='fijo', cc_cod='COS'),
                           D_('cargo', '629101', 'cts', cc='fijo', cc_cod='COS'), D_('abono', '411101', 'neto'), D_('abono', '403201', 'onp'),
                           D_('abono', '403101', 'essalud_por_pagar'), D_('abono', '411401', 'gratificacion_por_pagar'),
                           D_('abono', '411501', 'vacaciones_por_pagar'), D_('abono', '415101', 'cts_por_pagar'),
                           R('calculo', 'cargo', 'centro_costo_destino', None, 'gastos', cc='fijo', cc_cod='COS'), R('calculo', 'abono', 'fija', '791101', 'gastos'),
                           R('costo', 'cargo', 'proceso_objeto', tipo=['acumulacion'], nat=['mano_obra']),
                           R('costo', 'abono', 'fija', '713101', tipo=['acumulacion'], nat=['mano_obra'])],
    'cif.devengado': [D_('cargo', '684121', 'depreciacion', cc='fijo', cc_cod='PLA'), D_('abono', '395201', 'depreciacion'),
                      D_('cargo', '636101', 'energia', cc='fijo', cc_cod='PLA'), D_('cargo', '401111', 'igv'), D_('abono', '421201', 'total'),
                      R('calculo', 'abono', 'fija', '791101', 'gastos'),
                      R('costo', 'cargo', 'fija', '924101', tipo=['acumulacion'], nat=['cif_fijo', 'cif_variable']),
                      R('costo', 'cargo', 'proceso_objeto', tipo=['acumulacion'], nat=['cif_fijo', 'cif_variable']),
                      R('costo', 'abono', 'fija', '713101', tipo=['acumulacion'], nat=['cif_fijo', 'cif_variable']),
                      R('calculo', 'cargo', 'fija', '692401', 'diferencia')],
    'terminado.ingresado': TRASLADO,
    'terminado.vnr': VNR,
    'venta.reconocida': [D_('cargo', '121201', 'total'), D_('abono', '702111', 'total')] + COSTO_VENTA,
    'inventario.perdida': [R('costo', 'cargo', 'fija', '692501', tipo=['baja']), R('costo', 'abono', 'proceso_objeto', tipo=['baja'])],
    'cierre.reexpresion': [R('reexpresion', 'cargo', 'cuenta_hecho', None, 'tc_diferencia', signo='positivo'),
                           R('reexpresion', 'abono', 'fija', '776101', 'tc_diferencia', signo='positivo'),
                           R('reexpresion', 'abono', 'cuenta_hecho', None, 'tc_diferencia', signo='negativo'),
                           R('reexpresion', 'cargo', 'fija', '676101', 'tc_diferencia', signo='negativo')],
    'cierre.vnr': VNR,
    'pago.registrado': [D_('cargo', '104101', 'cobro'), R('dato', 'abono', 'fija', '121201', 'valor_libros', dato='cobro'),
                        R('calculo', 'abono', 'fija', '776101', 'diferencia'), R('calculo', 'cargo', 'fija', '676101', 'diferencia')],
}


def correr():
    k = Caso(); k.sembrar()
    o = calcular()
    # ================================ Noviembre 2026 ================================
    for t, c, p in (('grupo_produccion', 'G-01', None), ('op', 'OP-001', 'G-01'), ('op', 'OP-002', 'G-01'), ('partida', 'P-001', None),
                    ('orden_servicio', 'OS-T1', None), ('orden_servicio', 'OS-D1', None), ('orden_servicio', 'OS-C1', None),
                    ('terminado', 'PT-OP001', 'G-01'), ('terminado', 'PT-OP002', 'G-01'), ('terminado', 'SEG-OP001', 'G-01'), ('terminado', 'SAL-OP001', 'G-01'),
                    ('subproducto', 'RET-OP001', None)):
        k.objeto(t, c, p)
    k.commit()

    # 1. Recepción de hilo (guía, sin factura): 1,000 kg a S/ 12.00
    d = k.documento('NI', '2026-11-02', 'compra.recepcion', tercero='HIL'); k.lote('HIL-001', 'HIL-30')
    k.inv('ingreso', d, 'ingreso', 'HIL-001', destino='MP', cant=1000, costo=12000, fecha='2026-11-02')
    k.asiento('as-rec-hilo', d, 'compra.recepcion', '2026-11-02', 'Recepción 1,000 kg hilo 30/1 sin comprobante', [
        ('602101', 12000, 0), ('421101', 0, 12000, {'ter': 'HIL'}), ('241101', 12000, 0), ('612101', 0, 12000)])
    k.fin_paso(1, 'Recepción de 1,000 kg de hilo a S/ 12.00 (guía; factura por recibir 4211)')
    d = k.documento('FC', '2026-11-04', 'compra.comprobante', tercero='HIL', datos={'devengado': 12000, 'igv': 2160, 'total': 14160})
    k.asiento('as-fac-hilo', d, 'compra.comprobante', '2026-11-04', 'Factura de hilo: 4211 a 4212 e IGV', [
        ('421101', 12000, 0, {'ter': 'HIL'}), ('401111', 2160, 0), ('421201', 0, 14160, {'ter': 'HIL'})])
    k.fin_paso(2, 'Factura de hilo S/ 12,000 + IGV: cancela la factura por recibir; IGV recién con el comprobante')

    # 2. Avíos: recepción 03/11 y factura 06/11
    d = k.documento('NI', '2026-11-03', 'compra.recepcion', serie='0002', tercero='HIL'); k.lote('AV-001', 'AVI-ETQ')
    k.inv('ingreso', d, 'ingreso', 'AV-001', destino='MP', cant=3000, und='NIU', costo=1500, fecha='2026-11-03')
    k.asiento('as-rec-avios', d, 'compra.recepcion', '2026-11-03', 'Recepción 3,000 avíos sin comprobante', [
        ('603101', 1500, 0), ('421101', 0, 1500, {'ter': 'HIL'}), ('251101', 1500, 0), ('613101', 0, 1500)])
    k.fin_paso(3, 'Recepción de 3,000 avíos a S/ 0.50 (603/613, no 601/611)')
    d = k.documento('FC', '2026-11-06', 'compra.comprobante', serie='0002', tercero='HIL', datos={'devengado': 1500, 'igv': 270, 'total': 1770})
    k.asiento('as-fac-avios', d, 'compra.comprobante', '2026-11-06', 'Factura de avíos', [
        ('421101', 1500, 0, {'ter': 'HIL'}), ('401111', 270, 0), ('421201', 0, 1770, {'ter': 'HIL'})])
    k.fin_paso(4, 'Factura de avíos S/ 1,500 + IGV')

    # 3. Hilo a tejeduría y tejido de P-001
    d = k.documento('GR', '2026-11-03', 'inventario.custodia')
    k.inv('custodia', d, 'custodia', 'HIL-001', origen='MP', destino='TEJ', cant=1000, fecha='2026-11-03')
    k.fin_paso(5, 'Hilo en custodia de la tejeduría (no cambia propiedad ni valor)')
    d = k.documento('CI', '2026-11-08', 'textil.consumo_hilo')
    mv = k.inv('consumo', d, 'consumo', 'HIL-001', origen='TEJ', objeto='P-001', cant=1000, fecha='2026-11-08')
    k.acum('acumula', d, 'P-001', 'material', 12000, ('consumo', mv), mov=mv, cant=1000)
    k.asiento('as-con-hilo', d, 'textil.consumo_hilo', '2026-11-08', 'Hilo consumido en el tejido de P-001', [
        ('231101', 12000, 0, {'obj': 'P-001'}), ('241101', 0, 12000)])
    k.lote('P001-CRU', 'TEL-JER', 'libro_costos', 'partida')
    mo_ = k.inv('salida-cruda', d, 'ingreso', 'P001-CRU', destino='TEJ', cant=980, costo=0, fecha='2026-11-08')
    tr = k.q("INSERT INTO transformacion (empresa_id, documento_id, proceso, objeto_costo_id, merma_estandar_pct) VALUES (%s,%s,'tejido',%s,2.5) RETURNING id", (str(E), d, k.ids['P-001']))
    k.q("INSERT INTO transformacion_entrada VALUES (%s,%s,%s)", (str(E), tr, mv)); k.q("INSERT INTO transformacion_salida VALUES (%s,%s,%s)", (str(E), tr, mo_))
    k.fin_paso(6, 'Tejido de P-001: 1,000 kg hilo → 980 kg cruda (merma 2.0 %, estándar 2.5 %)')

    # 4. Conformidad de tejeduría (OS transitoria)
    d = k.documento('OS', '2026-11-09', 'partida.servicio_conforme', tercero='TEJ')
    k.acum('conformidad', d, 'OS-T1', 'servicio', 2450, ('conformidad', d)); k.fraccion('traslado', d, 'OS-T1', 'P-001', 1)
    k.asiento('as-conf-tej', d, 'partida.servicio_conforme', '2026-11-09', 'Conformidad tejido OS-T1 980 kg × 2.50', [
        ('633101', 2450, 0, {'cc': 'TEJ'}), ('421101', 0, 2450, {'ter': 'TEJ'}), ('921101', 2450, 0), ('791101', 0, 2450),
        ('231101', 2450, 0, {'obj': 'OS-T1'}), ('713101', 0, 2450), ('231101', 2450, 0, {'obj': 'P-001'}), ('231101', 0, 2450, {'obj': 'OS-T1'})])
    k.cerrar_objeto('OS-T1')
    k.fin_paso(7, 'Conformidad de tejeduría S/ 2,450 en OS-T1 y traslado a P-001; OS cerrada en cero')

    # 5. Teñido
    d = k.documento('GR', '2026-11-10', 'inventario.custodia', serie='0002')
    k.inv('custodia', d, 'custodia', 'P001-CRU', origen='TEJ', destino='TIN', cant=980, fecha='2026-11-10')
    k.fin_paso(8, 'Tela cruda en custodia de la tintorería')
    d = k.documento('OS', '2026-11-14', 'partida.servicio_conforme', serie='0002', tercero='TIN')
    k.reclasificar('P-001', '231102')   # v0.10: la partida pasa a teñido con su saldo (14,450)
    k.acum('conformidad', d, 'OS-D1', 'servicio', 2940, ('conformidad', d)); k.fraccion('traslado', d, 'OS-D1', 'P-001', 1)
    k.reclasificar('P-001', '231103')   # v0.10: tela acabada con el teñido incluido (17,390)
    mi = k.inv('consumo-cruda', d, 'consumo', 'P001-CRU', origen='TIN', objeto='P-001', cant=980, fecha='2026-11-14')
    k.lote('P001-ACA', 'TEL-JER', 'libro_costos', 'partida')
    mo_ = k.inv('salida-acabada', d, 'ingreso', 'P001-ACA', destino='TIN', cant=950, costo=0, fecha='2026-11-14')
    tr = k.q("INSERT INTO transformacion (empresa_id, documento_id, proceso, objeto_costo_id, merma_estandar_pct) VALUES (%s,%s,'tenido',%s,3.5) RETURNING id", (str(E), d, k.ids['P-001']))
    k.q("INSERT INTO transformacion_entrada VALUES (%s,%s,%s)", (str(E), tr, mi)); k.q("INSERT INTO transformacion_salida VALUES (%s,%s,%s)", (str(E), tr, mo_))
    k.asiento('as-conf-tin', d, 'partida.servicio_conforme', '2026-11-14', 'Conformidad teñido OS-D1 980 kg × 3.00; P-001 a tela acabada', [
        ('231102', 14450, 0, {'obj': 'P-001'}), ('231101', 0, 14450, {'obj': 'P-001'}),
        ('633101', 2940, 0, {'cc': 'TIN'}), ('421101', 0, 2940, {'ter': 'TIN'}), ('922101', 2940, 0), ('791101', 0, 2940),
        ('231102', 2940, 0, {'obj': 'OS-D1'}), ('713101', 0, 2940), ('231102', 2940, 0, {'obj': 'P-001'}), ('231102', 0, 2940, {'obj': 'OS-D1'}),
        ('231103', 17390, 0, {'obj': 'P-001'}), ('231102', 0, 17390, {'obj': 'P-001'})])
    k.cerrar_objeto('OS-D1')
    k.fin_paso(9, 'Teñido: 980 kg cruda → 950 kg acabada; P-001 = S/ 17,390')
    d = k.documento('GR', '2026-11-15', 'inventario.custodia', serie='0003')
    k.inv('custodia', d, 'custodia', 'P001-ACA', origen='TIN', destino='MP', cant=950, fecha='2026-11-15')
    k.fin_paso(10, 'Tela acabada vuelve a planta')

    # 6. Corte: P-001 abastece OP-001 (600 kg) y OP-002 (220 kg); quedan 130 kg; avíos; retazos
    d = k.documento('CI', '2026-11-16', 'corte.salida_tela', serie='0002')
    cost = {}
    for op, kg, restante in (('OP-001', 600, 950), ('OP-002', 220, 350)):
        antes = k.saldo('P-001'); k.fraccion(f'corte:{op[-1]}', d, 'P-001', op, D(kg) / D(restante), cant=kg); cost[op] = antes - k.saldo('P-001')
        k.inv(f'consumo-tela:{op[-1]}', d, 'consumo', 'P001-ACA', origen='MP', objeto=op, cant=kg, fecha='2026-11-16')
    k.asiento('as-corte', d, 'corte.salida_tela', '2026-11-16', 'Tela P-001 a corte de OP-001 (600 kg) y OP-002 (220 kg)', [
        ('231201', cost['OP-001'], 0, {'obj': 'OP-001'}), ('231201', cost['OP-002'], 0, {'obj': 'OP-002'}), ('231103', 0, cost['OP-001'] + cost['OP-002'], {'obj': 'P-001'})])
    avi = {}
    for op, n in (('OP-001', 1500), ('OP-002', 500)):
        mv = k.inv(f'consumo-avios:{op[-1]}', d, 'consumo', 'AV-001', origen='MP', objeto=op, cant=n, und='NIU', fecha='2026-11-16')
        avi[op] = k.q("SELECT costo_total FROM movimiento_inventario WHERE id=%s", (mv,))
        k.acum(f'avios:{op[-1]}', d, op, 'material', avi[op], ('consumo', mv), mov=mv, cant=n)
    k.asiento('as-avios', d, 'corte.consumo_avios', '2026-11-16', 'Avíos a OP-001 y OP-002 (promedio ponderado)', [
        ('231201', avi['OP-001'], 0, {'obj': 'OP-001'}), ('231201', avi['OP-002'], 0, {'obj': 'OP-002'}), ('251101', 0, avi['OP-001'] + avi['OP-002'])])
    k.lote('RET-001', 'RET', 'libro_costos', 'transformacion')
    k.inv('retazos', d, 'ingreso', 'RET-001', destino='MP', cant=15, costo=0, fecha='2026-11-16')
    k.importe_fijo('retazos-vnr', d, 'OP-001', 'RET-OP001', D('15.00'))
    k.asiento('as-retazos', d, 'corte.retazos', '2026-11-16', 'Retazos de OP-001 al VNR (subproducto incidental, NIC 2.14)', [
        ('222101', 15, 0, {'obj': 'RET-OP001'}), ('712101', 0, 15), ('713101', 15, 0), ('231201', 0, 15, {'obj': 'OP-001'})])
    assert (cost['OP-001'], cost['OP-002']) == (o['OP-001 tela'], o['OP-002 tela']), (cost, o['OP-001 tela'], o['OP-002 tela'])
    k.fin_paso(11, f"Corte: OP-001 S/ {cost['OP-001']:,.2f}, OP-002 S/ {cost['OP-002']:,.2f}; quedan 130 kg en P-001 (S/ {k.saldo('P-001'):,.2f}); avíos; 15 kg de retazos a S/ 1.00")
    d = k.documento('CI', '2026-11-17', 'corte.cerrado', serie='0003')
    k.reclasificar('OP-001', '231202'); k.reclasificar('OP-002', '231202')   # v0.10: de corte a costura
    k.asiento('as-cierre-corte', d, 'corte.cerrado', '2026-11-17', 'Fin de corte: 231201 → 231202', [
        ('231202', k.saldo('OP-001'), 0, {'obj': 'OP-001'}), ('231201', 0, k.saldo('OP-001'), {'obj': 'OP-001'}),
        ('231202', k.saldo('OP-002'), 0, {'obj': 'OP-002'}), ('231201', 0, k.saldo('OP-002'), {'obj': 'OP-002'})])
    k.fin_paso(12, 'Fin de corte: las OP pasan a costura (misma OP, otra subcuenta)')

    # 7. Confección de OP-001 en taller: 1,500 enviadas, 1,480 conformes × 3.00; 20 rechazadas por el taller
    d = k.documento('GR', '2026-11-18', 'inventario.custodia', serie='0004')
    k.fin_paso(13, 'Envío al taller de 1,500 piezas cortadas de OP-001 (control físico de la OP; costo en el libro)')
    d = k.documento('OS', '2026-11-24', 'servicio.conformidad', serie='0003', tercero='TAL')
    k.acum('conformidad', d, 'OS-C1', 'servicio', 4440, ('conformidad', d)); k.fraccion('traslado', d, 'OS-C1', 'OP-001', 1)
    k.asiento('as-conf-tal', d, 'servicio.conformidad', '2026-11-24', 'Conformidad OS-C1: 1,480 × 3.00; 20 rechazadas no se pagan', [
        ('633101', 4440, 0, {'cc': 'COS'}), ('421101', 0, 4440, {'ter': 'TAL'}), ('923101', 4440, 0), ('791101', 0, 4440),
        ('231202', 4440, 0, {'obj': 'OS-C1'}), ('713101', 0, 4440), ('231202', 4440, 0, {'obj': 'OP-001'}), ('231202', 0, 4440, {'obj': 'OS-C1'})])
    k.cerrar_objeto('OS-C1')
    k.fin_paso(14, 'Taller: 1,480 conformes pagadas a S/ 3.00; las 20 rechazadas vuelven como segundas y no se pagan (control D-028)')

    # 8. Planilla (30/11) y reparto por minutos
    d = k.documento('PL', '2026-11-30', 'planilla.devengada', datos={
        'remuneracion': 3000, 'gratificacion': 500, 'vacaciones': 250, 'essalud': 270, 'cts': 280, 'neto': 2610, 'onp': 390,
        'essalud_por_pagar': 270, 'gratificacion_por_pagar': 500, 'vacaciones_por_pagar': 250, 'cts_por_pagar': 280})
    k.asiento('as-planilla', d, 'planilla.devengada', '2026-11-30', 'Planilla noviembre: remuneración, aportes, retenciones y provisiones', [
        ('621101', 3000, 0, {'cc': 'COS'}), ('621401', 500, 0, {'cc': 'COS'}), ('621501', 250, 0, {'cc': 'COS'}), ('627101', 270, 0, {'cc': 'COS'}), ('629101', 280, 0, {'cc': 'COS'}),
        ('411101', 0, 2610), ('403201', 0, 390), ('403101', 0, 270), ('411401', 0, 500), ('411501', 0, 250), ('415101', 0, 280),
        ('923101', 4300, 0), ('791101', 0, 4300)])
    minutos = {'OP-001': 1500 * 3, 'OP-002': 500 * 12 + 500 * 3}
    mo = {'OP-001': R2(minutos['OP-001'] * D(4300) / sum(minutos.values()))}; mo['OP-002'] = D(4300) - mo['OP-001']
    for op in mo:
        k.acum(f'mano-obra:{op[-1]}', d, op, 'mano_obra', mo[op], ('planilla_reparto', str(uuid.uuid5(uuid.NAMESPACE_DNS, 'mo' + op))), cant=minutos[op])
    k.asiento('as-cap-mo', d, 'planilla.capitalizada', '2026-11-30', 'Mano de obra a las OP por minutos estándar', [
        ('231202', mo['OP-001'], 0, {'obj': 'OP-001'}), ('231202', mo['OP-002'], 0, {'obj': 'OP-002'}), ('713101', 0, 4300)])
    k.fin_paso(15, f"Planilla S/ 4,300 por 12,000 minutos: OP-001 {mo['OP-001']:,.2f}, OP-002 {mo['OP-002']:,.2f}")

    # 9. CIF (30/11): depreciación 1,200 (fijo, 6841/3952) y energía 800 (variable); capacidad normal 15,000 min
    d = k.documento('AJ', '2026-11-30', 'cif.devengado', tercero='HIL', datos={'depreciacion': 1200, 'energia': 800, 'igv': 144, 'total': 944})
    k.asiento('as-cif', d, 'cif.devengado', '2026-11-30', 'Depreciación de maquinaria y energía de planta', [
        ('684121', 1200, 0, {'cc': 'PLA'}), ('395201', 0, 1200), ('636101', 800, 0, {'cc': 'PLA'}), ('401111', 144, 0), ('421201', 0, 944, {'ter': 'HIL'})])
    real = sum(minutos.values())
    k.cur.execute("SELECT tasa FROM cif_tasa(1200, %s, 15000)", (real,)); tasa_f = k.cur.fetchone()[0]; tasa_v = D(800) / real
    cif = {op: (R2(minutos[op] * tasa_f), R2(minutos[op] * tasa_v)) for op in minutos}
    for op in minutos:
        k.acum(f'cif-fijo:{op[-1]}', d, op, 'cif_fijo', cif[op][0], ('cif_reparto', str(uuid.uuid5(uuid.NAMESPACE_DNS, 'cf' + op))), cant=minutos[op])
        k.acum(f'cif-variable:{op[-1]}', d, op, 'cif_variable', cif[op][1], ('cif_reparto', str(uuid.uuid5(uuid.NAMESPACE_DNS, 'cv' + op))), cant=minutos[op])
    absorbido = sum(a + b for a, b in cif.values()); ocioso = D(2000) - absorbido
    k.asiento('as-cap-cif', d, 'cif.capitalizado', '2026-11-30', 'CIF absorbidos con capacidad normal (NIC 2.13); no absorbido a 6924 contra 79', [
        ('924101', absorbido, 0), ('692401', ocioso, 0), ('791101', 0, 2000),
        ('231202', sum(cif['OP-001']), 0, {'obj': 'OP-001'}), ('231202', sum(cif['OP-002']), 0, {'obj': 'OP-002'}), ('713101', 0, absorbido)])
    assert absorbido == o['CIF absorbidos'] and ocioso == o['CIF no absorbidos (6924)']
    k.fin_paso(16, f'CIF S/ 2,000: absorbidos {absorbido:,.2f} (clase 9 → 23 / 71); {ocioso:,.2f} de capacidad ociosa a 6924 contra 79 (no entra a ningún objeto ni a la 71, I14)')

    # 10. Ingreso a terminado (30/11, después de MOD y CIF): costo unitario a primeras, segundas y saldos (D-049)
    d = k.documento('CI', '2026-11-30', 'terminado.ingresado', serie='0004')
    total = {op: k.saldo(op) for op in ('OP-001', 'OP-002')}
    assert total['OP-001'] == o['OP-001 total'] and total['OP-002'] == o['OP-002 total'], (total, o['OP-001 total'], o['OP-002 total'])
    k.fraccion('primeras:1', d, 'OP-001', 'PT-OP001', D(1450) / D(1500), cant=1450)
    k.fraccion('segundas:1', d, 'OP-001', 'SEG-OP001', D(30) / D(50), cant=30)
    k.fraccion('saldos:1', d, 'OP-001', 'SAL-OP001', 1, cant=20)
    k.fraccion('primeras:2', d, 'OP-002', 'PT-OP002', 1, cant=500)
    for lt in ('PT-001', 'SEG-TAL', 'SEG-INS', 'SAL-001', 'PT-002'):
        k.lote(lt, 'PRE-POL', 'libro_costos', 'transformacion')
    for clave, lt, al, n in (('ing-pt:1', 'PT-001', 'PT', 1450), ('ing-seg:1', 'SEG-TAL', 'SEG', 20), ('ing-seg:2', 'SEG-INS', 'SEG', 10),
                             ('ing-sal:1', 'SAL-001', 'SAL', 20), ('ing-pt:2', 'PT-002', 'PT', 500)):
        k.inv(clave, d, 'ingreso', lt, destino=al, cant=n, und='NIU', costo=0, fecha='2026-11-30')
    v = {x: k.saldo(x) for x in ('PT-OP001', 'SEG-OP001', 'SAL-OP001', 'PT-OP002')}
    k.asiento('as-terminado', d, 'terminado.ingresado', '2026-11-30', 'Ingreso a terminado: OP-001 1,450 primeras + 30 segundas + 20 saldos; OP-002 500', [
        ('211101', v['PT-OP001'], 0, {'obj': 'PT-OP001'}), ('211103', v['SEG-OP001'], 0, {'obj': 'SEG-OP001'}), ('211102', v['SAL-OP001'], 0, {'obj': 'SAL-OP001'}),
        ('211101', v['PT-OP002'], 0, {'obj': 'PT-OP002'}), ('711101', 0, sum(v.values())),
        ('713101', sum(v.values()), 0), ('231202', 0, total['OP-001'], {'obj': 'OP-001'}), ('231202', 0, total['OP-002'], {'obj': 'OP-002'})])
    prov = {'SEG': max(D(0), v['SEG-OP001'] - 30 * D('4.00')), 'SAL': max(D(0), v['SAL-OP001'] - 20 * D('6.00'))}
    k.evento('terminado.vnr', {'desvalorizacion': str(prov['SEG'] + prov['SAL'])})   # v0.10: el módulo publica la desvalorización al VNR
    k.asiento('as-vnr-nov', d, 'terminado.vnr', '2026-11-30', 'Segundas (VNR 4.00) y saldos (VNR 6.00) rebajados al VNR (NIC 2.9)', [
        ('695201', prov['SEG'] + prov['SAL'], 0), ('292101', 0, prov['SEG'] + prov['SAL'])])
    k.cerrar_objeto('OP-001', 'OP-002')
    k.fin_paso(17, f"Terminado: PT-OP001 {v['PT-OP001']:,.2f}; segundas {v['SEG-OP001']:,.2f} → VNR 120.00 (695: {prov['SEG']:,.2f}); "
                   f"saldos {v['SAL-OP001']:,.2f} → VNR 120.00 (695: {prov['SAL']:,.2f}); PT-OP002 {v['PT-OP002']:,.2f}. 30 segundas = 20 rechazadas del taller + 10 de inspección")

    # 11. Cierre de noviembre: costos y contabilidad
    k.q("SELECT costo_periodo_cerrar('2026-11')"); k.q("SELECT periodo_cerrar('2026-11')"); k.commit()
    # Inmutabilidad histórica (341): con noviembre cerrado no entra costo ni asiento con fecha de noviembre
    rech = []
    for sql, args in (("SELECT costo_acumular('tardio',%s,NULL,'2026-11','compra',gen_random_uuid(),%s,%s,1)", (d, k.ids['P-001'], k.ids['C-servicio'])),
                      ("SELECT asiento_registrar('tardio',%s,NULL,NULL,'2026-11-30','manual','fuera de plazo',%s)",
                       (d, Json([{'cuenta': '633101', 'cargo': '1', 'cc': 'TEJ'}, {'cuenta': '421201', 'abono': '1', 'anexo_tipo': 'tercero', 'anexo_id': str(k.ids['T-TEJ'])}])))):
        try:
            k.q(sql, args); k.c.commit(); rech.append('ACEPTÓ')
        except psycopg2.Error as ex:
            k.c.rollback(); rech.append(str(ex).split()[0])
        k.ctx()
    assert rech == ['NX060', 'NX101'], rech
    k.conciliar(18, f'Cierre de noviembre: costos (sin O.S. con saldo, I13) y contabilidad. Prueba de inmutabilidad: costo con periodo 2026-11 → {rech[0]}; asiento del 30/11 → {rech[1]}')

    # ================================ Diciembre 2026 ================================
    # 12. Embarque 1 (FOB, 03/12, TC 3.75)
    d = k.documento('FE', '2026-12-03', 'venta.reconocida', 'USD', D('3.75'), tercero='CLI', datos={'total': 7000}); k.ids['FE1'] = d
    k.inv('venta:1', d, 'venta', 'PT-001', origen='PT', cant=1000, und='NIU', fecha='2026-12-03')
    k.inv('venta:2', d, 'venta', 'PT-002', origen='PT', cant=500, und='NIU', fecha='2026-12-03')
    cv1 = k.salida('costo-venta:1', d, 'PT-OP001', D(1000) / D(1450)); cv2 = k.salida('costo-venta:2', d, 'PT-OP002', 1)
    k.asiento('as-venta-1', d, 'venta.reconocida', '2026-12-03', 'Exportación FOB 1: 1,000 OP-001 a US$ 4.50 y 500 OP-002 a US$ 5.00 (TC 3.75)', [
        ('121201', 26250, 0, {'ter': 'CLI', 'me': 7000, 'tc': '3.75'}), ('702111', 0, 26250, {'ter': 'CLI', 'me': 7000, 'tc': '3.75'}),
        ('692111', cv1, 0, {'obj': 'PT-OP001'}), ('211101', 0, cv1, {'obj': 'PT-OP001'}), ('692111', cv2, 0, {'obj': 'PT-OP002'}), ('211101', 0, cv2, {'obj': 'PT-OP002'})])
    assert (cv1, cv2) == (o['Costo de ventas embarque 1 OP-001'], o['Costo de ventas embarque 1 OP-002'])
    k.fin_paso(19, f'Embarque FOB 1 (03/12): venta US$ 7,000 = S/ 26,250; costo OP-001 {cv1:,.2f} (1,000/1,450), OP-002 {cv2:,.2f}')

    # 13. Factura tardía de tejeduría (05/12): S/ 2,500 vs devengo 2,450 → 50 por kg tejidos
    d = k.documento('FC', '2026-12-05', 'compra.comprobante', serie='0003', tercero='TEJ', datos={'devengado': 2450, 'igv': 450, 'total': 2950})
    k.acum('diferencia', d, 'P-001', 'servicio', 50, ('diferencia_factura', d))
    a1 = R2(D(50) * 600 / 950); a2 = R2(D(50) * 220 / 950)
    k.reabrir('OP-001', 'factura tardía de tejeduría'); k.reabrir('OP-002', 'factura tardía de tejeduría')
    k.q("SELECT costo_transferir('diferencia-op','transferencia',%s,%s,'2026-12',%s,%s,%s)",
        (d, k.ev, k.ids['P-001'], k.ids['C-servicio'], Json([{'objeto': str(k.ids['OP-001']), 'importe': str(a1)}, {'objeto': str(k.ids['OP-002']), 'importe': str(a2)}])))
    k.fraccion('dif-primeras:1', d, 'OP-001', 'PT-OP001', D(1450) / D(1500)); k.fraccion('dif-segundas:1', d, 'OP-001', 'SEG-OP001', D(30) / D(50))
    k.fraccion('dif-saldos:1', d, 'OP-001', 'SAL-OP001', 1); k.fraccion('dif-primeras:2', d, 'OP-002', 'PT-OP002', 1)
    dpt = k.q("SELECT sum(importe) FROM movimiento_costo m JOIN operacion_costo oc ON oc.id=m.operacion_id WHERE oc.clave_idempotente=%s AND m.objeto_costo_id=%s", (f'dif-primeras:{d}:1', k.ids['PT-OP001']))
    dseg = k.q("SELECT sum(importe) FROM movimiento_costo m JOIN operacion_costo oc ON oc.id=m.operacion_id WHERE oc.clave_idempotente=%s AND m.objeto_costo_id=%s", (f'dif-segundas:{d}:1', k.ids['SEG-OP001']))
    dsal = D(a1) - dpt - dseg
    cvd1 = R2(dpt * 1000 / 1450)
    op_ref1 = k.ops['costo-venta:1']; op_ref2 = k.ops['costo-venta:2']
    k.q("SELECT costo_salida_importe('dif-vendido:1','venta',%s,%s,'2026-12',%s,%s,%s)", (d, k.ev, k.ids['PT-OP001'], cvd1, op_ref1))
    k.q("SELECT costo_salida_importe('dif-vendido:2','venta',%s,%s,'2026-12',%s,%s,%s)", (d, k.ev, k.ids['PT-OP002'], a2, op_ref2))
    k.cerrar_objeto('OP-001', 'OP-002')
    k.asiento('as-fact-tej', d, 'compra.comprobante', '2026-12-05', 'Factura tejeduría S/ 2,500 + IGV: cancela devengo 2,450; diferencia 50 al costo donde está hoy', [
        ('421101', 2450, 0, {'ter': 'TEJ'}), ('633101', 50, 0, {'cc': 'TEJ'}), ('401111', 450, 0), ('421201', 0, 2950, {'ter': 'TEJ'}),
        ('921101', 50, 0), ('791101', 0, 50), ('231103', 50, 0, {'obj': 'P-001'}), ('713101', 0, 50),
        ('231202', a1, 0, {'obj': 'OP-001'}), ('231202', a2, 0, {'obj': 'OP-002'}), ('231103', 0, a1 + a2, {'obj': 'P-001'}),
        ('211101', dpt, 0, {'obj': 'PT-OP001'}), ('211103', dseg, 0, {'obj': 'SEG-OP001'}), ('211102', dsal, 0, {'obj': 'SAL-OP001'}), ('211101', a2, 0, {'obj': 'PT-OP002'}),
        ('231202', 0, a1, {'obj': 'OP-001'}), ('231202', 0, a2, {'obj': 'OP-002'}), ('713101', a1 + a2, 0), ('711101', 0, a1 + a2),
        ('692111', cvd1, 0, {'obj': 'PT-OP001'}), ('211101', 0, cvd1, {'obj': 'PT-OP001'}), ('692111', a2, 0, {'obj': 'PT-OP002'}), ('211101', 0, a2, {'obj': 'PT-OP002'})])
    for nombre, val in (('Diferencia a OP-001', a1), ('Diferencia a OP-002', a2), ('Diferencia a PT-OP001', dpt), ('Diferencia a segundas', dseg),
                        ('Diferencia a saldos', dsal), ('Diferencia a costo de ventas OP-001', cvd1)):
        assert val == o[nombre], (nombre, val, o[nombre])
    k.fin_paso(20, f'Factura tardía S/ 50 (05/12): P-001 {D(50) - a1 - a2:,.2f} (130 kg); OP-001 {a1:,.2f} → primeras {dpt:,.2f} (vendido {cvd1:,.2f}, queda {dpt - cvd1:,.2f}), '
                   f'segundas {dseg:,.2f}, saldos {dsal:,.2f}; OP-002 {a2:,.2f} → todo a costo de ventas. OP reabiertas con aprobación del gerente')

    # 14. Pérdida anormal (08/12): 10 kg de tela acabada de P-001 dañados por filtración de agua
    d = k.documento('AJ', '2026-12-08', 'inventario.perdida', serie='0002')
    k.inv('perdida', d, 'perdida', 'P001-ACA', origen='MP', cant=10, fecha='2026-12-08')
    baja = k.salida('baja', d, 'P-001', D(10) / D(130), tipo='baja')
    k.asiento('as-perdida', d, 'inventario.perdida', '2026-12-08', 'Pérdida anormal 10 kg tela P-001 (NIC 2.16a): al gasto, sin pasar por 61/71', [
        ('692501', baja, 0, {'obj': 'P-001'}), ('231103', 0, baja, {'obj': 'P-001'})])
    assert baja == o['Pérdida anormal (6925)']
    k.fin_paso(21, f'Pérdida anormal: 10 kg de P-001, S/ {baja:,.2f} a 6925 con abono a 23 (una sola vez)')

    # 15. Cierre de diciembre: reexpresión (TC 3.77) y actualización del VNR (segundas suben a 4.50)
    d = k.documento('AJ', '2026-12-31', 'cierre.reexpresion', 'USD', D('3.77'), serie='0003', datos={'tc_compra': '3.77', 'tc_venta': '3.78'})   # v0.10: TC de cierre de compra (saldos deudores) y de venta (acreedores)
    k.asiento('as-reexp-dic', d, 'cierre.reexpresion', '2026-12-31', 'Reexpresión de cuentas por cobrar US$ 7,000 al TC 3.77', [('121201', 140, 0, {'ter': 'CLI'}), ('776101', 0, 140)])
    k.fin_paso(22, 'Reexpresión al cierre de diciembre (TC 3.77): ganancia S/ 140')
    seg, sal = k.saldo('SEG-OP001'), k.saldo('SAL-OP001')
    req = {'SEG': max(D(0), seg - 30 * D('4.50')), 'SAL': max(D(0), sal - 20 * D('6.00'))}
    aj = {x: req[x] - prov[x] for x in req}
    # v0.10: el módulo publica el ajuste del VNR (aumento de la desvalorización y reversión limitada) en el evento
    d = k.documento('AJ', '2026-12-31', 'cierre.vnr', serie='0004', datos={'desvalorizacion': str(sum(x for x in aj.values() if x > 0)),
                                                                            'reversion': str(-sum(x for x in aj.values() if x < 0))})
    lineas = []
    if aj['SAL'] > 0:
        lineas += [('695201', aj['SAL'], 0), ('292101', 0, aj['SAL'])]
    if aj['SEG'] < 0:   # reversión limitada a la desvalorización registrada (NIC 2.33): 292 / 695 dentro del mismo ejercicio
        lineas += [('292101', -aj['SEG'], 0), ('695201', 0, -aj['SEG'])]
    k.asiento('as-vnr-dic', d, 'cierre.vnr', '2026-12-31', 'Actualización del VNR: segundas a 4.50 (reversión limitada), saldos a 6.00', lineas)
    assert aj['SEG'] == o['Ajuste desvalorización segundas dic'] and aj['SAL'] == o['Ajuste desvalorización saldos dic'], aj
    k.fin_paso(23, f"VNR al 31/12: segundas reversión {-aj['SEG']:,.2f} (≤ {prov['SEG']:,.2f} registrado); saldos +{aj['SAL']:,.2f} por la diferencia de factura")
    k.q("SELECT costo_periodo_cerrar('2026-12')"); k.q("SELECT periodo_cerrar('2026-12')"); k.commit()
    k.conciliar(24, 'Cierre de diciembre: costos y contabilidad')

    # ================================ Enero 2027 ================================
    d = k.documento('FE', '2027-01-10', 'venta.reconocida', 'USD', D('3.80'), serie='0002', tercero='CLI', datos={'total': 2025})
    k.inv('venta:1', d, 'venta', 'PT-001', origen='PT', cant=450, und='NIU', fecha='2027-01-10')
    cv3 = k.salida('costo-venta:1', d, 'PT-OP001', 1)
    k.asiento('as-venta-2', d, 'venta.reconocida', '2027-01-10', 'Exportación FOB 2: 450 OP-001 a US$ 4.50 (TC 3.80)', [
        ('121201', 7695, 0, {'ter': 'CLI', 'me': 2025, 'tc': '3.80'}), ('702111', 0, 7695, {'ter': 'CLI', 'me': 2025, 'tc': '3.80'}),
        ('692111', cv3, 0, {'obj': 'PT-OP001'}), ('211101', 0, cv3, {'obj': 'PT-OP001'})])
    assert cv3 == o['Costo de ventas embarque 2 OP-001'], (cv3, o['Costo de ventas embarque 2 OP-001'])
    k.fin_paso(25, f'Embarque FOB 2 (10/01): US$ 2,025 = S/ 7,695; costo OP-001 {cv3:,.2f} (saldo completo, incluye 9.47 de la diferencia)')
    d = k.documento('CB', '2027-01-15', 'pago.registrado', 'USD', D('3.80'), tercero='CLI', datos={'cobro': 7000, 'documento_cancelado': str(k.ids['FE1'])})   # v0.10: el voucher señala la factura del embarque 1
    k.asiento('as-cobro-1', d, 'pago.registrado', '2027-01-15', 'Cobro embarque 1 al TC 3.80', [
        ('104101', 26600, 0, {'me': 7000, 'tc': '3.80'}), ('121201', 0, 26390, {'ter': 'CLI', 'me': 7000, 'tc': '3.77'}), ('776101', 0, 210)])
    k.fin_paso(26, 'Cobro del embarque 1 (TC 3.80): diferencia de cambio S/ 210')
    # v0.10: la cuenta por cobrar se lleva por documento: la factura del embarque 1 queda en cero en PEN y en US$; la del 2, pendiente
    k.cur.execute("""SELECT l.documento_referencia_id, sum(l.cargo - l.abono), sum(CASE WHEN l.cargo > 0 THEN coalesce(l.importe_me, 0) ELSE -coalesce(l.importe_me, 0) END)
                     FROM asiento_linea l JOIN cuenta c ON c.id = l.cuenta_id WHERE c.codigo = '121201' GROUP BY 1""")
    porfac = {r[0]: (r[1], r[2]) for r in k.cur.fetchall()}; k.c.commit(); k.ctx()
    assert porfac.get(k.ids['FE1']) == (D('0.00'), D('0.00')) and None not in porfac and len(porfac) == 2, porfac
    return k, o


def informe(k, o):
    cur = k.cur; out = []; fallas = []
    m = lambda x: f'{D(x):,.2f}'
    def tabla(cab, filas):
        out.append('| ' + ' | '.join(cab) + ' |'); out.append('|' + '---|' * len(cab))
        for f in filas:
            out.append('| ' + ' | '.join(str(c) for c in f) + ' |')
        out.append('')
    out.append('# Caso integral v0.10 — resultados de la ejecución\n')
    out.append(f'Generado por `caso_integral_v10.py` sobre `DDL_FASE2_v0.10.sql` en PostgreSQL 16, empresa ficticia. Cifras en soles.\n')
    out.append('## 0. Asientos generados por el motor de plantillas frente al oráculo contable (observación 382)\n')
    out.append('Ningún asiento del circuito se registró con líneas escritas: cada uno lo generó `asiento_proyectar` con la plantilla vigente '
               'del tipo de evento y los hechos del evento. Las líneas esperadas son el oráculo; se comparan por cuenta, lado, anexo, centro '
               'de costo y moneda (importe e importe ME).\n')
    tabla(['Paso', 'Líneas del oráculo', 'Líneas generadas', 'Asientos generados', 'Diferencias'], [(n, a, b, c, d) for n, a, b, c, d in k.comparacion])
    cur.execute("SELECT count(*), count(*) FILTER (WHERE plantilla_version_id IS NOT NULL AND clave_idempotente LIKE 'proyeccion:%%') FROM asiento WHERE origen = 'automatico'")
    n_aut, n_proy = cur.fetchone()
    tot_dif = sum(x[4] for x in k.comparacion)
    out.append(f'Asientos automáticos: {n_aut}; generados por el motor: {n_proy}; diferencias con el oráculo: {tot_dif}.\n')
    if tot_dif or n_aut != n_proy:
        fallas.append('motor de plantillas distinto del oráculo')
    out.append('## 1. Pasos y conciliación al cierre de cada paso\n')
    conc = {n: (p, f, x) for n, p, f, x in k.conc}
    tabla(['N.°', 'Paso', 'Periodo', 'Filas conciliadas', 'Diferencias'],
          [(n, t, conc.get(n, ('—',))[0], conc.get(n, ('', '—'))[1], conc.get(n, ('', '', '—'))[2]) for n, t in sorted(k.pasos)])

    out.append('## 2. Comparación con el oráculo independiente\n')
    cur.execute("SELECT o.codigo, coalesce(sum(m.importe) FILTER (WHERE oc.tipo='baja'),0) FROM objeto_costo o LEFT JOIN movimiento_costo m ON m.objeto_costo_id=o.id LEFT JOIN operacion_costo oc ON oc.id=m.operacion_id GROUP BY 1")
    cur.execute("""SELECT c.codigo, sum(l.cargo-l.abono) FROM asiento_linea l JOIN cuenta c ON c.id=l.cuenta_id GROUP BY 1""")
    may = {r[0]: r[1] for r in cur.fetchall()}
    real = {
        'P-001 al cierre': k.saldo('P-001'), 'Segundas al costo': k.saldo('SEG-OP001'), 'Saldos al costo': k.saldo('SAL-OP001'),
        'Provisión 292 al cierre': -may.get('292101', 0), 'Costo de ventas total': may.get('692111', 0), 'Pérdida anormal (6925)': may.get('692501', 0),
        'CIF no absorbidos (6924)': may.get('692401', 0), 'Ventas': -may.get('702111', 0), 'Diferencia de cambio': -may.get('776101', 0),
    }
    filas = []
    for nombre, val in real.items():
        ok = D(val) == o[nombre]
        filas.append((nombre, m(o[nombre]), m(val), 'cuadra' if ok else 'NO CUADRA'))
        if not ok:
            fallas.append(nombre)
    tabla(['Cifra', 'Oráculo', 'Base de datos', 'Resultado'], filas)
    out.append('Además, cada paso comparó con el oráculo sus importes intermedios (costo de corte, total de cada OP, CIF, costo de ventas, reparto de la diferencia, '
               'pérdida y VNR) con `assert`: el caso no termina si alguno difiere.\n')

    out.append('## 3. Reparto de la factura tardía (S/ 50.00) frente a R3\n')
    tabla(['Destino', 'R3 (sobre 1,450 primeras)', 'v0.5 (D-049 reformulada: 1,500 prendas)', 'Cuenta'], [
        ('P-001 (130 kg en proceso)', '6.84', m(o['Diferencia queda en P-001']), '231103'),
        ('Costo de ventas OP-001 (1,000 vendidas)', '21.78', m(o['Diferencia a costo de ventas OP-001']), '692111'),
        ('Terminado OP-001 (450 en almacén)', '9.80', m(o['Diferencia queda en PT-OP001']), '211101'),
        ('Segundas OP-001 (30)', '—', m(o['Diferencia a segundas']), '211103'),
        ('Saldos OP-001 (20)', '—', m(o['Diferencia a saldos']), '211102'),
        ('Costo de ventas OP-002 (500 vendidas)', '11.58', m(o['Diferencia a costo de ventas OP-002']), '692111'),
        ('Total', '50.00', m(sum(o[x] for x in ('Diferencia queda en P-001', 'Diferencia a costo de ventas OP-001', 'Diferencia queda en PT-OP001',
                                            'Diferencia a segundas', 'Diferencia a saldos', 'Diferencia a costo de ventas OP-002'))), '')])
    out.append('La diferencia con R3 (0.73 + 0.32) es consecuencia de la D-049 reformulada aprobada: segundas y saldos son producto principal a costo unitario, '
               'así que la diferencia de OP-001 se reparte entre 1,500 prendas y no entre 1,450. Si el revisor sostiene el reparto sobre 1,450, el cambio es de un '
               'parámetro (fracciones del paso 20); el resto del circuito no cambia.\n')

    out.append('## 4. Balance de comprobación al 15/01/2027\n')
    cur.execute("""SELECT c.codigo, c.nombre, sum(l.cargo), sum(l.abono) FROM asiento_linea l JOIN cuenta c ON c.id=l.cuenta_id GROUP BY 1,2 ORDER BY 1""")
    bc = cur.fetchall(); tc = sum(r[2] for r in bc); ta = sum(r[3] for r in bc)
    tabla(['Cuenta', 'Nombre', 'Cargos', 'Abonos', 'Saldo deudor', 'Saldo acreedor'],
          [(r[0], r[1], m(r[2]), m(r[3]), m(max(r[2] - r[3], 0)), m(max(r[3] - r[2], 0))) for r in bc] + [('', 'Totales', m(tc), m(ta), '', '')])
    if tc != ta:
        fallas.append('balance de comprobación')

    out.append('## 5. Liquidación por objeto de costo (saldo acumulado al cierre de enero)\n')
    cur.execute("SELECT * FROM costo_balance_periodo('2027-01') ORDER BY 1")
    tabla(['Objeto', 'Tipo', 'Saldo inicial', 'Acumulado', 'Recibido', 'Transferido', 'Vendido', 'Bajas', 'Compensado', 'Saldo final'],
          [(r[0], r[1]) + tuple(m(x) for x in r[2:]) for r in cur.fetchall()])

    out.append('## 6. Conciliación final (enero 2027): libro de costos, contabilidad y kárdex\n')
    cur.execute("SELECT control, clave, libro, contabilidad, kardex, diferencia FROM conciliacion('2027-01') ORDER BY 1, 2")
    filas = cur.fetchall()
    tabla(['Control', 'Clave', 'Libro de costos', 'Contabilidad', 'Kárdex', 'Diferencia'],
          [(r[0], r[1], '' if r[2] is None else m(r[2]), m(r[3]), '' if r[4] is None else m(r[4]), m(r[5])) for r in filas])
    if any(r[5] != 0 for r in filas):
        fallas.append('conciliación final')
    por = defaultdict(int)
    for r in filas:
        por[r[0]] += 1
    out.append(f"Filas: {dict(por)}; diferencias distintas de cero: {sum(r[5] != 0 for r in filas)}.\n")

    out.append('## 7. Costos de conversión absorbidos, fuente por fuente (339)\n')
    cur.execute("""SELECT oc.fecha_registro, oc.fuente_tipo, d.serie || '-' || d.numero, o.codigo, c.codigo, m.importe, e.tipo
                   FROM operacion_costo oc JOIN movimiento_costo m ON m.operacion_id = oc.id JOIN objeto_costo o ON o.id = m.objeto_costo_id
                   JOIN componente_costo c ON c.id = m.componente_id JOIN documento d ON d.id = oc.documento_id JOIN evento e ON e.id = oc.evento_id
                   WHERE oc.tipo = 'acumulacion' AND oc.fuente_tipo <> 'consumo' ORDER BY d.fecha_operativa, oc.clave_idempotente""".replace('oc.fecha_registro', 'd.fecha_operativa'))
    fu = cur.fetchall(); tot_fu = sum(r[5] for r in fu)
    tabla(['Fecha', 'Fuente', 'Documento', 'Objeto que la recibe', 'Componente', 'Importe', 'Evento'], [(r[0], r[1], r[2], r[3], r[4], m(r[5]), r[6]) for r in fu] + [('', '', '', '', 'Total', m(tot_fu), '')])
    out.append(f'Total absorbido por fuentes de conversión: S/ {m(tot_fu)} (R3 cita S/ 15,940 para v0.4: servicios 9,830 + mano de obra 4,300 + CIF 1,760 + diferencia 50). '
               f'Cada fila es una operación con fuente única; la conciliación por fuente (sección 6) la cruza con su asiento objeto por objeto.\n')
    if tot_fu != D('15940'):
        fallas.append(f'absorbido {tot_fu} distinto de 15,940')
    cur.execute("""SELECT sum(l.cargo - l.abono) FILTER (WHERE c.codigo LIKE '9%%'), sum(l.cargo - l.abono) FILTER (WHERE c.codigo = '692401'),
                          -sum(l.cargo - l.abono) FILTER (WHERE c.codigo LIKE '79%%'), -sum(l.cargo - l.abono) FILTER (WHERE c.codigo LIKE '71%%')
                   FROM asiento_linea l JOIN cuenta c ON c.id = l.cuenta_id""")
    c9, c6924, c79, c71 = cur.fetchone()
    out.append(f'Destino (332): clase 9 S/ {m(c9)} + no absorbido 6924 S/ {m(c6924)} = cuenta 79 S/ {m(c79)}. La clase 9 recoge solo lo que se capitaliza; '
               f'el no absorbido va directo a 6924 contra 79 y no entra a ningún objeto ni a la 71. Identidad sin doble capitalización: clase 9 = 71 neto '
               f'S/ {m(c71)} = absorbido fuente por fuente S/ {m(tot_fu)}.\n')
    if c9 + c6924 != c79 or not (c9 == c71 == tot_fu):
        fallas.append('clase 9 + 6924 distinta de 79')

    out.append('## 8. Doble capitalización\n')
    cur.execute("""SELECT fuente_tipo, count(*), count(DISTINCT (fuente_tipo, fuente_id)), sum((SELECT sum(importe) FROM movimiento_costo m WHERE m.operacion_id=oc.id))
                   FROM operacion_costo oc WHERE tipo='acumulacion' GROUP BY 1 ORDER BY 1""")
    dc = cur.fetchall()
    tabla(['Fuente', 'Operaciones', 'Fuentes distintas', 'Importe acumulado'], [(r[0], r[1], r[2], m(r[3])) for r in dc])
    if any(r[1] != r[2] for r in dc):
        fallas.append('fuente acumulada dos veces')
    cur.execute("SELECT count(*) FROM movimiento_costo m JOIN componente_costo c ON c.id=m.componente_id WHERE NOT c.capitalizable")
    nc = cur.fetchone()[0]
    out.append(f'Cada fuente económica entra una sola vez al libro (índice único de fuente); movimientos con componentes no capitalizables: {nc}. '
               f'El CIF no absorbido (6924), la pérdida anormal (6925) y la desvalorización (695) no están en ningún objeto: el libro conserva el costo '
               f'y la provisión 292 vive solo en contabilidad (capa financiera, conciliada en la sección 2).\n')

    out.append('## 9. Kárdex de materiales (rubros valorizados en el kárdex)\n')
    cur.execute("""SELECT l.codigo, m.fecha, m.tipo, m.cantidad_base, m.costo_total FROM movimiento_inventario m JOIN lote l ON l.id=m.lote_id
                   WHERE l.valoracion='kardex' ORDER BY l.codigo, m.fecha, CASE m.tipo WHEN 'ingreso' THEN 0 WHEN 'custodia' THEN 1 ELSE 2 END""")
    tabla(['Lote', 'Fecha', 'Tipo', 'Cantidad', 'Costo'], [(r[0], r[1], r[2], f'{r[3]:,.2f}', m(r[4])) for r in cur.fetchall()])
    k.c.commit()
    out.append(f"## Resultado\n\n{'TODO CUADRA' if not fallas else 'FALLAS: ' + ', '.join(fallas)}\n")
    with open(os.path.join(AQUI, '..', 'CASO_INTEGRAL_resultados_v10.md'), 'w') as f:
        f.write('\n'.join(out))
    return fallas


if __name__ == '__main__':
    caso, oraculo = correr()
    caso.ctx()
    f = informe(caso, oraculo)
    print('FALLAS:', f) if f else print(f'OK: {len(caso.pasos)} pasos; asientos del motor = oráculo contable ({sum(x[4] for x in caso.comparacion)} diferencias); conciliación sin diferencias; oráculo coincide')
    sys.exit(1 if f else 0)
