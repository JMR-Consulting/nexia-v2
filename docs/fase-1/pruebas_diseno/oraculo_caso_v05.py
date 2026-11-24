"""Oráculo independiente del caso integral v0.5: recalcula con aritmética decimal, sin base de datos ni funciones del DDL,
los importes que el caso debe producir. caso_integral_v05.py compara cada cifra con este cálculo y falla si difieren.

Reglas que aplica (las mismas que declara el diseño, no el código):
- Transferencia por fracción: cada componente se redondea a 2 decimales; la fracción 1 lleva el saldo exacto (170).
- Importe fijo repartido por componentes (retazos, ajuste de costo vendido): proporcional al saldo, el último lleva el residuo.
- D-049 reformulada: segundas y saldos son producto principal a costo unitario; luego se rebajan al VNR (695/292).
- CIF fijos con capacidad normal (D-048); el no absorbido no entra al objeto (I14).
"""
from decimal import Decimal as D, ROUND_HALF_UP

R2 = lambda x: D(x).quantize(D('0.01'), ROUND_HALF_UP)
COMPS = ('material', 'servicio', 'mano_obra', 'cif_fijo', 'cif_variable')


class Obj(dict):
    def total(self):
        return sum(self.values(), D(0))


def nuevo():
    return Obj({c: D(0) for c in COMPS})


def fraccion(o, d, f):
    for c in COMPS:
        if o[c] > 0:
            imp = o[c] if f == 1 else R2(o[c] * f)
            o[c] -= imp; d[c] += imp


def importe_fijo(o, d, importe):
    comps = [c for c in COMPS if o[c] > 0]; tot = sum(o[c] for c in comps); acc = D(0)
    for i, c in enumerate(comps):
        imp = importe - acc if i == len(comps) - 1 else R2(importe * o[c] / tot)
        acc += imp; o[c] -= imp
        if d is not None:
            d[c] += imp


