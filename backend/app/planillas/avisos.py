"""Avisos de los contratos de trabajo (D-131) y su envío por correo (D-132)."""
from datetime import date

from sqlalchemy.engine import Connection

from app.planillas import modalidades
from app.planillas import repositorio as repo


def calcular(conn: Connection, hoy: date, empresa: str | None = None) -> tuple[int, list[dict]]:
    """Días de aviso del perfil (30 si no hay perfil) y los avisos de todos los contratos a la fecha, ordenados por fecha y trabajador."""
    p = repo.perfil(conn, empresa)
    dias = p['dias_alerta'] if p else 30
    salida = []
    for k in repo.contratos(conn, empresa):
        meses = modalidades.meses_modales(repo.tramos_modales(conn, k['trabajador_id'], empresa)) if k['modalidad'] != 'indeterminado' else 0
        for a in modalidades.alertas(hoy, dias, k, repo.prorrogas(conn, k['id'], empresa), meses):
            salida.append({**a, 'contrato_id': k['id'], 'nombre': k['nombre'], 'cargo': k['cargo'], 'modalidad': k['modalidad'], 'vence': k['vence']})
    return dias, sorted(salida, key=lambda x: (x['fecha'], x['nombre']))


def texto(empresa: str, hoy: date, avisos: list[dict]) -> str:
    lineas = [f'Avisos de contratos de trabajo de {empresa} al {hoy.isoformat()}:', '']
    for a in avisos:
        lineas.append(f"- {a['nombre']} ({a['cargo']}), contrato {modalidades.NOMBRES[a['modalidad']]}: {a['mensaje']} [{a['fecha'].isoformat()}]")
    lineas += ['', 'Revise el detalle en NEX.IA › Planillas › Vencimientos de contratos.', 'Este correo lo envía NEX.IA; los avisos ya enviados no se repiten.']
    return '\n'.join(lineas)
