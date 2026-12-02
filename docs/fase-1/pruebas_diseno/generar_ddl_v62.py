"""Arma DDL_FASE2_v0.62.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0054 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V61 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.61.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0054_corte_devoluciones.sql')
V62 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.62.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.62',
    '-- v0.62 (migración 0054, D-164): devolución de primera del corte a la 24 y desperdicio vendible a la 22.',
]

if __name__ == '__main__':
    v26 = open(V61).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V62, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.62.sql')
