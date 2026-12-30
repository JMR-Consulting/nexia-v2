"""Expediente de fehaciencia de la auditoría preventiva (DDL v1.29, D-267).

Revision ID: 0121
Revises: 0120
"""
import os

from alembic import op

revision = '0121'
down_revision = '0120'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0121_expediente_fehaciencia.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0121 no se revierte: se restaura desde respaldo')
