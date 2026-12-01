"""Textil X.4: teñido y lavado (DDL v0.55, D-153).

Revision ID: 0047
Revises: 0046
"""
import os

from alembic import op

revision = '0047'
down_revision = '0046'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0047_textil_tenido_lavado.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0047 no se revierte: se restaura desde respaldo')
