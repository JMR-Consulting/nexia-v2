"""Configuración por variables de entorno. Ninguna credencial vive en el repositorio (D-045, 274)."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(env_prefix='NEXIA_', env_file='.env', extra='ignore')

    database_url: str = 'postgresql+psycopg2://nexia_app@127.0.0.1:5432/nexia'   # sin clave: se pasa por entorno
    entorno: str = 'desarrollo'
    origenes_cors: list[str] = []
    horas_sesion: int = 12
    intentos_login_por_minuto: int = 5
    frontend_dist: str = ''
    clave_cifrado: str = ''          # llave de las credenciales SIRE (D-106); solo en el panel del servidor


@lru_cache
def configuracion() -> Configuracion:
    return Configuracion()
