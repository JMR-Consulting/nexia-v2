"""Configura una empresa nueva con el rol dueño del esquema (no el de la aplicación).

Crea empresa, roles con sus permisos, usuarios (clave con crypt), licencia de los módulos de la edición, plan de cuentas de
referencia, periodos del año, centros de costo básicos y el tipo de documento AS (asiento manual). No crea operaciones:
lo demás se registra por la aplicación.

Uso: NEXIA_MIGRACION_URL=... python scripts/configurar_empresa.py --ruc 20... --razon "..." --admin correo --clave-admin ... \
     [--supervisor correo --clave-supervisor ...] [--edicion contable] [--anio 2026]
"""
import argparse
import os
import sys
from datetime import date

import psycopg2
from psycopg2.extras import execute_values

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.contabilidad.eeff import RUBROS_PCGE  # noqa: E402  (D-249)
from plan_pcge_referencia import (ANEXO_ORDEN, AGRUPADORES, AGRUPADORES_FASE3, ARBOL, CUENTAS, CUENTAS_COSTEO, CUENTAS_FASE3,  # noqa: E402
                                  CUENTAS_PCGE, CUENTAS_PLANILLA, MONETARIAS)

ROLES = {
    'administrador': ['seguridad.rol.administrar', 'configuracion.documento.administrar', 'configuracion.periodo.administrar',
                      'contabilidad.plan.administrar', 'contabilidad.plantilla.administrar', 'costos.configuracion.administrar',
                      'nucleo.maestro.administrar', 'nucleo.sire.administrar', 'confeccion.maestro.administrar', 'comercial.pedido.registrar', 'textil.partida.registrar', 'textil.rollo.auditar', 'manufactura.op.registrar',
                      'agro.maestro.administrar', 'agro.recepcion.registrar', 'agro.calidad.registrar', 'agro.liquidacion.registrar', 'ventas.cpe.administrar',
                      'activo_fijo.activo.administrar', 'activo_fijo.depreciacion.registrar', 'transporte.unidad.administrar', 'transporte.viaje.registrar',
                      'estudio.cartera.administrar', 'estudio.declaracion.registrar', 'estudio.clave_sol.administrar', 'compras.orden.registrar', 'compras.recepcion.registrar'],
    'contador': ['documentos.documento.confirmar', 'contabilidad.periodo.cerrar', 'contabilidad.asiento.extornar', 'contabilidad.asiento.registrar',
                 'configuracion.periodo.administrar', 'costos.periodo.cerrar', 'compras.comprobante.registrar', 'ventas.comprobante.registrar',
                 'almacenes.movimiento.registrar', 'costos.objeto.administrar', 'confeccion.orden.registrar', 'confeccion.produccion.registrar',
                 'confeccion.planilla.cerrar', 'comercial.pedido.registrar', 'contabilidad.expediente.registrar', 'textil.partida.registrar', 'textil.rollo.auditar', 'manufactura.op.registrar',
                 'agro.recepcion.registrar', 'agro.calidad.registrar', 'agro.liquidacion.registrar', 'activo_fijo.depreciacion.registrar', 'transporte.viaje.registrar',
                 'estudio.cartera.administrar', 'estudio.declaracion.registrar', 'compras.orden.registrar', 'compras.recepcion.registrar'],
    # D-118: taller. Jefe de taller: órdenes, recepciones, tramos, devoluciones y producción. Digitador: solo producción.
    'jefe_taller': ['confeccion.orden.registrar', 'confeccion.produccion.registrar'],
    'digitador': ['confeccion.produccion.registrar'],
    'supervisor': ['seguridad.rol.administrar', 'configuracion.periodo.reabrir', 'documentos.documento.anular', 'costos.objeto.reabrir',
                   'costos.operacion.compensar', 'documentos.evento.descartar', 'plataforma.licencia.administrar'],
    'consulta': [],
    'visitador': ['visitas_campo.visita.marcar'],   # D-270: auditor o vendedor que sale a visitar talleres o clientes
}


def configurar(conn, ruc, razon, admin, clave_admin, nombre_admin='Administrador', supervisor=None, clave_supervisor=None,
               edicion='contable', anio=None, es_estudio=False):
    """es_estudio (D-230): la edición Contable trae Estudio contable incluido, pero solo se activa si la empresa es un estudio; cualquier otra
    empresa lo puede activar luego en «Módulos contratados» sin costo adicional."""
    anio = anio or date.today().year
    k = conn.cursor()
    k.execute("INSERT INTO empresa (ruc, razon_social) VALUES (%s,%s) RETURNING id", (ruc, razon)); e = k.fetchone()[0]
    roles = {}
    for r, permisos in ROLES.items():
        k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,%s) RETURNING id", (e, r)); roles[r] = k.fetchone()[0]
        for p in permisos:
            k.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (e, roles[r], p))
    def usuario(correo, clave, nombre, rs):
        k.execute("""INSERT INTO usuario (correo, nombre, clave_hash) VALUES (%s,%s,crypt(%s, gen_salt('bf', 10)))
                     ON CONFLICT (correo) DO UPDATE SET nombre = usuario.nombre RETURNING id""", (correo, nombre, clave))
        u = k.fetchone()[0]
        for r in rs:
            k.execute("INSERT INTO usuario_empresa_rol VALUES (%s,%s,%s)", (e, u, roles[r]))
        return u
    usuario(admin, clave_admin, nombre_admin, ['administrador', 'contador'])
    if supervisor:
        usuario(supervisor, clave_supervisor, 'Supervisor', ['supervisor'])
    k.execute("SELECT modulo FROM edicion_modulo WHERE edicion = %s AND incluido", (edicion,))
    for (m,) in k.fetchall():
        if m == 'estudio' and edicion == 'contable' and not es_estudio:
            continue
        # D-123: la edición Confección trae Ventas solo para registrar sus comprobantes (factura del servicio con detracción)
        alcance = 'registro' if (edicion, m) in ALCANCE_REGISTRO else 'completo'
        k.execute("""INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia, alcance)
                     VALUES (%s,%s,%s,'activo',%s,daterange(%s, NULL),%s)""", (e, m, edicion, date(anio, 1, 1), date(anio, 1, 1), alcance))
    plan_de_cuentas(k, e, CUENTAS)
    for mes in range(1, 13):
        p = f'{anio}-{mes:02d}'
        k.execute("INSERT INTO periodo_contable VALUES (%s,%s,'abierto')", (e, p))
        k.execute("INSERT INTO periodo_operativo VALUES (%s,'costos',%s,'abierto')", (e, p))
    for cod, nom, dest in (('ADM', 'Administración', 'administracion'), ('VEN', 'Ventas', 'ventas'), ('PRO', 'Producción', 'produccion')):
        k.execute("INSERT INTO centro_costo (empresa_id, codigo, nombre, destino) VALUES (%s,%s,%s,%s)", (e, cod, nom, dest))
    k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos) VALUES (%s,'AS','contabilidad','{asiento}') RETURNING id", (e,)); t = k.fetchone()[0]
    k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','documentos.documento.confirmar',false)", (e, t))
    k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'confirmado','anulado','documentos.documento.anular',true)", (e, t))
    k.execute("UPDATE tipo_documento SET maquina_publicada = 1 WHERE id = %s", (t,))
    completar(conn, e)
    return e


# Plantillas iniciales de Contabilidad (configuración de referencia; el contador las revisa, P-23). Cada línea:
# (lado, regla_cuenta, cuenta_fija, regla_importe, hecho, dato, filtro_signo, regla_centro_costo, centro_costo_codigo)
PLANTILLAS = {
    'contabilidad.reexpresion': [('cargo', 'cuenta_hecho', None, 'tc_diferencia', 'reexpresion', None, 'positivo', None, None),
                                 ('abono', 'fija', '776101', 'tc_diferencia', 'reexpresion', None, 'positivo', None, None),
                                 ('abono', 'cuenta_hecho', None, 'tc_diferencia', 'reexpresion', None, 'negativo', None, None),
                                 ('cargo', 'fija', '676101', 'tc_diferencia', 'reexpresion', None, 'negativo', None, None)],
    'contabilidad.servicio_por_pagar': [('cargo', 'fija', '639101', 'dato', 'dato', 'base', None, 'fijo', 'ADM'),
                                        ('cargo', 'fija', '401111', 'dato', 'dato', 'igv', None, None, None),
                                        ('abono', 'fija', '421201', 'dato', 'dato', 'total', None, None, None)],
}

