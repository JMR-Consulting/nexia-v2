"""Empresas de demostración (D-231, D-238): para mostrar NEX.IA a un prospecto con datos que parecen de verdad y no lo son.

Edición Contable (por defecto):

Crea «Demostración Contable S.A.C.» como estudio contable (se ve también Estudio contable) y le carga los últimos tres meses hasta la fecha
indicada: carga inicial, ventas (algunas en dólares), compras con centro de costo y una con detracción, cobros y pagos, activos fijos con su
depreciación, guías de remisión, un requerimiento de SUNAT y la cartera del estudio con declaraciones y tareas.

Edición Enterprise, perfil distribuidora (--edicion enterprise, D-238): crea «Demostración Distribuidora S.A.C.» con un almacén central y
una tienda, y le carga los últimos tres meses: inventario inicial, órdenes de compra con su recepción y su factura (una con diferencia de
precio y otra en dólares con diferencia de cambio, D-237), ventas que descargan el kárdex con su costo de ventas, transferencias a la
tienda, gastos, cobros y pagos, PDT 621 y, en el último mes, una orden por recibir y otra recibida sin factura (421101 abierta).

Todo entra por los servicios de la API, como lo haría un usuario: cada comprobante genera su asiento y su cartera. Los nombres y RUC son
inventados (RUC del rango 2099999…, con dígito verificador válido). No se ejecuta dos veces sobre la misma empresa.

Uso (las claves solo por variables de entorno, nunca en el repositorio):
    local:    NEXIA_MIGRACION_URL=…  NEXIA_DATABASE_URL=…  NEXIA_CLAVE_CIFRADO=…  NEXIA_DEMO_CLAVE=…  python scripts/demo_empresa.py [--hasta 2026-12-19]
              [--edicion enterprise --correo demo.distribuidora@nexia.pe]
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
RUC_DISTRIBUIDORA = ruc(1)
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


# ---- D-238: distribuidora de abarrotes en la edición Enterprise ----
MODULOS_DISTRIBUIDORA = ('compras', 'ventas', 'almacenes', 'tesoreria', 'contabilidad', 'activo_fijo')
PRODUCTOS = [('ARZ-50', 'Arroz extra saco 50 kg', '165.00', '198.00', 120), ('AZU-50', 'Azúcar rubia saco 50 kg', '150.00', '182.00', 120),
             ('ACE-12', 'Aceite vegetal caja 12 x 1 L', '84.00', '102.00', 150), ('FID-20', 'Fideo tallarín caja 20 x 500 g', '48.00', '59.00', 200),
             ('LEC-48', 'Leche evaporada caja 48 latas', '132.00', '158.00', 100)]
CLIENTES_D = ['Minimarket La Esquina S.A.C.', 'Bodegas Unidas del Sur S.A.C.', 'Comercial San Juan E.I.R.L.', 'Autoservicio El Ahorro S.A.C.',
              'Distribuidora Norte Chico S.R.L.', 'Abarrotes Doña Carmen E.I.R.L.']
PROVEEDORES_D = [('Molinos del Valle S.A.C.', ['ARZ-50', 'AZU-50']), ('Industrias Alimentarias Andinas S.A.', ['ACE-12', 'FID-20']),
                 ('Lácteos del Pacífico S.A.C.', ['LEC-48'])]
GASTOS_D = [('Inmobiliaria Las Palmeras S.A.', '635101', 'Alquiler de almacén', '4500.00', 'ADM'), ('Energía del Sur S.A.A.', '636101', 'Energía eléctrica', '680.00', 'ADM'),
            ('Transportes Rápidos Lima S.A.C.', '631101', 'Flete de reparto', '1850.00', 'VEN')]


def cargar_distribuidora(api: Api, hasta: date) -> dict:
    random.seed(2027)
    ms = meses(hasta)
    inicio = ms[0]
    q = lambda v: Decimal(v).quantize(Decimal('0.01'))
    abiertos = {p['periodo'] for p in api('GET', '/contabilidad/periodos')}
    for m in ms:
        if f'{m:%Y-%m}' not in abiertos:
            api('POST', '/contabilidad/periodos', json={'periodo': f'{m:%Y-%m}'})
    rm = api('POST', '/maestros/rubros', json={'codigo': 'MERC', 'nombre': 'Mercaderías', 'afecta_almacen': True, 'tipo_existencia': '01', 'cuenta_compra': '601111',
                                               'cuenta_existencia': '201111', 'cuenta_variacion': '611111', 'cuenta_venta': '701111', 'cuenta_costo_venta': '691111'})['id']
    item = {c: api('POST', '/maestros/items', json={'codigo': c, 'descripcion': d, 'tipo': 'otro', 'unidad_base': 'NIU', 'rubro_id': rm})['id'] for c, d, *_ in PRODUCTOS}
    gasto = []
    for i, (_, cuenta, desc, _, _) in enumerate(GASTOS_D):
        r = api('POST', '/maestros/rubros', json={'codigo': f'G{i + 1:02d}', 'nombre': desc, 'afecta_almacen': False, 'cuenta_compra': cuenta})['id']
        gasto.append(api('POST', '/maestros/items', json={'codigo': f'GAS-{i + 1:02d}', 'descripcion': desc, 'tipo': 'servicio', 'unidad_base': 'ZZ', 'rubro_id': r})['id'])
    api('POST', '/maestros/almacenes', json={'codigo': 'PRINCIPAL', 'nombre': 'Almacén central', 'tipo': 'propio'})
    api('POST', '/maestros/almacenes', json={'codigo': 'TIENDA', 'nombre': 'Tienda de venta al público', 'tipo': 'tienda'})
    rucs_c = [ruc(100 + i) for i in range(len(CLIENTES_D))]
    rucs_p = [ruc(130 + i) for i in range(len(PROVEEDORES_D))]
    rucs_g = [ruc(140 + i) for i in range(len(GASTOS_D))]
    api('POST', '/terceros/importacion', json={'terceros': [{'tipo_documento': '6', 'numero_documento': r, 'nombre': n, 'es_cliente': True} for r, n in zip(rucs_c, CLIENTES_D)] +
                                                [{'tipo_documento': '6', 'numero_documento': r, 'nombre': p[0], 'es_proveedor': True} for r, p in zip(rucs_p, PROVEEDORES_D)] +
                                                [{'tipo_documento': '6', 'numero_documento': r, 'nombre': g[0], 'es_proveedor': True} for r, g in zip(rucs_g, GASTOS_D)]})
    ter = {t['numero_documento']: t['id'] for t in api('GET', '/terceros', params={'limite': 200})}
    costo = {c: Decimal(x) for c, _, x, _, _ in PRODUCTOS}
    precio = {c: Decimal(x) for c, _, _, x, _ in PRODUCTOS}
    stock = {(c, 'PRINCIPAL'): Decimal(n) for c, _, _, _, n in PRODUCTOS}
    stock.update({(c, 'TIENDA'): Decimal(0) for c, *_ in PRODUCTOS})
    inventario = sum(costo[c] * n for c, _, _, _, n in PRODUCTOS)
    api('POST', '/contabilidad/apertura', json={'fecha': f'{inicio:%Y-%m-%d}', 'lineas': [
        {'cuenta': '104101', 'cargo': '250000.00'}, {'cuenta': '201111', 'cargo': str(q(inventario))},
        {'cuenta': '501101', 'abono': '250000.00'}, {'cuenta': '591101', 'abono': str(q(inventario))}]})
    api('POST', '/almacenes/saldo-inicial', json={'fecha': f'{inicio:%Y-%m-%d}', 'almacen': 'PRINCIPAL', 'lineas': [
        {'item_id': item[c], 'cantidad': str(n), 'costo_total': str(q(costo[c] * n))} for c, _, _, _, n in PRODUCTOS]})
    banco = api('POST', '/tesoreria/cuentas', json={'codigo': 'BCO_MN', 'nombre': 'Banco cta. cte. soles', 'tipo': 'banco', 'moneda': 'PEN',
                                                    'cuenta_contable': '104101', 'saldo_inicial': '0.00', 'fecha_inicial': f'{inicio:%Y-%m-%d}'})['id']
    banco_me = api('POST', '/tesoreria/cuentas', json={'codigo': 'BCO_ME', 'nombre': 'Banco cta. cte. dólares', 'tipo': 'banco', 'moneda': 'USD',
                                                       'cuenta_contable': '104102', 'saldo_inicial': '0.00', 'fecha_inicial': f'{inicio:%Y-%m-%d}'})['id']

    # operaciones del periodo, en orden de fecha (el kárdex no admite movimientos con fecha anterior al último)
    ops, n_oc, n_fc = [], 0, 7000
    for k, m in enumerate(ms):
        dias = habiles(m, hasta)
        if len(dias) < 4:
            continue
        ultimo = m == ms[-1]
        d = lambda i: dias[min(i, len(dias) - 1)]
        for j, (prov, prods) in enumerate(PROVEEDORES_D):
            usd = k == 1 and j == 1                                      # una compra en dólares con diferencia de cambio (D-237)
            sube = k == 1 and j == 0                                     # una factura más cara que la orden (ajuste de precio, D-237)
            cant = {c: 120 if c in ('ARZ-50', 'AZU-50', 'ACE-12') else 160 if c == 'FID-20' else 90 for c in prods}
            pre = {c: (costo[c] / Decimal('3.75')).quantize(Decimal('0.01')) if usd else costo[c] for c in prods}
            ops.append((d(1 + j), 'oc', {'j': j, 'prods': prods, 'cant': cant, 'pre': pre, 'usd': usd, 'sube': sube, 'ultimo': ultimo, 'dias': (d(3 + j), d(6 + j))}))
        for i, (prov, _, desc, base, cc) in enumerate(GASTOS_D):
            ops.append((d(2 + 2 * i), 'gasto', {'i': i, 'base': base, 'cc': cc}))
        ops.append((d(8), 'transferencia', {}))
        for v in range(20):
            ops.append((dias[min(4 + v * max(1, (len(dias) - 5)) // 20, len(dias) - 1)], 'venta', {'v': v}))
    ops.sort(key=lambda x: (x[0], ['oc', 'recepcion', 'factura', 'gasto', 'transferencia', 'venta'].index(x[1])))
    pendientes, n_v, resumen = [], 500, {'ordenes': 0, 'ventas': 0, 'compras': 0}
    i = 0
    while i < len(ops):
        f, tipo, x = ops[i]
        if tipo == 'oc':
            prov = PROVEEDORES_D[x['j']][0]
            o = api('POST', '/compras/ordenes', json={'proveedor_id': ter[rucs_p[x['j']]], 'fecha': f'{f:%Y-%m-%d}', 'entrega': f'{x["dias"][0]:%Y-%m-%d}',
                                                      'condicion_pago': 'Crédito 30 días', 'almacen': 'PRINCIPAL',
                                                      **({'moneda': 'USD', 'tipo_cambio': '3.750'} if x['usd'] else {}),
                                                      'lineas': [{'item_id': item[c], 'cantidad': str(x['cant'][c]), 'precio': str(x['pre'][c])} for c in x['prods']]})
            resumen['ordenes'] += 1
            if not (x['ultimo'] and x['j'] == 2):                         # la última orden del periodo queda por recibir
                ops.append((x['dias'][0], 'recepcion', {**x, 'orden': o}))
                if not (x['ultimo'] and x['j'] == 1):                     # y la anterior, recibida sin factura (421101 abierta)
                    ops.append((x['dias'][1], 'factura', {**x, 'orden': o}))
                ops.sort(key=lambda y: (y[0], ['oc', 'recepcion', 'factura', 'gasto', 'transferencia', 'venta'].index(y[1])))
        elif tipo == 'recepcion':
            api('POST', f"/compras/ordenes/{x['orden']['id']}/recepciones", json={'fecha': f'{f:%Y-%m-%d}', 'guia': f"T{x['j'] + 1:03d}-{4100 + len(pendientes)}",
                                                                              **({'tipo_cambio': '3.750'} if x['usd'] else {}),
                                                                              'lineas': [{'linea': n, 'cantidad': str(x['cant'][c])} for n, c in enumerate(x['prods'], 1)]})
            for c in x['prods']:
                stock[(c, 'PRINCIPAL')] += x['cant'][c]
            pendientes.append(x['orden']['id'])
        elif tipo == 'factura':
            lineas = [{'item_id': item[c], 'cantidad': str(x['cant'][c]), 'orden_linea': n,
                       'base': str(q(x['cant'][c] * (x['pre'][c] + (Decimal('1.50') if x['sube'] and c == 'ARZ-50' else 0))))} for n, c in enumerate(x['prods'], 1)]
            api('POST', '/compras', json={'tipo': '01', 'proveedor_id': ter[rucs_p[x['j']]], 'serie': 'F001', 'numero': str(n_fc), 'fecha_emision': f'{f:%Y-%m-%d}',
                                          'fecha_vencimiento': f'{f + timedelta(60 if x["usd"] else 30):%Y-%m-%d}', 'orden_id': x['orden']['id'], 'lineas': lineas,
                                          **({'moneda': 'USD', 'tipo_cambio': '3.780'} if x['usd'] else {})})
            n_fc += 1; resumen['compras'] += 1
        elif tipo == 'gasto':
            g = GASTOS_D[x['i']]
            api('POST', '/compras', json={'tipo': '01', 'proveedor_id': ter[rucs_g[x['i']]], 'serie': 'F010', 'numero': str(n_fc), 'fecha_emision': f'{f:%Y-%m-%d}',
                                          'fecha_vencimiento': f'{f + timedelta(15):%Y-%m-%d}',
                                          'lineas': [{'item_id': gasto[x['i']], 'cantidad': '1', 'base': x['base'], 'centro_costo': x['cc']}]})
            n_fc += 1; resumen['compras'] += 1
        elif tipo == 'transferencia':
            lineas = [(c, min(Decimal(25), stock[(c, 'PRINCIPAL')])) for c in ('ARZ-50', 'ACE-12', 'LEC-48')]
            lineas = [(c, n) for c, n in lineas if n > 0]
            if lineas:
                api('POST', '/almacenes/transferencias', json={'fecha': f'{f:%Y-%m-%d}', 'origen': 'PRINCIPAL', 'destino': 'TIENDA', 'guia': f'T001-{900 + i}',
                                                               'lineas': [{'item_id': item[c], 'cantidad': str(n)} for c, n in lineas]})
                for c, n in lineas:
                    stock[(c, 'PRINCIPAL')] -= n; stock[(c, 'TIENDA')] += n
        elif tipo == 'venta':
            alm = 'TIENDA' if x['v'] % 4 == 3 else 'PRINCIPAL'
            lineas = []
            for c in random.sample([p[0] for p in PRODUCTOS], random.randint(1, 3)):
                n = min(Decimal(random.randrange(8, 26) if alm == 'PRINCIPAL' else random.randrange(3, 11)), stock[(c, alm)])
                if n > 0:
                    lineas.append({'item_id': item[c], 'cantidad': str(n), 'base': str(q(n * precio[c])), 'almacen': alm})
                    stock[(c, alm)] -= n
            if lineas:
                api('POST', '/ventas', json={'tipo': '01', 'cliente_id': ter[random.choice(rucs_c)], 'serie': 'F001', 'numero': str(n_v), 'fecha_emision': f'{f:%Y-%m-%d}',
                                             'fecha_vencimiento': f'{f + timedelta(30):%Y-%m-%d}', 'lineas': lineas})
                n_v += 1; resumen['ventas'] += 1
        i += 1

    # cobros y pagos de lo vencido a la fecha
    for lado in ('cobrar', 'pagar'):
        for x in api('GET', '/tesoreria/cartera', params={'lado': lado, 'pendientes': 'true'}):
            if x['vencimiento'] and date.fromisoformat(x['vencimiento']) + timedelta(3) <= hasta and Decimal(x['saldo']) > 0:
                fecha = min(date.fromisoformat(x['vencimiento']) + timedelta(2), hasta)
                usd = x['moneda'] == 'USD'
                api('POST', '/tesoreria/' + ('cobros' if lado == 'cobrar' else 'pagos'),
                    json={'cuenta_id': banco_me if usd else banco, 'documento_id': x['id'], 'fecha': f'{fecha:%Y-%m-%d}', 'importe': x['saldo'],
                          **({'tipo_cambio': '3.790'} if usd else {})})
    # PDT 621 de cada mes cerrado: IGV neto (si hay a pagar) y pago a cuenta del 1.5 % de las ventas (D-232)
    venc = {}
    for anio in sorted({m.year for m in ms}):
        venc.update({v['periodo']: v['vence'] for v in api('GET', '/contabilidad/vencimientos', params={'anio': anio, 'obligacion': 'igv_renta'})['vencimientos']})
    for m in ms[:-1]:
        p = f'{m:%Y-%m}'
        if not venc.get(p) or date.fromisoformat(venc[p]) > hasta:
            continue
        neto = lambda cuenta: sum(Decimal(x['abono']) - Decimal(x['cargo']) for x in api('GET', '/contabilidad/mayor', params={'cuenta': cuenta, 'periodo': p})['movimientos'])
        conceptos = {'renta_tercera': str(q(neto('701111') * Decimal('0.015')))}
        if neto('401111') > 0:
            conceptos['igv'] = str(neto('401111'))
        api('POST', '/tesoreria/tributos', json={'cuenta_id': banco, 'fecha': venc[p], 'formulario': '621', 'periodo': p,
                                                 'numero_orden': f'7600{m:%Y%m}', 'conceptos': conceptos})
    return {**resumen, 'desde': f'{inicio:%Y-%m-%d}', 'hasta': f'{hasta:%Y-%m-%d}'}


def main():
    a = argparse.ArgumentParser(description='Carga la empresa de demostración de la edición Contable')
    a.add_argument('--hasta', type=date.fromisoformat, default=date.today(), help='último día con movimientos (por defecto hoy)')
    a.add_argument('--correo', default=None, help='usuario administrador (por defecto demo@nexia.pe o demo.distribuidora@nexia.pe)')
    a.add_argument('--edicion', choices=('contable', 'enterprise'), default='contable', help='contable (estudio) o enterprise (distribuidora, D-238)')
    x = a.parse_args()
    dist = x.edicion == 'enterprise'
    x.correo = x.correo or ('demo.distribuidora@nexia.pe' if dist else 'demo@nexia.pe')
    ruc_demo, razon = (RUC_DISTRIBUIDORA, 'Demostración Distribuidora S.A.C.') if dist else (RUC_DEMO, 'Demostración Contable S.A.C.')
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
    k.execute('SELECT 1 FROM empresa WHERE ruc = %s', (ruc_demo,))
    if k.fetchone():
        sys.exit(f'[demo] la empresa de demostración {ruc_demo} ya existe: no se carga dos veces')
    inicio = meses(x.hasta)[0]
    if dist:
        configurar(conn, ruc_demo, razon, x.correo, clave, 'Gerente de demostración', None, None, 'enterprise', inicio.year)
        # la distribuidora muestra solo lo que usa: los módulos de otros sectores quedan fuera de su menú
        k.execute("""DELETE FROM modulo_empresa WHERE empresa_id = (SELECT id FROM empresa WHERE ruc = %s) AND modulo <> ALL (%s)""",
                  (ruc_demo, list(MODULOS_DISTRIBUIDORA)))
    else:
        configurar(conn, ruc_demo, razon, x.correo, clave, 'Contador de demostración', None, None, 'contable', inicio.year, es_estudio=True)
    conn.commit(); conn.close()
    from fastapi.testclient import TestClient

    from app.main import app
    api = Api(TestClient(app), x.correo, clave)
    api.correo = x.correo
    r = (cargar_distribuidora if dist else cargar)(api, x.hasta)
    print(f"[demo] empresa {ruc_demo} lista: {r['ventas']} ventas y {r['compras']} compras del {r['desde']} al {r['hasta']}; ingrese con {x.correo}")


if __name__ == '__main__':
    main()
