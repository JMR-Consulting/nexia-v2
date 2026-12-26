from datetime import date

from cryptography.hazmat.primitives.asymmetric import rsa
from lxml import etree
from signxml import XMLVerifier

from app.ventas.cpe import baja, firma
from tests.unit.ventas.cpe.test_firma import SHA1, _pfx

DATOS = {'fecha_generacion': '2026-12-24', 'correlativo': 3, 'fecha_referencia': '2026-12-22', 'emisor': {'ruc': '20608231359', 'razon_social': 'EMPRESA PRUEBA S.A.C.'},
         'lineas': [{'tipo': '01', 'serie': 'F001', 'numero': '000125', 'motivo': 'Error en el RUC del cliente'},
                    {'tipo': '07', 'serie': 'FC01', 'numero': '8', 'motivo': 'Nota emitida por duplicado'}]}


def _t(r, ruta):
    return r.findtext(ruta, namespaces=baja.TODO)


def test_nombre_identificador_y_plazo_de_siete_dias_desde_la_cdr():
    assert baja.identificador('2026-12-24', 3) == 'RA-20261224-3'
    assert baja.nombre('20608231359', '2026-12-24', 3) == '20608231359-RA-20261224-3'
    assert baja.limite(date(2026, 12, 22)) == date(2026, 12, 29)
    assert baja.limite(date(2026, 12, 28)) == date(2027, 1, 4)


def test_construye_la_comunicacion_con_sus_lineas():
    r = baja.construir(DATOS)
    assert etree.QName(r).localname == 'VoidedDocuments' and r.nsmap[None] == baja.RAIZ_NS
    assert [_t(r, x) for x in ('cbc:UBLVersionID', 'cbc:CustomizationID', 'cbc:ID', 'cbc:ReferenceDate', 'cbc:IssueDate')] == ['2.0', '1.0', 'RA-20261224-3', '2026-12-22', '2026-12-24']
    assert [_t(r, x) for x in ('cac:AccountingSupplierParty/cbc:CustomerAssignedAccountID', 'cac:AccountingSupplierParty/cbc:AdditionalAccountID',
                               'cac:AccountingSupplierParty/cac:Party/cac:PartyLegalEntity/cbc:RegistrationName')] == ['20608231359', '6', 'EMPRESA PRUEBA S.A.C.']
    lineas = [[_t(ln, x) for x in ('cbc:LineID', 'cbc:DocumentTypeCode', 'sac:DocumentSerialID', 'sac:DocumentNumberID', 'sac:VoidReasonDescription')]
              for ln in r.findall('sac:VoidedDocumentsLine', baja.TODO)]
    assert lineas == [['1', '01', 'F001', '125', 'Error en el RUC del cliente'], ['2', '07', 'FC01', '8', 'Nota emitida por duplicado']]
    assert baja.errores(etree.tostring(r)) == []


def test_la_firma_es_valida_y_la_comunicacion_cumple_la_guia():
    pfx, cert = _pfx(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    contenido, resumen = firma.firmar(baja.construir(DATOS), firma.leer_pfx(pfx, 'clave')['pem'])
    assert baja.errores(contenido) == [] and len(resumen) >= 20
    XMLVerifier().verify(contenido, x509_cert=cert, expect_config=SHA1)


def test_errores_de_la_guia():
    mal = {**DATOS, 'fecha_referencia': '2026-12-25', 'emisor': {'ruc': '12345678901', 'razon_social': ' '},
           'lineas': [{'tipo': '03', 'serie': 'B001', 'numero': '0', 'motivo': 'x' * 101}]}
    assert baja.errores(etree.tostring(baja.construir(mal))) == [
        'la fecha de los comprobantes (ReferenceDate) no puede ser posterior a la de la comunicación (IssueDate)', 'el RUC del emisor no es válido',
        'falta la razón social del emisor', 'línea 1: solo factura (01) y notas (07, 08) se dan de baja con esta comunicación',
        'línea 1: la serie debe ser de factura (F y tres caracteres)', 'línea 1: el número debe tener de 1 a 8 dígitos', 'línea 1: el motivo debe tener de 1 a 100 caracteres']
    assert baja.errores(b'<Invoice/>') == ['la raíz debe ser VoidedDocuments']
    assert baja.errores(b'<x')[0].startswith('XML ilegible')


def test_no_resuelve_entidades_externas():
    xml = b'<?xml version="1.0"?><!DOCTYPE r [<!ENTITY x SYSTEM "file:///etc/passwd">]><VoidedDocuments xmlns="' + baja.RAIZ_NS.encode() + b'"><x>&x;</x></VoidedDocuments>'
    assert 'root' not in ' '.join(baja.errores(xml))


def test_resumen_de_reversiones_rr_de_retencion_y_percepcion():
    rr = {**DATOS, 'prefijo': 'RR', 'lineas': [{'tipo': '20', 'serie': 'R001', 'numero': '7', 'motivo': 'Tasa mal aplicada'},
                                              {'tipo': '40', 'serie': 'P001', 'numero': '4', 'motivo': 'Cliente equivocado'}]}
    assert (baja.identificador('2026-12-24', 3, 'RR'), baja.nombre('20608231359', '2026-12-24', 3, 'RR')) == ('RR-20261224-3', '20608231359-RR-20261224-3')
    r = baja.construir(rr)
    assert _t(r, 'cbc:ID') == 'RR-20261224-3'
    contenido = etree.tostring(r)
    assert baja.errores(contenido, 'RR') == []
    assert baja.errores(contenido) == ['ID debe ser RA-AAAAMMDD-correlativo', 'línea 1: solo factura (01) y notas (07, 08) se dan de baja con esta comunicación',
                                       'línea 1: la serie debe ser de factura (F y tres caracteres)', 'línea 2: solo factura (01) y notas (07, 08) se dan de baja con esta comunicación',
                                       'línea 2: la serie debe ser de factura (F y tres caracteres)']
    malo = {**rr, 'lineas': [{'tipo': '20', 'serie': 'P001', 'numero': '7', 'motivo': 'x'}, {'tipo': '01', 'serie': 'F001', 'numero': '1', 'motivo': 'x'}]}
    assert baja.errores(etree.tostring(baja.construir(malo)), 'RR') == ['línea 1: la serie del tipo 20 empieza con R y tiene tres caracteres más',
                                                                       'línea 2: solo el comprobante de retención (20) y el de percepción (40) se revierten con este resumen']
