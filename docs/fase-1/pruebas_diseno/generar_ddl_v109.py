"""Arma DDL_FASE2_v1.09.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0060 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
ANTERIOR = os.path.join(AQUI, '..', 'DDL_FASE2_v1.08.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0101_lectura_y_claves.sql')
NUEVO = os.path.join(AQUI, '..', 'DDL_FASE2_v1.09.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v1.09',
    '-- v1.09 (migración 0101, D-229): permiso para consultar planillas y auditoría; cambio y restablecimiento de clave.',
]

if __name__ == '__main__':
    v26 = open(ANTERIOR).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(NUEVO, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v1.09.sql')
