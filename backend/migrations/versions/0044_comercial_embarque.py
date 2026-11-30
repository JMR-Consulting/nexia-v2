"""Comercial y exportación C.3: embarque, packing list y DAM (DDL v0.52, D-148).

Revision ID: 0044
Revises: 0043
"""
import os

from alembic import op

revision = '0044'
down_revision = '0043'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0044_comercial_embarque.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0044 no se revierte: se restaura desde respaldo')
