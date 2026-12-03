"""Utilidad: cuentas de caja y bancos de Tesorería (no son lo que se prueba)."""
from tests.integration.utils.datos import ejecutar


def cuenta(url: str, e: dict, codigo: str = 'BCP', tipo: str = 'banco', moneda: str = 'PEN', contable: str | None = '104101',
           sobregiro: bool | None = None, saldo_inicial: str = '0') -> str:
    return ejecutar(url, """INSERT INTO tes_cuenta (empresa_id, codigo, nombre, tipo, moneda, cuenta_contable, saldo_inicial, fecha_inicial, sobregiro)
                            VALUES (%s,%s,%s,%s,%s,%s,%s,'2026-01-01',%s) RETURNING id::text""",
                    (e['id'], codigo, f'Cuenta {codigo}', tipo, moneda, contable, saldo_inicial, tipo == 'banco' if sobregiro is None else sobregiro))[0][0]
