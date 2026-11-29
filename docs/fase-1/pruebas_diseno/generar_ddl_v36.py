"""Arma DDL_FASE2_v0.36.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0028 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V35 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.35.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0028_planillas_contratos_trabajo.sql')
V36 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.36.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.36',
    '-- v0.36 (migración 0028, D-131): Planillas: perfil laboral de la empresa (sectores, REMYPE) y contratos de trabajo por modalidad con prórrogas, presentación a la AAT y avisos de vencimiento.',
]

if __name__ == '__main__':
    v26 = open(V35).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V36, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.36.sql')
