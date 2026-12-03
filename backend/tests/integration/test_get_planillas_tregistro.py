from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def _archivo(cliente, t, archivo, **params):
    return cliente.get(f'/api/planillas/t-registro/{archivo}', headers=cabecera(t), params=params)


def _preparar(cliente, url, e, t):
    """Ana (régimen general, ONP, indeterminado desde 2025, obrera, SCTR EsSalud y ONP) y Luis (AFP HABITAT, empleado, cesó el 20/11/2026 por renuncia)."""
    planillas.contrato(url, e, '41234567', 'Ana Torres', '3000.00')
    b = planillas.contrato(url, e, '42345678', 'Luis Quispe', '2500.00', pension='AFP', afp='HABITAT', comision='flujo', ingreso='2026-03-01')
    ejecutar(url, "UPDATE pla_contrato SET cuspp = '123456LQPSE1' WHERE id = %s RETURNING 1", (b,))
    cliente.put(f"/api/planillas/trabajadores/{planillas.trabajador_id(url, e, '41234567')}/ficha", headers=cabecera(t),
                json={**planillas.FICHA, 'sctr_salud': '1', 'sctr_pension': '1'})
    cliente.put(f"/api/planillas/trabajadores/{planillas.trabajador_id(url, e, '42345678')}/ficha", headers=cabecera(t),
                json={**planillas.FICHA, 'apellido_paterno': 'Quispe', 'apellido_materno': None, 'nombres': 'Luis', 'sexo': '1', 'nacimiento': '1985-11-02',
                      'categoria_ocupacional': '03', 'tipo_pago': '1', 'sindicalizado': True})
    return b


def test_ide_tra_y_per_con_el_formato_del_anexo_3(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    b = _preparar(cliente, url_admin_bd, e, t)
    cliente.put(f'/api/planillas/contratos/{b}/cese', headers=cabecera(t), json={'fecha': '2026-11-20', 'motivo': '01'})
    ruc = e['ruc']
    r = _archivo(cliente, t, 'ide')
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition'], r.text) == (200, 'text/plain; charset=iso-8859-1',
        f'attachment; filename="RP_{ruc}.ide"',
        '01|41234567||14/05/1990|Torres|Vega|Ana María|2|||987654321|ana.torres@correo.pe|2|Los Pinos|123||||||||1|Santa Rosa||140108|' + '|' * 15 + '\r\n'
        '01|42345678||02/11/1985|Quispe||Luis|1|||987654321|ana.torres@correo.pe|2|Los Pinos|123||||||||1|Santa Rosa||140108|' + '|' * 15 + '\r\n')
    # régimen 01, situación educativa, ocupación, discapacidad, CUSPP (solo AFP), SCTR pensión, contrato 1 (indeterminado), jornada, sindicalizado,
    # periodicidad mensual, básica, situación (Luis cesó: 0), rentas exoneradas, situación especial, tipo de pago; la categoría no va con los tipos 19 a 21
    r = _archivo(cliente, t, 'tra')
    assert (r.status_code, r.headers['content-disposition'], r.text) == (200, f'attachment; filename="RP_{ruc}.tra"',
        '01|41234567||01|07|771003|0||1|1|0|1|0|0|1|3000.00|1|0|0|2||0||\r\n01|42345678||01|07|771003|0|123456LQPSE1|0|1|0|1|0|1|1|2500.00|0|0|0|1||0||\r\n')
    # períodos: vínculo (con fin y motivo de Luis), tipo de trabajador (obrero 20, empleado 21), salud 00, pensión (ONP 02, HABITAT 25) y SCTR salud de Ana
    r = _archivo(cliente, t, 'per')
    assert (r.status_code, r.headers['content-disposition'], r.text) == (200, f'attachment; filename="RP_{ruc}.per"',
        '01|41234567||1|1|01/01/2025||||\r\n01|41234567||1|2|01/01/2025||20||\r\n01|41234567||1|3|01/01/2025||00||\r\n01|41234567||1|4|01/01/2025||02||\r\n'
        '01|41234567||1|5|01/01/2025||1||\r\n01|42345678||1|1|01/03/2026|20/11/2026|01||\r\n01|42345678||1|2|01/03/2026||21||\r\n'
        '01|42345678||1|3|01/03/2026||00||\r\n01|42345678||1|4|01/03/2026||25||\r\n')
    # desde una fecha: solo los contratos con alta o baja desde entonces
    r = _archivo(cliente, t, 'per', desde='2026-11-01')
    assert (r.status_code, r.text.count('\r\n'), r.text.startswith('01|42345678|')) == (200, 4, True)
    assert ejecutar(url_admin_bd, 'SELECT motivo_cese FROM pla_contrato WHERE id = %s', (b,)) == [('01',)]


def test_sin_ficha_cese_sin_motivo_o_eps_sin_codigo_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    b = _preparar(cliente, url_admin_bd, e, t)
    planillas.contrato(url_admin_bd, e, '43456789', 'Rosa Mamani', '3000.00', salud='eps')
    r = _archivo(cliente, t, 'ide')
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'falta la ficha del T-Registro de: Rosa Mamani'})
    cliente.put(f"/api/planillas/trabajadores/{planillas.trabajador_id(url_admin_bd, e, '43456789')}/ficha", headers=cabecera(t), json=planillas.FICHA)
    r = _archivo(cliente, t, 'per')
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'Rosa Mamani: falta la EPS de su ficha (tabla 14)'})
    cliente.put(f"/api/planillas/trabajadores/{planillas.trabajador_id(url_admin_bd, e, '43456789')}/ficha", headers=cabecera(t), json={**planillas.FICHA, 'eps': '3'})
    cliente.put(f'/api/planillas/contratos/{b}/cese', headers=cabecera(t), json={'fecha': '2026-11-20'})
    r = _archivo(cliente, t, 'per')
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'Luis Quispe: falta el motivo del cese (tabla 17)'})
    ejecutar(url_admin_bd, "UPDATE pla_contrato SET motivo_cese = '08' WHERE id = %s RETURNING 1", (b,))
    r = _archivo(cliente, t, 'per')
    assert (r.status_code, '01|43456789||1|3|01/01/2025||01|3|' in r.text) == (200, True)


def test_archivo_o_fecha_invalidos_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for archivo, params in (('rem', {}), ('ide;DROP', {}), ('ide', {'desde': '2026-13-01'}), ('ide', {'desde': "x'--"})):
        assert (_archivo(cliente, t, archivo, **params).status_code, archivo, params) == (422, archivo, params)
    r = _archivo(cliente, t, 'ide')
    assert (r.status_code, r.text) == (200, '')
    otra = empresa(url_admin_bd)
    r = _archivo(cliente, token(cliente, otra['admin']), 'ide')
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Planillas'})
    assert cliente.get('/api/planillas/t-registro/ide').status_code == 401
