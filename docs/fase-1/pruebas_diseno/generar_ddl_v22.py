"""Arma DDL_FASE2_v0.22.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0014 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V21 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.21.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0014_confeccion_cupones.sql')
V22 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.22.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.22',
    '-- v0.22 (migración 0014, D-116): NEXIA Confección, fichas de operario y módulo, sistema de costura, ruta de la orden en tramos, cupones, horas y destajo.',
]

if __name__ == '__main__':
    v21 = open(V21).read().split('\n')
    cuerpo = v21[:1] + CABECERA + v21[1:]
    with open(V22, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.22.sql')