# Compras (contrato v0.2 §4.1, validado por Pablo, P-55). Datos por línea: base (cuenta de compra del rubro), base_bien (existencia
# y variación del rubro con almacén), base_destino (cuenta de destino del centro de costo contra 791101), total_linea (boleta).
def _L(lado, regla, dato, cc=None, fija=None):
    return (lado, regla, fija, 'dato', 'linea', dato, None, cc, None)


def _D(lado, fija, dato):
    return (lado, 'fija', fija, 'dato', 'dato', dato, None, None, None)


_DESTINOS = [_L('cargo', 'rubro_existencia', 'base_bien'), _L('abono', 'rubro_variacion', 'base_bien'),
             _L('cargo', 'centro_costo_destino', 'base_destino', 'linea'), _L('abono', 'fija', 'base_destino', fija='791101')]
PLANTILLAS_COMPRAS = {
    'compras.factura': [_L('cargo', 'rubro_compra', 'base', 'linea'), _D('cargo', '401111', 'igv'), _D('abono', '421201', 'total'),
                        _D('cargo', '401131', 'percepcion'), _D('abono', '421201', 'percepcion')] + _DESTINOS,
    # D-235: recepción contra la orden de compra: compra del rubro contra facturas no emitidas, y existencia contra variación
    'compras.recepcion': [_L('cargo', 'rubro_compra', 'base', 'linea'), _D('abono', '421101', 'total')] + _DESTINOS[:2],
    'compras.nota_debito': [_L('cargo', 'rubro_compra', 'base', 'linea'), _D('cargo', '401111', 'igv'), _D('abono', '421201', 'total')] + _DESTINOS,
    'compras.boleta': [_L('cargo', 'rubro_compra', 'total_linea', 'linea'), _D('abono', '421201', 'total')] + _DESTINOS,
    'compras.honorarios': [_L('cargo', 'rubro_compra', 'base', 'linea'), _D('abono', '401721', 'retencion_cuarta'), _D('abono', '424101', 'neto')]
                          + _DESTINOS[2:],
    'compras.nota_credito': [_D('cargo', '421201', 'total'), _L('abono', 'rubro_compra', 'base', 'linea'), _D('abono', '401111', 'igv'),
                             _L('abono', 'rubro_existencia', 'base_bien'), _L('cargo', 'rubro_variacion', 'base_bien'),
                             _L('abono', 'centro_costo_destino', 'base_destino', 'linea'), _L('cargo', 'fija', 'base_destino', fija='791101')],
}
# Tipos de documento de compras: código interno -> (tipo SUNAT de la tabla 10, evento al confirmar)
TIPOS_COMPRA = {'FC': ('01', 'compras.factura'), 'RH': ('02', 'compras.honorarios'), 'BC': ('03', 'compras.boleta'),
                'NCC': ('07', 'compras.nota_credito'), 'NDC': ('08', 'compras.nota_debito')}

# Ventas (contrato v0.2 §4.2, validado por Pablo, P-55; D-107). Ingreso por línea a la cuenta de venta del rubro; notas por concepto.
PLANTILLAS_VENTAS = {
    'ventas.factura': [_D('cargo', '121201', 'total'), _D('abono', '401111', 'igv'), _L('abono', 'rubro_venta', 'base', 'linea')],
    'ventas.boleta': [_D('cargo', '121201', 'total'), _D('abono', '401111', 'igv'), _L('abono', 'rubro_venta', 'base', 'linea')],
    'ventas.nota_credito': [_D('cargo', '709101', 'base_devolucion'), _D('cargo', '706101', 'base_descuento'), _D('cargo', '401111', 'igv'),
                            _D('abono', '121201', 'total')],
    'ventas.nota_debito': [_D('cargo', '121201', 'total'), _D('abono', '401111', 'igv'), _L('abono', 'rubro_venta', 'base', 'linea'),
                           _D('abono', '772101', 'base_interes'), _D('abono', '759101', 'base_otros')],
}
# Kárdex (D-108): el costo de la venta sale del kárdex contra la existencia del rubro; la salida a una orden o proyecto (D-109)
# va al consumo del rubro con el centro de costo de la orden y a su destino 9x contra 791101.
def _K(lado, regla, tipo, cc=None, fija=None):
    return (lado, regla, fija, 'costo', 'kardex', None, None, cc, None, [tipo])


_COSTO_VENTA = [_K('cargo', 'rubro_costo_venta', 'venta'), _K('abono', 'rubro_existencia', 'venta')]
for _t in ('ventas.factura', 'ventas.boleta'):
    PLANTILLAS_VENTAS[_t] = PLANTILLAS_VENTAS[_t] + _COSTO_VENTA
# D-111: la devolución de una venta reingresa el bien al costo con que salió y extorna su costo de ventas
PLANTILLAS_VENTAS['ventas.nota_credito'] = PLANTILLAS_VENTAS['ventas.nota_credito'] + [_K('cargo', 'rubro_existencia', 'ingreso'),
                                                                                         _K('abono', 'rubro_costo_venta', 'ingreso')]
# D-248: la comunicación de baja aceptada revierte el comprobante con el asiento espejo del suyo (cargo y abono invertidos); en la
# factura, el bien reingresa al almacén al costo con que salió y se extorna su costo de ventas, como en la devolución (D-111)
_ESPEJO = lambda lineas: [('abono' if x[0] == 'cargo' else 'cargo', *x[1:]) for x in lineas if x[4] != 'kardex']
PLANTILLAS_VENTAS['ventas.baja_factura'] = _ESPEJO(PLANTILLAS_VENTAS['ventas.factura']) + [_K('cargo', 'rubro_existencia', 'ingreso'),
                                                                                          _K('abono', 'rubro_costo_venta', 'ingreso')]
PLANTILLAS_VENTAS['ventas.baja_nota_credito'] = _ESPEJO(PLANTILLAS_VENTAS['ventas.nota_credito'])
PLANTILLAS_VENTAS['ventas.baja_nota_debito'] = _ESPEJO(PLANTILLAS_VENTAS['ventas.nota_debito'])
PLANTILLAS_ALMACENES = {
    'almacenes.salida': [_K('cargo', 'rubro_consumo', 'consumo', 'objeto_costo'), _K('abono', 'rubro_existencia', 'consumo'),
                         _K('cargo', 'centro_costo_destino', 'consumo', 'objeto_costo'), _K('abono', 'fija', 'consumo', fija='791101')],
    # D-197 (confirmado por Pablo, P-97): inventario físico; el faltante a otros gastos de gestión y el sobrante a otros ingresos de gestión
    'almacenes.inventario': [_K('cargo', 'fija', 'ajuste_menos', fija='659901'), _K('abono', 'rubro_existencia', 'ajuste_menos'),
                             _K('cargo', 'rubro_existencia', 'ajuste_mas'), _K('abono', 'fija', 'ajuste_mas', fija='759902')],
}
# D-124 (P-69, opción B): destino mensual del costo de las órdenes contra 791101. La MOD imputada (tarifa × cargas) a 923101 y el
# CIF repartido a 924101, ambos con la orden como anexo; el CIF fijo no absorbido (baja, NIC 2 p. 13) a 925101.
def _C(lado, tipo, fija, signo=None):
    return (lado, 'fija', fija, 'costo', 'costo', None, signo, None, None, [tipo])


