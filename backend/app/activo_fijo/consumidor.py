"""Activo fijo como suscriptor de eventos (D-013, D-207): Transporte informa el recorrido del viaje cerrado (placa, mes y km) y Activo fijo
lo suma a la lectura de uso del mes de la unidad que se deprecia por kilómetro, sin leer las tablas de Transporte."""
from decimal import Decimal

from sqlalchemy.engine import Connection

from app.comun.errores import ErrorNegocio
from app.db import fila, valor
from app.plataforma.eventos import suscribir


@suscribir('activo_fijo')
def lectura_de_recorrido(conn: Connection, evento_id: str, tipo: str) -> dict:
    r = (fila(conn, "SELECT datos -> 'recorrido' AS r FROM evento WHERE id = CAST(:e AS uuid)", e=evento_id) or {}).get('r')
    sumado = None
    if r:
        a = fila(conn, """SELECT a.id::text AS id, a.codigo FROM af_activo a JOIN af_clase k ON k.empresa_id = a.empresa_id AND k.id = a.clase_id
                          WHERE a.placa = :p AND a.estado = 'activo' AND a.metodo = 'unidades' AND k.unidad = 'km'""", p=r['placa'])
        if a:
            ultimo = valor(conn, 'SELECT max(periodo) FROM af_depreciacion WHERE NOT anulada')
            if ultimo and r['periodo'] <= ultimo:
                raise ErrorNegocio(409, 'ESTADO', f"la depreciación de {ultimo} ya está registrada: el recorrido de {r['periodo']} no puede sumarse a la "
                                                  f"lectura del activo {a['codigo']}; anule esa depreciación o cierre el viaje con fecha posterior")
            valor(conn, """INSERT INTO af_lectura (empresa_id, activo_id, periodo, unidades) VALUES (app_empresa_id(), CAST(:a AS uuid), :p, :k)
                           ON CONFLICT (empresa_id, activo_id, periodo) DO UPDATE SET unidades = af_lectura.unidades + EXCLUDED.unidades,
                           registrado_en = clock_timestamp() RETURNING 1""", a=a['id'], p=r['periodo'], k=str(Decimal(r['km'])))
            sumado = a['codigo']
    valor(conn, "SELECT evento_marcar_procesado(CAST(:e AS uuid), 'activo_fijo')", e=evento_id)
    return {'lectura': sumado}
