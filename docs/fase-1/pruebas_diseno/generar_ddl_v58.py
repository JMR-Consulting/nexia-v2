"""Arma DDL_FASE2_v0.58.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0050 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V57 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.57.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0050_ajustes_pablo_30_11.sql')
V58 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.58.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.58',
    '-- v0.58 (migración 0050, D-156 a D-158): tolerancia de embarque por cliente, guía del remitente según el rubro y reclamo de la mayor merma.',
]

if __name__ == '__main__':
    v26 = open(V57).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V58, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.58.sql')
