"""Arma DDL_FASE2_v0.19.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0011 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V18 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.18.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0011_confeccion_maestros.sql')
V19 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.19.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.19',
    '-- v0.19 (migración 0011, D-113): NEXIA Confección, maestros del taller (operaciones, modelos y su ruta, líneas, operarios).',
]

if __name__ == '__main__':
    v18 = open(V18).read().split('\n')
    cuerpo = v18[:1] + CABECERA + v18[1:]
    with open(V19, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.19.sql')
