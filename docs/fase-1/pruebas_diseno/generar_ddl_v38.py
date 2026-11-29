"""Arma DDL_FASE2_v0.38.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0030 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V37 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.37.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0030_construccion_civil.sql')
V38 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.38.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.38',
    '-- v0.38 (migración 0030, D-133): Planillas: régimen de construcción civil, obras, tabla del convenio y planilla semanal por obra.',
]

if __name__ == '__main__':
    v26 = open(V37).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V38, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.38.sql')
