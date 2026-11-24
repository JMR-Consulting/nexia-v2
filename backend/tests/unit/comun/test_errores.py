from app.comun.errores import traducir


class Orig(Exception):
    def __init__(self, texto, pgcode=None):
        super().__init__(texto)
        self.pgcode = pgcode


class Envoltura(Exception):
    def __init__(self, orig):
        self.orig = orig


def test_credenciales_invalidas_es_401():
    assert traducir(Envoltura(Orig('NX004 credenciales inválidas\nCONTEXT: x'))) == (401, 'NX004', 'credenciales inválidas')


def test_falta_de_permiso_es_403():
    assert traducir(Envoltura(Orig('NX011 se requiere el permiso x (367)'))) == (403, 'NX011', 'se requiere el permiso x (367)')


def test_inexistente_es_404():
    assert traducir(Envoltura(Orig('NX132 asiento inexistente'))) == (404, 'NX132', 'asiento inexistente')


def test_regla_de_negocio_es_409():
    assert traducir(Envoltura(Orig('NX103 asiento descuadrado: cargo 1 abono 2 (212)'))) == (409, 'NX103', 'asiento descuadrado: cargo 1 abono 2 (212)')


def test_privilegio_y_rls_son_403():
    assert traducir(Envoltura(Orig('permission denied for table rol', '42501')))[0:2] == (403, 'PERMISO')
    assert traducir(Envoltura(Orig('new row violates row-level security policy for table "tercero"')))[0:2] == (403, 'PERMISO')


def test_duplicado_es_409_y_error_desconocido_no_expone_detalle():
    assert traducir(Envoltura(Orig('duplicate key value', '23505'))) == (409, 'DUPLICADO', 'ya existe un registro con esos datos')
    assert traducir(Envoltura(Orig('connection reset by peer'))) == (500, 'INTERNO', 'error interno')
