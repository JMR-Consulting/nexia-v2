"""Comunicación de baja de facturas y de sus notas electrónicas (D-248): documento VoidedDocuments de SUNAT. Funciones puras.

Reglas (R.S. 097-2012/SUNAT, art. 14, modificado por la R.S. 114-2019/SUNAT, y guía de elaboración de la comunicación de baja):
- Se dan de baja la factura (01) y la nota de crédito o débito vinculada a una factura (07 y 08 de serie F) no entregadas al
  adquirente, aun con CDR de aceptación, a más tardar el sétimo día calendario contado desde el día siguiente al de la CDR.
- Una comunicación agrupa documentos emitidos el mismo día (ReferenceDate); su número es RA-AAAAMMDD-correlativo, con la fecha
  en que se genera (IssueDate); el archivo se llama RUC-RA-AAAAMMDD-correlativo.
- Cada línea lleva tipo, serie, número y el motivo de la baja (hasta 100 caracteres).
- La boleta (03) no va aquí: se da de baja en el resumen diario.

D-255: el mismo documento, con prefijo RR, es el resumen diario de reversiones de comprobantes de retención (20, serie R) y de
percepción (40, serie P) (R.S. 274-2015/SUNAT): se comunica hasta el sétimo día calendario desde que se informó la reversión al receptor.
"""
import re
from datetime import date, timedelta

from lxml import etree

from app.ventas.cpe.ubl import FIRMA_ID, NS

RAIZ_NS = 'urn:sunat:names:specification:ubl:peru:schema:xsd:VoidedDocuments-1'
SAC = 'urn:sunat:names:specification:ubl:peru:schema:xsd:SunatAggregateComponents-1'
TODO = {**NS, 'sac': SAC}
TIPOS = ('01', '07', '08')
TIPOS_RR = {'20': 'R', '40': 'P'}                    # comprobante de retención y de percepción, con la letra de su serie
PLAZO_DIAS = 7
SEGURO = etree.XMLParser(resolve_entities=False, no_network=True)


def identificador(fecha_generacion: str, correlativo: int, prefijo: str = 'RA') -> str:
    return f"{prefijo}-{fecha_generacion.replace('-', '')}-{correlativo}"


def nombre(ruc: str, fecha_generacion: str, correlativo: int, prefijo: str = 'RA') -> str:
    """Nombre del archivo: RUC-RA-AAAAMMDD-correlativo (sin extensión); RR en las reversiones."""
    return f'{ruc}-{identificador(fecha_generacion, correlativo, prefijo)}'


def limite(fecha_cdr: date) -> date:
    """Último día para comunicar la baja: sétimo día calendario desde el día siguiente al de la CDR."""
    return fecha_cdr + timedelta(days=PLAZO_DIAS)


def _e(padre, etiqueta: str, texto: str | None = None, **atributos) -> etree._Element:
    p, n = etiqueta.split(':')
    el = etree.SubElement(padre, f'{{{TODO[p]}}}{n}', {k: v for k, v in atributos.items() if v is not None})
    if texto is not None:
        el.text = texto
    return el


def construir(d: dict) -> etree._Element:
    """d: fecha_generacion, correlativo, fecha_referencia, emisor {ruc, razon_social} y lineas [{tipo, serie, numero, motivo}].
    Devuelve el XML sin firmar, con ext:ExtensionContent vacío donde va la firma."""
    r = etree.Element(f'{{{RAIZ_NS}}}VoidedDocuments', nsmap={None: RAIZ_NS, **TODO})
    _e(_e(_e(r, 'ext:UBLExtensions'), 'ext:UBLExtension'), 'ext:ExtensionContent')
    _e(r, 'cbc:UBLVersionID', '2.0')
    _e(r, 'cbc:CustomizationID', '1.0')
    _e(r, 'cbc:ID', identificador(d['fecha_generacion'], d['correlativo'], d.get('prefijo', 'RA')))
    _e(r, 'cbc:ReferenceDate', d['fecha_referencia'])
    _e(r, 'cbc:IssueDate', d['fecha_generacion'])
    em = d['emisor']
    firma = _e(r, 'cac:Signature')
    _e(firma, 'cbc:ID', FIRMA_ID)
    sp = _e(firma, 'cac:SignatoryParty')
    _e(_e(sp, 'cac:PartyIdentification'), 'cbc:ID', em['ruc'])
    _e(_e(sp, 'cac:PartyName'), 'cbc:Name', em['razon_social'])
    _e(_e(_e(firma, 'cac:DigitalSignatureAttachment'), 'cac:ExternalReference'), 'cbc:URI', f'#{FIRMA_ID}')
    sup = _e(r, 'cac:AccountingSupplierParty')
    _e(sup, 'cbc:CustomerAssignedAccountID', em['ruc'])
    _e(sup, 'cbc:AdditionalAccountID', '6')
    _e(_e(_e(sup, 'cac:Party'), 'cac:PartyLegalEntity'), 'cbc:RegistrationName', em['razon_social'])
    for n, x in enumerate(d['lineas'], 1):
        ln = _e(r, 'sac:VoidedDocumentsLine')
        _e(ln, 'cbc:LineID', str(n))
        _e(ln, 'cbc:DocumentTypeCode', x['tipo'])
        _e(ln, 'sac:DocumentSerialID', x['serie'])
        _e(ln, 'sac:DocumentNumberID', str(int(x['numero'])))
        _e(ln, 'sac:VoidReasonDescription', x['motivo'])
    return r


