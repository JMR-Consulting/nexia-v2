"""Manufactura: orden de servicio al taller y tabla de descuentos (DDL v0.75, D-181).

Revision ID: 0067
Revises: 0066
"""
import os

from alembic import op

revision = '0067'
down_revision = '0066'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0067_manufactura_orden_servicio_taller.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0067 no se revierte: se restaura desde respaldo')
