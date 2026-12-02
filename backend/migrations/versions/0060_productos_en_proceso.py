"""Productos en proceso en la 23 y objeto y cuenta por línea en el motor (DDL v0.68, D-171).

Revision ID: 0060
Revises: 0059
"""
import os

from alembic import op

revision = '0060'
down_revision = '0059'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0060_productos_en_proceso.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0060 no se revierte: se restaura desde respaldo')
