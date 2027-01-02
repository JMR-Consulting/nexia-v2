"""Visitas de campo: lugares, ruta del día, jornada, llegada y salida con GPS y posiciones (DDL v1.31, D-270).

Revision ID: 0123
Revises: 0122
"""
import os

from alembic import op

revision = '0123'
down_revision = '0122'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0123_visitas_campo.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0123 no se revierte: se restaura desde respaldo')
