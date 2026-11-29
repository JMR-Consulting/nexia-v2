"""Documento del contrato de trabajo y de su prórroga (D-131), en Word para revisarlo antes de firmar. El texto es el modelo
de NEX.IA por modalidad (lo valida la dirección del proyecto, P-73); el empleador lo puede ajustar en el documento."""
import io
from datetime import date
from decimal import Decimal

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from app.planillas.modalidades import NOMBRES

MESES = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'setiembre', 'octubre', 'noviembre', 'diciembre')
BASE = {'inicio_actividad': 'artículo 57', 'necesidad_mercado': 'artículo 58', 'reconversion': 'artículo 59', 'ocasional': 'artículo 60', 'suplencia': 'artículo 61',
        'emergencia': 'artículo 62', 'especifico': 'artículo 63', 'intermitente': 'artículo 64', 'temporada': 'artículo 67'}
REGIMEN = {'general': 'el régimen laboral general de la actividad privada',
           'pequena': 'el régimen laboral especial de la pequeña empresa del TUO de la Ley de Impulso al Desarrollo Productivo y al Crecimiento Empresarial (D. S. 013-2013-PRODUCE)',
           'micro': 'el régimen laboral especial de la microempresa del TUO de la Ley de Impulso al Desarrollo Productivo y al Crecimiento Empresarial (D. S. 013-2013-PRODUCE)'}
DOCUMENTO = {'1': 'DNI', '4': 'carné de extranjería', '7': 'pasaporte', 'A': 'cédula diplomática'}
TUO = 'Texto Único Ordenado del Decreto Legislativo N.° 728, Ley de Productividad y Competitividad Laboral, aprobado por Decreto Supremo N.° 003-97-TR'


def fecha(d: date) -> str:
    return f'{d.day} de {MESES[d.month - 1]} de {d.year}'


def _soles(v) -> str:
    return f'S/ {Decimal(v):,.2f}'


def _base(modalidad: str) -> str:
    return 'del Decreto Ley N.° 22342, Ley de Promoción de Exportaciones No Tradicionales, y del ' + TUO if modalidad == 'exportacion' else f'del {BASE[modalidad]} del {TUO}'


def _documento() -> Document:
    d = Document()
    s = d.sections[0]
    s.page_height, s.page_width = Cm(29.7), Cm(21)
    s.left_margin = s.right_margin = Cm(2.5)
    s.top_margin = s.bottom_margin = Cm(2.2)
    estilo = d.styles['Normal']
    estilo.font.name, estilo.font.size = 'Calibri', Pt(11)
    estilo.paragraph_format.space_after = Pt(6)
    return d


def _titulo(d: Document, texto: str) -> None:
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(texto.upper())
    r.bold, r.font.size = True, Pt(13)


def _clausula(d: Document, nombre: str, texto: str) -> None:
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(f'{nombre}. ').bold = True
    p.add_run(texto)


def _partes(empresa: dict, perfil: dict, k: dict) -> str:
    return (f"{empresa['razon_social']}, con RUC {empresa['ruc']}, con domicilio en {perfil['domicilio']}, representada por {perfil['representante']}, identificado con "
            f"documento N.° {perfil['representante_documento']}, en su calidad de {perfil['representante_cargo']}, a quien en adelante se denominará EL EMPLEADOR; y, de la otra "
            f"parte, {k['nombre']}, identificado con {DOCUMENTO.get(k['tipo_documento'], 'documento')} N.° {k['numero_documento']}"
            + (f", con domicilio en {k['domicilio']}" if k['domicilio'] else '') + ', a quien en adelante se denominará EL TRABAJADOR')


def _firmas(d: Document, perfil: dict, k: dict, el: date, ejemplares: str) -> None:
    p = d.add_paragraph(f'Las partes firman el presente documento en {ejemplares} ejemplares de igual tenor, el {fecha(el)}.')
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    t = d.add_table(rows=2, cols=2)
    for i, (linea, nombre) in enumerate((('EL EMPLEADOR', f"{perfil['representante']} · {perfil['representante_cargo']}"), ('EL TRABAJADOR', k['nombre']))):
        t.cell(0, i).text = '\n\n\n______________________________'
        t.cell(1, i).text = f'{linea}\n{nombre}'
        for c in (t.cell(0, i), t.cell(1, i)):
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER


