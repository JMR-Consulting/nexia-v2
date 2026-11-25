"""Arma DDL_FASE2_v0.10.sql = DDL v0.9 (migración 0001) + migración 0002 (motor de plantillas, observación 382).

La migración 0002 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V09 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.9.sql')
M2 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0002_motor_plantillas.sql')
V10 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.10.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fase 2 (núcleo, plataforma y contabilidad) · v0.10',
    '-- v0.10 (observación 382, migración 0002): el asiento automático lo genera asiento_proyectar desde los hechos del evento y la',
    '-- plantilla vigente (sección final); cuenta contable del objeto de costo con historia y reclasificación; ME por partidas.',
]

if __name__ == '__main__':
    v9 = open(V09).read().split('\n')
    cuerpo = v9[:1] + CABECERA + v9[2:]
    with open(V10, 'w') as f:
        f.write('\n'.join(cuerpo) + '\n\n' + open(M2).read())
    print('DDL_FASE2_v0.10.sql')
