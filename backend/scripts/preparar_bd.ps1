# NEX.IA v2 · Windows (PowerShell 5.1 o 7): crea o actualiza el esquema con Alembic y habilita el rol de la aplicación.
# Pide las claves por teclado; no quedan en el historial ni en archivos. Uso (desde la carpeta backend):
#   powershell -ExecutionPolicy Bypass -File scripts\preparar_bd.ps1 -Base nexia
param(
  [string]$Servidor = "localhost",
  [int]$Puerto = 5432,
  [string]$Usuario = "postgres",
  [Parameter(Mandatory = $true)][string]$Base
)
$ErrorActionPreference = "Stop"
function Leer-Clave([string]$texto) {
  $s = Read-Host -AsSecureString $texto
  return [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
}
$claveAdmin = Leer-Clave "Clave de $Usuario en PostgreSQL"
$claveApp = Leer-Clave "Clave nueva para nexia_app (la usará la API)"
$url = "postgresql://${Usuario}:$([uri]::EscapeDataString($claveAdmin))@${Servidor}:${Puerto}/${Base}"
try {
  $env:NEXIA_MIGRACION_URL = $url
  $env:NEXIA_APP_CLAVE = $claveApp
  python -m alembic upgrade head
  if ($LASTEXITCODE -ne 0) { throw "Alembic falló" }
  python -c "import os, psycopg2; from psycopg2 import sql; c = psycopg2.connect(os.environ['NEXIA_MIGRACION_URL']); c.autocommit = True; c.cursor().execute(sql.SQL('ALTER ROLE nexia_app LOGIN PASSWORD {}').format(sql.Literal(os.environ['NEXIA_APP_CLAVE']))); print('nexia_app habilitado')"
  if ($LASTEXITCODE -ne 0) { throw "No se pudo habilitar nexia_app" }
  # Como en el arranque en la nube: cada empresa recibe lo que trae la versión (tipos de documento, permisos de los roles, cuentas y plantillas)
  python -c "import os, sys, psycopg2; sys.path.insert(0, 'scripts'); from configurar_empresa import completar; c = psycopg2.connect(os.environ['NEXIA_MIGRACION_URL']); k = c.cursor(); k.execute('SELECT id FROM empresa'); [completar(c, e) for (e,) in k.fetchall()]; c.commit(); print('empresas al día')"
  if ($LASTEXITCODE -ne 0) { throw "No se pudo completar la configuración de las empresas" }
} finally {
  Remove-Item Env:NEXIA_MIGRACION_URL -ErrorAction SilentlyContinue
  Remove-Item Env:NEXIA_APP_CLAVE -ErrorAction SilentlyContinue
}