# D-154: la tela acabada propia de la partida entra a la existencia de su rubro (24, Pablo 30/11) contra la variación de la producción
# almacenada; cuando va a producción sale de la 24 con el vale de salida de Almacenes.
# Agroexportación (D-180): liquidación al productor. Con factura, como la compra; con liquidación de compra, la empresa retiene el IGV
# (401113) y lo paga a SUNAT: al productor se le debe el total menos ese IGV.
PLANTILLAS_AGRO = {
    'agro.liquidacion': [_L('cargo', 'rubro_compra', 'base'), _D('cargo', '401111', 'igv'), _D('abono', '421201', 'total')] + _DESTINOS[:2],
    'agro.liquidacion_compra': [_L('cargo', 'rubro_compra', 'base'), _D('cargo', '401111', 'igv'), _D('abono', '401113', 'igv_retenido'),
                                _D('abono', '421201', 'neto')] + _DESTINOS[:2],
    # D-184: el producto sale del kárdex a la orden de proceso como un vale; las cajas entran a la 21 contra la 711101 y el descarte vendible a
    # su valor neto de realización a la 22 contra la 712101
    'agro.consumo_producto': PLANTILLAS_ALMACENES['almacenes.salida'],
    'agro.ingreso_cajas': [_K('cargo', 'rubro_existencia', 'ingreso'), _K('abono', 'fija', 'ingreso', fija='711101')],
    'agro.ingreso_descarte': [_K('cargo', 'rubro_existencia', 'ingreso'), _K('abono', 'fija', 'ingreso', fija='712101')],
    # D-189 (NIC 41, párrafos 13 y 28): la cosecha propia entra al kárdex a su valor razonable menos costos de venta contra la ganancia por
    # medición (cuenta de referencia, P-94)
    # D-190 (cuentas de Pablo, 07/12): la cosecha propia entra a la 241101 a valor razonable; sale de la 23 o la 35 el costo de la campaña y
    # la diferencia va a la 762201. Al cierre de mes, la campaña en curso pasa a la 231101 o la 352101 contra la 713101; el costo posterior a la
    # última cosecha sale al cerrarla contra la 762201. La fruta propia sale al proceso desde la 241101.
    # D-213: la cuenta de cada clase de cultivo es de la plantilla (cultivo transitorio 231101, plantación permanente 352201)
    'agro.cosecha': [_K('cargo', 'fija', 'ingreso', fija='241101'), _L('abono', 'fija', 'costo_transitorio', fija='231101'),
                     _L('abono', 'fija', 'costo_permanente', fija='352201'), _L('abono', 'fija', 'ganancia', fija='762201'),
                     _L('cargo', 'fija', 'perdida', fija='762201')],
    'agro.campana_proceso': [_L('cargo', 'fija', 'sube_transitorio', fija='231101'), _L('cargo', 'fija', 'sube_permanente', fija='352201'),
                             _L('abono', 'fija', 'sube_transitorio', fija='713101'), _L('abono', 'fija', 'sube_permanente', fija='713101'),
                             _L('abono', 'fija', 'baja_transitorio', fija='231101'), _L('abono', 'fija', 'baja_permanente', fija='352201'),
                             _L('cargo', 'fija', 'baja_transitorio', fija='713101'), _L('cargo', 'fija', 'baja_permanente', fija='713101')],
    'agro.ajuste_campana': [_L('cargo', 'fija', 'costo_transitorio', fija='762201'), _L('cargo', 'fija', 'costo_permanente', fija='762201'),
                            _L('abono', 'fija', 'costo_transitorio', fija='231101'), _L('abono', 'fija', 'costo_permanente', fija='352201')],
    'agro.consumo_propio': [_K('cargo', 'rubro_consumo', 'consumo', 'objeto_costo'), _K('abono', 'fija', 'consumo', fija='241101'),
                            _K('cargo', 'centro_costo_destino', 'consumo', 'objeto_costo'), _K('abono', 'fija', 'consumo', fija='791101')],
    # D-197 (confirmado por Pablo, P-97): inventario físico; el faltante a otros gastos de gestión y el sobrante a otros ingresos de gestión
    'almacenes.inventario': [_K('cargo', 'fija', 'ajuste_menos', fija='659901'), _K('abono', 'rubro_existencia', 'ajuste_menos'),
                             _K('cargo', 'rubro_existencia', 'ajuste_mas'), _K('abono', 'fija', 'ajuste_mas', fija='759902')],
}
PLANTILLAS_TEXTIL = {'textil.ingreso_tela': [_K('cargo', 'rubro_existencia', 'ingreso'), _K('abono', 'fija', 'ingreso', fija='711101')],
                     # D-162: la tela que el almacén atiende al corte se consume en la OP, igual que un vale de salida
                     'manufactura.atencion_tela': PLANTILLAS_ALMACENES['almacenes.salida'],
                     # D-163: la prenda buena de la OP liquidada entra a la 21 a su costo real contra la variación de productos terminados
                     'manufactura.ingreso_producto': [_K('cargo', 'rubro_existencia', 'ingreso'), _K('abono', 'fija', 'ingreso', fija='711101')],
                     # D-164 (P-89): la devolución de primera extorna el vale de tela a su costo; el desperdicio vendible entra a la 22 contra la
                     # variación de desechos y desperdicios. En ambos la OP baja su costo y la 92 baja contra la 79 por el mismo importe.
                     'manufactura.devolucion_tela': [_K('cargo', 'rubro_existencia', 'ingreso'), _K('abono', 'rubro_consumo', 'ingreso', 'objeto_costo'),
                                                     _K('abono', 'centro_costo_destino', 'ingreso', 'objeto_costo'), _K('cargo', 'fija', 'ingreso', fija='791101')],
                     # D-171 (P-91): la 23 de cada OP (anexo la OP) sube o baja hasta su costo acumulado, contra la 713101; la cuenta de cada
                     # etapa es de la plantilla (D-213: corte 231201, proceso 231202)
                     'manufactura.proceso': [_L('cargo', 'fija', 'sube_corte', fija='231201'), _L('cargo', 'fija', 'sube_proceso', fija='231202'),
                                             _L('abono', 'fija', 'sube_corte', fija='713101'), _L('abono', 'fija', 'sube_proceso', fija='713101'),
                                             _L('abono', 'fija', 'baja_corte', fija='231201'), _L('abono', 'fija', 'baja_proceso', fija='231202'),
                                             _L('cargo', 'fija', 'baja_corte', fija='713101'), _L('cargo', 'fija', 'baja_proceso', fija='713101')],
                     'manufactura.desperdicio': [_K('cargo', 'rubro_existencia', 'ingreso'), _K('abono', 'fija', 'ingreso', fija='712101'),
                                                 _K('abono', 'centro_costo_destino', 'ingreso', 'objeto_costo'), _K('cargo', 'fija', 'ingreso', fija='791101')]}
PLANTILLAS_COSTEO = {
    'confeccion.mano_obra': [_C('cargo', 'acumulacion', '923101'), _C('abono', 'acumulacion', '791101')],
    'costos.distribucion': [_C('cargo', 'distribucion', '924101', 'positivo'), _C('abono', 'distribucion', '791101', 'positivo'),
                            _C('cargo', 'baja', '925101'), _C('abono', 'baja', '791101')],
    # D-208: provisión del drawback al numerar la solicitud y su ajuste cuando SUNAT aprueba menos o rechaza
    'comercial.drawback': [_D('cargo', '169902', 'restitucion'), _D('abono', '759903', 'restitucion')],
    'comercial.drawback_ajuste': [_D('cargo', '759903', 'menor'), _D('abono', '169902', 'menor')],
    # D-207: el CIF de las unidades repartido a los viajes por km (absorbido) o como gasto del periodo (unidad sin recorrido);
    # D-212 (P-101): lo absorbido es costo del servicio de transporte, 693211
    'transporte.liquidacion': [_C('cargo', 'distribucion', '693211', 'positivo'), _C('abono', 'distribucion', '791101', 'positivo'),
                               _C('cargo', 'baja', '925101'), _C('abono', 'baja', '791101')],
}
# D-127 (contrato de Compras y Ventas v0.2 §4.3, validado por Pablo, P-55): cobros y pagos que cancelan un comprobante a su valor en
# libros; la caja o el banco y la cuenta de detracciones (107101) son las cuentas contables que publica Tesorería (cuenta_banco,
# cuenta_detraccion); la diferencia de cambio cuadra el asiento.
def _T(lado, regla, dato, fija=None, importe='dato', hecho='dato'):
    return (lado, regla, fija, importe, hecho, dato, None, None, None)


_DIFERENCIA = [_T('cargo', 'fija', None, '676101', 'diferencia', 'calculo'), _T('abono', 'fija', None, '776101', 'diferencia', 'calculo')]
# D-235, D-237 (P-109): factura contra la orden de compra. Lo recibido sale de la 421101 a su valor en libros, al tipo de cambio de la
# recepción (NIC 21 párr. 23; LIR art. 61), y la diferencia de cambio va a 676101 / 776101. La diferencia de precio con la orden pasa
# por la compra del rubro y ajusta el inventario por lo que sigue en el almacén (20 / 61) y el costo de ventas por lo que ya salió
# (69 / 61), según los ajustes de precio que registra el kárdex (NIC 2 párr. 10-11 y 34; LIR art. 20)
PLANTILLAS_COMPRAS['compras.factura_orden'] = ([_L('cargo', 'rubro_compra', 'base', 'linea'), _D('cargo', '401111', 'igv'), _D('abono', '421201', 'total'),
                                             _D('cargo', '401131', 'percepcion'), _D('abono', '421201', 'percepcion'),
                                             _T('cargo', 'fija', 'recibido', '421101', 'valor_libros'), _L('abono', 'rubro_compra', 'base_menor', 'linea')] + _DESTINOS
                                            + [_K('cargo', 'rubro_existencia', 'precio_mas'), _K('abono', 'rubro_variacion', 'precio_mas'),
                                               _K('cargo', 'rubro_variacion', 'precio_menos'), _K('abono', 'rubro_existencia', 'precio_menos'),
                                               _K('cargo', 'rubro_costo_venta', 'precio_costo'), _K('abono', 'rubro_variacion', 'precio_costo'),
                                               _K('cargo', 'rubro_variacion', 'precio_costo_menos'), _K('abono', 'rubro_costo_venta', 'precio_costo_menos')] + _DIFERENCIA)