def contrato(empresa: dict, perfil: dict, k: dict) -> bytes:
    m = k['modalidad']
    d = _documento()
    _titulo(d, f'Contrato de trabajo {NOMBRES[m]}')
    p = d.add_paragraph(f'Conste por el presente documento el contrato de trabajo {NOMBRES[m]} que celebran, de una parte, {_partes(empresa, perfil, k)}; '
                        'en los términos y condiciones siguientes:')
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    n = iter(('PRIMERA', 'SEGUNDA', 'TERCERA', 'CUARTA', 'QUINTA', 'SEXTA', 'SÉPTIMA', 'OCTAVA', 'NOVENA', 'DÉCIMA', 'UNDÉCIMA'))
    if m != 'indeterminado':
        _clausula(d, next(n), f"EL EMPLEADOR requiere contratar personal en forma temporal por la siguiente causa objetiva: {k['causa']} Por ello celebra el presente "
                              f'contrato {NOMBRES[m]}, al amparo {_base(m)}.')
    funciones = f" Sus funciones son: {k['funciones']}" if k['funciones'] else ''
    _clausula(d, next(n), f"EL EMPLEADOR contrata a EL TRABAJADOR para desempeñar el cargo de {k['cargo']}.{funciones} EL TRABAJADOR prestará sus servicios en forma "
                          'personal, cumpliendo las instrucciones de EL EMPLEADOR y el reglamento interno de trabajo.')
    if m == 'indeterminado':
        plazo = f"El presente contrato rige desde el {fecha(k['ingreso'])} y es de duración indeterminada."
    elif m == 'intermitente':
        plazo = (f"El presente contrato rige desde el {fecha(k['ingreso'])}. Las labores se prestarán en forma intermitente, en los periodos que la actividad lo requiera; "
                 'EL TRABAJADOR tiene derecho preferencial a ser convocado en cada periodo.')
    else:
        plazo = (f"El plazo del presente contrato es del {fecha(k['ingreso'])} al {fecha(k['fin'])}, fecha en que concluirá. Podrá prorrogarse por escrito mientras "
                 'subsista la causa que lo motiva y dentro de los plazos máximos de ley.')
    _clausula(d, next(n), plazo)
    _clausula(d, next(n), f"EL TRABAJADOR está sujeto a un periodo de prueba de {k['prueba_meses']} meses, conforme al artículo 10 del {TUO}.")
    jornada = ('a tiempo parcial, de ' if k['jornada'] == 'parcial' else 'de ') + f"{Decimal(k['horas_semana']):g} horas semanales"
    _clausula(d, next(n), f'EL TRABAJADOR cumplirá una jornada {jornada}, en el horario que establezca EL EMPLEADOR dentro de los límites legales.')
    if k['pago'] == 'mensual':
        pago = f"EL TRABAJADOR percibirá una remuneración mensual de {_soles(k['remuneracion'])}"
    else:
        pago = ('EL TRABAJADOR percibirá una remuneración a destajo, según la tarifa por operación vigente en el taller, sin que la remuneración del mes por jornada '
                'completa sea inferior a la remuneración mínima vital')
    asignacion = ', más la asignación familiar' if k['asignacion_familiar'] else ''
    _clausula(d, next(n), f'{pago}{asignacion}, sujeta a los descuentos y aportes de ley.')
    _clausula(d, next(n), f"EL TRABAJADOR está comprendido en {REGIMEN[k['regimen']]}, con los derechos y beneficios que este le reconoce.")
    _clausula(d, next(n), 'EL TRABAJADOR se obliga a cumplir las normas de seguridad y salud en el trabajo (Ley N.° 29783), el reglamento interno y las políticas de '
                          'EL EMPLEADOR, y a guardar reserva de la información a la que acceda por razón de su trabajo, aun después de terminado el contrato.')
    extincion = 'el vencimiento del plazo, la conclusión de la causa que lo motiva o ' if m not in ('indeterminado', 'intermitente') else ''
    _clausula(d, next(n), f'El contrato se extingue por {extincion}las causas previstas en el {TUO}.')
    registro = (' Una copia se presentará a la Autoridad Administrativa de Trabajo dentro de los quince días naturales de su celebración.'
                if m != 'indeterminado' else '')
    _clausula(d, next(n), f'En lo no previsto rige el {TUO}, su reglamento y las demás normas laborales.{registro}')
    _firmas(d, perfil, k, k['ingreso'], 'tres' if m != 'indeterminado' else 'dos')
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def prorroga(empresa: dict, perfil: dict, k: dict, p: dict) -> bytes:
    d = _documento()
    _titulo(d, f"Prórroga N.° {p['numero']} del contrato de trabajo {NOMBRES[k['modalidad']]}")
    x = d.add_paragraph(f'Conste por el presente documento la prórroga que celebran, de una parte, {_partes(empresa, perfil, k)}; en los términos siguientes:')
    x.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    _clausula(d, 'PRIMERA', f"Las partes celebraron el {fecha(k['ingreso'])} un contrato de trabajo {NOMBRES[k['modalidad']]}, para el cargo de {k['cargo']}, al amparo "
                            f"{_base(k['modalidad'])}.")
    _clausula(d, 'SEGUNDA', f"Subsiste la causa objetiva que motiva la contratación: {p['causa']} Por ello, las partes acuerdan prorrogar el contrato del "
                            f"{fecha(p['desde'])} al {fecha(p['hasta'])}.")
    _clausula(d, 'TERCERA', 'Las demás cláusulas del contrato se mantienen sin variación. Una copia de esta prórroga se presentará a la Autoridad Administrativa de '
                            'Trabajo dentro de los quince días naturales de su celebración.')
    _firmas(d, perfil, k, p['creado'], 'tres')
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()
