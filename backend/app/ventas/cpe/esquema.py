"""Validación del comprobante contra los esquemas oficiales UBL 2.1 de OASIS (carpeta xsd, copia sin cambios de
docs.oasis-open.org/ubl/os-UBL-2.1/xsd; DespatchAdvice en su versión runtime, xsdrt, D-250). La firma va dentro de ext:ExtensionContent, que el esquema valida en modo «lax»: el
esquema de firmas de UBL no se incluye (se resuelve vacío) y la firma se comprueba aparte, criptográficamente.
El comprobante de retención (D-252) y el de percepción (D-255) siguen el esquema UBL 2.0 de SUNAT (Retention-1 y Perception-1, carpeta
xsd/v20), con ext:ExtensionContent sin validar."""
import os
from functools import lru_cache

from lxml import etree

XSD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'xsd', 'maindoc')
XSD20 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'xsd', 'v20', 'maindoc')
FIRMAS_VACIO = (b'<xsd:schema xmlns:xsd="http://www.w3.org/2001/XMLSchema" '
                b'targetNamespace="urn:oasis:names:specification:ubl:schema:xsd:CommonSignatureComponents-2"/>')


class _Resolver(etree.Resolver):
    def resolve(self, url, id_publico, contexto):
        if url.endswith('UBL-CommonSignatureComponents-2.1.xsd'):
            return self.resolve_string(FIRMAS_VACIO, contexto)
        return None


@lru_cache
def _esquema(documento: str) -> etree.XMLSchema:
    p = etree.XMLParser(no_network=True)
    p.resolvers.add(_Resolver())
    if documento in ('Retention', 'Perception'):
        return etree.XMLSchema(etree.parse(os.path.join(XSD20, f'UBL-{documento}-2.0.xsd'), p))
    return etree.XMLSchema(etree.parse(os.path.join(XSD, f'UBL-{documento}-2.1.xsd'), p))


def errores(xml: bytes) -> list[str]:
    """Lista vacía si el XML cumple el esquema UBL 2.1 de su tipo de documento."""
    raiz = etree.fromstring(xml, etree.XMLParser(resolve_entities=False, no_network=True))
    documento = etree.QName(raiz).localname
    if documento not in ('Invoice', 'CreditNote', 'DebitNote', 'DespatchAdvice', 'Retention', 'Perception'):
        return [f'documento UBL no soportado: {documento}']
    e = _esquema(documento)
    if e.validate(raiz):
        return []
    return [f'línea {x.line}: {x.message}' for x in e.error_log]
