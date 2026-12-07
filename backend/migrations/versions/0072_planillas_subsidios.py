"""Planillas: descansos médicos y subsidios de EsSalud (DDL v0.80, D-188).

Revision ID: 0072
Revises: 0071
"""
import os

from alembic import op

revision = '0072'
down_revision = '0071'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0072_planillas_subsidios.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0072 no se revierte: se restaura desde respaldo')
