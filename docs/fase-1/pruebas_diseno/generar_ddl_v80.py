"""Arma DDL_FASE2_v0.80.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0060 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V79 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.79.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0072_planillas_subsidios.sql')
V80 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.80.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.80',
    '-- v0.80 (migración 0072, D-188): Planillas, descansos médicos y subsidios de EsSalud.',
]

if __name__ == '__main__':
    v26 = open(V79).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V80, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.80.sql')
