"""Arma DDL_FASE2_v0.46.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0038 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V45 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.45.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0038_planillas_eps_bonificaciones_obra.sql')
V46 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.46.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.46',
    '-- v0.46 (migración 0038, D-142): Planillas: crédito EPS y bonificaciones de obra.',
]

if __name__ == '__main__':
    v26 = open(V45).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V46, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.46.sql')
