// Manuales de usuario NEX.IA v2 · JMR Consulting · A4, Calibri, azul marino #1F3864 y dorado #BF8F00
const fs = require('fs')
const { Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType, AlignmentType, BorderStyle,
  HeadingLevel, LevelFormat, Footer, Header, PageNumber, PageBreak, TabStopType } = require('docx')

const NAVY = '1F3864', ORO = 'BF8F00', GRIS = '595959', CLARO = 'EEF2F8'
const ANCHO = 9638 // A4 con márgenes de 2 cm: 11906 - 2*1134
const M = JSON.parse(fs.readFileSync('/tmp/man/contenido_proc.json', 'utf8'))
const FECHA = '28 de noviembre de 2026'

const t = (text, o = {}) => new TextRun({ text, font: 'Calibri', ...o })
const p = (runs, o = {}) => new Paragraph({ children: Array.isArray(runs) ? runs : [t(runs)], spacing: { after: 100, line: 276 }, ...o })
const filete = () => new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: ORO, space: 1 } }, spacing: { after: 160 }, children: [] })
const h1 = (x) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [t(x)] })
const h2 = (x) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [t(x)] })
const vineta = (x) => new Paragraph({ numbering: { reference: 'vinetas', level: 0 }, spacing: { after: 60, line: 264 }, children: [t(x)] })
let lista = 0
const pasos = (xs) => { lista += 1; const ref = `pasos${lista}`; return { ref, parrafos: xs.map((x) => new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: 60, line: 264 }, children: [t(x)] })) } }
const numeracionesPasos = []

const borde = { style: BorderStyle.SINGLE, size: 4, color: 'BFC7D5' }
const bordes = { top: borde, bottom: borde, left: borde, right: borde }
function tabla(cab, filas, anchos) {
  const tot = anchos.reduce((a, b) => a + b, 0)
  const w = anchos.map((x) => Math.round(x * ANCHO / tot))
  w[w.length - 1] = ANCHO - w.slice(0, -1).reduce((a, b) => a + b, 0)
  const celda = (x, i, encabezado) => new TableCell({ width: { size: w[i], type: WidthType.DXA }, borders: bordes,
    shading: encabezado ? { fill: NAVY, type: ShadingType.CLEAR, color: 'auto' } : undefined, margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({ children: [t(String(x), { bold: encabezado, color: encabezado ? 'FFFFFF' : undefined, size: 19 })] })] })
  return new Table({ width: { size: ANCHO, type: WidthType.DXA }, columnWidths: w,
    rows: [new TableRow({ tableHeader: true, children: cab.map((x, i) => celda(x, i, true)) }), ...filas.map((f) => new TableRow({ cantSplit: true, children: f.map((x, i) => celda(x, i, false)) }))] })
}
function imagen(s) {
  const fr = s.ancho || 1
  const ancho = Math.round(6.69 * 96 * fr) // px a 96 ppp: 17 cm
  let alto = Math.round(ancho * s.img_h / s.img_w)
  let a = ancho
  if (alto > 560) { a = Math.round(a * 560 / alto); alto = 560 }
  return [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 80, after: 40 }, keepNext: true,
      children: [new ImageRun({ type: 'png', data: fs.readFileSync(`/tmp/man/proc/${s.img_proc || s.img}.png`), transformation: { width: a, height: alto },
        altText: { title: s.titulo, description: `Pantalla: ${s.titulo}`, name: s.img } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 }, children: [t(`Pantalla: ${s.titulo}`, { italics: true, size: 18, color: GRIS })] })]
}
const nota = (x) => new Paragraph({ spacing: { after: 80, line: 264 }, indent: { left: 200 }, border: { left: { style: BorderStyle.SINGLE, size: 18, color: ORO, space: 8 } },
  children: [t('Importante: ', { bold: true, color: ORO }), t(x)] })

