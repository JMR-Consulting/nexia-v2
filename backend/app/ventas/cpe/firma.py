"""Firma digital del comprobante (XMLDSig con firma envolvente, como exige SUNAT para la emisión electrónica) y lectura del
certificado digital del emisor.

- Canonicalización C14N inclusiva 1.0 (http://www.w3.org/TR/2001/REC-xml-c14n-20010315).
- Referencia al documento completo (URI="") con la transformación enveloped-signature; resumen SHA-1 y firma RSA-SHA1,
  los algoritmos de la guía de SUNAT para el UBL 2.1.
- La firma va en ext:UBLExtensions/ext:UBLExtension/ext:ExtensionContent con Id igual al de cac:Signature; KeyInfo lleva el
  certificado X.509 del emisor.
- El DigestValue es el «valor resumen» que se imprime en la representación impresa del comprobante.
"""
import base64
import hashlib
from datetime import date

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from lxml import etree

from app.ventas.cpe.ubl import FIRMA_ID, NS

DS = NS['ds']
C14N = 'http://www.w3.org/TR/2001/REC-xml-c14n-20010315'
RSA_SHA1 = 'http://www.w3.org/2000/09/xmldsig#rsa-sha1'
SHA1 = 'http://www.w3.org/2000/09/xmldsig#sha1'
ENVOLVENTE = 'http://www.w3.org/2000/09/xmldsig#enveloped-signature'


class CertificadoInvalido(ValueError):
    pass


def leer_pfx(contenido: bytes, clave: str) -> dict:
    """Abre el certificado .pfx/.p12 con su clave y devuelve la llave y el certificado en PEM, el titular y el vencimiento."""
    try:
        llave, cert, _ = pkcs12.load_key_and_certificates(contenido, clave.encode())
    except (ValueError, TypeError) as ex:
        raise CertificadoInvalido('el certificado no se abre con esa clave o no es un archivo .pfx/.p12') from ex
    if llave is None or cert is None:
        raise CertificadoInvalido('el archivo no trae la llave privada y el certificado')
    if not isinstance(llave, rsa.RSAPrivateKey):
        raise CertificadoInvalido('la llave del certificado debe ser RSA')
    pem = (llave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
           + cert.public_bytes(serialization.Encoding.PEM)).decode()
    return {'pem': pem, 'titular': cert.subject.rfc4514_string()[:200], 'vence': cert.not_valid_after_utc.date()}


def _cargar(pem: str):
    llave = serialization.load_pem_private_key(pem.encode(), password=None)
    cert = x509.load_pem_x509_certificate(pem.encode())
    return llave, cert


def vence(pem: str) -> date:
    return _cargar(pem)[1].not_valid_after_utc.date()


def _e(padre, nombre: str, texto: str | None = None, **atributos):
    el = etree.SubElement(padre, f'{{{DS}}}{nombre}', atributos)
    if texto is not None:
        el.text = texto
    return el


def firmar(raiz: etree._Element, pem: str) -> tuple[bytes, str]:
    """Firma el documento en su sitio y devuelve el XML serializado (UTF-8) y el valor resumen (DigestValue)."""
    llave, cert = _cargar(pem)
    contenido = raiz.find('ext:UBLExtensions/ext:UBLExtension/ext:ExtensionContent', NS)
    if contenido is None or len(contenido):
        raise ValueError('el documento debe traer ext:ExtensionContent vacío para la firma')
    resumen = base64.b64encode(hashlib.sha1(etree.tostring(raiz, method='c14n')).digest()).decode()
    firma = _e(contenido, 'Signature', Id=FIRMA_ID)
    si = _e(firma, 'SignedInfo')
    _e(si, 'CanonicalizationMethod', Algorithm=C14N)
    _e(si, 'SignatureMethod', Algorithm=RSA_SHA1)
    ref = _e(si, 'Reference', URI='')
    _e(_e(ref, 'Transforms'), 'Transform', Algorithm=ENVOLVENTE)
    _e(ref, 'DigestMethod', Algorithm=SHA1)
    _e(ref, 'DigestValue', resumen)
    valor = _e(firma, 'SignatureValue')
    _e(_e(_e(firma, 'KeyInfo'), 'X509Data'), 'X509Certificate', base64.b64encode(cert.public_bytes(serialization.Encoding.DER)).decode())
    # C14N inclusiva de SignedInfo en su contexto: incluye los espacios de nombres que hereda del documento
    valor.text = base64.b64encode(llave.sign(etree.tostring(si, method='c14n'), padding.PKCS1v15(), hashes.SHA1())).decode()
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + etree.tostring(raiz, encoding='UTF-8', xml_declaration=False), resumen
