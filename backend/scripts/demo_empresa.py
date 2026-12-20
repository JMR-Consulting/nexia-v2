"""Empresa de demostración de la edición Contable (D-231): para mostrar NEX.IA a un prospecto con datos que parecen de verdad y no lo son.

Crea «Demostración Contable S.A.C.» como estudio contable (se ve también Estudio contable) y le carga los últimos tres meses hasta la fecha
indicada: carga inicial, ventas (algunas en dólares), compras con centro de costo y una con detracción, cobros y pagos, activos fijos con su
depreciación, guías de remisión, un requerimiento de SUNAT y la cartera del estudio con declaraciones y tareas.

Todo entra por los servicios de la API, como lo haría un usuario: cada comprobante genera su asiento y su cartera. Los nombres y RUC son
inventados (RUC del rango 2099999…, con dígito verificador válido). No se ejecuta dos veces sobre la misma empresa.

Uso (las claves solo por variables de entorno, nunca en el repositorio):
    local:    NEXIA_MIGRACION_URL=…  NEXIA_DATABASE_URL=…  NEXIA_CLAVE_CIFRADO=…  NEXIA_DEMO_CLAVE=…  python scripts/demo_empresa.py [--hasta 2026-12-19]
    Railway:  en la consola del servicio (railway ssh) ya están DATABASE_URL, NEXIA_APP_CLAVE y NEXIA_CLAVE_CIFRADO:
              NEXIA_DEMO_CLAVE=…  python backend/scripts/demo_empresa.py
"""
import argparse
import os
import random
import sys
from datetime import date, timedelta
from decimal import Decimal

import psycopg2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.configurar_empresa import configurar

PESOS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)


def ruc(base: int) -> str:
    d = f'2099999{base:03d}'
    return d + str((11 - sum(int(a) * b for a, b in zip(d, PESOS)) % 11) % 10)


RUC_DEMO = ruc(0)
CLIENTES = ['Comercializadora Los Andes S.A.C.', 'Agrícola Valle Verde S.A.C.', 'Textil Pacífico E.I.R.L.', 'Constructora Horizonte S.A.C.',
            'Distribuidora Santa Rosa S.R.L.', 'Transportes El Sol S.A.C.', 'Clínica San Martín S.A.C.', 'Inversiones Miraflores S.A.']
PROVEEDORES = [('Inmobiliaria Las Palmeras S.A.', '635101', 'Alquiler de oficina'), ('Energía del Sur S.A.A.', '636101', 'Energía eléctrica'),
               ('Telecomunicaciones Perú Digital S.A.C.', '636401', 'Telefonía e internet'), ('Seguridad Integral S.A.C.', '639101', 'Servicio de vigilancia'),
               ('Útiles y Oficina S.A.C.', '656101', 'Útiles de oficina'), ('Mantenimiento Técnico Lima E.I.R.L.', '634101', 'Mantenimiento de equipos')]
SERVICIOS = [('SRV-CON', 'Servicio de contabilidad mensual'), ('SRV-TRI', 'Asesoría tributaria'), ('SRV-AUD', 'Revisión de costos'),
             ('SRV-PLA', 'Elaboración de planillas')]


