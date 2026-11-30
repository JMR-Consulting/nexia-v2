"""Arma DDL_FASE2_v0.49.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0041 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V48 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.48.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0041_comercial_pedidos.sql')
V49 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.49.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.49',
    '-- v0.49 (migración 0041, D-145): Comercial y exportación C.1: pedido del cliente y su negociación.',
]

if __name__ == '__main__':
    v26 = open(V48).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V49, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.49.sql')
