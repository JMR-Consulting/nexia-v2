"""Arma DDL_FASE2_v0.32.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0024 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V31 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.31.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0024_tesoreria_minima.sql')
V32 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.32.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.32',
    '-- v0.32 (migración 0024, D-127): Tesorería mínima: caja y bancos, cartera por cobrar y por pagar, cobros y pagos; regla de cuenta cuenta_dato del motor.',
]

if __name__ == '__main__':
    v26 = open(V31).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V32, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.32.sql')
