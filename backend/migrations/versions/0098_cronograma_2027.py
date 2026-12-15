"""Cronograma tributario 2027 de los anexos I y II (DDL v1.06, D-226).

Revision ID: 0098
Revises: 0097
"""
import os

from alembic import op

revision = '0098'
down_revision = '0097'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0098_cronograma_2027.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0098 no se revierte: se restaura desde respaldo')
