"""Aplicación con una carpeta de interfaz web propia, para probar la ruta que la sirve (D-228)."""
import os

from fastapi.testclient import TestClient


def cliente_con_interfaz(dist: str) -> TestClient:
    from app.config import configuracion
    from app.main import crear_app
    previo = os.environ.get('NEXIA_FRONTEND_DIST')
    os.environ['NEXIA_FRONTEND_DIST'] = dist
    configuracion.cache_clear()
    try:
        return TestClient(crear_app())
    finally:
        if previo is None:
            os.environ.pop('NEXIA_FRONTEND_DIST')
        else:
            os.environ['NEXIA_FRONTEND_DIST'] = previo
        configuracion.cache_clear()
