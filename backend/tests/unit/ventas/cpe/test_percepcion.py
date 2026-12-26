from decimal import Decimal

from cryptography.hazmat.primitives.asymmetric import rsa
from signxml import XMLVerifier

from app.ventas.cpe import esquema, firma, percepcion
from tests.unit.ventas.cpe.test_firma import SHA1, _pfx

NS = {'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2', 'cac': 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2',
      'sac': 'urn:sunat:names:specification:ubl:peru:schema:xsd:SunatAggregateComponents-1'}
FACTURA = {'tipo': '01', 'comprobante': 'F001-15', 'fecha_emision': '2026-12-01', 'total': '1180.00', 'numero_cobro': 1, 'cobrado': '1180.00',
           'fecha_cobro': '2026-12-20', 'percibido': '23.60'}
BOLETA = {'tipo': '03', 'comprobante': 'B001-9', 'fecha_emision': '2026-12-03', 'total': '590.00', 'numero_cobro': 2, 'cobrado': '290.00',
          'fecha_cobro': '2026-12-20', 'percibido': '5.80'}
DATOS = {'serie': 'P001', 'numero': 4, 'fecha': '2026-12-20', 'regimen': '01', 'tasa': Decimal('0.02'), 'observacion': None,
         'emisor': {'ruc': '20608231359', 'razon_social': 'Emisora S.A.C.', 'nombre_comercial': None},
         'cliente': {'tipo': '1', 'numero': '45678912', 'nombre': 'Cliente Persona'}, 'cobros': [FACTURA, BOLETA]}


def test_nombre_y_totales_con_la_percepcion_sumada_al_cobro():
    assert percepcion.nombre('20608231359', 'P001', 4) == '20608231359-40-P001-4'
    assert percepcion.totales(DATOS) == (Decimal('29.40'), Decimal('1499.40'))


def test_firmado_cumple_el_esquema_ubl_20_de_sunat():
    pfx, cert = _pfx(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    r = percepcion.construir(DATOS)
    bol = r.findall('sac:SUNATPerceptionDocumentReference', NS)[1]
    assert [bol.findtext(p, namespaces=NS) for p in ('cbc:ID', 'cac:Payment/cbc:ID', 'cac:Payment/cbc:PaidAmount', 'sac:SUNATPerceptionInformation/sac:SUNATNetTotalCashed')] == [
        'B001-9', '2', '290.00', '295.80']
    assert (bol.find('cbc:ID', NS).get('schemeID'), r.findtext('cac:ReceiverParty/cac:PartyIdentification/cbc:ID', namespaces=NS)) == ('03', '45678912')
    contenido, resumen = firma.firmar(r, firma.leer_pfx(pfx, 'clave')['pem'])
    assert esquema.errores(contenido) == [] and len(resumen) >= 20
    XMLVerifier().verify(contenido, x509_cert=cert, expect_config=SHA1)


def test_reglas_del_comprobante_de_percepcion():
    assert percepcion.errores(DATOS, '2026-12-25') == []
    casos = [({'fecha': '2026-12-26', 'cobros': [{**FACTURA, 'fecha_cobro': '2026-12-26'}]}, ['el comprobante de percepción no puede tener fecha futura']),
             ({'regimen': '04'}, ['el régimen de percepción debe ser 01, 02 o 03 (catálogo 22)']),
             ({'cobros': []}, ['el comprobante de percepción lleva al menos un cobro']),
             ({'cobros': [{**FACTURA, 'tipo': '07'}]}, ['el F001-15 no es una factura, boleta ni nota de débito: no se percibe en un comprobante de percepción']),
             ({'cobros': [{**FACTURA, 'comprobante': 'F1-15'}]}, ['el número F1-15 no tiene la forma serie-número de SUNAT (4 caracteres de serie y hasta 8 dígitos)']),
             ({'cobros': [FACTURA, {**BOLETA, 'fecha_cobro': '2026-12-21'}]}, ['todos los cobros del comprobante de percepción son de la misma fecha: la de su emisión']),
             ({'tasa': Decimal('0.005')}, ['la percepción del cobro de F001-15 es S/ 23.60 y el 0.50 % del cobro es S/ 5.90',
                                           'la percepción del cobro de B001-9 es S/ 5.80 y el 0.50 % del cobro es S/ 1.45']),
             ({'cobros': [FACTURA, FACTURA]}, ['el cobro de F001-15 está repetido'])]
    for cambio, esperado in casos:
        assert percepcion.errores({**DATOS, **cambio}, '2026-12-25') == esperado
