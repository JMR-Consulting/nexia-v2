"""Transporte T.2: tarifario por ruta y mantenimiento preventivo (DDL v0.95, D-211).

Revision ID: 0087
Revises: 0086
"""
import os

from alembic import op

revision = '0087'
down_revision = '0086'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0087_transporte_tarifas_mantenimiento.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0087 no se revierte: se restaura desde respaldo')
