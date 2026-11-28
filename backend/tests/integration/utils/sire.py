"""Utilidad: archivos de propuesta SIRE armados con los títulos del manual (RCE de compras y RVIE de ventas)."""
RCE = ('RUC|Apellidos y Nombres o Razón social|Periodo|CAR SUNAT|Fecha de emisión|Fecha Vcto/Pago|Tipo CP/Doc.|Serie del CDP|Año|'
       'Nro CP o Doc. Nro Inicial (Rango)|Nro Final (Rango)|Tipo Doc Identidad|Nro Doc Identidad|Apellidos Nombres/ Razón  Social|'
       'BI Gravado DG|IGV / IPM DG|BI Gravado DGNG|IGV / IPM DGNG|BI Gravado DNG|IGV / IPM DNG|Valor Adq. NG|ISC|ICBPER|Otros Trib/ Cargos|'
       'Total CP|Moneda|Tipo de Cambio')
RVIE = ('RUC|Apellidos y Nombres o Razón social|Periodo|CAR SUNAT|Fecha de emisión|Fecha Vcto/Pago|Tipo CP/Doc.|Serie del CDP|'
        'Nro CP o Doc. Nro Inicial (Rango)|Nro Final (Rango)|Tipo Doc Identidad|Nro Doc Identidad|Apellidos Nombres/ Razón Social|'
        'Valor Facturado Exportación|BI Gravada|Dscto BI|IGV / IPM|Dscto IGV / IPM|Mto Exonerado|Mto Inafecto|ISC|BI Grav IVAP|IVAP|ICBPER|'
        'Otros Tributos|Total CP|Moneda|Tipo Cambio')


def rce(empresa_ruc: str, filas: list[tuple]) -> bytes:
    """filas: (periodo AAAAMM, fecha dd/mm/aaaa, tipo, serie, numero, ruc proveedor, nombre, base, igv, no gravado, total, moneda, tc)"""
    lineas = [RCE]
    for per, fecha, tipo, serie, numero, ruc, nombre, base, igv, ng, total, moneda, tc in filas:
        lineas.append(f'{empresa_ruc}|EMPRESA|{per}|CAR{numero}|{fecha}||{tipo}|{serie}|2026|{numero}||6|{ruc}|{nombre}|{base}|{igv}|0.00|0.00|0.00|0.00|'
                      f'{ng}|0.00|0.00|0.00|{total}|{moneda}|{tc}')
    return ('\n'.join(lineas) + '\n').encode('utf-8')


def rvie(empresa_ruc: str, filas: list[tuple]) -> bytes:
    """filas: (periodo AAAAMM, fecha dd/mm/aaaa, tipo, serie, numero, doc cliente, nombre, exportacion, base, igv, inafecto, total, moneda, tc)"""
    lineas = [RVIE]
    for per, fecha, tipo, serie, numero, doc, nombre, exp, base, igv, inaf, total, moneda, tc in filas:
        tdoc = '6' if len(doc) == 11 else '1'
        lineas.append(f'{empresa_ruc}|EMPRESA|{per}|CAR{numero}|{fecha}||{tipo}|{serie}|{numero}||{tdoc}|{doc}|{nombre}|{exp}|{base}|0.00|{igv}|0.00|0.00|'
                      f'{inaf}|0.00|0.00|0.00|0.00|0.00|{total}|{moneda}|{tc}')
    return ('\n'.join(lineas) + '\n').encode('utf-8')
