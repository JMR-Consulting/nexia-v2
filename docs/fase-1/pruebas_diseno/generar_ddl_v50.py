"""Arma DDL_FASE2_v0.50.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0042 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V49 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.49.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0042_expediente_tributario.sql')
V50 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.50.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.50',
    '-- v0.50 (migración 0042, D-146): Control tributario T.1: expediente de sustento por comprobante y paquete para SUNAT.',
]

if __name__ == '__main__':
    v26 = open(V49).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V50, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.50.sql')
