from tests.integration.utils import activo_fijo as af
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

URL = '/api/activo-fijo/ple/{}'


def test_registro_de_activos_fijos_7_1_del_ejercicio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    v = af.activo(cliente, t, adquisicion='2025-01-10', corte='2026-01', acumulada_inicial='65000.00', tributaria_inicial='78000.00')
    m = af.activo(cliente, t, codigo='MUE-001', descripcion='Escritorios', clase='MUE', marca=None, modelo=None, placa=None, centro_costo='ADM',
                  costo='12000.00', residual='0', adquisicion='2026-02-10')
    af.depreciar(cliente, t, '2026-02')
    af.depreciar(cliente, t, '2026-03')
    r = cliente.get(URL.format('2026'), headers=cabecera(t))
    cuenta_mue = ejecutar(url_admin_bd, "SELECT cuenta_activo FROM af_clase WHERE empresa_id = %s AND codigo = 'MUE'", (e['id'],))[0][0]
    cuenta_veh = ejecutar(url_admin_bd, "SELECT cuenta_activo FROM af_clase WHERE empresa_id = %s AND codigo = 'VEH'", (e['id'],))[0][0]
    # escritorios comprados en el año: adquisición; camión de 2025: saldo inicial, depreciación previa 65,000 (carga) y 10,000 del año
    assert (r.status_code, r.headers['content-disposition'], r.text) == (200, f'attachment; filename="LE{e["ruc"]}20260000070100001111.TXT"',
        f"20260000|{m['id']}|M1|9|MUE-001|||1|{cuenta_mue}|9|Escritorios|-|-|-|0.00|12000.00|0.00|0.00|0.00|0.00|0.00|0.00|0.00|10/02/2026|10/02/2026|1|-|10.00|"
        "0.00|200.00|0.00|0.00|0.00|0.00|0.00|0.00|1|\r\n"
        f"20260000|{v['id']}|M2|9|VEH-001|||1|{cuenta_veh}|9|Camión Volvo FH 460|Volvo|FH 460|ABC-123|360000.00|0.00|0.00|0.00|0.00|0.00|0.00|0.00|0.00|"
        "10/01/2025|10/01/2025|1|-|20.00|65000.00|10000.00|0.00|0.00|0.00|0.00|0.00|0.00|1|\r\n")


def test_ejercicio_sin_bienes_da_el_archivo_vacio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(URL.format('2026'), headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.headers['content-disposition'], r.text) == (200, f'attachment; filename="LE{e["ruc"]}20260000070100001011.TXT"', '')


def test_no_incluye_bienes_de_otra_empresa(cliente, url_admin_bd):
    a, b = empresa(url_admin_bd), empresa(url_admin_bd)
    af.activo(cliente, token(cliente, a['admin']))
    assert cliente.get(URL.format('2026'), headers=cabecera(token(cliente, b['admin']))).text == ''


def test_anio_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    for anio in ('26', '2026-01', "2026' OR '1'='1"):
        assert cliente.get(URL.format(anio), headers=cabecera(t)).status_code in (404, 422), anio
    assert cliente.get(URL.format('1999'), headers=cabecera(t)).status_code == 422
    c = empresa(url_admin_bd, edicion='confeccion')
    r = cliente.get(URL.format('2026'), headers=cabecera(token(cliente, c['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Activo fijo'})
    assert cliente.get(URL.format('2026')).status_code == 401