# D-239 (P-110): nota de crédito por descuento o rebaja de un bien que entró al almacén: la 20 baja según el kárdex (lo que sigue en el
# almacén) y el costo de ventas por lo que ya salió (NIC 2 párr. 11 y 34; LIR art. 20)
PLANTILLAS_COMPRAS['compras.nota_credito_precio'] = (PLANTILLAS_COMPRAS['compras.nota_credito']
                                                      + [_K('cargo', 'rubro_variacion', 'precio_menos'), _K('abono', 'rubro_existencia', 'precio_menos'),
                                                         _K('cargo', 'rubro_variacion', 'precio_costo_menos'), _K('abono', 'rubro_costo_venta', 'precio_costo_menos')])
PLANTILLAS_TESORERIA = {
    # D-255: la percepción cobrada como agente de percepción va a 401132 (IGV - percepciones por pagar), incluida en el banco
    'tesoreria.cobro': [_T('cargo', 'cuenta_dato', 'banco'), _T('cargo', 'cuenta_dato', 'detraccion'), _T('cargo', 'fija', 'retencion', '401141'),
                        _T('abono', 'fija', 'cancelado', '121201', 'valor_libros'), _T('abono', 'fija', 'percepcion', '401132')] + _DIFERENCIA,
    # D-208: el abono en cuenta del drawback cancela la cuenta por cobrar a SUNAT
    'tesoreria.cobro_drawback': [_T('cargo', 'cuenta_dato', 'banco'), _T('abono', 'fija', 'cancelado', '169902', 'valor_libros')] + _DIFERENCIA,
    'tesoreria.pago': [_T('cargo', 'fija', 'cancelado', '421201', 'valor_libros'), _T('abono', 'cuenta_dato', 'banco'),
                       _T('abono', 'fija', 'retencion', '401141')] + _DIFERENCIA,
    'tesoreria.pago_honorarios': [_T('cargo', 'fija', 'cancelado', '424101', 'valor_libros'), _T('abono', 'cuenta_dato', 'banco')] + _DIFERENCIA,
    # D-130: pago del neto de la planilla, del destajo o adelanto del taller y del destajo con recibo simple
    'tesoreria.pago_remuneracion': [_T('cargo', 'fija', 'cancelado', '411101', 'valor_libros'), _T('abono', 'cuenta_dato', 'banco')],
    'tesoreria.pago_destajo': [_T('cargo', 'fija', 'cancelado', '141201'), _T('abono', 'cuenta_dato', 'banco')],
    'tesoreria.pago_gratificacion': [_T('cargo', 'fija', 'cancelado', '411401'), _T('abono', 'cuenta_dato', 'banco')],
    'tesoreria.pago_cts': [_T('cargo', 'fija', 'cancelado', '415101'), _T('abono', 'cuenta_dato', 'banco')],
    'tesoreria.pago_recibo': [_T('cargo', 'fija', 'cancelado', '469905', 'valor_libros'), _T('abono', 'cuenta_dato', 'banco')],
    # D-203 (cuentas por confirmar, P-98): comisiones y portes, ITF e intereses del banco registrados desde la conciliación bancaria
    # D-204 (Pablo, 10/12): la comisión está gravada con IGV; el IGV va a 401111 como crédito fiscal
    # D-213 (P-98): sin factura del banco, la comisión va entera al gasto (sin crédito fiscal); con factura se registra en Compras
    'tesoreria.cargo_banco': [_T('cargo', 'fija', 'comision', '639102'), _T('cargo', 'fija', 'itf', '641201'),
                              _T('cargo', 'fija', 'interes', '673111'), _T('abono', 'cuenta_dato', 'banco')] + _DIFERENCIA,   # redondeo al pasar a soles
    'tesoreria.abono_banco': [_T('cargo', 'cuenta_dato', 'banco'), _T('abono', 'fija', 'interes', '772201')],
    # D-232 (cuentas confirmadas por Pablo, P-107): pago de tributos; cada concepto carga su tributo por pagar con el importe del libro y lo
    # pagado sale del banco; D-233: SUNAT cobra en soles enteros y la diferencia va a 659902 (se pagó más) o 759904 (se pagó menos)
    'tesoreria.pago_tributo': [_T('cargo', 'fija', 'igv', '401111'), _T('cargo', 'fija', 'renta_tercera', '401711'),
                               _T('cargo', 'fija', 'renta_cuarta', '401721'), _T('cargo', 'fija', 'renta_quinta', '401731'),
                               _T('cargo', 'fija', 'essalud', '403101'), _T('cargo', 'fija', 'onp', '403201'),
                               _T('cargo', 'fija', 'redondeo_gasto', '659902'), _T('abono', 'fija', 'redondeo_ingreso', '759904'),
                               _T('abono', 'cuenta_dato', 'banco')],
}
# D-259 (Pablo, 26/12): Caja del negocio. Lo que entra en efectivo va a la caja y lo que entra por Yape o Plin al banco; la venta va a la
# venta de mercaderías local (puesto, bodega) o a servicios prestados a clientes varios (barbería), según el giro del negocio
PLANTILLAS_CAJA_NEGOCIO = {
    'caja_negocio.venta': [_T('cargo', 'fija', 'efectivo', '101101'), _T('cargo', 'fija', 'billetera', '104101'),
                           _T('abono', 'fija', 'mercaderia', '701201'), _T('abono', 'fija', 'servicio', '703203')],
    'caja_negocio.venta_anulada': [_T('cargo', 'fija', 'mercaderia', '701201'), _T('cargo', 'fija', 'servicio', '703203'),
                                   _T('abono', 'fija', 'efectivo', '101101'), _T('abono', 'fija', 'billetera', '104101')],
}
# D-260 (Pablo, 26/12, P-121 a): Cobranza de cuotas. El cobro entra a la caja (efectivo) o al banco (Yape o Plin) contra 759101
PLANTILLAS_COBRANZA_CUOTAS = {
    'cobranza_cuotas.cobro': [_T('cargo', 'fija', 'efectivo', '101101'), _T('cargo', 'fija', 'billetera', '104101'), _T('abono', 'fija', 'cuota', '759101')],
    'cobranza_cuotas.cobro_anulado': [_T('cargo', 'fija', 'cuota', '759101'), _T('abono', 'fija', 'efectivo', '101101'), _T('abono', 'fija', 'billetera', '104101')],
}
# D-264: Mi Puesto. El cierre del día entra a caja (efectivo) y banco (Yape o Plin) contra la venta: 701201 si revende (pollería, carnes,
# verduras, frutas, abarrotes, especería, bazar) o 702201 si elabora (menú y juguería, P-122)
PLANTILLAS_MI_PUESTO = {
    'mi_puesto.cierre': [_T('cargo', 'fija', 'efectivo', '101101'), _T('cargo', 'fija', 'billetera', '104101'),
                         _T('abono', 'fija', 'mercaderia', '701201'), _T('abono', 'fija', 'elaborado', '702201')],
    'mi_puesto.cierre_anulado': [_T('cargo', 'fija', 'mercaderia', '701201'), _T('cargo', 'fija', 'elaborado', '702201'),
                                 _T('abono', 'fija', 'efectivo', '101101'), _T('abono', 'fija', 'billetera', '104101')],
}
TIPOS_TESORERIA = ('COB', 'PAG', 'MBA', 'CIN', 'TRI')   # D-203: MBA, cargo o abono del banco sin comprobante; D-224: CIN, cartera inicial al corte; D-232: TRI, pago de tributos


# D-128 (contrato de Planillas v0.1 §4): asiento de la planilla mensual por trabajador (línea con su centro y su anexo).
def _P(lado, cuenta, dato, regla='fija', cc=False):
    return (lado, regla, cuenta if regla == 'fija' else None, 'dato', 'linea', dato, None, 'linea' if lado == 'cargo' or cc else None, None)


def _B(lado, cuenta, dato):
    """Línea de una cuenta de balance, sin centro de costo."""
    return (lado, 'fija', cuenta, 'dato', 'linea', dato, None, None, None)


