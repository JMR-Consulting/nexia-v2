"""Arma DDL_FASE2_v0.14.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0006 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V13 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.13.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0006_motor_lineas.sql')
V14 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.14.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 y 3 · v0.14',
    '-- v0.14 (migración 0006, D-102): hecho «línea» en el motor de plantillas (cuenta por rubro y centro de costo de cada línea).',
]

if __name__ == '__main__':
    v13 = open(V13).read().split('\n')
    cuerpo = v13[:1] + CABECERA + v13[1:]
    with open(V14, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.14.sql')
