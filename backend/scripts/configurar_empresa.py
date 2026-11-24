"""Configura una empresa nueva con el rol dueño del esquema (no el de la aplicación).

Crea empresa, roles con sus permisos, usuarios (clave con crypt), licencia de los módulos de la edición, plan de cuentas de
referencia, periodos del año, centros de costo básicos y el tipo de documento AS (asiento manual). No crea operaciones:
lo demás se registra por la aplicación.

Uso: NEXIA_MIGRACION_URL=... python scripts/configurar_empresa.py --ruc 20... --razon "..." --admin correo --clave-admin ... \
     [--supervisor correo --clave-supervisor ...] [--edicion contable] [--anio 2026]
"""
import argparse
import os
import sys
from datetime import date

import psycopg2

sys.path.insert(0, os.path.dirname(__file__))
from plan_pcge_referencia import AGRUPADORES, CUENTAS  # noqa: E402

ROLES = {
    'administrador': ['seguridad.rol.administrar', 'configuracion.documento.administrar', 'configuracion.periodo.administrar',
                      'contabilidad.plan.administrar', 'contabilidad.plantilla.administrar', 'costos.configuracion.administrar',
                      'nucleo.maestro.administrar'],
    'contador': ['documentos.documento.confirmar', 'contabilidad.periodo.cerrar', 'contabilidad.asiento.extornar', 'contabilidad.asiento.registrar',
                 'configuracion.periodo.administrar', 'costos.periodo.cerrar'],
    'supervisor': ['seguridad.rol.administrar', 'configuracion.periodo.reabrir', 'documentos.documento.anular', 'costos.objeto.reabrir',
                   'costos.operacion.compensar', 'documentos.evento.descartar', 'plataforma.licencia.administrar'],
    'consulta': [],
}


def configurar(conn, ruc, razon, admin, clave_admin, nombre_admin='Administrador', supervisor=None, clave_supervisor=None,
               edicion='contable', anio=None):
    anio = anio or date.today().year
    k = conn.cursor()
    k.execute("INSERT INTO empresa (ruc, razon_social) VALUES (%s,%s) RETURNING id", (ruc, razon)); e = k.fetchone()[0]
    roles = {}
    for r, permisos in ROLES.items():
        k.execute("INSERT INTO rol (empresa_id, codigo) VALUES (%s,%s) RETURNING id", (e, r)); roles[r] = k.fetchone()[0]
        for p in permisos:
            k.execute("INSERT INTO rol_permiso VALUES (%s,%s,%s)", (e, roles[r], p))
    def usuario(correo, clave, nombre, rs):
        k.execute("""INSERT INTO usuario (correo, nombre, clave_hash) VALUES (%s,%s,crypt(%s, gen_salt('bf', 10)))
                     ON CONFLICT (correo) DO UPDATE SET nombre = usuario.nombre RETURNING id""", (correo, nombre, clave))
        u = k.fetchone()[0]
        for r in rs:
            k.execute("INSERT INTO usuario_empresa_rol VALUES (%s,%s,%s)", (e, u, roles[r]))
        return u
    usuario(admin, clave_admin, nombre_admin, ['administrador', 'contador'])
    if supervisor:
        usuario(supervisor, clave_supervisor, 'Supervisor', ['supervisor'])
    k.execute("SELECT modulo FROM edicion_modulo WHERE edicion = %s AND incluido", (edicion,))
    for (m,) in k.fetchall():
        k.execute("""INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s,%s,%s,'activo',%s,daterange(%s, NULL))""", (e, m, edicion, date(anio, 1, 1), date(anio, 1, 1)))
    padres = set()
    for cod, nom, nat, anexo, cc in CUENTAS:
        for n in (2, 3):
            if cod[:n] not in padres:
                k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo) VALUES (%s,%s,%s,%s,%s)",
                          (e, cod[:n], AGRUPADORES.get(cod[:n], f'Cuenta {cod[:n]}'), nat, None if n == 2 else cod[:2])); padres.add(cod[:n])
        k.execute("INSERT INTO cuenta (empresa_id, codigo, nombre, naturaleza, padre_codigo, pide_anexo, pide_centro_costo) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                  (e, cod, nom, nat, cod[:3], anexo, cc))
    for mes in range(1, 13):
        p = f'{anio}-{mes:02d}'
        k.execute("INSERT INTO periodo_contable VALUES (%s,%s,'abierto')", (e, p))
        k.execute("INSERT INTO periodo_operativo VALUES (%s,'costos',%s,'abierto')", (e, p))
    for cod, nom, dest in (('ADM', 'Administración', 'administracion'), ('VEN', 'Ventas', 'ventas'), ('PRO', 'Producción', 'produccion')):
        k.execute("INSERT INTO centro_costo (empresa_id, codigo, nombre, destino) VALUES (%s,%s,%s,%s)", (e, cod, nom, dest))
    k.execute("INSERT INTO tipo_documento (empresa_id, codigo, modulo, efectos) VALUES (%s,'AS','contabilidad','{asiento}') RETURNING id", (e,)); t = k.fetchone()[0]
    k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'borrador','confirmado','documentos.documento.confirmar',false)", (e, t))
    k.execute("INSERT INTO tipo_documento_transicion VALUES (%s,%s,1,'confirmado','anulado','documentos.documento.anular',true)", (e, t))
    k.execute("UPDATE tipo_documento SET maquina_publicada = 1 WHERE id = %s", (t,))
    return e


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--ruc', required=True); a.add_argument('--razon', required=True)
    a.add_argument('--admin', required=True); a.add_argument('--clave-admin', required=True); a.add_argument('--nombre-admin', default='Administrador')
    a.add_argument('--supervisor'); a.add_argument('--clave-supervisor')
    a.add_argument('--edicion', default='contable'); a.add_argument('--anio', type=int)
    x = a.parse_args()
    url = os.environ.get('NEXIA_MIGRACION_URL', '').replace('postgresql+psycopg2://', 'postgresql://')
    if not url:
        sys.exit('Defina NEXIA_MIGRACION_URL')
    conn = psycopg2.connect(url)
    e = configurar(conn, x.ruc, x.razon, x.admin, x.clave_admin, x.nombre_admin, x.supervisor, x.clave_supervisor, x.edicion, x.anio)
    conn.commit(); conn.close()
    print(f'empresa {x.ruc} configurada ({e})')


if __name__ == '__main__':
    main()
