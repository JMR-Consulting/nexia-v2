from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/clases'


def test_clases_de_referencia_con_sus_cuentas_a_6_digitos_vida_util_y_tasa_tributaria(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 200
    assert [{k: v for k, v in c.items() if k != 'id'} for c in r.json()] == [
        # D-220: por sector, con el método de unidades de producción (semanas de postura, toneladas extraídas)
        {'codigo': 'AVE', 'nombre': 'Aves de postura', 'cuenta_activo': '351111', 'deprecia': True, 'cuenta_acumulada': '398111', 'cuenta_gasto': '685111',
         'metodo': 'unidades', 'vida_util_meses': 18, 'unidad': 'semana', 'tasa_tributaria': '25.00', 'activa': True},
        {'codigo': 'CMP', 'nombre': 'Equipos de cómputo', 'cuenta_activo': '336101', 'deprecia': True, 'cuenta_acumulada': '395161', 'cuenta_gasto': '683161',
         'metodo': 'linea_recta', 'vida_util_meses': 48, 'unidad': None, 'tasa_tributaria': '25.00', 'activa': True},
        {'codigo': 'EDI', 'nombre': 'Edificaciones', 'cuenta_activo': '332101', 'deprecia': True, 'cuenta_acumulada': '395121', 'cuenta_gasto': '683121',
         'metodo': 'linea_recta', 'vida_util_meses': 240, 'unidad': None, 'tasa_tributaria': '5.00', 'activa': True},
        {'codigo': 'EQD', 'nombre': 'Equipos diversos', 'cuenta_activo': '336901', 'deprecia': True, 'cuenta_acumulada': '395161', 'cuenta_gasto': '683161',
         'metodo': 'linea_recta', 'vida_util_meses': 120, 'unidad': None, 'tasa_tributaria': '10.00', 'activa': True},
        {'codigo': 'MAQ', 'nombre': 'Maquinaria y equipo', 'cuenta_activo': '333101', 'deprecia': True, 'cuenta_acumulada': '395131', 'cuenta_gasto': '683131',
         'metodo': 'linea_recta', 'vida_util_meses': 120, 'unidad': None, 'tasa_tributaria': '10.00', 'activa': True},
        {'codigo': 'MIN', 'nombre': 'Desarrollo minero', 'cuenta_activo': '344201', 'deprecia': True, 'cuenta_acumulada': '396101', 'cuenta_gasto': '686141',
         'metodo': 'unidades', 'vida_util_meses': 120, 'unidad': 'tonelada', 'tasa_tributaria': '10.00', 'activa': True},
        {'codigo': 'MUE', 'nombre': 'Muebles y enseres', 'cuenta_activo': '335101', 'deprecia': True, 'cuenta_acumulada': '395151', 'cuenta_gasto': '683151',
         'metodo': 'linea_recta', 'vida_util_meses': 120, 'unidad': None, 'tasa_tributaria': '10.00', 'activa': True},
        {'codigo': 'TER', 'nombre': 'Terrenos', 'cuenta_activo': '331101', 'deprecia': False, 'cuenta_acumulada': None, 'cuenta_gasto': None,
         'metodo': None, 'vida_util_meses': None, 'unidad': None, 'tasa_tributaria': None, 'activa': True},
        {'codigo': 'VEH', 'nombre': 'Unidades de transporte', 'cuenta_activo': '334101', 'deprecia': True, 'cuenta_acumulada': '395141', 'cuenta_gasto': '683141',
         'metodo': 'linea_recta', 'vida_util_meses': 60, 'unidad': None, 'tasa_tributaria': '20.00', 'activa': True}]


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='confeccion')
    r = cliente.get(URL, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Activo fijo'})
    assert (cliente.get(URL).status_code, cliente.get(URL, headers=cabecera('x.y.z')).status_code) == (401, 401)
