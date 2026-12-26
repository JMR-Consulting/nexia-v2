"""Caja del negocio, primera microapp (DDL v1.24, D-259).

Revision ID: 0116
Revises: 0115
"""
import os

from alembic import op

revision = '0116'
down_revision = '0115'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0116_caja_negocio.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0116 no se revierte: se restaura desde respaldo')
