import io

from openpyxl import Workbook

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/activos/importacion'
CSV = ('codigo;descripcion;clase;centro_costo;adquisicion;costo;residual;placa;ubicacion;corte;acumulada_inicial;tributaria_inicial\n'
       'VEH-001;Camión Volvo FH 460;VEH;PRO;15/01/2022;360000.00;60000;ABC-123;Planta Chillón;2025-12;240000.00;288000.00\n'
       'MAQ-001;Remalladora Juki;maq;PRO;2024-06-01;12000;;;Planta Chillón;;;\n'
       'TER-001;Terreno Chillón;TER;ADM;2018-05-10;2500000;;;Chillón;;;\n')


def _subir(cliente, t, contenido, nombre='activos.csv'):
    return cliente.post(URL, files={'archivo': (nombre, contenido, 'text/csv')}, headers=cabecera(t))


def test_carga_los_bienes_del_csv_con_su_depreciacion_al_corte(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = _subir(cliente, token(cliente, e['admin']), CSV.encode())
    assert (r.status_code, r.json()) == (201, {'registrados': 3, 'costo': '2872000.00', 'acumulada_inicial': '240000.00'})
    assert ejecutar(url_admin_bd, """SELECT a.codigo, k.codigo, a.adquisicion::text, a.costo::text, a.metodo, a.vida_util_meses, a.corte, a.acumulada_inicial::text, a.ubicacion
                                     FROM af_activo a JOIN af_clase k ON k.id = a.clase_id WHERE a.empresa_id = %s ORDER BY 1""", (e['id'],)) == [
        ('MAQ-001', 'MAQ', '2024-06-01', '12000.00', 'linea_recta', 120, None, '0.00', 'Planta Chillón'),
        ('TER-001', 'TER', '2018-05-10', '2500000.00', None, None, None, '0.00', 'Chillón'),
        ('VEH-001', 'VEH', '2022-01-15', '360000.00', 'linea_recta', 60, '2025-12', '240000.00', 'Planta Chillón')]


def test_carga_desde_excel(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    libro = Workbook()
    hoja = libro.active
    hoja.append(['Código', 'Descripción', 'Clase', 'Centro costo', 'Adquisición', 'Costo', 'Vida útil meses'])
    hoja.append(['CMP-001', 'Servidor HPE ProLiant', 'CMP', 'ADM', __import__('datetime').date(2026, 2, 3), 24000.5, 36])
    b = io.BytesIO()
    libro.save(b)
    r = cliente.post(URL, files={'archivo': ('activos.xlsx', b.getvalue(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
                     headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (201, {'registrados': 1, 'costo': '24000.50', 'acumulada_inicial': '0.00'})
    assert ejecutar(url_admin_bd, 'SELECT codigo, costo::text, vida_util_meses, tasa_tributaria::text FROM af_activo WHERE empresa_id = %s', (e['id'],)) == [
        ('CMP-001', '24000.50', 36, '25.00')]


def test_con_una_fila_mala_no_registra_ninguna_y_dice_cuales_fallan(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    malo = CSV + ('VEH-002;Camión repetido;VEH;PRO;2022-01-15;360000;;ABC-123;;;;\n'
                  'XX-1;Sin clase;ZZZ;PRO;2022-01-15;1000;;;;;;\n'
                  'XX-2;Costo malo;MAQ;PRO;2022-01-15;mil;;;;;;\n'
                  'XX-3;Residual mayor;MAQ;PRO;2022-01-15;1000;2000;;;;;\n')
    r = _subir(cliente, t, malo.encode())
    x = r.json()
    assert (r.status_code, x['codigo'], x['mensaje']) == (422, 'DATOS', '4 de 7 filas con errores: no se registró ningún bien')
    assert [(f['fila'], f['mensaje']) for f in x['errores'][:2]] == [(5, 'código o placa repetidos en el archivo: VEH-002'),
                                                                    (6, 'la clase de activo ZZZ no existe o no está activa')]
    assert [f['fila'] for f in x['errores']] == [5, 6, 7, 8]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM af_activo WHERE empresa_id = %s', (e['id'],)) == [(0,)]
    _subir(cliente, t, CSV.encode())
    r = _subir(cliente, t, CSV.encode())
    assert (r.status_code, r.json()['errores'][0]) == (422, {'fila': 2, 'mensaje': 'ya existe un activo con el código VEH-001'})


def test_archivo_sin_columnas_o_vacio_422_contador_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = _subir(cliente, t, b'codigo;descripcion\nVEH-001;Camion\n')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'faltan las columnas: clase, centro_costo, adquisicion, costo'})
    r = _subir(cliente, t, b'codigo;descripcion;clase;centro_costo;adquisicion;costo\n')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el archivo no trae títulos y bienes'})
    r = _subir(cliente, t, b'PK\x03\x04basura', 'activos.xlsx')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el archivo Excel no se puede leer'})
    assert cliente.post(URL, headers=cabecera(t)).status_code == 422
    r = _subir(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador')), CSV.encode())
    assert r.status_code == 403
    assert cliente.post(URL, files={'archivo': ('a.csv', CSV.encode(), 'text/csv')}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM af_activo WHERE empresa_id = %s', (e['id'],)) == [(0,)]
