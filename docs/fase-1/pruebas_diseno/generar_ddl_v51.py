"""Arma DDL_FASE2_v0.51.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0043 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V50 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.50.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0043_comercial_produccion.sql')
V51 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.51.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.51',
    '-- v0.51 (migración 0043, D-147): Comercial y exportación C.2: producción del pedido en planta o en un taller tercero.',
]

if __name__ == '__main__':
    v26 = open(V50).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V51, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.51.sql')
