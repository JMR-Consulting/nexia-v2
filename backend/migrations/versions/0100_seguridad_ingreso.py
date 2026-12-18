"""Revisión de seguridad: el ingreso no revela por su tiempo qué correos existen (DDL v1.08, D-228).

Revision ID: 0100
Revises: 0099
"""
import os

from alembic import op

revision = '0100'
down_revision = '0099'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0100_seguridad_ingreso.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0100 no se revierte: se restaura desde respaldo')
