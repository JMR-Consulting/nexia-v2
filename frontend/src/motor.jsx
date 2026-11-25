// Contabilidad · motor de plantillas (v0.10, obs. 382): plantillas, documento contable por plantilla y diferencia de cambio
import { useState } from 'react'
import { api, soles } from './api.js'
import { Error, Etiqueta, Tabla, useDatos } from './comunes.jsx'

const nombreEvento = (t) => t.replace(/^contabilidad\./, '').replaceAll('_', ' ')
const etiqueta = (k) => ({ igv: 'IGV', tc_compra: 'TC compra', tc_venta: 'TC venta' }[k] || (k.charAt(0).toUpperCase() + k.slice(1)).replaceAll('_', ' '))
const HECHO = { dato: 'importe del documento', kardex: 'kárdex', costo: 'libro de costos', reclasificacion: 'reclasificación', reexpresion: 'saldo en ME', calculo: 'cálculo' }
const CUENTA = { fija: '', cuenta_hecho: 'cuenta reexpresada', proceso_objeto: 'cuenta del objeto', objeto_variacion: 'variación del objeto', cuenta_anterior: 'cuenta anterior',
  centro_costo_destino: 'destino del centro de costo', rubro_existencia: 'existencia del rubro', rubro_compra: 'compra del rubro', rubro_variacion: 'variación del rubro', rubro_consumo: 'consumo del rubro' }
const IMPORTE = { dato: 'dato', tc_diferencia: 'diferencia de cambio', diferencia: 'cuadre', gastos: 'suma de gastos', valor_libros: 'valor en libros', costo: 'importe del hecho' }

export function Plantillas({ ir }) {
  const { datos, error } = useDatos('/contabilidad/plantillas', null, [])
  return (
    <>
      <h2>Plantillas de asiento</h2>
      <p className="nota">Cada evento contable genera su asiento con la plantilla vigente de su tipo: el motor toma los importes del documento y los hechos del evento, y aplica estas reglas.</p>
      <Error error={error} />
      <Tabla filas={datos} alClic={(p) => ir(`plantilla/${p.id}`)} columnas={[{ campo: 'tipo_evento', titulo: 'Evento', ver: (p) => nombreEvento(p.tipo_evento) },
        { campo: 'version', titulo: 'Versión' }, { campo: 'vigente_desde', titulo: 'Vigente desde' },
        { campo: 'datos', titulo: 'Importes que pide', ver: (p) => p.datos.map(etiqueta).join(', ') || '—' }, { campo: 'n_lineas', titulo: 'Reglas', num: true },
        { campo: 'publicada', titulo: 'Estado', ver: (p) => <Etiqueta valor={p.publicada ? 'publicada' : 'borrador'} /> }]} />
    </>
  )
}

export function PlantillaDetalle({ id, ir }) {
  const { datos: p, error } = useDatos(`/contabilidad/plantillas/${id}`, null, [id])
  if (!p) return <Error error={error} />
  return (
    <>
      <h2>Plantilla: {nombreEvento(p.tipo_evento)} <Etiqueta valor={p.publicada ? 'publicada' : 'borrador'} /></h2>
      <p>Versión {p.version}, vigente desde {p.vigente_desde}.</p>
      <Tabla filas={p.lineas} columnas={[{ campo: 'orden', titulo: '#' }, { campo: 'lado', titulo: 'Lado' }, { campo: 'hecho', titulo: 'Toma', ver: (l) => HECHO[l.hecho] },
        { campo: 'cuenta', titulo: 'Cuenta', ver: (l) => l.cuenta_fija || CUENTA[l.regla_cuenta] },
        { campo: 'importe', titulo: 'Importe', ver: (l) => (l.dato ? etiqueta(l.dato) : IMPORTE[l.regla_importe]) },
        { campo: 'condicion', titulo: 'Condición', ver: (l) => [l.filtro_signo && (l.filtro_signo === 'positivo' ? 'si aumenta' : 'si disminuye'), l.filtro_tipo?.join(', '), l.filtro_naturaleza?.join(', '), l.filtro_fuente?.join(', '), l.filtro_entre_clases && 'entre clases'].filter(Boolean).join(' · ') },
        { campo: 'cc', titulo: 'C. costo', ver: (l) => l.centro_costo_codigo || (l.regla_centro_costo === 'objeto_costo' ? 'del objeto' : '') }]} />
      <div className="fila" style={{ marginTop: 12 }}><button className="secundario" onClick={() => ir('plantillas')}>Volver</button></div>
    </>
  )
}

