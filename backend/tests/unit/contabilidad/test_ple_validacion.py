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


def _inv(**cambios) -> str:
    """Registro 13.1 válido de 27 campos: compra de 5 a 120 sobre un saldo de 10 a 100."""
    f = ['20261100', 'a-1', 'M2', '0000001', '9', '01', 'MOC-01', '', '', '05/11/2026', '01', 'F001', '2', '02', 'Mochila', 'NIU', '1',
         '5.00000000', '120.00000000', '600.00', '0.00000000', '0.00000000', '0.00', '15.00000000', '106.66666667', '1600.00', '1']
    for k, x in cambios.items():
        f[int(k[1:]) - 1] = x
    return '|'.join(f) + '|\r\n'


SALDO = '20261100|SI|A1|0000001|9|01|MOC-01|||01/11/2026|00|0|0|16|Mochila|NIU|1|10.00000000|100.00000000|1000.00|0.00000000|0.00000000|0.00|10.00000000|100.00000000|1000.00|1|\r\n'


def test_inventario_13_1_valido_y_sus_reglas():
    assert v.validar_inventario(SALDO + _inv(), '2026-11') == []
    assert v.validar_inventario(SALDO + _inv(c6=''), '2026-11') == [(2, 6, 'la existencia MOC-01 no tiene tipo de existencia de la tabla 5: asígnelo en su rubro (Maestros › Rubros)')]
    assert v.validar_inventario(SALDO + _inv(c11='00'), '2026-11') == [(2, 11, 'la operación 02 exige el comprobante o la guía que la sustenta (no puede ser 00)')]
    assert v.validar_inventario(SALDO + _inv(c16='UND'), '2026-11') == [(2, 16, 'la unidad UND no está en la tabla 6')]
    assert v.validar_inventario(SALDO + _inv(c14='40'), '2026-11') == [(2, 14, 'el tipo de operación debe ser de la tabla 12')]
    assert v.validar_inventario(SALDO + _inv(c20='700.00', c26='1700.00'), '2026-11') == [(2, 20, 'el costo total no es la cantidad por el costo unitario'),
                                                                                       (2, 26, 'el costo total no es la cantidad por el costo unitario')]
    assert v.validar_inventario(SALDO + _inv(c24='16.00000000', c25='100.00000000'), '2026-11') == [
        (2, 24, 'el saldo final no es el saldo anterior más la entrada y menos la salida')]
    assert v.validar_inventario(SALDO + _inv(c10='01/12/2026'), '2026-11') == [(2, 10, 'la fecha debe tener el formato DD/MM/AAAA y estar dentro del periodo')]


def _af(**cambios) -> str:
    f = ['20260000', 'a-1', 'M1', '9', 'VEH-001', '', '', '1', '334101', '9', 'Camión', 'Volvo', 'FH', 'ABC-123', '360000.00', *['0.00'] * 8,
         '10/01/2025', '10/01/2025', '1', '-', '20.00', '65000.00', '10000.00', *['0.00'] * 6, '1']
    for k, x in cambios.items():
        f[int(k[1:]) - 1] = x
    return '|'.join(f) + '|\r\n'


def test_activos_7_1_valido_y_sus_reglas():
    assert v.validar_activos(_af(), '2026') == []
    assert v.validar_activos(_af(c1='20261200'), '2026') == [(1, 1, 'el periodo del registro anual debe ser 20260000')]
    assert v.validar_activos(_af(c12=''), '2026') == [(1, 12, 'es obligatorio')]
    assert v.validar_activos(_af(c26='3', c28='120.00'), '2026') == [(1, 26, 'el método de depreciación debe ser de la tabla 20'),
                                                                     (1, 28, 'el porcentaje debe ser ###.## entre 0 y 100')]
    assert v.validar_activos(_af(c25='01/01/2027'), '2026') == [(1, 25, 'la fecha debe tener el formato DD/MM/AAAA y no ser posterior al ejercicio')]
    assert v.validar_activos(_af() + _af(), '2026') == [(2, 0, 'repite la llave única (periodo, CUO, correlativo, catálogo y código del activo)')]
    assert v.validar_nombre('LE2051234567120260000070100001111.TXT', '20512345671', '2026', '070100', True) == []
