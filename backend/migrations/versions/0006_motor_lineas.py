"""Hecho «línea» en el motor de plantillas (DDL v0.14, D-102).

Revision ID: 0006
Revises: 0005
"""
import os

from alembic import op

revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0006_motor_lineas.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0006 no se revierte: se restaura desde respaldo')
