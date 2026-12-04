"""Arma DDL_FASE2_v0.76.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0060 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V75 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.75.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0068_manufactura_paquetes_taller.sql')
V76 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.76.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.76',
    '-- v0.76 (migración 0068, D-182): Manufactura, paquetes por color y talla y su envío al taller.',
]

if __name__ == '__main__':
    v26 = open(V75).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V76, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.76.sql')
