"""Arma DDL_FASE2_v0.41.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0033 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V40 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.40.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0033_planillas_beneficios.sql')
V41 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.41.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.41',
    '-- v0.41 (migración 0033, D-136): Planillas P.4: pago de gratificaciones y depósito de CTS.',
]

if __name__ == '__main__':
    v26 = open(V40).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V41, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.41.sql')
