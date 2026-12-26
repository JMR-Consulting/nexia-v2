"""Datos extra para los pantallazos de los manuales 04, 07, 10, 11 y 13 (D-257), sobre la empresa de demostración Contable
(scripts/demo_empresa.py). Todo entra por la API como un usuario; nombres y RUC ficticios. Los comprobantes electrónicos quedan
firmados y por enviar: no se simula ninguna respuesta de SUNAT.

Uso, desde backend:  NEXIA_MIGRACION_URL=…  NEXIA_DATABASE_URL=…  NEXIA_CLAVE_CIFRADO=…  NEXIA_DEMO_CLAVE=…  python ../docs/manuales/sectores/extras_tributos.py
"""
import os
import sys
from decimal import ROUND_HALF_UP, Decimal

sys.path.insert(0, os.getcwd())
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from scripts.demo_empresa import ruc  # noqa: E402
from tests.integration.utils.cpe import configurar_emisor  # noqa: E402
from tests.integration.utils.datos import cabecera, ejecutar  # noqa: E402
from tests.integration.utils.guias import CONDUCTOR, LLEGADA, PARTIDA  # noqa: E402

URL = os.environ['NEXIA_MIGRACION_URL']
c = TestClient(app)
t = c.post('/api/auth/login', json={'correo': 'demo@nexia.pe', 'clave': os.environ['NEXIA_DEMO_CLAVE']}).json()['token']
E = ejecutar(URL, 'SELECT id::text FROM empresa WHERE razon_social = %s', ('Demostración Contable S.A.C.',))[0][0]
C2 = lambda x: Decimal(x).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def ok(r, codigo=(200, 201)):
    assert r.status_code in codigo, r.text
    return r.json()


bco = ejecutar(URL, "SELECT id::text FROM tes_cuenta WHERE empresa_id = %s AND codigo = 'BCO_MN'", (E,))[0][0]
hay = lambda tabla: ejecutar(URL, f'SELECT count(*) FROM {tabla} WHERE empresa_id = %s', (E,))[0][0] > 0   # el guion se puede repetir sin duplicar
if not hay('venta_cpe_emisor'):
    configurar_emisor(c, t)
# 1. retención del IGV en el pago de una factura de compra de S/ 700 o más, y su comprobante de retención
compra = None if hay('venta_retencion') else ejecutar(URL, """SELECT d.documento_id::text, d.total FROM tes_documento d WHERE d.empresa_id = %s AND d.tipo_evento = 'compras.factura' AND d.moneda = 'PEN'
                          AND d.total >= 700 AND coalesce(d.detraccion, 0) = 0
                          AND NOT EXISTS (SELECT 1 FROM tes_movimiento m WHERE m.cancelado_id = d.documento_id) ORDER BY d.fecha DESC LIMIT 1""", (E,))[0]
if compra:
    ret = C2(Decimal(compra[1]) * Decimal('0.03'))
    p = ok(c.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': bco, 'documento_id': compra[0], 'fecha': '2026-12-23',
                                                                  'importe': format(Decimal(compra[1]) - ret, 'f'), 'retencion': format(ret, 'f'), 'operacion': '771204'}))
    ok(c.post('/api/ventas/retenciones', headers=cabecera(t), json={'serie': 'R001', 'pagos': [p['id']]}))
# 2. percepción del 2 % en el cobro de una factura de venta en soles, y su comprobante de percepción
venta = None if hay('venta_percepcion') else ejecutar(URL, """SELECT d.documento_id::text, d.total FROM tes_documento d WHERE d.empresa_id = %s AND d.tipo_evento = 'ventas.factura' AND d.moneda = 'PEN'
                         AND coalesce(d.detraccion, 0) = 0 AND NOT EXISTS (SELECT 1 FROM tes_movimiento m WHERE m.cancelado_id = d.documento_id)
                         ORDER BY d.fecha DESC LIMIT 1""", (E,))[0]
if venta:
    per = C2(Decimal(venta[1]) * Decimal('0.02'))
    cb = ok(c.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': bco, 'documento_id': venta[0], 'fecha': '2026-12-23',
                                                                     'importe': format(Decimal(venta[1]) + per, 'f'), 'percepcion': format(per, 'f'), 'operacion': '771205'}))
    ok(c.post('/api/ventas/percepciones', headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [cb['id']]}))
