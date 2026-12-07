"""Arma DDL_FASE2_v0.83.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0060 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V82 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.82.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0075_decisiones_pendientes.sql')
V83 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.83.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.83',
    '-- v0.83 (migración 0075, D-191): decisiones de Pablo sobre los pendientes (ediciones y tela de segunda).',
]

if __name__ == '__main__':
    v26 = open(V82).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V83, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.83.sql')
