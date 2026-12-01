"""Arma DDL_FASE2_v0.59.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0051 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V58 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.58.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0051_manufactura_op.sql')
V59 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.59.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.59',
    '-- v0.59 (migración 0051, D-161): Manufactura M.2, núcleo por OP con ruta de etapas, receta y avance.',
]

if __name__ == '__main__':
    v26 = open(V58).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V59, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.59.sql')
