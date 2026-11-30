"""Planillas: vacaciones gozadas (DDL v0.44, D-140).

Revision ID: 0036
Revises: 0035
"""
import os

from alembic import op

revision = '0036'
down_revision = '0035'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0036_planillas_vacaciones_gozadas.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0036 no se revierte: se restaura desde respaldo')
