"""Arma DDL_FASE2_v0.21.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0013 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V20 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.20.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0013_confeccion_recepcion.sql')
V21 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.21.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.21',
    '-- v0.21 (migración 0013, D-115): NEXIA Confección, estados de la orden de punta a punta, avíos por prenda del modelo y recepción de cortes y avíos con la guía del cliente.',
]

if __name__ == '__main__':
    v20 = open(V20).read().split('\n')
    cuerpo = v20[:1] + CABECERA + v20[1:]
    with open(V21, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.21.sql')
