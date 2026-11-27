"""Arma DDL_FASE2_v0.12.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0004 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V11 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.11.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0004_alta_usuarios.sql')
V12 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.12.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fase 2 (núcleo, plataforma y contabilidad) · v0.12',
    '-- v0.12 (migración 0004, D-097): alta de usuarios desde la aplicación con usuario_crear.',
]

if __name__ == '__main__':
    v11 = open(V11).read().split('\n')
    cuerpo = v11[:1] + CABECERA + v11[1:]
    with open(V12, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.12.sql')
