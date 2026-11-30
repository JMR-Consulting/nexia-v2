"""Arma DDL_FASE2_v0.53.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0045 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V52 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.52.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0045_textil_hilo_partida.sql')
V53 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.53.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.53',
    '-- v0.53 (migración 0045, D-151): Textil X.1 y X.2: ingreso de hilo por lote, partida y envío a tejeduría.',
]

if __name__ == '__main__':
    v26 = open(V52).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V53, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.53.sql')
