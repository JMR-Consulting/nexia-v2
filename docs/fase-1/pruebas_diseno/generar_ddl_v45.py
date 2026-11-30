"""Arma DDL_FASE2_v0.45.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0037 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V44 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.44.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0037_construccion_civil_convenio.sql')
V45 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.45.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.45',
    '-- v0.45 (migración 0037, D-141): Construcción civil según el convenio CAPECO-FTCCP 2026: bonificación y renta de 5.ª semanal.',
]

if __name__ == '__main__':
    v26 = open(V44).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V45, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.45.sql')
