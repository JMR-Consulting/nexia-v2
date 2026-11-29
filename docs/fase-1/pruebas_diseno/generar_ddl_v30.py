"""Arma DDL_FASE2_v0.30.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0022 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V29 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.29.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0022_destino_costo_ordenes.sql')
V30 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.30.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.30',
    '-- v0.30 (migración 0022, D-124): destino mensual del costo de las órdenes (923101, 924101, 925101 contra 791101); un centro CIF no lleva cuenta de destino.',
]

if __name__ == '__main__':
    v26 = open(V29).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V30, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.30.sql')
