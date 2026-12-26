from tests.integration.utils import activo_fijo as af
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/activo-fijo/ple/inventarios-balances/{}/030900/validacion'
SOFTWARE = {'codigo': 'SOF', 'nombre': 'Programas de computadora', 'cuenta_activo': '343111', 'cuenta_acumulada': '394311', 'cuenta_gasto': '684311',
            'metodo': 'linea_recta', 'vida_util_meses': 48, 'tasa_tributaria': '25.00'}


def test_el_3_9_de_un_intangible_cargado_no_tiene_observaciones(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.post('/api/activo-fijo/clases', json=SOFTWARE, headers=cabecera(t))
    af.activo(cliente, t, codigo='SOF-001', descripcion='Licencia perpetua del ERP', clase='SOF', placa=None, marca=None, modelo=None, costo='48000.00',
              residual='0.00', adquisicion='2025-01-02', corte='2025-12', acumulada_inicial='12000.00')
    r = cliente.get(URL.format('2026-12-31'), headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'libro': '030900', 'nombre_libro': 'Detalle del saldo de la cuenta 34 (intangibles)', 'fecha': '2026-12-31',
                                               'oportunidad': '01', 'archivo': f'LE{e["ruc"]}20261231030900011111.TXT', 'registros': 1, 'observaciones': []})
    r = cliente.get(URL.format('2026-06-30'), headers=cabecera(t), params={'oportunidad': '01'})
    assert (r.status_code, r.json()['archivo'], r.json()['observaciones']) == (200, f'LE{e["ruc"]}20260630030900011111.TXT', [
        {'registro': 0, 'campo': 0, 'mensaje': 'la oportunidad 01 corresponde al balance al 31 de diciembre'}])


def test_oportunidad_invalida_422_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    assert cliente.get(URL.format('2026-12-31'), headers=cabecera(t), params={'oportunidad': '09'}).status_code == 422
    r = cliente.get(URL.format('2026-12-31'))
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
