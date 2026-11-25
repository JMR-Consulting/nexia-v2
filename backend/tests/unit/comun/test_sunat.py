from app.comun.sunat import aviso_sunat

FIN = 'según el padrón de SUNAT: verifique antes de registrar operaciones con este contribuyente'


def test_activo_y_habido_no_lleva_aviso():
    assert aviso_sunat('20131312955', 'ACTIVO', 'HABIDO') is None


def test_ruc_que_no_figura_en_el_padron_no_lleva_aviso():
    assert aviso_sunat('20131312955', None, None) is None


def test_baja_de_oficio_y_no_habido():
    assert aviso_sunat('20131312955', 'BAJA DE OFICIO', 'NO HABIDO') == f'RUC 20131312955 con estado BAJA DE OFICIO y con domicilio NO HABIDO {FIN}'


def test_solo_baja():
    assert aviso_sunat('20131312955', 'BAJA DEFINITIVA', 'HABIDO') == f'RUC 20131312955 con estado BAJA DEFINITIVA {FIN}'


def test_solo_domicilio_observado():
    assert aviso_sunat('20131312955', 'ACTIVO', 'NO HALLADO') == f'RUC 20131312955 con domicilio NO HALLADO {FIN}'
