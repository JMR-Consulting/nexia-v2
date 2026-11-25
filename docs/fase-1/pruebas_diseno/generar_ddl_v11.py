"""Arma DDL_FASE2_v0.11.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0003 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V10 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.10.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0003_padron_sunat.sql')
V11 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.11.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fase 2 (núcleo, plataforma y contabilidad) · v0.11',
    '-- v0.11 (migración 0003, D-095): padrón reducido del RUC de SUNAT para completar y verificar clientes y proveedores.',
]

if __name__ == '__main__':
    v10 = open(V10).read().split('\n')
    cuerpo = v10[:1] + CABECERA + v10[1:]
    with open(V11, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.11.sql')