# D-205: depreciación del activo fijo; el gasto por cuenta y centro de costo (y su destino) contra la depreciación acumulada, y su reversión
PLANTILLAS_ACTIVO_FIJO = {
    'activo_fijo.depreciacion': [_L('cargo', 'cuenta_hecho', 'gasto', 'linea'), _L('abono', 'cuenta_hecho', 'acumulada'),
                                 _L('cargo', 'centro_costo_destino', 'base_destino', 'linea'), _L('abono', 'fija', 'base_destino', fija='791101')],
    'activo_fijo.depreciacion_anulada': [_L('cargo', 'cuenta_hecho', 'acumulada'), _L('abono', 'cuenta_hecho', 'gasto', 'linea'),
                                         _L('cargo', 'fija', 'base_destino', fija='791101'), _L('abono', 'centro_costo_destino', 'base_destino', 'linea')],
    # D-206: baja o venta del bien; cargo depreciación acumulada (39) y costo neto de enajenación (655141), abono costo (33)
    'activo_fijo.retiro': [_L('cargo', 'cuenta_hecho', 'acumulada'), _D('cargo', '655141', 'valor_neto'), _L('abono', 'cuenta_hecho', 'costo')],
}
# D-205: clases de activo de referencia (cuenta del bien, depreciación acumulada, gasto, método, vida útil en meses, tasa tributaria máxima anual)
CLASES_ACTIVO = [('TER', 'Terrenos', '331101', None, None, None, None, None),
                 ('EDI', 'Edificaciones', '332101', '395121', '683121', 'linea_recta', 240, 5),
                 ('MAQ', 'Maquinaria y equipo', '333101', '395131', '683131', 'linea_recta', 120, 10),
                 ('VEH', 'Unidades de transporte', '334101', '395141', '683141', 'linea_recta', 60, 20),
                 ('MUE', 'Muebles y enseres', '335101', '395151', '683151', 'linea_recta', 120, 10),
                 ('CMP', 'Equipos de cómputo', '336101', '395161', '683161', 'linea_recta', 48, 25),
                 ('EQD', 'Equipos diversos', '336901', '395161', '683161', 'linea_recta', 120, 10),
                 # D-220: por sector (cuentas confirmadas por Pablo); método de unidades de producción
                 ('AVE', 'Aves de postura', '351111', '398111', '685111', 'unidades', 18, 25, 'semana'),
                 ('MIN', 'Desarrollo minero', '344201', '396101', '686141', 'unidades', 120, 10, 'tonelada')]
PLANTILLAS_PLANILLAS = {
    # D-193: remuneración, EsSalud y CTS por área del centro de costo (administración, ventas, planta), como el plan de Pablo
    'planillas.planilla': [_P('cargo', '621101', 'remuneracion'), _P('cargo', '621102', 'remuneracion_ventas'), _P('cargo', '621103', 'remuneracion_planta'),
                           _P('cargo', '627101', 'essalud_adm'), _P('cargo', '627102', 'essalud_planta'), _P('cargo', '627101', 'sis'), _P('cargo', '621401', 'gratificacion'),
                           _P('cargo', '629101', 'cts_adm'), _P('cargo', '629102', 'cts_planta'), _P('cargo', '621501', 'vacaciones'), _P('cargo', None, 'destino', 'centro_costo_destino'),
                           _P('abono', '411101', 'neto'), _P('abono', '403201', 'onp'), _P('abono', '417101', 'afp'), _P('abono', '401731', 'quinta'),
                           _P('abono', '141201', 'adelantos'), _P('abono', '403101', 'essalud'), _P('abono', '403901', 'sis'), _P('abono', '411401', 'gratificacion'),
                           _P('abono', '415101', 'cts'), _P('abono', '411501', 'vacaciones'), _P('abono', '791101', 'destino'),
                           # D-130: destajo: descuentos por defectos como recupero y lo que falta retener, por cobrar al trabajador
                           _P('abono', '759901', 'defectos'), ('cargo', 'fija', '141201', 'dato', 'linea', 'por_retener', None, None, None),
                           # D-134: régimen agrario: gratificación y CTS prorrateadas del mes y BETA
                           _P('cargo', '621401', 'grati_pagada'), _P('cargo', '629101', 'cts_pagada'), _P('cargo', '622101', 'beta'),
                           # D-140: remuneración vacacional del mes contra la provisión
                           _B('cargo', '411501', 'vacaciones_gozadas'),
                           # D-142: crédito EPS, del aporte a EsSalud a la EPS
                           _B('cargo', '403101', 'credito_eps'), _B('abono', '469904', 'credito_eps'),
                           # D-188: subsidio de EsSalud pagado en la planilla, por cobrar a EsSalud (cuenta de referencia, P-95)
                           _B('cargo', '169901', 'subsidio')],
    # D-133: planilla semanal de construcción civil por obra (línea por obrero, con el centro de costo de la obra)
    'planillas.construccion': [_P('cargo', '621103', 'remuneracion'), _P('cargo', '621901', 'movilidad'), _P('cargo', '627102', 'essalud'),
                               _P('cargo', '627901', 'capacitacion'), _P('cargo', '621401', 'gratificacion'), _P('cargo', '629102', 'cts'),
                               _P('cargo', '621501', 'vacaciones'), _P('cargo', None, 'destino', 'centro_costo_destino'),
                               _P('abono', '411101', 'neto'), _P('abono', '403201', 'onp'), _P('abono', '417101', 'afp'), _P('abono', '469902', 'conafovicer'),
                               _P('abono', '403101', 'essalud'), _P('abono', '469903', 'capacitacion'), _P('abono', '411401', 'gratificacion'),
                               _P('abono', '415101', 'cts'), _P('abono', '411501', 'vacaciones'), _P('abono', '791101', 'destino'),
                               _P('abono', '401731', 'quinta'),   # D-141: renta de 5.ª de la semana
                               _P('cargo', '621901', 'asfalto'),   # D-142: asfalto caliente, condición de trabajo
                               _P('cargo', '622102', 'escolaridad')],   # D-221: asignación por escolaridad
    # D-136: ajuste de la provisión al importe real de la gratificación y de la CTS del semestre
    'planillas.gratificacion': [_P('cargo', '621401', 'ajuste_mas'), _P('abono', '411401', 'ajuste_mas'), _P('cargo', '411401', 'ajuste_menos'),
                                ('abono', 'fija', '621401', 'dato', 'linea', 'ajuste_menos', None, 'linea', None)],
    'planillas.cts': [_P('cargo', '629101', 'ajuste_mas'), _P('abono', '415101', 'ajuste_mas'), _P('cargo', '415101', 'ajuste_menos'),
                      ('abono', 'fija', '629101', 'dato', 'linea', 'ajuste_menos', None, 'linea', None)],
    # D-137: liquidación de beneficios sociales: aplica lo que queda de cada provisión, ajusta la diferencia contra el gasto y lleva el total a 411101
    'planillas.liquidacion': [_P('cargo', '621401', 'grati_mas'), _P('abono', '411401', 'grati_mas'), _B('cargo', '411401', 'grati_menos'), _P('abono', '621401', 'grati_menos', cc=True),
                              _P('cargo', '629101', 'cts_mas'), _P('abono', '415101', 'cts_mas'), _B('cargo', '415101', 'cts_menos'), _P('abono', '629101', 'cts_menos', cc=True),
                              _P('cargo', '621501', 'vac_mas'), _P('abono', '411501', 'vac_mas'), _B('cargo', '411501', 'vac_menos'), _P('abono', '621501', 'vac_menos', cc=True),
                              _B('cargo', '411401', 'gratificacion'), _B('cargo', '415101', 'cts'), _B('cargo', '411501', 'vacaciones'),
                              # D-139: indemnizaciones, EsSalud sobre las vacaciones y retenciones; el neto a 411101
                              _P('cargo', '622901', 'indemnizaciones'), _P('cargo', '627101', 'essalud'), _P('abono', '403101', 'essalud'),
                              _P('abono', '403201', 'onp'), _P('abono', '417101', 'afp'), _P('abono', '401731', 'quinta'), _P('abono', '411101', 'total')],
    # D-130: destajo con recibo simple al cerrar la planilla de destajo y recibo por honorarios del destajo
    'confeccion.destajo': [_P('cargo', '639101', 'servicio'), _P('abono', '141201', 'aplicado'), _P('abono', '469905', 'por_pagar')],
    'confeccion.honorarios': [_P('cargo', '639101', 'servicio'), _P('abono', '401721', 'retencion'), _P('abono', '141201', 'aplicado'),
                              _P('abono', '424101', 'por_pagar')],
}
# Valores legales iniciales (contrato de Planillas v0.1 §3; P-71): UIT 2026 (D. S. 301-2025-EF), RMV (D. S. 015-2026-TR), tasas SBS 2026-08
PARAMETROS_PLANILLA = [('2026-01-01', '5500.00', '1130.00', '0.0900', '0.1300', '0.1000'), ('2026-10-01', '5500.00', '1230.00', '0.0900', '0.1300', '0.1000')]
# D-133: construcción civil, convenio CAPECO-FTCCP 2026 (jornales del 1/1 al 31/12/2026); movilidad, vacaciones, gratificación y Conafovicer por validar (P-75)
CC_JORNAL_2026 = [('operario', '89.30', '0.3200', '8.60'), ('oficial', '69.75', '0.3000', '8.60'), ('peon', '62.80', '0.3000', '8.60')]
CC_TASA_2026 = ('0.1500', '0.1000', '0.2222', '0.0200', '0.0045', '0.6000', '1.0000')   # D-141: tabla CAPECO-FTCCP 2026
AFP_2026_08 = [('HABITAT', '0.0147'), ('INTEGRA', '0.0155'), ('PRIMA', '0.0160'), ('PROFUTURO', '0.0169')]
COMPONENTES = [('material', 'material'), ('mano_obra', 'mano_obra'), ('servicio', 'servicio'), ('cif_variable', 'cif_variable'), ('cif_fijo', 'cif_fijo')]
TIPOS_ALMACEN = ('SII', 'VS', 'TIF', 'TAL')   # D-197: toma de inventario físico; D-236: transferencia entre almacenes
ALCANCE_REGISTRO = {('confeccion', 'ventas')}
TIPOS_CONFECCION = ('OSC', 'RMC', 'DAV', 'LMO', 'PLD', 'SRP', 'GSC', 'COC', 'RHD', 'ADC')   # D-130: recibo por honorarios del destajo y adelanto
TIPOS_COSTEO = (('contabilidad', 'CIF'), ('costos', 'DCI'))   # D-119: CIF del periodo y su distribución
SUSTENTO_EXIGIDO = (('compra', '01', 'orden_compra'), ('compra', '01', 'guia_remitente'), ('compra', '01', 'constancia_pago'), ('compra', '02', 'conformidad'),
                    ('venta', '01', 'orden_compra'), ('venta', '01', 'guia_remitente'))
