"""Guía de remisión electrónica transportista y factura 1004 (DDL v1.18, D-251).

Revision ID: 0110
Revises: 0109
"""
import os

from alembic import op

revision = '0110'
down_revision = '0109'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0110_guia_remision_transportista.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0110 no se revierte: se restaura desde respaldo')
