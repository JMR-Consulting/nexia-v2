"""Plan de cuentas sobre el árbol del PCGE 2026 (DDL v0.84, D-193).

Revision ID: 0076
Revises: 0075
"""
import os

from alembic import op

revision = '0076'
down_revision = '0075'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0076_plan_pcge_2026.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0076 no se revierte: se restaura desde respaldo')
