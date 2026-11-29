"""Utilidad: cuentas de caja y bancos de Tesorería (no son lo que se prueba)."""
from tests.integration.utils.datos import ejecutar


def cuenta(url: str, e: dict, codigo: str = 'BCP', tipo: str = 'banco', moneda: str = 'PEN', contable: str | None = '104101') -> str:
    return ejecutar(url, """INSERT INTO tes_cuenta (empresa_id, codigo, nombre, tipo, moneda, cuenta_contable, saldo_inicial, fecha_inicial)
                            VALUES (%s,%s,%s,%s,%s,%s,0,'2026-01-01') RETURNING id::text""", (e['id'], codigo, f'Cuenta {codigo}', tipo, moneda, contable))[0][0]
