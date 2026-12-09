import base64
import datetime

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID
from lxml import etree
from signxml import DigestAlgorithm, SignatureConfiguration, SignatureMethod, XMLVerifier

from app.ventas.cpe import esquema, firma, ubl
from tests.unit.ventas.cpe.test_ubl import _venta

SHA1 = SignatureConfiguration(signature_methods=frozenset({SignatureMethod.RSA_SHA1}), digest_algorithms=frozenset({DigestAlgorithm.SHA1}))


def _pfx(llave, clave=b'clave'):
    nombre = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'EMPRESA PRUEBA'), x509.NameAttribute(NameOID.SERIAL_NUMBER, '20608231359')])
    hoy = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(nombre).issuer_name(nombre).public_key(llave.public_key()).serial_number(7)
            .not_valid_before(hoy).not_valid_after(hoy + datetime.timedelta(days=730)).sign(llave, hashes.SHA256()))
    return pkcs12.serialize_key_and_certificates(b'x', llave, cert, None, serialization.BestAvailableEncryption(clave)), cert


def test_lee_el_pfx_con_su_titular_y_vencimiento():
    pfx, _ = _pfx(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    c = firma.leer_pfx(pfx, 'clave')
    assert (c['titular'], c['vence'].isoformat()) == ('2.5.4.5=20608231359,CN=EMPRESA PRUEBA', '2028-01-01')
    assert c['pem'].startswith('-----BEGIN PRIVATE KEY-----') and '-----BEGIN CERTIFICATE-----' in c['pem']
    assert firma.vence(c['pem']).isoformat() == '2028-01-01'


def test_rechaza_clave_equivocada_archivo_invalido_y_llave_no_rsa():
    pfx, _ = _pfx(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    with pytest.raises(firma.CertificadoInvalido, match='no se abre con esa clave'):
        firma.leer_pfx(pfx, 'otra')
    with pytest.raises(firma.CertificadoInvalido, match='no se abre con esa clave'):
        firma.leer_pfx(b'no es un pfx', 'clave')
    pfx_ec, _ = _pfx(ec.generate_private_key(ec.SECP256R1()))
    with pytest.raises(firma.CertificadoInvalido, match='debe ser RSA'):
        firma.leer_pfx(pfx_ec, 'clave')


def test_la_firma_se_verifica_con_el_certificado_y_el_documento_sigue_valido():
    pfx, cert = _pfx(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    pem = firma.leer_pfx(pfx, 'clave')['pem']
    xml, resumen = firma.firmar(ubl.construir(_venta()), pem)
    assert xml.startswith(b'<?xml version="1.0" encoding="UTF-8"?>\n<Invoice ')
    assert esquema.errores(xml) == []
    r = XMLVerifier().verify(xml, x509_cert=cert.public_bytes(serialization.Encoding.PEM).decode(), expect_config=SHA1)
    assert r.signed_xml.findtext('{urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2}ID') == 'F001-15'
    raiz = etree.fromstring(xml)
    assert raiz.find('.//{http://www.w3.org/2000/09/xmldsig#}DigestValue').text == resumen
    assert base64.b64decode(raiz.find('.//{http://www.w3.org/2000/09/xmldsig#}X509Certificate').text) == cert.public_bytes(serialization.Encoding.DER)


def test_un_cambio_despues_de_firmar_rompe_la_firma():
    pfx, cert = _pfx(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    xml, _ = firma.firmar(ubl.construir(_venta()), firma.leer_pfx(pfx, 'clave')['pem'])
    alterado = xml.replace(b'>1180.00<', b'>1.00<')
    with pytest.raises(Exception, match='[Dd]igest'):
        XMLVerifier().verify(alterado, x509_cert=cert.public_bytes(serialization.Encoding.PEM).decode(), expect_config=SHA1)


def test_no_firma_dos_veces():
    pfx, _ = _pfx(rsa.generate_private_key(public_exponent=65537, key_size=2048))
    pem = firma.leer_pfx(pfx, 'clave')['pem']
    r = ubl.construir(_venta())
    firma.firmar(r, pem)
    with pytest.raises(ValueError, match='ExtensionContent vacío'):
        firma.firmar(r, pem)
