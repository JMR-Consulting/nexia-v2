"""Manufactura: paquetes por color y talla y su envío al taller (DDL v0.76, D-182).

Revision ID: 0068
Revises: 0067
"""
import os

from alembic import op

revision = '0068'
down_revision = '0067'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0068_manufactura_paquetes_taller.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0068 no se revierte: se restaura desde respaldo')
