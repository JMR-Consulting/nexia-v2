"""Guía del transportista: vehículos y conductores secundarios y transporte subcontratado (DDL v1.30, D-268).

Revision ID: 0122
Revises: 0121
"""
import os

from alembic import op

revision = '0122'
down_revision = '0121'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0122_guia_transportista_secundarios.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0122 no se revierte: se restaura desde respaldo')
