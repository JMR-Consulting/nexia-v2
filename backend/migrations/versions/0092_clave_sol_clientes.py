"""Clave SOL cifrada de los clientes del estudio (DDL v1.00, D-217).

Revision ID: 0092
Revises: 0091
"""
import os

from alembic import op

revision = '0092'
down_revision = '0091'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0092_clave_sol_clientes.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0092 no se revierte: se restaura desde respaldo')