def errores(xml: bytes, prefijo: str = 'RA') -> list[str]:
    """Estructura y valores que exige la guía de SUNAT para la comunicación de baja (RA) o el resumen de reversiones (RR); lista vacía si cumple."""
    try:
        r = etree.fromstring(xml, SEGURO)
    except etree.XMLSyntaxError as ex:
        return [f'XML ilegible: {ex}']
    f = []
    if r.tag != f'{{{RAIZ_NS}}}VoidedDocuments':
        return ['la raíz debe ser VoidedDocuments']
    t = lambda ruta: r.findtext(ruta, namespaces=TODO)
    if r.find('ext:UBLExtensions/ext:UBLExtension/ext:ExtensionContent', TODO) is None:
        f.append('falta ext:ExtensionContent para la firma')
    if (t('cbc:UBLVersionID'), t('cbc:CustomizationID')) != ('2.0', '1.0'):
        f.append('UBLVersionID debe ser 2.0 y CustomizationID 1.0')
    ident, ref, emi = t('cbc:ID') or '', t('cbc:ReferenceDate') or '', t('cbc:IssueDate') or ''
    if not re.fullmatch(prefijo + r'-[0-9]{8}-[0-9]{1,5}', ident):
        f.append(f'ID debe ser {prefijo}-AAAAMMDD-correlativo')
    try:
        if date.fromisoformat(ref) > date.fromisoformat(emi):
            f.append('la fecha de los comprobantes (ReferenceDate) no puede ser posterior a la de la comunicación (IssueDate)')
        if ident[3:11] != emi.replace('-', ''):
            f.append('la fecha del ID debe ser la de la comunicación (IssueDate)')
    except ValueError:
        f.append('ReferenceDate e IssueDate deben ser fechas AAAA-MM-DD')
    if not re.fullmatch(r'(10|15|17|20)[0-9]{9}', t('cac:AccountingSupplierParty/cbc:CustomerAssignedAccountID') or ''):
        f.append('el RUC del emisor no es válido')
    if t('cac:AccountingSupplierParty/cbc:AdditionalAccountID') != '6':
        f.append('el tipo de documento del emisor debe ser 6 (RUC)')
    if not (t('cac:AccountingSupplierParty/cac:Party/cac:PartyLegalEntity/cbc:RegistrationName') or '').strip():
        f.append('falta la razón social del emisor')
    lineas = r.findall('sac:VoidedDocumentsLine', TODO)
    if not lineas:
        f.append('la comunicación debe tener al menos una línea')
    for n, ln in enumerate(lineas, 1):
        x = lambda ruta: ln.findtext(ruta, namespaces=TODO) or ''
        if x('cbc:LineID') != str(n):
            f.append(f'línea {n}: LineID debe ser {n}')
        tipo = x('cbc:DocumentTypeCode')
        if prefijo == 'RR':
            if tipo not in TIPOS_RR:
                f.append(f'línea {n}: solo el comprobante de retención (20) y el de percepción (40) se revierten con este resumen')
            elif not re.fullmatch(TIPOS_RR[tipo] + r'[A-Z0-9]{3}', x('sac:DocumentSerialID')):
                f.append(f'línea {n}: la serie del tipo {tipo} empieza con {TIPOS_RR[tipo]} y tiene tres caracteres más')
        else:
            if tipo not in TIPOS:
                f.append(f'línea {n}: solo factura (01) y notas (07, 08) se dan de baja con esta comunicación')
            if not re.fullmatch(r'F[A-Z0-9]{3}', x('sac:DocumentSerialID')):
                f.append(f'línea {n}: la serie debe ser de factura (F y tres caracteres)')
        if not re.fullmatch(r'[1-9][0-9]{0,7}', x('sac:DocumentNumberID')):
            f.append(f'línea {n}: el número debe tener de 1 a 8 dígitos')
        if not 1 <= len(x('sac:VoidReasonDescription').strip()) <= 100:
            f.append(f'línea {n}: el motivo debe tener de 1 a 100 caracteres')
    return f
