"""Motor de plantillas (observación 382, DDL v0.10).

Cuenta contable del objeto de costo con historia y reclasificación, configuración contable de rubros, centros de costo
y cuentas de existencias producidas, DSL de plantillas por hechos y asiento_proyectar, que genera el asiento automático
desde los hechos del evento. Primer cambio posterior a la fusión con main: va en una migración nueva (D-069).

Revision ID: 0002
Revises: 0001
"""
import os

from alembic import op

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0002_motor_plantillas.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0002 no se revierte: se restaura desde respaldo')