def meses(hasta: date, n: int = 3) -> list[date]:
    m = hasta.year * 12 + hasta.month - 1
    return [date((m - i) // 12, (m - i) % 12 + 1, 1) for i in range(n - 1, -1, -1)]


def habiles(inicio: date, hasta: date) -> list[date]:
    fin = min(hasta, date(inicio.year + inicio.month // 12, inicio.month % 12 + 1, 1) - timedelta(1))
    return [inicio + timedelta(d) for d in range((fin - inicio).days + 1) if (inicio + timedelta(d)).weekday() < 5]


class Api:
    def __init__(self, cliente, correo, clave):
        self.c = cliente
        r = cliente.post('/api/auth/login', json={'correo': correo, 'clave': clave})
        assert r.status_code == 200, r.text
        self.h = {'Authorization': 'Bearer ' + r.json()['token']}

    def __call__(self, metodo, ruta, **kw):
        r = self.c.request(metodo, '/api' + ruta, headers=self.h, **kw)
        if r.status_code not in (200, 201, 204):
            raise SystemExit(f'[demo] {metodo} {ruta}: {r.status_code} {r.text[:300]}')
        return r.json() if r.content else None


def cargar(api: Api, hasta: date) -> dict:
    random.seed(2026)
    ms = meses(hasta)
    inicio = ms[0]
    corte = inicio - timedelta(1)
    abiertos = {p['periodo'] for p in api('GET', '/contabilidad/periodos')}
    for m in ms:
        if f'{m:%Y-%m}' not in abiertos:
            api('POST', '/contabilidad/periodos', json={'periodo': f'{m:%Y-%m}'})

    # maestros por la API
    rv = api('POST', '/maestros/rubros', json={'codigo': 'SRV', 'nombre': 'Servicios prestados', 'afecta_almacen': False, 'cuenta_venta': '703201'})['id']
    items_v = [api('POST', '/maestros/items', json={'codigo': c, 'descripcion': d, 'tipo': 'servicio', 'unidad_base': 'ZZ', 'rubro_id': rv})['id'] for c, d in SERVICIOS]
    items_c = []
    for i, (_, cuenta, desc) in enumerate(PROVEEDORES):
        r = api('POST', '/maestros/rubros', json={'codigo': f'G{i + 1:02d}', 'nombre': desc, 'afecta_almacen': False, 'cuenta_compra': cuenta})['id']
        items_c.append(api('POST', '/maestros/items', json={'codigo': f'GAS-{i + 1:02d}', 'descripcion': desc, 'tipo': 'servicio', 'unidad_base': 'ZZ', 'rubro_id': r})['id'])
    rucs_c = [ruc(10 + i) for i in range(len(CLIENTES))]
    rucs_p = [ruc(50 + i) for i in range(len(PROVEEDORES))]
    api('POST', '/terceros/importacion', json={'terceros': [{'tipo_documento': '6', 'numero_documento': r, 'nombre': n, 'es_cliente': True} for r, n in zip(rucs_c, CLIENTES)] +
                                                [{'tipo_documento': '6', 'numero_documento': r, 'nombre': p[0], 'es_proveedor': True} for r, p in zip(rucs_p, PROVEEDORES)]})
    terceros = {t['numero_documento']: t['id'] for t in api('GET', '/terceros', params={'limite': 200})}

    # carga inicial: apertura y cartera pendiente al corte
    api('POST', '/contabilidad/apertura', json={'fecha': f'{inicio:%Y-%m-%d}', 'lineas': [
        {'cuenta': '104101', 'cargo': '48500.00'}, {'cuenta': '121201', 'cargo': '8260.00', 'documento': rucs_c[0]},
        {'cuenta': '121201', 'cargo': '4720.00', 'documento': rucs_c[1]}, {'cuenta': '336101', 'cargo': '12500.00'},
        {'cuenta': '421201', 'abono': '3540.00', 'documento': rucs_p[0]}, {'cuenta': '501101', 'abono': '50000.00'},
        {'cuenta': '591101', 'abono': '20440.00'}]})
    api('POST', '/tesoreria/cartera-inicial', json={'corte': f'{corte:%Y-%m-%d}', 'documentos': [
        {'lado': 'cobrar', 'documento': rucs_c[0], 'tipo': '01', 'comprobante': 'F001-212', 'emision': f'{corte - timedelta(20):%Y-%m-%d}',
         'vencimiento': f'{corte + timedelta(10):%Y-%m-%d}', 'moneda': 'PEN', 'saldo': '8260.00'},
        {'lado': 'cobrar', 'documento': rucs_c[1], 'tipo': '01', 'comprobante': 'F001-219', 'emision': f'{corte - timedelta(5):%Y-%m-%d}',
         'vencimiento': f'{corte + timedelta(25):%Y-%m-%d}', 'moneda': 'PEN', 'saldo': '4720.00'},
        {'lado': 'pagar', 'documento': rucs_p[0], 'tipo': '01', 'comprobante': 'F010-8841', 'emision': f'{corte - timedelta(10):%Y-%m-%d}',
         'vencimiento': f'{corte + timedelta(5):%Y-%m-%d}', 'moneda': 'PEN', 'saldo': '3540.00'}]})
    banco = api('POST', '/tesoreria/cuentas', json={'codigo': 'BCO_MN', 'nombre': 'Banco cta. cte. soles', 'tipo': 'banco', 'moneda': 'PEN',
                                                    'cuenta_contable': '104101', 'saldo_inicial': '0.00', 'fecha_inicial': f'{inicio:%Y-%m-%d}'})['id']
    banco_me = api('POST', '/tesoreria/cuentas', json={'codigo': 'BCO_ME', 'nombre': 'Banco cta. cte. dólares', 'tipo': 'banco', 'moneda': 'USD',
                                                       'cuenta_contable': '104102', 'saldo_inicial': '0.00', 'fecha_inicial': f'{inicio:%Y-%m-%d}'})['id']

    # operación de cada mes
    n_v, n_c, docs = 230, 9000, []
    for m in ms:
        dias = habiles(m, hasta)
        if not dias:
            continue
        for k in range(12):
            f = random.choice(dias)
            usd = k == 0
            c = {'tipo': '01', 'cliente_id': terceros[random.choice(rucs_c)], 'serie': 'F001', 'numero': str(n_v), 'fecha_emision': f'{f:%Y-%m-%d}',
                 'fecha_vencimiento': f'{f + timedelta(30):%Y-%m-%d}',
                 'lineas': [{'item_id': random.choice(items_v), 'cantidad': '1', 'base': str(Decimal(random.randrange(80000, 650000, 500)) / 100)}],
                 **({'moneda': 'USD', 'tipo_cambio': '3.750'} if usd else {})}
            docs.append(('cobrar', api('POST', '/ventas', json=c)['id'], f + timedelta(30), usd)); n_v += 1
        for i, (prov, _, _) in enumerate(PROVEEDORES):
            f = dias[min(i * 2, len(dias) - 1)]
            base = {0: '3000.00', 1: '850.00', 2: '420.00', 3: '2800.00', 4: '310.00', 5: '1250.00'}[i]
            c = {'tipo': '01', 'proveedor_id': terceros[rucs_p[i]], 'serie': 'F010', 'numero': str(n_c), 'fecha_emision': f'{f:%Y-%m-%d}',
                 'fecha_vencimiento': f'{f + timedelta(15):%Y-%m-%d}',
                 'lineas': [{'item_id': items_c[i], 'cantidad': '1', 'base': base, 'centro_costo': 'ADM' if i != 3 else 'VEN'}],
                 **({'detraccion_codigo': '037'} if i == 3 else {})}
            docs.append(('pagar', api('POST', '/compras', json=c)['id'], f + timedelta(15), False)); n_c += 1

    # cobros y pagos de lo vencido a la fecha (más la cartera inicial)
    for lado in ('cobrar', 'pagar'):
        for x in api('GET', '/tesoreria/cartera', params={'lado': lado, 'pendientes': 'true'}):
            if x['vencimiento'] and date.fromisoformat(x['vencimiento']) + timedelta(3) <= hasta and Decimal(x['saldo']) > 0:
                fecha = min(date.fromisoformat(x['vencimiento']) + timedelta(2), hasta)
                usd = x['moneda'] == 'USD'
                api('POST', '/tesoreria/' + ('cobros' if lado == 'cobrar' else 'pagos'),
                    json={'cuenta_id': banco_me if usd else banco, 'documento_id': x['id'], 'fecha': f'{fecha:%Y-%m-%d}', 'importe': x['saldo'],
                          **({'tipo_cambio': '3.760'} if usd else {})})

    # PDT 621 de cada mes cerrado, pagado el día de su vencimiento: IGV neto del mes y pago a cuenta del 1.5 % de los ingresos (D-232), redondeados por SUNAT a soles enteros (D-233)
    venc = {}
    for anio in sorted({m.year for m in ms}):
        venc.update({v['periodo']: v['vence'] for v in api('GET', '/contabilidad/vencimientos', params={'anio': anio, 'obligacion': 'igv_renta'})['vencimientos']})
    for m in ms[:-1]:
        p = f'{m:%Y-%m}'
        if not venc.get(p) or date.fromisoformat(venc[p]) > hasta:
            continue
        neto = lambda cuenta: sum(Decimal(x['abono']) - Decimal(x['cargo']) for x in api('GET', '/contabilidad/mayor', params={'cuenta': cuenta, 'periodo': p})['movimientos'])
        conceptos = {'renta_tercera': str((neto('703201') * Decimal('0.015')).quantize(Decimal('0.01')))}   # importes del libro; SUNAT redondea (D-233)
        if neto('401111') > 0:
            conceptos['igv'] = str(neto('401111'))
        api('POST', '/tesoreria/tributos', json={'cuenta_id': banco, 'fecha': venc[p], 'formulario': '621', 'periodo': p,
                                                 'numero_orden': f'7500{m:%Y%m}', 'conceptos': conceptos})

    # activo fijo con su depreciación
    for a in ({'codigo': 'CMP-001', 'descripcion': 'Laptop Dell Latitude 5440', 'clase': 'CMP', 'marca': 'Dell', 'modelo': 'Latitude 5440', 'costo': '4800.00'},
              {'codigo': 'CMP-002', 'descripcion': 'Servidor HP ProLiant ML30', 'clase': 'CMP', 'marca': 'HP', 'modelo': 'ML30', 'costo': '7700.00'}):
        api('POST', '/activo-fijo/activos', json={**a, 'centro_costo': 'ADM', 'comprobante': 'F004-1120', 'adquisicion': f'{corte - timedelta(5):%Y-%m-%d}',
                                                    'residual': '0.00'})
    for m in ms[:-1]:
        api('POST', '/activo-fijo/depreciaciones', json={'periodo': f'{m:%Y-%m}'})

    # contabilidad: guías y requerimiento de SUNAT
    ult = habiles(ms[-1], hasta)
    api('POST', '/contabilidad/guias', json={'guias': [
        {'guia': f'T001-{300 + i}', 'fecha': f'{ult[min(i, len(ult) - 1)]:%Y-%m-%d}', 'motivo': '01', 'destinatario': rucs_c[i], 'nombre': CLIENTES[i]} for i in range(3)]})
    api('POST', '/contabilidad/requerimientos', json={'tipo': 'carta_inductiva', 'numero': '0222269990001', 'notificacion': f'{ult[0]:%Y-%m-%d}',
                                                      'plazo_habiles': 5, 'materia': f'Sustento de compras de {ms[-2]:%m/%Y}', 'responsable': 'Contador general'})

    # estudio contable: cartera de clientes, una declaración presentada y tareas
    regimen = ['general', 'mype', 'mype', 'especial', 'general', 'mype']
    ids = []
    for i in range(6):
        obl = ['igv_renta', 'plame'] + (['registros'] if regimen[i] != 'especial' else [])
        ids.append(api('POST', '/estudio/clientes', json={'ruc': rucs_c[i], 'nombre': CLIENTES[i], 'regimen': regimen[i], 'obligaciones': obl,
                                                         'honorario': f'{[850, 1200, 650, 450, 980, 700][i]}.00'})['id'])
    # del mes anterior: lo vencido a la fecha figura presentado el día del vencimiento, salvo un caso que muestra el semáforo en rojo
    previo, orden = f'{ms[-2]:%Y-%m}', 750001000
    panel = api('GET', '/estudio/panel', params={'periodo': previo, 'al': f'{hasta:%Y-%m-%d}'})['declaraciones']
    for d in [x for x in panel if x['vence'] and date.fromisoformat(x['vence']) <= hasta][1:]:
        orden += 1
        api('POST', f"/estudio/clientes/{d['cliente_id']}/declaraciones", json={'obligacion': d['obligacion'], 'periodo': previo, 'presentada': d['vence'],
                                                                               'numero_orden': str(orden), 'pagado': f'{random.randrange(300, 2500)}.00'})
    for i, t in enumerate(('Conciliar SIRE de compras', 'Preparar PLAME del mes', 'Revisar detracciones pendientes de depósito')):
        api('POST', '/estudio/tareas', json={'cliente_id': ids[i], 'titulo': t, 'vence': f'{hasta + timedelta(3 + i):%Y-%m-%d}', 'responsable': api.correo})
    return {'ventas': n_v - 230, 'compras': n_c - 9000, 'desde': f'{inicio:%Y-%m-%d}', 'hasta': f'{hasta:%Y-%m-%d}'}


def main():
    a = argparse.ArgumentParser(description='Carga la empresa de demostración de la edición Contable')
    a.add_argument('--hasta', type=date.fromisoformat, default=date.today(), help='último día con movimientos (por defecto hoy)')
    a.add_argument('--correo', default='demo@nexia.pe')
    x = a.parse_args()
    url = (os.environ.get('NEXIA_MIGRACION_URL') or os.environ.get('DATABASE_URL') or '').replace('postgresql+psycopg2://', 'postgresql://')
    clave = os.environ.get('NEXIA_DEMO_CLAVE', '')
    if not url or len(clave) < 10:
        sys.exit('[demo] defina NEXIA_MIGRACION_URL y NEXIA_DEMO_CLAVE (10 caracteres o más)')
    if not os.environ.get('NEXIA_DATABASE_URL') and os.environ.get('NEXIA_APP_CLAVE'):
        # en Railway, la API entra con el rol nexia_app como en arranque_nube.py, no con el dueño de la base
        from scripts.arranque_nube import url_app
        os.environ['NEXIA_DATABASE_URL'] = url_app(url, os.environ['NEXIA_APP_CLAVE'])
    conn = psycopg2.connect(url)
    k = conn.cursor()
    k.execute('SELECT 1 FROM empresa WHERE ruc = %s', (RUC_DEMO,))
    if k.fetchone():
        sys.exit(f'[demo] la empresa de demostración {RUC_DEMO} ya existe: no se carga dos veces')
    inicio = meses(x.hasta)[0]
    configurar(conn, RUC_DEMO, 'Demostración Contable S.A.C.', x.correo, clave, 'Contador de demostración', None, None, 'contable', inicio.year, es_estudio=True)
    conn.commit(); conn.close()
    from fastapi.testclient import TestClient

    from app.main import app
    api = Api(TestClient(app), x.correo, clave)
    api.correo = x.correo
    r = cargar(api, x.hasta)
    print(f"[demo] empresa {RUC_DEMO} lista: {r['ventas']} ventas y {r['compras']} compras del {r['desde']} al {r['hasta']}; ingrese con {x.correo}")


if __name__ == '__main__':
    main()
