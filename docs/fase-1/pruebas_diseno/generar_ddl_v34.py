"""Arma DDL_FASE2_v0.34.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0026 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V33 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.33.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0026_planillas_sis_cts.sql')
V34 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.34.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.34',
    '-- v0.34 (migración 0026, D-129): Planillas: SIS semicontributivo de la microempresa (aporte fijo del empleador) y ajustes de P-71.',
]

if __name__ == '__main__':
    v26 = open(V33).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V34, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.34.sql')
