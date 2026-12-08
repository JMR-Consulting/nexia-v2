"""Arma DDL_FASE2_v0.84.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0060 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V83 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.83.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0076_plan_pcge_2026.sql')
V84 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.84.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.84',
    '-- v0.84 (migración 0076, D-193): plan de cuentas sobre el árbol del PCGE 2026.',
]

if __name__ == '__main__':
    v26 = open(V83).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V84, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.84.sql')
