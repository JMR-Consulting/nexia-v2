from decimal import Decimal as D

from app.nucleo.sire_conciliacion import conciliar


def _c(doc, serie, numero, total, **x):
    return {'id': f'{serie}-{numero}', 'documento_contraparte': doc, 'nombre_contraparte': 'P', 'tipo_comprobante': '01', 'serie': serie, 'numero': numero,
            'fecha_emision': '2026-11-10', 'base_gravada': D(total) / D('1.18'), 'igv': D('0'), 'total': D(total), 'estado': 'confirmado', **x}


def test_clasifica_conciliado_diferencia_y_faltantes():
    sire = [_c('201', 'F001', '1', '118.00', igv=D('18.00'), base_gravada=D('100.00')), _c('201', 'F001', '2', '236.00'), _c('202', 'F002', '9', '50.00')]
    nexia = [_c('201', 'F001', '0001', '118.00', igv=D('18.00'), base_gravada=D('100.00')), _c('201', 'F001', '2', '200.00'), _c('203', 'F003', '4', '10.00')]
    r = conciliar(sire, nexia)
    assert [(x['estado'], x['serie'], x['numero']) for x in r] == [('conciliado', 'F001', '1'), ('diferencia', 'F001', '2'), ('falta_en_nexia', 'F002', '9'),
                                                                  ('falta_en_sire', 'F003', '4')]
    assert r[1]['diferencias'][-1] == 'total: SIRE 236.00 · NEX.IA 200.00'
    assert (r[2]['sire_id'], r[2]['compra_id'], r[3]['sire_id'], r[3]['compra_id']) == ('F002-9', None, None, 'F003-4')
