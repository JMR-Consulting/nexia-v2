"""Arma DDL_FASE2_v0.27.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0019 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V26 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.26.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0019_confeccion_reposicion.sql')
V27 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.27.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.27',
    '-- v0.27 (migración 0019, D-121): NEXIA Confección, reposición de piezas falladas o faltantes con su llegada y efecto en las prendas útiles.',
]

if __name__ == '__main__':
    v26 = open(V26).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V27, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.27.sql')
