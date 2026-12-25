from decimal import Decimal

from cryptography.hazmat.primitives.asymmetric import rsa
from signxml import XMLVerifier

from app.ventas.cpe import esquema, firma, retencion
from app.ventas.retencion_router import url_otros
from tests.unit.ventas.cpe.test_firma import SHA1, _pfx

NS = {'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2', 'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2',
      'sac': 'urn:sunat:names:specification:ubl:peru:schema:xsd:SunatAggregateComponents-1'}
PEN = {'tipo': '01', 'comprobante': 'F001-15', 'fecha_emision': '2026-12-01', 'total': '1180.00', 'moneda': 'PEN', 'numero_pago': 1, 'pagado': '1180.00',
       'fecha_pago': '2026-12-20', 'retenido': '35.40', 'tipo_cambio': None}
USD = {'tipo': '08', 'comprobante': 'F001-16', 'fecha_emision': '2026-12-02', 'total': '1000.00', 'moneda': 'USD', 'numero_pago': 2, 'pagado': '500.00',
       'fecha_pago': '2026-12-20', 'retenido': '56.25', 'tipo_cambio': '3.75'}
DATOS = {'serie': 'R001', 'numero': 7, 'fecha': '2026-12-20', 'emisor': {'ruc': '20608231359', 'razon_social': 'Emisora S.A.C.', 'nombre_comercial': 'Emisora'},
         'proveedor': {'tipo': '6', 'numero': '20131312955', 'nombre': 'Proveedor S.A.C.'}, 'tasa': Decimal('0.03'), 'observacion': None, 'pagos': [PEN, USD]}


def test_nombre_totales_y_servicio_de_otros_comprobantes():
    assert retencion.nombre('20608231359', 'R001', 7) == '20608231359-20-R001-7'
    assert retencion.totales(DATOS) == (Decimal('91.65'), Decimal('2963.35'))
    assert url_otros('https://e-factura.sunat.gob.pe/ol-ti-itcpfegem/billService') == 'https://e-factura.sunat.gob.pe/ol-ti-itemision-otroscpe-gem/billService'
    assert url_otros('https://e-beta.sunat.gob.pe/ol-ti-itcpfegem-beta/billService') == 'https://e-beta.sunat.gob.pe/ol-ti-itemision-otroscpe-gem-beta/billService'
    assert url_otros('https://ose.ejemplo.pe/ol-ti-itcpe/billService') == 'https://ose.ejemplo.pe/ol-ti-itcpe/billService'


def test_firmado_cumple_el_esquema_ubl_20_de_sunat_con_moneda_extranjera():
    pfx, cert = _pfx(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    r = retencion.construir(DATOS)
    usd = r.findall('sac:SUNATRetentionDocumentReference', NS)[1]
    assert [usd.findtext(p, namespaces=NS) for p in ('cbc:ID', 'cac:Payment/cbc:ID', 'cac:Payment/cbc:PaidAmount', 'sac:SUNATRetentionInformation/sac:SUNATNetTotalPaid',
                                                     'sac:SUNATRetentionInformation/cac:ExchangeRate/cbc:CalculationRate')] == ['F001-16', '2', '500.00', '1818.75', '3.750000']
    assert usd.find('cbc:ID', NS).get('schemeID') == '08'
    contenido, resumen = firma.firmar(r, firma.leer_pfx(pfx, 'clave')['pem'])
    assert esquema.errores(contenido) == [] and len(resumen) >= 20
    XMLVerifier().verify(contenido, x509_cert=cert, expect_config=SHA1)


def test_reglas_del_comprobante_de_retencion():
    assert retencion.errores(DATOS, '2026-12-25') == []
    casos = [({'fecha': '2026-12-26', 'pagos': [{**PEN, 'fecha_pago': '2026-12-26'}]}, ['el comprobante de retención no puede tener fecha futura']),
             ({'proveedor': {'tipo': '1', 'numero': '45678912', 'nombre': 'x'}}, ['solo se retiene a proveedores con RUC']),
             ({'pagos': [{**PEN, 'tipo': '03'}]}, ['el F001-15 no es una factura ni una nota de débito: no se retiene en un comprobante de retención']),
             ({'pagos': [{**PEN, 'comprobante': 'F1-15'}]}, ['el número F1-15 no tiene la forma serie-número de SUNAT (4 caracteres de serie y hasta 8 dígitos)']),
             ({'pagos': [{**PEN, 'fecha_pago': '2026-12-19'}]}, ['todos los pagos del comprobante de retención son de la misma fecha: la de su emisión']),
             ({'pagos': [{**PEN, 'retenido': '30.00'}]}, ['la retención del pago de F001-15 es S/ 30.00 y el 3.00 % del pago es S/ 35.40']),
             ({'pagos': [PEN, PEN]}, ['el pago de F001-15 está repetido'])]
    for extra, esperado in casos:
        assert retencion.errores({**DATOS, **extra}, '2026-12-25') == esperado, extra