function manual(m) {
  lista = 0
  const hijos = []
  // Portada
  hijos.push(new Paragraph({ spacing: { before: 1800 }, children: [t('NEX.IA v2', { size: 28, bold: true, color: ORO })] }))
  hijos.push(new Paragraph({ spacing: { after: 120 }, children: [t('Manual de usuario', { size: 44, color: NAVY })] }))
  hijos.push(new Paragraph({ spacing: { after: 200 }, children: [t(m.titulo, { size: 64, bold: true, color: NAVY })] }))
  hijos.push(filete())
  hijos.push(p([t('Código: ', { bold: true }), t(m.codigo)]))
  hijos.push(p([t('Módulo: ', { bold: true }), t(m.modulo)]))
  hijos.push(p([t('Versión: ', { bold: true }), t(`${m.version || '1.0'} · ${m.fecha || FECHA}`)]))
  hijos.push(p([t('Elaborado por: ', { bold: true }), t('JMR Consulting')]))
  hijos.push(new Paragraph({ spacing: { before: 2400 }, children: [t(m.lema || 'ERP modular para pymes peruanas', { italics: true, color: GRIS })] }))
  hijos.push(new Paragraph({ children: [new PageBreak()] }))
  // 1. Resumen
  hijos.push(h1('1. Para qué sirve'))
  hijos.push(p(m.para_que))
  hijos.push(p([t('Quién lo usa: ', { bold: true }), t(m.quien)]))
  if (m.antes.length) { hijos.push(h2('Antes de empezar')); m.antes.forEach((x) => hijos.push(vineta(x))) }
  hijos.push(h2('Contenido'))
  const sec = ['1. Para qué sirve']
  let n = 2
  if (m.flujo) sec.push(`${n++}. ${m.flujo_titulo || 'Recorrido de una orden'}`)
  const nSec = n
  sec.push(`${nSec}. Uso paso a paso`)
  m.secciones.forEach((s, i) => sec.push(`${nSec}.${i + 1} ${s.titulo}`))
  n++
  sec.push(`${n}. Reglas que el sistema controla`, `${n + 1}. Mensajes frecuentes y qué hacer`)
  sec.forEach((x) => hijos.push(vineta(x)))
  // Flujo
  let k = 2
  if (m.flujo) {
    hijos.push(h1(`${k}. ${m.flujo_titulo || 'Recorrido de una orden'}`)); k++
    hijos.push(tabla(['#', 'Paso', 'Qué se hace', m.flujo_estado || 'Estado'], m.flujo, [5, 20, 52, 23]))
  }
  hijos.push(h1(`${k}. Uso paso a paso`))
  m.secciones.forEach((s, i) => {
    hijos.push(h2(`${k}.${i + 1} ${s.titulo}`))
    if (s.intro) hijos.push(p(s.intro))
    if (s.img) hijos.push(...imagen(s))
    if (s.pasos) { const ps = pasos(s.pasos); numeracionesPasos.push(ps.ref); hijos.push(...ps.parrafos) }
    if (s.tabla) { hijos.push(new Paragraph({ spacing: { after: 60 }, children: [] })); hijos.push(tabla(s.tabla.cab, s.tabla.filas, s.tabla.cab.length === 3 ? [24, 38, 38] : [30, 70])); hijos.push(new Paragraph({ spacing: { after: 60 }, children: [] })) }
    ;(s.notas || []).forEach((x) => hijos.push(nota(x)))
  })
  k++
  hijos.push(h1(`${k}. Reglas que el sistema controla`))
  hijos.push(tabla(['Regla', 'Qué asegura'], m.reglas, [28, 72]))
  k++
  hijos.push(h1(`${k}. Mensajes frecuentes y qué hacer`))
  hijos.push(tabla(['Mensaje', 'Qué hacer'], m.mensajes, [38, 62]))
  hijos.push(new Paragraph({ spacing: { before: 600 }, children: [t('Pablo Quiroz Aquino', { bold: true, color: NAVY })] }))
  hijos.push(p('CPC · Mg. Finanzas ESAN'))
  hijos.push(p('JMR Consulting'))
  return hijos
}

async function main() {
  const solo = process.argv.slice(2)
  for (const m of M.filter((x) => !solo.length || solo.includes(x.codigo))) {
    numeracionesPasos.length = 0
    const hijos = manual(m)
    const doc = new Document({
      creator: 'JMR Consulting', title: `Manual de usuario NEX.IA v2 · ${m.titulo}`,
      styles: {
        default: { document: { run: { font: 'Calibri', size: 21 } } },
        paragraphStyles: [
          { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: 'Calibri', size: 30, bold: true, color: NAVY },
            paragraph: { spacing: { before: 320, after: 140 }, keepNext: true, outlineLevel: 0, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: ORO, space: 2 } } } },
          { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: 'Calibri', size: 24, bold: true, color: NAVY },
            paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 1 } },
        ],
      },
      numbering: { config: [{ reference: 'vinetas', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 500, hanging: 260 } } } }] },
        ...numeracionesPasos.map((ref) => ({ reference: ref, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 500, hanging: 320 } } } }] }))] },
      sections: [{
        properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } }, titlePage: true },
        headers: { default: new Header({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: ANCHO }],
          border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: ORO, space: 4 } },
          children: [t('NEX.IA v2 · Manual de usuario', { size: 16, color: NAVY, bold: true }), t(`\t${m.codigo} · ${m.titulo}`, { size: 16, color: GRIS })] })] }) },
        footers: { default: new Footer({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: ANCHO }],
          children: [t('JMR Consulting', { size: 16, color: GRIS }), t('\tPágina ', { size: 16, color: GRIS }), new TextRun({ children: [PageNumber.CURRENT], size: 16, color: GRIS, font: 'Calibri' })] })] }) },
        children: hijos,
      }],
    })
    fs.writeFileSync(`/tmp/man/salida/${m.codigo}_${m.archivo.replace(/^[0-9]+_/, "")}.docx`, await Packer.toBuffer(doc))
    console.log(m.codigo, hijos.length)
  }
}
fs.mkdirSync('/tmp/man/salida', { recursive: true })
main()
