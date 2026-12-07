"""Agroexportación A.5: campo, costo de la campaña y cosecha propia (DDL v0.81, D-189).

Revision ID: 0073
Revises: 0072
"""
import os

from alembic import op

revision = '0073'
down_revision = '0072'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0073_agro_campo_cosecha.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0073 no se revierte: se restaura desde respaldo')