# 3. guía de remisión del remitente por la venta y del transportista, firmadas y por enviar
cli = ejecutar(URL, "SELECT tercero_id::text FROM tes_documento WHERE empresa_id = %s AND tipo_evento = 'ventas.factura' ORDER BY fecha DESC LIMIT 1", (E,))[0]
# la empresa de demostración vende servicios: la guía traslada al cliente los archivadores de su documentación contable (motivo 13, otros)
item = ejecutar(URL, "SELECT id::text FROM item WHERE empresa_id = %s AND codigo = 'GAS-05'", (E,))[0][0]
lineas = [{'item_id': item, 'cantidad': '10'}]
if not hay('venta_guia'):
    ok(c.post('/api/ventas/guias', headers=cabecera(t), json={'serie': 'T001', 'motivo': '13', 'descripcion_motivo': 'Entrega de archivadores al cliente', 'destinatario_id': cli[0], 'peso_bruto': '12.500', 'modalidad': '02',
                                                          'fecha_traslado': '2026-12-28', 'conductor': CONDUCTOR, 'placa': 'ABC-123', 'partida': PARTIDA, 'llegada': LLEGADA,
                                                          'lineas': lineas}))
# 4. estados complementarios: banco de la cuenta 104101, capital y accionistas, títulos
ok(c.put('/api/contabilidad/eeff/cuentas-efectivo', headers=cabecera(t), json={'cuentas': [{'cuenta': '104101', 'entidad': '02', 'numero': '193-2345678-0-11', 'moneda': 'PEN'},
                                                                                         {'cuenta': '104102', 'entidad': '02', 'numero': '193-2345679-1-56', 'moneda': 'USD'}]}))
socios = []
for n, (dni, nombre) in enumerate((('40123456', 'Socia Fundadora'), ('40654321', 'Socio Minoritario'))):
    s = c.post('/api/terceros', headers=cabecera(t), json={'tipo_documento': '1', 'numero_documento': dni, 'nombre': nombre, 'es_proveedor': False, 'es_cliente': False})
    socios.append(s.json()['id'] if s.status_code == 201 else ejecutar(URL, 'SELECT id::text FROM tercero WHERE empresa_id = %s AND numero_documento = %s', (E, dni))[0][0])
capital = Decimal(next(x['capital'] for x in c.get('/api/contabilidad/eeff/complementarios', headers=cabecera(t), params={'fecha': '2026-12-24'}).json()['cambios_patrimonio']
                       if x['codigo'] == '4D02ST'))
if capital > 0:
    acciones = int(capital / 10)
    ok(c.put('/api/contabilidad/eeff/capital', headers=cabecera(t), json={'capital': {'valor_nominal': '10.00', 'suscritas': acciones, 'pagadas': acciones},
                                                                        'accionistas': [{'tercero_id': socios[0], 'tipo': '01', 'acciones': acciones - acciones // 4},
                                                                                        {'tercero_id': socios[1], 'tipo': '01', 'acciones': acciones // 4}]}))
# 5. intangible: licencia de software en una clase de la cuenta 34
if not ejecutar(URL, "SELECT count(*) FROM af_clase WHERE empresa_id = %s AND codigo = 'SOF'", (E,))[0][0]:
    ok(c.post('/api/activo-fijo/clases', headers=cabecera(t), json={'codigo': 'SOF', 'nombre': 'Programas de computadora', 'cuenta_activo': '343111', 'cuenta_acumulada': '394311',
                                                               'cuenta_gasto': '684311', 'metodo': 'linea_recta', 'vida_util_meses': 48, 'tasa_tributaria': '25.00'}))
if not ejecutar(URL, "SELECT count(*) FROM af_activo WHERE empresa_id = %s AND codigo = 'SOF-001'", (E,))[0][0]:
    ok(c.post('/api/activo-fijo/activos', headers=cabecera(t), json={'codigo': 'SOF-001', 'descripcion': 'Licencia perpetua del sistema contable', 'clase': 'SOF', 'centro_costo': 'ADM',
                                                                'costo': '24000.00', 'residual': '0.00', 'adquisicion': '2025-01-02', 'corte': '2026-11', 'acumulada_inicial': '11500.00'}))
# 6. avisos del estudio: correo y WhatsApp del responsable
ok(c.put('/api/estudio/avisos/configuracion', headers=cabecera(t), json={'por_correo': True, 'por_whatsapp': True, 'correos_generales': ['equipo@demostracion.pe'],
                                                                        'telefonos': [{'responsable': 'demo@nexia.pe', 'telefono': '51900000001'}]}))
print('extras listos', ruc(3))
