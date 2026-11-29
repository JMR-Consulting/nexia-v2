"""Arma DDL_FASE2_v0.33.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0025 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V32 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.32.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0025_planillas.sql')
V33 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.33.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.33',
    '-- v0.33 (migración 0025, D-128): Planillas: parámetros legales, contratos, novedades y planilla mensual; anexo trabajador en la línea publicada.',
]

if __name__ == '__main__':
    v26 = open(V32).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V33, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.33.sql')
