"""Mi Puesto, tercera microapp (DDL v1.27, D-264).

Revision ID: 0119
Revises: 0118
"""
import os

from alembic import op

revision = '0119'
down_revision = '0118'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0119_mi_puesto.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0119 no se revierte: se restaura desde respaldo')
