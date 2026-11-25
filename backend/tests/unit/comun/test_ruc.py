from app.comun.ruc import ruc_valido


def test_acepta_ruc_reales_con_digito_verificador_correcto():
    assert [ruc_valido(r) for r in ('20131312955', '20100047218', '10000000006')] == [True, True, True]


def test_rechaza_digito_verificador_incorrecto():
    assert [ruc_valido(r) for r in ('20131312954', '20131312956', '20555555551')] == [False, False, False]


def test_resto_10_da_digito_0_y_resto_11_da_digito_1():
    # 2000000001: suma 12, 11 - 12 % 11 = 10 -> 0 · 2000000006: suma 22, 11 - 22 % 11 = 11 -> 1
    assert [ruc_valido('20000000010'), ruc_valido('20000000061'), ruc_valido('20000000011'), ruc_valido('20000000060')] == [True, True, False, False]


def test_rechaza_longitud_o_caracteres_invalidos():
    assert [ruc_valido(r) for r in ('2013131295', '201313129551', '2013131295A', '')] == [False, False, False, False]
