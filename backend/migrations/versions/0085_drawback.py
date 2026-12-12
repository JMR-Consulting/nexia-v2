"""Comercial C.5: drawback (DDL v0.93, D-208).

Revision ID: 0085
Revises: 0084
"""
import os

from alembic import op

revision = '0085'
down_revision = '0084'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0085_drawback.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0085 no se revierte: se restaura desde respaldo')
