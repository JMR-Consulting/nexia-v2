"""Control tributario T.1: expediente de sustento por comprobante (DDL v0.50, D-146).

Revision ID: 0042
Revises: 0041
"""
import os

from alembic import op

revision = '0042'
down_revision = '0041'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0042_expediente_tributario.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0042 no se revierte: se restaura desde respaldo')
