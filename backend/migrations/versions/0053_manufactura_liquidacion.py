"""Manufactura M.2b: minutos por colaborador y liquidación de la OP con ingreso a producto terminado (DDL v0.61, D-163).

Revision ID: 0053
Revises: 0052
"""
import os

from alembic import op

revision = '0053'
down_revision = '0052'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0053_manufactura_liquidacion.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0053 no se revierte: se restaura desde respaldo')