TIPOS_VENTA = {'FV': ('01', 'ventas.factura'), 'BV': ('03', 'ventas.boleta'), 'NCV': ('07', 'ventas.nota_credito'), 'NDV': ('08', 'ventas.nota_debito')}


def plan_de_cuentas(k, e, hojas):
    """D-193: árbol del PCGE 2026 (agrupadores de 2 a 5 dígitos) y las hojas que la empresa aún no tenga, cada una bajo su ancestro más largo."""
    k.execute("SELECT codigo FROM cuenta WHERE empresa_id = %s", (e,))
    hay = {c for (c,) in k.fetchall()}
    nombres = {**AGRUPADORES, **AGRUPADORES_FASE3}
    grupos = {c: (n, nat) for c, n, nat in ARBOL}
    for cod, _, nat, _, _ in hojas:
        for n in (2, 3):
            grupos.setdefault(cod[:n], (nombres.get(cod[:n], f'Cuenta {cod[:n]}'), nat))
    filas = []
    for cod in sorted(grupos, key=lambda c: (len(c), c)):
        if cod not in hay:
            padre = next((cod[:n] for n in range(len(cod) - 1, 1, -1) if cod[:n] in grupos), None)
            filas.append((e, cod, grupos[cod][0][:200], grupos[cod][1], padre, None, False)); hay.add(cod)
    for cod, nom, nat, anexo, cc in hojas:
        if cod not in hay:
            filas.append((e, cod, nom, nat, next(cod[:n] for n in range(5, 1, -1) if cod[:n] in grupos), anexo, cc)); hay.add(cod)
    execute_values(k, "INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo, pide_centro_costo) VALUES %s", filas, page_size=1000)


