"""Utilidad: cuentas de caja y bancos de Tesorería (no son lo que se prueba)."""
from tests.integration.utils.datos import ejecutar


def cuenta(url: str, e: dict, codigo: str = 'BCP', tipo: str = 'banco', moneda: str = 'PEN', contable: str | None = '104101',
           sobregiro: bool | None = None, saldo_inicial: str = '0') -> str:
    return ejecutar(url, """INSERT INTO tes_cuenta (empresa_id, codigo, nombre, tipo, moneda, cuenta_contable, saldo_inicial, fecha_inicial, sobregiro)
                            VALUES (%s,%s,%s,%s,%s,%s,%s,'2026-01-01',%s) RETURNING id::text""",
                    (e['id'], codigo, f'Cuenta {codigo}', tipo, moneda, contable, saldo_inicial, tipo == 'banco' if sobregiro is None else sobregiro))[0][0]


def cobro(cliente_http, t: str, m: dict, cuenta_id: str, numero: str, importe: str, fecha: str, operacion: str | None = None) -> dict:
    """Factura F001-numero por S/ 1,180 (m: maestros de ventas) y su cobro en la cuenta; devuelve el cobro."""
    from tests.integration.utils.datos import cabecera
    f = cliente_http.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': numero, 'fecha_emision': fecha,
                          'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00'}]}).json()
    r = cliente_http.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': cuenta_id, 'documento_id': f['id'], 'fecha': fecha, 'importe': importe,
                          **({'operacion': operacion} if operacion else {})})
    assert r.status_code == 201, r.text
    return r.json()


def csv_extracto(*filas: tuple) -> bytes:
    """Extracto como lo baja la banca por internet: dos líneas de cabecera, títulos y una fila por operación (fecha, descripción, operación, cargo, abono)."""
    texto = 'BANCO DE CREDITO DEL PERU\nCuenta corriente soles 193-0000000-0-00\nFecha;Descripción;Nº Operación;Cargo;Abono\n'
    return (texto + '\n'.join(';'.join(str(x) for x in f) for f in filas) + '\n').encode('latin-1')


def extracto(cliente_http, t: str, cuenta_id: str, contenido: bytes, saldo_inicial: str, saldo_final: str, desde: str, hasta: str) -> dict:
    from tests.integration.utils.datos import cabecera
    r = cliente_http.post(f'/api/tesoreria/cuentas/{cuenta_id}/extractos', headers=cabecera(t), files={'archivo': ('extracto.csv', contenido, 'text/csv')},
                          data={'saldo_inicial': saldo_inicial, 'saldo_final': saldo_final, 'desde': desde, 'hasta': hasta})
    assert r.status_code == 201, r.text
    return r.json()
