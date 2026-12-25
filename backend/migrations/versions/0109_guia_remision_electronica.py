"""Guía de remisión electrónica remitente (DDL v1.17, D-250).

Revision ID: 0109
Revises: 0108
"""
import os

from alembic import op

revision = '0109'
down_revision = '0108'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0109_guia_remision_electronica.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0109 no se revierte: se restaura desde respaldo')
