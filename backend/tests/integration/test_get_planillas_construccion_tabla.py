from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token


def test_muestra_la_tabla_del_convenio_por_categoria_y_vigencia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.construccion(url_admin_bd, e)
    r = cliente.get('/api/planillas/construccion/tabla', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, {'jornales': [
        {'desde': '2026-01-01', 'categoria': 'oficial', 'jornal': '69.75', 'buc': '0.3000', 'movilidad': '8.60'},
        {'desde': '2026-01-01', 'categoria': 'operario', 'jornal': '89.30', 'buc': '0.3200', 'movilidad': '8.60'},
        {'desde': '2026-01-01', 'categoria': 'peon', 'jornal': '62.80', 'buc': '0.3000', 'movilidad': '8.60'}],
        'tasas': [{'desde': '2026-01-01', 'cts': '0.1500', 'vacaciones': '0.1000', 'gratificacion': '0.2222', 'conafovicer': '0.0200', 'capacitacion': '0.0045',
                   'extra_1': '0.6000', 'extra_2': '1.0000', 'altura': '0.0800', 'asfalto': '4.50', 'bae_equipo_mediano': '0.0800', 'bae_equipo_pesado': '0.1000', 'bae_electromecanico': '0.2200', 'bae_soldador_6g': '0.2500', 'bae_topografo': '0.0900', 'nocturno': '0.2000', 'agua': '0.2000',
         'escolaridad_jornales': '30.00', 'escolaridad_pago': 'mensual', 'escolaridad_mes': 3,
         'feriado_sobretasa': '1.0000', 'feriado_buc': '0.1000', 'feriado_bae': '0.2500'}]})


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/construccion/tabla')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
