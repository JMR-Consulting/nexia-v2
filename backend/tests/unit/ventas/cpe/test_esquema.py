from app.ventas.cpe import esquema

INV = 'urn:oasis:names:specification:ubl:schema:xsd:Invoice-2'
CBC = 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2'


def test_un_documento_incompleto_no_cumple_el_esquema():
    xml = f'<Invoice xmlns="{INV}" xmlns:cbc="{CBC}"><cbc:ID>F001-1</cbc:ID></Invoice>'.encode()
    fallas = esquema.errores(xml)
    assert len(fallas) == 1 and 'IssueDate' in fallas[0] and fallas[0].startswith('línea 1:')


def test_elementos_en_desorden_no_cumplen_el_esquema():
    xml = f'<Invoice xmlns="{INV}" xmlns:cbc="{CBC}"><cbc:IssueDate>2026-11-10</cbc:IssueDate><cbc:ID>F001-1</cbc:ID></Invoice>'.encode()
    assert esquema.errores(xml) != []


def test_otro_documento_ubl_no_se_admite():
    assert esquema.errores(b'<Order xmlns="urn:oasis:names:specification:ubl:schema:xsd:Order-2"/>') == ['documento UBL no soportado: Order']
