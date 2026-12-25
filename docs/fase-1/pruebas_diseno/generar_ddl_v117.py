"""Arma DDL_FASE2_v1.17.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0060 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
ANTERIOR = os.path.join(AQUI, '..', 'DDL_FASE2_v1.16.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0109_guia_remision_electronica.sql')
NUEVO = os.path.join(AQUI, '..', 'DDL_FASE2_v1.17.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v1.17',
    '-- v1.17 (migración 0109, D-250): guía de remisión electrónica remitente.',
]

if __name__ == '__main__':
    v26 = open(ANTERIOR).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(NUEVO, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v1.17.sql')
