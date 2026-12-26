from tests.integration.utils import activo_fijo as af
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/activo-fijo/ple/inventarios-balances/{}/030900'
SOFTWARE = {'codigo': 'SOF', 'nombre': 'Programas de computadora', 'cuenta_activo': '343111', 'cuenta_acumulada': '394311', 'cuenta_gasto': '684311',
            'metodo': 'linea_recta', 'vida_util_meses': 48, 'tasa_tributaria': '25.00'}


def test_intangibles_con_su_amortizacion_acumulada_a_la_fecha(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.post('/api/activo-fijo/clases', json=SOFTWARE, headers=cabecera(t)).status_code == 201
    # el camión (cuenta 33) no va al 3.9; el ERP, con su amortización hasta el corte, sí
    af.activo(cliente, t)
    erp = af.activo(cliente, t, codigo='SOF-001', descripcion='Licencia perpetua del ERP', clase='SOF', placa=None, marca=None, modelo=None, costo='48000.00',
                    residual='0.00', adquisicion='2025-01-02', corte='2025-12', acumulada_inicial='12000.00')
    r = cliente.get(URL.format('2026-12-31'), headers=cabecera(t))
    assert (r.status_code, r.text) == (200, f'20261231|{erp["id"]}|M1|02/01/2025|343111|Licencia perpetua del ERP|48000.00|12000.00|1|\r\n')
    assert r.headers['content-disposition'] == f'attachment; filename="LE{e["ruc"]}20261231030900011111.TXT"'
    # el intangible no va al Registro de Activos Fijos 7.1; el camión sí
    registro = cliente.get('/api/activo-fijo/ple/2026', headers=cabecera(t)).text
    assert ('SOF-001' in registro, 'VEH-001' in registro) == (False, True)
    # antes de contratar el módulo no hay 3.9
    r = cliente.get(URL.format('2024-12-31'), headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Activo fijo'})
    assert cliente.get(URL.format('2026-12-31'), headers=cabecera(token(cliente, empresa(url_admin_bd)['admin']))).text == ''


def test_fecha_invalida_422_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    assert cliente.get(URL.format('2026-02-30'), headers=cabecera(t)).status_code == 422
    assert cliente.get(URL.format('2026-13-01'), headers=cabecera(t)).status_code == 422
    r = cliente.get(URL.format('2026-12-31'))
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
