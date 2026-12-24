from app.contabilidad import ple_validacion as v

SIN_CIERRE = '20261100|a-1|M1|104101'


def _linea(**cambios) -> str:
    """Registro 5.1 válido de 21 campos; cambios = {campo (1 a 21): valor}."""
    f = ['20261100', 'a-1', 'M1', '104101', '', '', 'PEN', '6', '20512345671', '01', 'F001', '123', '05/11/2026', '', '04/11/2026', 'Venta', '',
         '100.00', '0.00', '', '1']
    for k, x in cambios.items():
        f[int(k[1:]) - 1] = x
    return '|'.join(f) + '|\r\n'


def _par(**cambios) -> str:
    return _linea(**cambios) + _linea(c3='M2', c18='0.00', c19='100.00')


def test_ruc_por_modulo_11():
    assert (v.ruc_valido('20512345671'), v.ruc_valido('20512345678'), v.ruc_valido('30512345671'), v.ruc_valido('2051234567')) == (True, False, False, False)


def test_un_asiento_cuadrado_y_bien_formado_no_tiene_observaciones():
    assert v.validar_diario(_par(), '2026-11', {'104101'}) == []


def test_formatos_de_campo():
    casos = {'c1': ('20261300', 1), 'c3': ('X1', 3), 'c4': ('10410A', 4), 'c7': ('soles', 7), 'c13': ('2026-11-05', 13), 'c15': ('01/12/2026', 15),
             'c16': ('', 16), 'c18': ('1,000.00', 18), 'c21': ('5', 21), 'c20': ('140100&202611&x&M1', 20)}
    for campo, (valor, esperado) in casos.items():
        obs = v.validar_diario(_linea(**{campo: valor}) + _linea(c3='M2', c18='0.00', c19='100.00'), '2026-11', set())
        assert esperado in [c for n, c, m in obs if n == 1], (campo, obs)


def test_documento_de_identidad_y_comprobante():
    assert v.validar_diario(_par(c9='20512345678'), '2026-11', set()) == [(1, 9, 'el RUC 20512345678 no pasa el dígito verificador')]
    assert v.validar_diario(_par(c8='1', c9='4000001'), '2026-11', set()) == [(1, 9, 'el documento tipo 1 debe tener exactamente 8 caracteres')]
    assert v.validar_diario(_par(c8='', c9='40000001'), '2026-11', set()) == [(1, 8, 'falta el tipo de documento de identidad del número informado')]
    assert v.validar_diario(_par(c11='B001'), '2026-11', set()) == [
        (1, 11, 'la serie «B001» no corresponde al tipo 01: 4 dígitos si es físico o E001, F[A-Z0-9]{3} si es electrónico')]
    assert v.validar_diario(_par(c12='0'), '2026-11', set()) == [(1, 12, 'el número del comprobante tipo 01 debe ser numérico, mayor a cero y de hasta 8 dígitos')]
    assert v.validar_diario(_par(c10='00', c11='ASI', c12='ASI-7'), '2026-11', set()) == []


def test_cuadre_exclusion_cuenta_del_plan_y_llave_unica():
    assert v.validar_diario(_linea(), '2026-11', set()) == [(0, 18, 'el total del cargo (100.00) no es igual al total del abono (0.00)')]
    assert v.validar_diario(_par(c19='100.00'), '2026-11', set()) == [(1, 18, 'el cargo y el abono son excluyentes'),
                                                                      (0, 18, 'el total del cargo (100.00) no es igual al total del abono (200.00)')]
    assert v.validar_diario(_par(), '2026-11', {'101'}) == [(1, 4, 'la cuenta 104101 no está en el detalle del plan contable (5.3)'),
                                                            (2, 4, 'la cuenta 104101 no está en el detalle del plan contable (5.3)')]
    assert v.validar_diario(_linea() + _linea(c18='0.00', c19='100.00'), '2026-11', set()) == [
        (2, 0, 'repite la llave única (periodo, CUO, correlativo, cuenta y número de documento)')]


def test_estructura_del_registro():
    assert v.validar_diario('20261100|a|M1|\r\n', '2026-11', set()) == [(1, 0, 'tiene 3 campos y la estructura pide 21')]
    assert v.validar_diario(SIN_CIERRE, '2026-11', set()) == [(1, 0, 'el registro no termina en «|»')]


def test_plan_5_3():
    assert v.validar_plan('20261100|101|Caja|01||||1|\r\n20261100|104101|Cuentas corrientes|01||||1|\r\n', '2026-11') == []
    assert v.validar_plan('20261100|10|Efectivo|01||||1|\r\n20261100|101|Caja / bancos|18||||1|\r\n20261100|101|Caja|01||||1|\r\n', '2026-11') == [
        (1, 2, 'la cuenta debe ser numérica de 3 a 24 dígitos'), (2, 3, 'contiene «|», «/» o «\\»'), (2, 4, 'el plan de cuentas debe ser un código de la tabla 17'),
        (3, 2, 'la cuenta 101 está repetida')]


def test_nombre_del_archivo():
    assert v.validar_nombre('LE2051234567120261100050100001111.TXT', '20512345671', '2026-11', '050100', True) == []
    assert v.validar_nombre('LE2051234567120261100050100001011.TXT', '20512345671', '2026-11', '050100', True) == [
        'el indicador de contenido del nombre no coincide con el archivo']
    assert v.validar_nombre('LE2051234567120261100050100001111.txt', '20512345671', '2026-11', '050100', True) == [
        'el nombre «LE2051234567120261100050100001111.txt» no sigue la estructura LE + RUC + AAAA + MM + 00 + libro + 00 + O + I + M + 1 .TXT']
