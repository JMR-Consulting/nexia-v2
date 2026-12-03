"""Tesorería: sobregiro del banco y caja en negativo (DDL v0.72, D-177).

Revision ID: 0064
Revises: 0063
"""
import os

from alembic import op

revision = '0064'
down_revision = '0063'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0064_tesoreria_sobregiro.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0064 no se revierte: se restaura desde respaldo')