def completar(conn, e):
    """Configuración de la v0.10 (motor de plantillas), idempotente: también completa empresas creadas antes.
    Tipo DP (documento contable por plantilla, confirmado con el permiso de registrar asientos), cuentas monetarias y
    plantillas iniciales de Contabilidad si la empresa aún no las tiene."""
    k = conn.cursor()
    k.execute("SELECT id FROM tipo_documento WHERE empresa_id = %s AND codigo = 'DP'", (e,))
    if not k.fetchone():
        k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos) VALUES (%s,'DP','contabilidad','{}') RETURNING id", (e,)); t = k.fetchone()[0]
        k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','contabilidad.asiento.registrar',false)", (e, t))
        k.execute("UPDATE tipo_documento SET maquina_publicada = 1 WHERE id = %s", (t,))
    # D-204: el ITAN estaba como 641101, bajo la 6411 (IGV); pasa a la 641301, bajo la 6413, si aún no tiene movimientos
    k.execute("""UPDATE cuenta c SET codigo = '641301', padre_codigo = '6413' WHERE c.empresa_id = %s AND c.codigo = '641101'
                 AND c.nombre = 'Impuesto temporal a los activos netos'
                 AND EXISTS (SELECT 1 FROM cuenta g WHERE g.empresa_id = c.empresa_id AND g.codigo = '6413')
                 AND NOT EXISTS (SELECT 1 FROM cuenta x WHERE x.empresa_id = c.empresa_id AND x.codigo = '641301')
                 AND NOT EXISTS (SELECT 1 FROM asiento_linea l WHERE l.empresa_id = c.empresa_id AND l.cuenta_id = c.id)""", (e,))
    # cuentas de Compras y Ventas (fase 3) que la empresa no tenga
    plan_de_cuentas(k, e, CUENTAS_FASE3 + CUENTAS_COSTEO + CUENTAS_PLANILLA + CUENTAS_PCGE)
    k.execute("UPDATE cuenta SET monetaria = true WHERE empresa_id = %s AND codigo = ANY(%s) AND NOT monetaria", (e, list(MONETARIAS)))
    # D-124: 923101 y 924101 piden la orden como anexo si aún no tienen movimientos ni son destino de un centro de costo
    k.execute("""UPDATE cuenta c SET pide_anexo = 'objeto_costo' WHERE c.empresa_id = %s AND c.codigo = ANY(%s) AND c.pide_anexo IS NULL
                 AND NOT EXISTS (SELECT 1 FROM asiento_linea l WHERE l.empresa_id = c.empresa_id AND l.cuenta_id = c.id)
                 AND NOT EXISTS (SELECT 1 FROM centro_costo cc WHERE cc.empresa_id = c.empresa_id AND cc.cuenta_destino = c.codigo)""", (e, list(ANEXO_ORDEN)))
    # D-103: con Contabilidad vienen Compras y Ventas con alcance registro (si no están contratados ya)
    k.execute("SELECT edicion, lower(vigencia), fecha_corte FROM modulo_empresa WHERE empresa_id = %s AND modulo = 'contabilidad' AND estado = 'activo'", (e,))
    cont = k.fetchone()
    for m in ('compras', 'ventas'):
        k.execute("SELECT 1 FROM modulo_empresa WHERE empresa_id = %s AND modulo = %s", (e, m))
        if cont and not k.fetchone():
            k.execute("""INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia, alcance)
                         VALUES (%s,%s,%s,'activo',%s,daterange(%s, NULL),'registro')""", (e, m, cont[0], cont[2], cont[1]))
    # D-123: las empresas de la edición Confección ya configuradas reciben Ventas con alcance registro
    k.execute("""SELECT edicion, lower(vigencia), fecha_corte FROM modulo_empresa WHERE empresa_id = %s AND modulo = 'confeccion' AND estado = 'activo'
                 AND edicion = 'confeccion'""", (e,))
    conf = k.fetchone()
    k.execute("SELECT 1 FROM modulo_empresa WHERE empresa_id = %s AND modulo = 'ventas'", (e,))
    if conf and not k.fetchone():
        k.execute("""INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia, alcance)
                     VALUES (%s,'ventas',%s,'activo',%s,daterange(%s, NULL),'registro')""", (e, conf[0], conf[2], conf[1]))
    # D-128: valores legales de planilla si el módulo está activo y la empresa aún no los tiene
    k.execute("SELECT 1 FROM modulo_empresa WHERE empresa_id = %s AND modulo = 'planillas' AND estado = 'activo'", (e,))
    if k.fetchone():
        k.execute("SELECT set_config('app.empresa_id', %s, true)", (e,))
        for desde, uit, rmv, ess, onp, afp in PARAMETROS_PLANILLA:
            k.execute("""INSERT INTO pla_parametro (empresa_id, desde, uit, rmv, essalud, onp, afp_aporte) VALUES (%s,%s,%s,%s,%s,%s,%s)
                         ON CONFLICT DO NOTHING""", (e, desde, uit, rmv, ess, onp, afp))
        for afp, flujo in AFP_2026_08:
            k.execute("""INSERT INTO pla_afp (empresa_id, afp, desde, comision_flujo, prima, tope_prima) VALUES (%s,%s,'2026-08',%s,'0.0137','12672.65')
                         ON CONFLICT DO NOTHING""", (e, afp, flujo))
        for cat, jornal, buc, mov in CC_JORNAL_2026:
            k.execute("""INSERT INTO pla_cc_jornal (empresa_id, desde, categoria, jornal, buc, movilidad) VALUES (%s,'2026-01-01',%s,%s,%s,%s)
                         ON CONFLICT DO NOTHING""", (e, cat, jornal, buc, mov))
        k.execute("""INSERT INTO pla_cc_tasa (empresa_id, desde, cts, vacaciones, gratificacion, conafovicer, capacitacion, extra_1, extra_2)
                     VALUES (%s,'2026-01-01',%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""", (e, *CC_TASA_2026))
    # D-205: clases de activo de referencia (el contador las ajusta)
    for cod, nom, activo, acum, gasto, metodo, vida, tasa, *unidad in CLASES_ACTIVO:
        k.execute("""INSERT INTO af_clase (empresa_id, codigo, nombre, cuenta_activo, deprecia, cuenta_acumulada, cuenta_gasto, metodo, vida_util_meses, tasa_tributaria,
                                          unidad)
                     VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""", (e, cod, nom, activo, acum is not None, acum, gasto, metodo, vida, tasa,
                                                                         unidad[0] if unidad else None))
    # D-208: tasa de restitución del drawback vigente (3 % del FOB en 2026); una nueva tasa se registra con su fecha de inicio
    k.execute("""INSERT INTO com_drawback_tasa (empresa_id, desde, tasa, norma) VALUES (%s, '2026-01-01', 3.00, 'D.S. 104-95-EF y modificatorias')
                 ON CONFLICT DO NOTHING""", (e,))
    # D-119: centro de costos indirectos de producción (CIF): sus gastos del mes forman el CIF que Costos reparte
    k.execute("""INSERT INTO centro_costo (empresa_id, codigo, nombre, destino, cif) SELECT %s, 'CIF', 'Costos indirectos de producción', 'produccion', true
                 WHERE NOT EXISTS (SELECT 1 FROM centro_costo WHERE empresa_id = %s AND codigo = 'CIF') RETURNING id""", (e, e))
    for rol in ('jefe_taller', 'digitador'):
        k.execute("INSERT INTO rol (empresa_id, codigo) SELECT %s, %s WHERE NOT EXISTS (SELECT 1 FROM rol WHERE empresa_id = %s AND codigo = %s) RETURNING id",
                  (e, rol, e, rol))
    for rol, p in (('contador', 'compras.comprobante.registrar'), ('contador', 'ventas.comprobante.registrar'), ('administrador', 'nucleo.sire.administrar'),
                   ('contador', 'almacenes.movimiento.registrar'), ('contador', 'costos.objeto.administrar'),
                   ('administrador', 'confeccion.maestro.administrar'), ('contador', 'confeccion.orden.registrar'),
                   ('contador', 'confeccion.produccion.registrar'), ('jefe_taller', 'confeccion.orden.registrar'),
                   ('jefe_taller', 'confeccion.produccion.registrar'), ('digitador', 'confeccion.produccion.registrar'), ('contador', 'confeccion.planilla.cerrar'),
                   ('contador', 'tesoreria.movimiento.registrar'), ('contador', 'tesoreria.cuenta.administrar'),
                   ('contador', 'planillas.planilla.cerrar'), ('contador', 'planillas.trabajador.administrar'),
                   ('contador', 'planillas.planilla.consultar'), ('administrador', 'nucleo.auditoria.consultar'), ('supervisor', 'nucleo.auditoria.consultar'),  # D-229
                   ('administrador', 'comercial.pedido.registrar'), ('contador', 'comercial.pedido.registrar'),
                   ('contador', 'contabilidad.expediente.registrar'), ('administrador', 'textil.partida.registrar'), ('contador', 'textil.partida.registrar'), ('administrador', 'textil.rollo.auditar'), ('contador', 'textil.rollo.auditar'), ('administrador', 'manufactura.op.registrar'), ('contador', 'manufactura.op.registrar'),
                   ('administrador', 'agro.maestro.administrar'), ('administrador', 'agro.recepcion.registrar'), ('administrador', 'agro.calidad.registrar'),
                   ('contador', 'agro.recepcion.registrar'), ('contador', 'agro.calidad.registrar'),
                   ('administrador', 'agro.liquidacion.registrar'), ('contador', 'agro.liquidacion.registrar'), ('administrador', 'ventas.cpe.administrar'),
                   ('administrador', 'activo_fijo.activo.administrar'), ('administrador', 'activo_fijo.depreciacion.registrar'), ('contador', 'activo_fijo.depreciacion.registrar'),
                   ('administrador', 'transporte.unidad.administrar'), ('administrador', 'transporte.viaje.registrar'), ('contador', 'transporte.viaje.registrar'),
                   ('administrador', 'compras.orden.registrar'), ('administrador', 'compras.recepcion.registrar'), ('contador', 'compras.orden.registrar'), ('contador', 'compras.recepcion.registrar'),  # D-235
                   ('administrador', 'estudio.cartera.administrar'), ('administrador', 'estudio.declaracion.registrar'), ('administrador', 'estudio.clave_sol.administrar'),
                   ('contador', 'estudio.cartera.administrar'), ('contador', 'estudio.declaracion.registrar'),
                   ('administrador', 'caja_negocio.movimiento.registrar'), ('administrador', 'caja_negocio.movimiento.anular'),   # D-259
                   ('administrador', 'caja_negocio.maestro.administrar'), ('contador', 'caja_negocio.movimiento.registrar'),
                   ('contador', 'caja_negocio.movimiento.anular'),
                   ('administrador', 'cobranza_cuotas.cobro.registrar'), ('administrador', 'cobranza_cuotas.cobro.anular'),   # D-260
                   ('administrador', 'cobranza_cuotas.maestro.administrar'), ('contador', 'cobranza_cuotas.cobro.registrar'),
                   ('contador', 'cobranza_cuotas.cobro.anular'),
                   ('administrador', 'mi_puesto.cierre.registrar'), ('administrador', 'mi_puesto.cierre.anular'),   # D-264
                   ('administrador', 'mi_puesto.maestro.administrar'), ('contador', 'mi_puesto.cierre.registrar'), ('contador', 'mi_puesto.cierre.anular'),
                   ('administrador', 'visitas_campo.maestro.administrar'), ('administrador', 'visitas_campo.tablero.ver'),   # D-270
                   ('supervisor', 'visitas_campo.tablero.ver')):
        k.execute("""INSERT INTO rol_permiso SELECT empresa_id, id, %s FROM rol WHERE empresa_id = %s AND codigo = %s
                     ON CONFLICT DO NOTHING""", (p, e, rol))
    # D-249: asignación por defecto de las cuentas del PCGE a los rubros de los estados financieros (tabla 34); solo si la empresa aún no tiene
    k.execute("SELECT 1 FROM ctb_rubro_eeff WHERE empresa_id = %s LIMIT 1", (e,))
    if not k.fetchone():
        for prefijo, codigo, contrario in RUBROS_PCGE:
            k.execute("INSERT INTO ctb_rubro_eeff (empresa_id, prefijo, codigo, codigo_contrario) VALUES (%s, %s, %s, %s)", (e, prefijo, codigo, contrario))
    # D-146: sustento que se espera en el expediente de cada tipo de comprobante (editable; por validar, P-83)
    k.execute("SELECT 1 FROM tex_tolerancia WHERE empresa_id = %s LIMIT 1", (e,))
    if not k.fetchone():                                               # D-151: tolerancias de merma que dio Pablo; lavado por definir
        k.execute("INSERT INTO tex_tolerancia (empresa_id, etapa, clase, minima, maxima) VALUES (%s,'tejido','general',0,1.5), (%s,'tenido','general',6,15)", (e, e))
    k.execute("SELECT 1 FROM ctb_sustento_exigido WHERE empresa_id = %s LIMIT 1", (e,))
    if not k.fetchone():                                               # una vez: si la empresa lo cambió, no se repone
        for lado, tipo, clase in SUSTENTO_EXIGIDO:
            k.execute("INSERT INTO ctb_sustento_exigido (empresa_id, lado, tipo, clase) VALUES (%s,%s,%s,%s)", (e, lado, tipo, clase))
    for cod, nat in COMPONENTES:
        k.execute("INSERT INTO componente_costo (empresa_id, codigo, naturaleza, capitalizable) VALUES (%s,%s,%s,true) ON CONFLICT DO NOTHING", (e, cod, nat))
    for modulo, codigo in [('compras', c) for c in TIPOS_COMPRA] + [('compras', 'OCP'), ('compras', 'RCP')] + [('ventas', c) for c in TIPOS_VENTA] + [('ventas', 'BJV'), ('ventas', 'GRR')] + [('almacenes', c) for c in TIPOS_ALMACEN] + [('confeccion', c) for c in TIPOS_CONFECCION] + [('tesoreria', c) for c in TIPOS_TESORERIA] + [('planillas', 'PLA'), ('planillas', 'PCC'), ('planillas', 'PGR'), ('planillas', 'DCT'), ('planillas', 'LBS'), ('comercial', 'PED'), ('comercial', 'EMB'), ('textil', 'IHL'), ('textil', 'PTX'), ('textil', 'LTX'), ('manufactura', 'OPR'), ('manufactura', 'OCO'), ('manufactura', 'ATL'), ('manufactura', 'LOP'), ('manufactura', 'DTL'), ('manufactura', 'DSP'), ('manufactura', 'PEP'), ('manufactura', 'MOM'), ('manufactura', 'OST'), ('agro', 'TBR'), ('agro', 'LQA'), ('agro', 'OPA'), ('agro', 'VFA'), ('agro', 'CPA'), ('agro', 'DPA'), ('agro', 'CSA'), ('agro', 'CCA'), ('agro', 'PCA'), ('activo_fijo', 'DAF'), ('activo_fijo', 'MAF'), ('transporte', 'VTR'), ('transporte', 'LTR'), ('comercial', 'SDR'), ('comercial', 'RDB'), ('caja_negocio', 'CJN'), ('cobranza_cuotas', 'CBC'), ('mi_puesto', 'MPT')] + list(TIPOS_COSTEO):
        k.execute("SELECT 1 FROM tipo_documento WHERE empresa_id = %s AND codigo = %s", (e, codigo))
        if not k.fetchone():
            k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos) VALUES (%s,%s,%s,'{}') RETURNING id", (e, codigo, modulo))
            t = k.fetchone()[0]
            k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado',%s,false)", (e, t, {'almacenes': 'almacenes.movimiento.registrar', 'confeccion': 'confeccion.orden.registrar', 'tesoreria': 'tesoreria.movimiento.registrar', 'planillas': 'planillas.planilla.cerrar', 'contabilidad': 'contabilidad.asiento.registrar', 'costos': 'costos.objeto.administrar', 'comercial': 'comercial.pedido.registrar', 'textil': 'textil.partida.registrar', 'manufactura': 'manufactura.op.registrar', 'agro': 'agro.liquidacion.registrar' if codigo == 'LQA' else 'agro.recepcion.registrar', 'activo_fijo': 'activo_fijo.activo.administrar' if codigo == 'MAF' else 'activo_fijo.depreciacion.registrar', 'transporte': 'transporte.viaje.registrar', 'caja_negocio': 'caja_negocio.movimiento.registrar', 'cobranza_cuotas': 'cobranza_cuotas.cobro.registrar', 'mi_puesto': 'mi_puesto.cierre.registrar'}.get(modulo, f'{modulo}.comprobante.registrar') if codigo not in ('OCP', 'RCP') else {'OCP': 'compras.orden.registrar', 'RCP': 'compras.recepcion.registrar'}[codigo]))
            # D-145: el pedido en negociación lo anula el propio comercial (no es un comprobante con asiento)
            k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'confirmado','anulado',%s,%s)", (e, t, *(('comercial.pedido.registrar', False) if codigo in ('PED', 'EMB') else ('textil.partida.registrar', False) if codigo in ('IHL', 'PTX', 'LTX') else ('manufactura.op.registrar', False) if codigo in ('OPR', 'OCO', 'ATL', 'LOP', 'DTL', 'DSP', 'PEP', 'MOM', 'OST') else ('agro.recepcion.registrar', False) if codigo in ('TBR', 'OPA', 'VFA', 'CPA', 'DPA', 'CSA', 'CCA', 'PCA') else ('agro.liquidacion.registrar', False) if codigo == 'LQA' else ('activo_fijo.depreciacion.registrar', False) if codigo == 'DAF' else ('activo_fijo.activo.administrar', False) if codigo == 'MAF' else ('transporte.viaje.registrar', False) if codigo == 'VTR' else ('compras.orden.registrar', False) if codigo == 'OCP' else ('caja_negocio.movimiento.anular', False) if codigo == 'CJN' else ('cobranza_cuotas.cobro.anular', False) if codigo == 'CBC' else ('mi_puesto.cierre.anular', False) if codigo == 'MPT' else ('documentos.documento.anular', True))))
            k.execute("UPDATE tipo_documento SET maquina_publicada = 1 WHERE id = %s", (t,))
    for tipo, lineas in {**PLANTILLAS, **PLANTILLAS_COMPRAS, **PLANTILLAS_VENTAS, **PLANTILLAS_ALMACENES, **PLANTILLAS_COSTEO, **PLANTILLAS_TESORERIA, **PLANTILLAS_PLANILLAS, **PLANTILLAS_TEXTIL, **PLANTILLAS_AGRO, **PLANTILLAS_ACTIVO_FIJO, **PLANTILLAS_CAJA_NEGOCIO, **PLANTILLAS_COBRANZA_CUOTAS, **PLANTILLAS_MI_PUESTO}.items():
        k.execute("SELECT 1 FROM plantilla_asiento WHERE empresa_id = %s AND tipo_evento = %s", (e, tipo))
        if k.fetchone():
            continue
        if any(f and not _existe(k, e, f) for _, _, f, *_ in lineas):
            continue                                                   # plan sin esas cuentas: no se instala
        k.execute("INSERT INTO plantilla_asiento (empresa_id, tipo_evento) VALUES (%s,%s) RETURNING id", (e, tipo)); p = k.fetchone()[0]
        k.execute("INSERT INTO plantilla_version (empresa_id, plantilla_id, version, vigencia) VALUES (%s,%s,1,'[2000-01-01,)') RETURNING id", (e, p)); v = k.fetchone()[0]
        for i, (lado, rc, fija, ri, hecho, dato, signo, rcc, cc, *filtro) in enumerate(lineas, 1):
            k.execute("""INSERT INTO plantilla_linea (empresa_id, plantilla_version_id, orden, lado, regla_cuenta, cuenta_fija, regla_importe, hecho, dato,
                         filtro_signo, regla_centro_costo, centro_costo_codigo, filtro_tipo) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                      (e, v, i, lado, rc, fija, ri, hecho, dato, signo, rcc, cc, filtro[0] if filtro else None))
        k.execute("UPDATE plantilla_version SET publicada = true WHERE id = %s", (v,))

def _existe(k, e, cuenta):
    k.execute("SELECT 1 FROM cuenta WHERE empresa_id = %s AND codigo = %s", (e, cuenta))
    return k.fetchone() is not None


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--ruc', required=True); a.add_argument('--razon', required=True)
    a.add_argument('--admin', required=True); a.add_argument('--clave-admin', required=True); a.add_argument('--nombre-admin', default='Administrador')
    a.add_argument('--supervisor'); a.add_argument('--clave-supervisor')
    a.add_argument('--edicion', default='contable'); a.add_argument('--anio', type=int)
    a.add_argument('--estudio', action='store_true', help='la empresa es un estudio contable: activa Estudio contable (D-230)')
    x = a.parse_args()
    url = os.environ.get('NEXIA_MIGRACION_URL', '').replace('postgresql+psycopg2://', 'postgresql://')
    if not url:
        sys.exit('Defina NEXIA_MIGRACION_URL')
    conn = psycopg2.connect(url)
    e = configurar(conn, x.ruc, x.razon, x.admin, x.clave_admin, x.nombre_admin, x.supervisor, x.clave_supervisor, x.edicion, x.anio, x.estudio)
    conn.commit(); conn.close()
    print(f'empresa {x.ruc} configurada ({e})')


if __name__ == '__main__':
    main()
