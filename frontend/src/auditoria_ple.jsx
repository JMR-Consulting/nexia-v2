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
      <Encabezado titulo="Auditoría preventiva del PLE" descripcion="Compara el libro que presentó a SUNAT con el de hoy y deja listas las líneas de ajuste con su indicador." />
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
