"""Alembic: una sola cadena de migraciones (CLAUDE.md). La URL del dueño del esquema viene de NEXIA_MIGRACION_URL."""
import os

from alembic import context
from sqlalchemy import create_engine, pool

url = os.environ.get('NEXIA_MIGRACION_URL') or context.config.get_main_option('sqlalchemy.url')
if not url:
    raise SystemExit('Defina NEXIA_MIGRACION_URL con el rol dueño del esquema (no el de la aplicación)')

if url.startswith('postgresql://'):
    url = 'postgresql+psycopg2://' + url[len('postgresql://'):]
motor = create_engine(url, poolclass=pool.NullPool)
with motor.connect() as conn:
    context.configure(connection=conn, target_metadata=None, transaction_per_migration=True)
    with context.begin_transaction():
        context.run_migrations()
