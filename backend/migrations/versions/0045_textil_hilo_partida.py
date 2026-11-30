"""Textil X.1 y X.2: hilo por lote, partida y envío a tejeduría (DDL v0.53, D-151).

Revision ID: 0045
Revises: 0044
"""
import os

from alembic import op

revision = '0045'
down_revision = '0044'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0045_textil_hilo_partida.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0045 no se revierte: se restaura desde respaldo')
