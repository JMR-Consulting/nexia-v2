"""Estudio contable: clientes, cronograma de SUNAT, declaraciones, tareas y calendario (DDL v0.99, D-216).

Revision ID: 0091
Revises: 0090
"""
import os

from alembic import op

revision = '0091'
down_revision = '0090'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0091_estudio_contable.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0091 no se revierte: se restaura desde respaldo')
