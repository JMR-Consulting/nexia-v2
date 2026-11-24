#!/usr/bin/env bash
# Crea o actualiza el esquema con Alembic y habilita el ingreso del rol de la aplicación.
# Variables (nunca en el repositorio): NEXIA_MIGRACION_URL (dueño del esquema) y NEXIA_APP_CLAVE (clave de nexia_app).
set -euo pipefail
cd "$(dirname "$0")/.."
: "${NEXIA_MIGRACION_URL:?defina NEXIA_MIGRACION_URL}"
: "${NEXIA_APP_CLAVE:?defina NEXIA_APP_CLAVE}"
alembic upgrade head
python3 - <<'PY'
import os, psycopg2
from psycopg2 import sql
c = psycopg2.connect(os.environ['NEXIA_MIGRACION_URL'].replace('postgresql+psycopg2://', 'postgresql://')); c.autocommit = True
c.cursor().execute(sql.SQL('ALTER ROLE nexia_app LOGIN PASSWORD {}').format(sql.Literal(os.environ['NEXIA_APP_CLAVE'])))
print('nexia_app habilitado')
PY
