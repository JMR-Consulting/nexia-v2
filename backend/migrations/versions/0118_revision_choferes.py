"""Revisión diaria del chofer y del auto (DDL v1.26, D-263).

Revision ID: 0118
Revises: 0117
"""
import os

from alembic import op

revision = '0118'
down_revision = '0117'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0118_revision_choferes.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0118 no se revierte: se restaura desde respaldo')
