"""Planillas: crédito EPS y bonificaciones de obra (DDL v0.46, D-142).

Revision ID: 0038
Revises: 0037
"""
import os

from alembic import op

revision = '0038'
down_revision = '0037'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0038_planillas_eps_bonificaciones_obra.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0038 no se revierte: se restaura desde respaldo')