function Resultado({ asiento, ir }) {
  if (!asiento) return null
  return (
    <div style={{ marginTop: 16 }}>
      <h3>Asiento generado: {asiento.serie}-{asiento.numero} · {asiento.fecha} <Etiqueta valor={asiento.estado} /></h3>
      {(asiento.avisos || []).map((a) => <div key={a} className="aviso grave">{a}</div>)}
      <Tabla filas={asiento.lineas} columnas={[{ campo: 'cuenta', titulo: 'Cuenta' }, { campo: 'nombre', titulo: 'Nombre' }, { campo: 'centro_costo', titulo: 'C. costo' },
        { campo: 'cargo', titulo: 'Cargo', num: true, ver: (l) => soles(l.cargo) }, { campo: 'abono', titulo: 'Abono', num: true, ver: (l) => soles(l.abono) }]}
        total={{ nombre: 'Totales', cargo: soles(asiento.lineas.reduce((s, l) => s + Number(l.cargo), 0)), abono: soles(asiento.lineas.reduce((s, l) => s + Number(l.abono), 0)) }} />
      <div className="fila" style={{ marginTop: 8 }}><button className="secundario" onClick={() => ir(`asiento/${asiento.id}`)}>Ver en Asientos</button></div>
    </div>
  )
}

export function DocumentoPlantilla({ ir }) {
  const hoy = new Date().toISOString().slice(0, 10)
  const plantillas = (useDatos('/contabilidad/plantillas', null, []).datos || []).filter((p) => p.publicada && p.tipo_evento !== 'contabilidad.reexpresion' && p.datos.length)
  const terceros = useDatos('/terceros', null, []).datos || []
  const [f, setF] = useState({ tipo_evento: '', fecha: hoy, glosa: '', moneda: 'PEN', tipo_cambio: '', tercero_id: '' })
  const [importes, setImportes] = useState({})
  const [error, setError] = useState(null)
  const [asiento, setAsiento] = useState(null)
  const elegida = plantillas.find((p) => p.tipo_evento === f.tipo_evento)
  const aviso = terceros.find((t) => t.id === f.tercero_id)?.aviso_sunat
  const registrar = async () => {
    setError(null); setAsiento(null)
    const datos = Object.fromEntries(Object.entries(importes).filter(([k, v]) => elegida?.datos.includes(k) && Number(v) > 0).map(([k, v]) => [k, Number(v).toFixed(2)]))
    const cuerpo = { tipo_evento: f.tipo_evento, fecha: f.fecha, glosa: f.glosa, moneda: f.moneda, datos,
      ...(f.moneda !== 'PEN' ? { tipo_cambio: f.tipo_cambio } : {}), ...(f.tercero_id ? { tercero_id: f.tercero_id } : {}) }
    try { setAsiento(await api('/contabilidad/documentos', { metodo: 'POST', cuerpo, cabeceras: { 'Idempotency-Key': crypto.randomUUID() } })) } catch (ex) { setError(ex) }
  }
  return (
    <>
      <h2>Documento contable por plantilla</h2>
      <p className="nota">Se registra el documento, se confirma con su numeración y el motor genera el asiento con la plantilla del evento elegido.</p>
      <Error error={error} />
      <div className="fila">
        <label>Evento<select value={f.tipo_evento} onChange={(e) => { setF({ ...f, tipo_evento: e.target.value }); setImportes({}) }}>
          <option value="">— elegir —</option>{plantillas.map((p) => <option key={p.id} value={p.tipo_evento}>{nombreEvento(p.tipo_evento)}</option>)}</select></label>
        <label>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
        <label>Tercero<select value={f.tercero_id} onChange={(e) => setF({ ...f, tercero_id: e.target.value })}>
          <option value="">— ninguno —</option>{terceros.map((t) => <option key={t.id} value={t.id}>{t.aviso_sunat ? '⚠ ' : ''}{t.nombre} ({t.numero_documento})</option>)}</select></label>
        <label>Moneda<select value={f.moneda} onChange={(e) => setF({ ...f, moneda: e.target.value })}><option>PEN</option><option>USD</option></select></label>
        {f.moneda !== 'PEN' && <label>Tipo de cambio<input type="number" step="0.001" min="0" value={f.tipo_cambio} onChange={(e) => setF({ ...f, tipo_cambio: e.target.value })} style={{ width: 90 }} /></label>}
      </div>
      {aviso && <div className="aviso grave">{aviso}</div>}
      <div className="fila"><label style={{ flex: 1 }}>Glosa<input value={f.glosa} onChange={(e) => setF({ ...f, glosa: e.target.value })} /></label></div>
      {elegida && <div className="fila">{elegida.datos.map((k) => <label key={k}>{etiqueta(k)}<input type="number" step="0.01" min="0" value={importes[k] || ''} onChange={(e) => setImportes({ ...importes, [k]: e.target.value })} style={{ width: 120 }} /></label>)}</div>}
      <div className="fila" style={{ marginTop: 12 }}>
        <button onClick={registrar} disabled={!elegida || f.glosa.trim().length < 3}>Registrar y confirmar</button>
        <button className="secundario" onClick={() => ir('plantillas')}>Ver plantillas</button>
      </div>
      <Resultado asiento={asiento} ir={ir} />
    </>
  )
}

