"""Cobranza de cuotas, segunda microapp (DDL v1.25, D-260).

Revision ID: 0117
Revises: 0116
"""
import os

from alembic import op

revision = '0117'
down_revision = '0116'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0117_cobranza_cuotas.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0117 no se revierte: se restaura desde respaldo')
