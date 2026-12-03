"""Usuario en varias empresas y doble aviso de vencimiento (DDL v0.70, D-173).

Revision ID: 0062
Revises: 0061
"""
import os

from alembic import op

revision = '0062'
down_revision = '0061'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0062_usuarios_alertas.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0062 no se revierte: se restaura desde respaldo')
