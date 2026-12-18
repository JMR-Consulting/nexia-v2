import io

from openpyxl import load_workbook

from app.comun.exportar import Reporte, xlsx


def test_un_texto_que_empieza_con_igual_se_exporta_como_texto_y_no_como_formula():
    # D-228: inyección de fórmulas en Excel desde un dato registrado por un usuario
    r = Reporte('Terceros', 'terceros', '=cmd|calc', '20600000064', '=1+1', [('nombre', 'Razón social', 'texto'), ('saldo', 'Saldo', 'importe')],
                [{'nombre': '=HYPERLINK("http://malo.example","Ver")', 'saldo': '10.50'}, {'nombre': '@SUM(1)', 'saldo': '-2.00'}])
    hoja = load_workbook(io.BytesIO(xlsx(r))).active
    assert [(c.value, c.data_type) for c in hoja['A']] == [('Terceros', 's'), ('=cmd|calc · RUC 20600000064', 's'), ('=1+1', 's'), (None, 'n'),
                                                         ('Razón social', 's'), ('=HYPERLINK("http://malo.example","Ver")', 's'), ('@SUM(1)', 's')]
    assert [(c.value, c.data_type) for c in hoja['B'][5:]] == [(10.5, 'n'), (-2.0, 'n')]