def calcular():
    x = {}
    P, OS = nuevo(), {}
    # Tejido y teñido
    P['material'] += D(12000); P['servicio'] += D(2450) + D(2940)
    x['P-001 tela acabada'] = P.total()
    # Corte
    OP1, OP2 = nuevo(), nuevo()
    fraccion(P, OP1, D(600) / D(950)); x['OP-001 tela'] = OP1.total()
    fraccion(P, OP2, D(220) / D(350)); x['OP-002 tela'] = OP2.total()
    x['P-001 130 kg'] = P.total()
    OP1['material'] += D(750); OP2['material'] += D(250)                      # avíos a S/ 0.50
    RET = nuevo(); importe_fijo(OP1, RET, D(15))                              # retazos al VNR (NIC 2.14)
    OP1['servicio'] += D(4440)                                                # taller: 1,480 conformes × 3.00
    # Mano de obra y CIF por minutos
    minutos = {'OP-001': 1500 * 3, 'OP-002': 500 * 12 + 500 * 3}; real = sum(minutos.values())
    mo1 = R2(minutos['OP-001'] * D(4300) / real); mo2 = D(4300) - mo1
    OP1['mano_obra'] += mo1; OP2['mano_obra'] += mo2
    tf = D(1200) / max(real, 15000); tv = D(800) / real
    for o, k in ((OP1, 'OP-001'), (OP2, 'OP-002')):
        o['cif_fijo'] += R2(minutos[k] * tf); o['cif_variable'] += R2(minutos[k] * tv)
    x['CIF absorbidos'] = sum(R2(m * tf) + R2(m * tv) for m in minutos.values())
    x['CIF no absorbidos (6924)'] = D(2000) - x['CIF absorbidos']
    x['OP-001 total'] = OP1.total(); x['OP-002 total'] = OP2.total()
    # Terminado (30/11): costo unitario a primeras, segundas y saldos
    PT1, SEG, SAL, PT2 = nuevo(), nuevo(), nuevo(), nuevo()
    fraccion(OP1, PT1, D(1450) / D(1500)); fraccion(OP1, SEG, D(30) / D(50)); fraccion(OP1, SAL, 1); fraccion(OP2, PT2, 1)
    x['PT-OP001'] = PT1.total(); x['SEG-OP001'] = SEG.total(); x['SAL-OP001'] = SAL.total(); x['PT-OP002'] = PT2.total()
    vnr = {'SEG': D(30) * D('4.00'), 'SAL': D(20) * D('6.00')}
    prov = {'SEG': max(D(0), SEG.total() - vnr['SEG']), 'SAL': max(D(0), SAL.total() - vnr['SAL'])}
    x['Desvalorización inicial segundas'] = prov['SEG']; x['Desvalorización inicial saldos'] = prov['SAL']
    # Embarque 1 (03/12)
    cv1 = nuevo(); fraccion(PT1, cv1, D(1000) / D(1450)); cv2 = nuevo(); fraccion(PT2, cv2, 1)
    x['Costo de ventas embarque 1 OP-001'] = cv1.total(); x['Costo de ventas embarque 1 OP-002'] = cv2.total()
    # Factura tardía (05/12): S/ 50 por kg
    a1 = R2(D(50) * 600 / 950); a2 = R2(D(50) * 220 / 950); ap = D(50) - a1 - a2
    x['Diferencia a OP-001'] = a1; x['Diferencia a OP-002'] = a2; x['Diferencia queda en P-001'] = ap
    P['servicio'] += ap
    t1 = nuevo(); t1['servicio'] = a1
    d_pt, d_seg, d_sal = nuevo(), nuevo(), nuevo()
    fraccion(t1, d_pt, D(1450) / D(1500)); fraccion(t1, d_seg, D(30) / D(50)); fraccion(t1, d_sal, 1)
    x['Diferencia a PT-OP001'] = d_pt.total(); x['Diferencia a segundas'] = d_seg.total(); x['Diferencia a saldos'] = d_sal.total()
    x['Diferencia a costo de ventas OP-001'] = R2(d_pt.total() * 1000 / 1450)
    x['Diferencia queda en PT-OP001'] = d_pt.total() - x['Diferencia a costo de ventas OP-001']
    x['Diferencia a costo de ventas OP-002'] = a2
    for c in COMPS:
        PT1[c] += d_pt[c]; SEG[c] += d_seg[c]; SAL[c] += d_sal[c]
    importe_fijo(PT1, None, x['Diferencia a costo de ventas OP-001'])
    # Pérdida anormal (08/12): 10 de 130 kg de P-001
    baja = nuevo(); fraccion(P, baja, D(10) / D(130)); x['Pérdida anormal (6925)'] = baja.total(); x['P-001 al cierre'] = P.total()
    # Cierre de diciembre: VNR segundas sube a 4.50; saldos sin cambio
    req = {'SEG': max(D(0), SEG.total() - D(30) * D('4.50')), 'SAL': max(D(0), SAL.total() - vnr['SAL'])}
    x['Ajuste desvalorización segundas dic'] = req['SEG'] - prov['SEG']; x['Ajuste desvalorización saldos dic'] = req['SAL'] - prov['SAL']
    x['Provisión 292 al cierre'] = req['SEG'] + req['SAL']
    x['Segundas al costo'] = SEG.total(); x['Saldos al costo'] = SAL.total()
    # Embarque 2 (10/01)
    x['Costo de ventas embarque 2 OP-001'] = PT1.total()
    x['Costo de ventas total'] = (x['Costo de ventas embarque 1 OP-001'] + x['Costo de ventas embarque 1 OP-002'] + x['Diferencia a costo de ventas OP-001']
                                  + x['Diferencia a costo de ventas OP-002'] + x['Costo de ventas embarque 2 OP-001'])
    x['Ventas'] = D(7000) * D('3.75') + D(2025) * D('3.80')
    x['Diferencia de cambio'] = D(7000) * (D('3.77') - D('3.75')) + D(7000) * (D('3.80') - D('3.77'))
    return x


if __name__ == '__main__':
    for k, v in calcular().items():
        print(f'{k:45} {v:>12,.2f}')
