"""Registro de Ventas con asiento automático y cuenta de venta del rubro (DDL v0.17, D-107).

Revision ID: 0009
Revises: 0008
"""
import os

from alembic import op

revision = '0009'
down_revision = '0008'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0009_ventas_registro.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0009 no se revierte: se restaura desde respaldo')