export function DiferenciaCambio({ ir }) {
  const fin = new Date(); fin.setDate(0)
  const [f, setF] = useState({ fecha: fin.toISOString().slice(0, 10), moneda: 'USD', tc_compra: '', tc_venta: '' })
  const [error, setError] = useState(null)
  const [asiento, setAsiento] = useState(null)
  const [sinSaldos, setSinSaldos] = useState(false)
  const ejecutar = async () => {
    setError(null); setAsiento(null); setSinSaldos(false)
    const cuerpo = { tipo_evento: 'contabilidad.reexpresion', fecha: f.fecha, moneda: f.moneda, tipo_cambio: f.tc_compra,
      glosa: `Diferencia de cambio al ${f.fecha} (compra ${f.tc_compra}, venta ${f.tc_venta})`, datos: { tc_compra: f.tc_compra, tc_venta: f.tc_venta } }
    try { setAsiento(await api('/contabilidad/documentos', { metodo: 'POST', cuerpo, cabeceras: { 'Idempotency-Key': crypto.randomUUID() } })) } catch (ex) { ex.codigo === 'SIN_ASIENTO' ? setSinSaldos(true) : setError(ex) }
  }
  return (
    <>
      <h2>Diferencia de cambio al cierre</h2>
      <p className="nota">Actualiza los saldos en moneda extranjera de las cuentas monetarias (activo y pasivo), documento por documento: TC compra para los activos y TC venta para los pasivos (RLIR art. 34 inc. d; cierre SBS). La diferencia va a 776101 o 676101.</p>
      <Error error={error} />
      <div className="fila">
        <label>Fecha de cierre<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
        <label>Moneda<select value={f.moneda} onChange={(e) => setF({ ...f, moneda: e.target.value })}><option>USD</option><option>EUR</option></select></label>
        <label>TC compra<input type="number" step="0.001" min="0" value={f.tc_compra} onChange={(e) => setF({ ...f, tc_compra: e.target.value })} style={{ width: 90 }} /></label>
        <label>TC venta<input type="number" step="0.001" min="0" value={f.tc_venta} onChange={(e) => setF({ ...f, tc_venta: e.target.value })} style={{ width: 90 }} /></label>
        <button onClick={ejecutar} disabled={!(Number(f.tc_compra) > 0 && Number(f.tc_venta) > 0)}>Calcular y contabilizar</button>
      </div>
      {sinSaldos && <div className="vacio">No hay saldos en moneda extranjera por reexpresar a esa fecha (o ya están al tipo de cambio indicado). No se registró nada.</div>}
      <Resultado asiento={asiento} ir={ir} />
    </>
  )
}
