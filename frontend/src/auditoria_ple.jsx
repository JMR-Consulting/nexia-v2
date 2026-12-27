// D-261: Auditoría preventiva del PLE. El contador sube el TXT que presentó a SUNAT y la pantalla lo compara con el libro de hoy: el Diario
// y el Mayor salen de la contabilidad; las Compras y las Ventas (que se llevan en el SIRE) piden el TXT de hoy. Veredicto, totales,
// cambios campo por campo y líneas listas con su indicador para el PLE del periodo de anotación.
import { useState } from 'react'
import { api, periodoActual, soles } from './api.js'
import { Encabezado, Error, Tabla } from './comunes.jsx'

const LIBROS = [['050100', 'Libro Diario (5.1)'], ['060100', 'Libro Mayor (6.1)'], ['080100', 'Registro de Compras (8.1)'], ['140100', 'Registro de Ventas (14.1)']]
const DEL_SISTEMA = ['050100', '060100']
const IMPORTE = { debe: 'Debe', haber: 'Haber', base: 'Base gravada', igv: 'IGV', total: 'Importe total', exportacion: 'Valor de exportación' }

function mesAnterior(p) {
  const [a, m] = p.split('-').map(Number)
  return m === 1 ? `${a - 1}-12` : `${a}-${String(m - 1).padStart(2, '0')}`
}

const leer = (archivo) => new Promise((ok, mal) => {
  const r = new FileReader()
  r.onload = () => ok(r.result)
  r.onerror = () => mal(r.error)
  r.readAsText(archivo, 'ISO-8859-1')   // el PLE graba los TXT en Latin-1
})

export function AuditoriaPle() {
  const [vista, setVista] = useState('validar')
  return (
    <>
      <Encabezado titulo="Auditoría preventiva del PLE" descripcion="Valide el libro presentado contra el de hoy o analice los riesgos de sus libros y del banco ante una fiscalización." />
      <div className="pestanas">
        <button type="button" className={vista === 'validar' ? 'activa' : 'secundario'} onClick={() => setVista('validar')}>Validar PLE</button>
        <button type="button" className={vista === 'analizar' ? 'activa' : 'secundario'} onClick={() => setVista('analizar')}>Analizar libros</button>
      </div>
      {vista === 'validar' ? <ValidarPle /> : <AnalizarLibros />}
    </>
  )
}

