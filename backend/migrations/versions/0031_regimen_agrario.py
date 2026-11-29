"""Planillas: régimen laboral agrario (DDL v0.39, D-134).

Revision ID: 0031
Revises: 0030
"""
import os

from alembic import op

revision = '0031'
down_revision = '0030'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0031_regimen_agrario.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0031 no se revierte: se restaura desde respaldo')
