"""Activo fijo AF.2: mejoras, traslados, bajas y ventas del bien (DDL v0.91, D-206).

Revision ID: 0083
Revises: 0082
"""
import os

from alembic import op

revision = '0083'
down_revision = '0082'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0083_activo_fijo_movimientos.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0083 no se revierte: se restaura desde respaldo')