function ValidarPle() {
  const [libro, setLibro] = useState('050100')
  const [periodo, setPeriodo] = useState(mesAnterior(periodoActual()))
  const [anotacion, setAnotacion] = useState(periodoActual())
  const [presentado, setPresentado] = useState(null)
  const [actual, setActual] = useState(null)
  const [res, setRes] = useState(null)
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const [copiado, setCopiado] = useState(false)
  const pideActual = !DEL_SISTEMA.includes(libro)
  const comparar = async (e) => {
    e.preventDefault()
    if (ocupado) return
    setOcupado(true); setErr(null); setRes(null); setCopiado(false)
    try {
      const cuerpo = { presentado: await leer(presentado), periodo_anotacion: anotacion }
      if (actual) cuerpo.actual = await leer(actual)
      setRes(await api(`/contabilidad/ple/${periodo}/${libro}/comparacion`, { metodo: 'POST', cuerpo }))
    } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  const copiar = async () => { await navigator.clipboard.writeText(res.lineas.join('\r\n') + '\r\n'); setCopiado(true) }
  const cambios = (res?.modificados || []).flatMap((m) => m.cambios.map((c, i) => ({ ...c, linea: i ? '' : `${m.cuo} · ${m.correlativo}`, clave: `${m.cuo}-${m.correlativo}-${c.campo}` })))
  return (
    <>
      <p className="nota">Compara el libro que presentó a SUNAT con el de hoy y deja listas las líneas de ajuste con su indicador.</p>
      <form className="tarjeta" onSubmit={comparar}>
        <div className="fila">
          <label>Libro<select value={libro} onChange={(e) => { setLibro(e.target.value); setActual(null); setRes(null) }}>
            {LIBROS.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select></label>
          <label>Periodo del libro<input type="month" required value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
          <label>Periodo donde se anota el ajuste<input type="month" required value={anotacion} onChange={(e) => setAnotacion(e.target.value)} /></label>
        </div>
        <div className="fila">
          <label>TXT presentado a SUNAT<input type="file" accept=".txt,text/plain" required onChange={(e) => setPresentado(e.target.files[0] || null)} /></label>
          <label>{pideActual ? 'TXT de hoy (del SIRE o de su sistema)' : 'TXT de hoy (opcional: si lo deja vacío, sale de NEX.IA)'}
            <input type="file" accept=".txt,text/plain" required={pideActual} onChange={(e) => setActual(e.target.files[0] || null)} /></label>
        </div>
        <button type="submit" disabled={ocupado}>{ocupado ? 'Comparando…' : 'Comparar'}</button>
      </form>
      <Error error={err} />
      {res && <>
        <div className={`tarjeta veredicto ${res.veredicto}`}>
          {res.veredicto === 'validado'
            ? <p><b>Validado: todo coincide.</b> {res.registros.presentado} registros presentados iguales a los de hoy.</p>
            : <p><b>Se encontraron diferencias:</b> {res.no_anotados.length} por agregar, {res.modificados.length} modificadas y {res.solo_presentado.length} solo en lo presentado.</p>}
          <p className="nota">{res.nombre_libro} · {res.periodo} · el libro de hoy salió {res.origen_actual === 'sistema' ? 'de NEX.IA' : 'del archivo subido'}</p>
          {res.avisos.map((a) => <p key={a} className="error">{a}</p>)}
        </div>
        <Tabla nombre="totales" filas={res.totales.map((t) => ({ ...t, importe: IMPORTE[t.importe] }))} columnas={[{ campo: 'importe', titulo: 'Importe' },
          { campo: 'presentado', titulo: 'Presentado', num: true, ver: (t) => soles(t.presentado) }, { campo: 'actual', titulo: 'Hoy', num: true, ver: (t) => soles(t.actual) },
          { campo: 'diferencia', titulo: 'Diferencia', num: true, ver: (t) => soles(t.diferencia) }]} />
        {cambios.length > 0 && <><h3>Modificadas: se anotan con indicador 9</h3>
          <Tabla nombre="modificadas" filas={cambios} columnas={[{ campo: 'linea', titulo: 'CUO · correlativo' }, { campo: 'nombre', titulo: 'Campo' },
            { campo: 'presentado', titulo: 'Presentado' }, { campo: 'actual', titulo: 'Hoy' }]} /></>}
        {res.no_anotados.length > 0 && <><h3>No estaban en lo presentado</h3>
          {libro === '080100' && <p className="nota">En el Registro de Compras no existe el 8: va 6 si se emitió dentro de los 12 meses anteriores al periodo de anotación y 7 si es más antiguo.</p>}
          <Tabla nombre="no-anotadas" filas={res.no_anotados} columnas={[{ campo: 'cuo', titulo: 'CUO' }, { campo: 'correlativo', titulo: 'Correlativo' }, { campo: 'indicador', titulo: 'Indicador' }]} /></>}
        {res.solo_presentado.length > 0 && <><h3>Solo en lo presentado (ya no están hoy)</h3>
          <p className="nota">Revíselas una por una: si se anularon, el ajuste se anota con indicador 9. No se generan solas.</p>
          <Tabla nombre="solo-presentadas" filas={res.solo_presentado} columnas={[{ campo: 'cuo', titulo: 'CUO' }, { campo: 'correlativo', titulo: 'Correlativo' }]} /></>}
        {res.lineas.length > 0 && <div className="tarjeta"><h3>Líneas listas para el PLE de {res.periodo_anotacion}</h3>
          <p className="nota">Propuesta para revisión del CPC antes de presentarlas.</p>
          <pre className="lineas-ple">{res.lineas.join('\n')}</pre>
          <button type="button" className="secundario" onClick={copiar}>{copiado ? 'Copiadas' : 'Copiar líneas'}</button></div>}
      </>}
    </>
  )
}

// D-262: análisis de riesgo de los libros del PLE (uno o varios meses) y del extracto bancario
const CLASE = { '050100': 'diario', '060100': 'mayor', '080100': 'compras', '140100': 'ventas' }
const ETIQUETA = { diario: 'Diario', mayor: 'Mayor', compras: 'Compras', ventas: 'Ventas' }
const COLOR = { verde: 'f-verde', ambar: 'f-ambar', rojo: 'f-rojo' }
const SEMAFORO = { verde: 'Sin riesgos detectados', ambar: 'Revisar antes de una fiscalización', rojo: 'Riesgo alto ante una fiscalización', sin_datos: 'Sin datos para analizar' }
const RESULTADO = { venta: 'Cruza con venta', contabilidad: 'Solo en contabilidad', sin_sustento: 'Sin sustento' }
// nombre del PLE: LE + RUC (11) + AAAA + MM + 00 + libro (6) + ...
const clase = (nombre) => CLASE[/^LE\d{11}\d{6}00(\d{6})/i.exec(nombre)?.[1]]

const COLUMNAS = {
  cuadre: [{ campo: 'periodo', titulo: 'Periodo' }, { campo: 'cuenta', titulo: 'Cuenta' }, { campo: 'debe_diario', titulo: 'Debe Diario', num: true, ver: (x) => soles(x.debe_diario) },
    { campo: 'debe_mayor', titulo: 'Debe Mayor', num: true, ver: (x) => soles(x.debe_mayor) }, { campo: 'haber_diario', titulo: 'Haber Diario', num: true, ver: (x) => soles(x.haber_diario) },
    { campo: 'haber_mayor', titulo: 'Haber Mayor', num: true, ver: (x) => soles(x.haber_mayor) }, { campo: 'lineas_diario', titulo: 'Líneas D / M', ver: (x) => `${x.lineas_diario} / ${x.lineas_mayor}` }],
  banc: [{ campo: 'proveedor', titulo: 'Proveedor' }, { campo: 'comprobante', titulo: 'Comprobante' }, { campo: 'fecha', titulo: 'Fecha' },
    { campo: 'total', titulo: 'Total', num: true, ver: (x) => `${soles(x.total)}${x.moneda !== 'PEN' ? ' ' + x.moneda : ''}` }, { campo: 'igv', titulo: 'IGV', num: true, ver: (x) => soles(x.igv) }],
  prov: [{ campo: 'proveedor', titulo: 'Proveedor' }, { campo: 'ruc', titulo: 'RUC' }, { campo: 'comprobantes', titulo: 'Comprobantes', num: true },
    { campo: 'base', titulo: 'Base', num: true, ver: (x) => soles(x.base) }, { campo: 'igv', titulo: 'IGV', num: true, ver: (x) => soles(x.igv) },
    { campo: 'senales', titulo: 'Señales', ver: (x) => x.senales.join(' · ') || 'Sin señales' }],
  nc: [{ campo: 'nota_credito', titulo: 'Nota de crédito' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'modifica', titulo: 'Comprobante que modifica' },
    { campo: 'cliente', titulo: 'Cliente' }, { campo: 'valor_exportacion', titulo: 'Valor de exportación', num: true, ver: (x) => soles(x.valor_exportacion) }],
  vd: [{ campo: 'periodo', titulo: 'Periodo' }, { campo: 'registro_ventas', titulo: 'Registro de Ventas', num: true, ver: (x) => soles(x.registro_ventas) },
    { campo: 'cuenta_70', titulo: 'Cuenta 70 neta', num: true, ver: (x) => soles(x.cuenta_70) },
    { campo: 'diferencia', titulo: 'Diferencia', num: true, ver: (x) => <span className={x.difiere ? 'error' : ''}>{soles(x.diferencia)}</span> }],
  ban: [{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'descripcion', titulo: 'Descripción' }, { campo: 'operacion', titulo: 'Operación' },
    { campo: 'abono', titulo: 'Abono', num: true, ver: (x) => soles(x.abono) }, { campo: 'resultado', titulo: 'Resultado', ver: (x) => RESULTADO[x.resultado] }, { campo: 'cruce', titulo: 'Con qué cruzó' }],
}

function AnalizarLibros() {
  const [libros, setLibros] = useState([])
  const [ignorados, setIgnorados] = useState([])
  const [extracto, setExtracto] = useState(null)
  const [moneda, setMoneda] = useState('PEN')
  const [tc, setTc] = useState('')
  const [umbral, setUmbral] = useState('100000')
  const [conc, setConc] = useState('20')
  const [res, setRes] = useState(null)
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const elegir = (archivos) => {
    const nuevos = [...archivos]
    setLibros((l) => [...l, ...nuevos.filter((a) => clase(a.name)).map((a) => ({ archivo: a, clase: clase(a.name) }))])
    setIgnorados((l) => [...l, ...nuevos.filter((a) => !clase(a.name)).map((a) => a.name)])
  }
  const limpiar = () => { setLibros([]); setIgnorados([]); setExtracto(null); setRes(null); setErr(null) }
  const analizar = async (e) => {
    e.preventDefault()
    if (ocupado) return
    setOcupado(true); setErr(null); setRes(null)
    try {
      const cuerpo = { diario: [], mayor: [], compras: [], ventas: [], moneda, umbral_ruc10: umbral || '0', concentracion: conc || '20' }
      for (const l of libros) cuerpo[l.clase].push(await leer(l.archivo))
      if (extracto) cuerpo.extracto = await leer(extracto)
      if (moneda === 'USD' && tc) cuerpo.tipo_cambio = tc
      setRes(await api('/contabilidad/ple/analisis', { metodo: 'POST', cuerpo }))
    } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  const resumen = Object.entries(ETIQUETA).map(([k, t]) => [t, libros.filter((l) => l.clase === k).length]).filter(([, n]) => n).map(([t, n]) => `${t}: ${n}`).join(' · ')
  const ir = (id) => document.getElementById(`riesgo-${id}`)?.scrollIntoView({ behavior: 'smooth' })
  return (
    <>
      <form className="tarjeta" onSubmit={analizar}>
        <div className="fila">
          <label>TXT del PLE (Diario 5.1, Mayor 6.1, Compras 8.1, Ventas 14.1; varios meses a la vez)
            <input type="file" accept=".txt,text/plain" multiple onChange={(e) => { elegir(e.target.files); e.target.value = '' }} /></label>
          <label>Extracto bancario (CSV o TXT con encabezado)<input type="file" accept=".csv,.txt,text/plain,text/csv" onChange={(e) => setExtracto(e.target.files[0] || null)} /></label>
        </div>
        <p className="nota">{resumen || 'Ningún libro cargado'}{extracto ? ` · extracto: ${extracto.name}` : ''}{ignorados.length ? ` · no reconocidos por el nombre: ${ignorados.join(', ')}` : ''}</p>
        <div className="fila">
          <label>Moneda del extracto<select value={moneda} onChange={(e) => setMoneda(e.target.value)}><option value="PEN">Soles</option><option value="USD">Dólares</option></select></label>
          {moneda === 'USD' && <label>Tipo de cambio<input type="number" step="0.001" min="0.001" required value={tc} onChange={(e) => setTc(e.target.value)} /></label>}
          <label>Compras de un RUC 10 desde (S/)<input type="number" step="0.01" min="0" value={umbral} onChange={(e) => setUmbral(e.target.value)} /></label>
          <label>Concentración en un proveedor (%)<input type="number" step="0.01" min="0.01" max="100" value={conc} onChange={(e) => setConc(e.target.value)} /></label>
        </div>
        <div className="fila"><button type="submit" disabled={ocupado || (!libros.length && !extracto)}>{ocupado ? 'Analizando…' : 'Analizar'}</button>
          <button type="button" className="secundario" onClick={limpiar}>Limpiar</button></div>
      </form>
      <Error error={err} />
      {res && <>
        <div className={`tarjeta veredicto ${res.semaforo === 'verde' ? 'validado' : 'diferencias'}`}>
          <p><b>{SEMAFORO[res.semaforo]}</b></p>
          <p className="nota">Periodos: {res.periodos.join(', ') || 'según el extracto'} · {res.rojos} revisiones en rojo, {res.ambar} en ámbar ·
            exposición estimada S/ {soles(res.exposicion)} (IGV y 29.5 % de renta, sin multas ni intereses)</p>
          {res.avisos.map((a) => <p key={a} className="error">{a}</p>)}
          {res.faltan.length > 0 && <p className="nota">Para un análisis completo suba también: {res.faltan.join(', ')}.</p>}
        </div>
        <div className="luces">
          {res.revisiones.map((v) => <button key={v.id} type="button" className="luz" onClick={() => ir(v.id)}>
            <i className={`foco ${COLOR[v.estado]}`} /><span><b>{v.titulo}</b><br />{v.resumen}</span>
            <span className="monto">{Number(v.exposicion) ? `S/ ${soles(v.exposicion)}` : '—'}<small>{Number(v.exposicion) ? `base S/ ${soles(v.base)}` : v.nota}</small></span></button>)}
        </div>
        {res.revisiones.map((v) => (v.filas > 0 || v.periodos_descuadrados?.length > 0) && <div key={v.id} id={`riesgo-${v.id}`}>
          <h3>{v.titulo}</h3>
          <p className="nota">{v.nota}{v.filas > v.detalle.length ? ` · se muestran ${v.detalle.length} de ${v.filas} filas` : ''}</p>
          {v.periodos_descuadrados?.length > 0 && <p className="error">Diario descuadrado: {v.periodos_descuadrados.map((p) => `${p.periodo} (Debe ${soles(p.debe)} · Haber ${soles(p.haber)})`).join(' · ')}</p>}
          <Tabla nombre={`riesgo-${v.id}`} filas={v.detalle} columnas={COLUMNAS[v.id]} />
        </div>)}
      </>}
    </>
  )
}
