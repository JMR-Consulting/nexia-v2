"""Almacenes: toma de inventario físico (DDL v0.87, D-197).

Revision ID: 0079
Revises: 0078
"""
import os

from alembic import op

revision = '0079'
down_revision = '0078'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0079_almacenes_inventario_fisico.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0079 no se revierte: se restaura desde respaldo')
