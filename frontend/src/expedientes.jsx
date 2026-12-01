// Contabilidad · control tributario T.1 (D-146): expediente de sustento por comprobante y paquete digital para SUNAT.
import { useState } from 'react'
import { api, descargar, periodoActual, soles, subir } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

export const CLASES = [['orden_compra', 'Orden de compra'], ['guia_remitente', 'Guía de remisión remitente'], ['guia_transportista', 'Guía de remisión transportista'],
  ['contrato', 'Contrato'], ['cotizacion', 'Cotización'], ['conformidad', 'Conformidad del servicio'], ['correo', 'Correo'], ['comprobante_xml', 'XML del comprobante'],
  ['constancia_pago', 'Constancia de pago'], ['detraccion', 'Constancia de detracción'], ['otro', 'Otro']]
const CLASE = Object.fromEntries(CLASES)
const TIPO = { '01': 'Factura', '02': 'Recibo por honorarios', '03': 'Boleta', '07': 'Nota de crédito', '08': 'Nota de débito' }
const N = ({ children }) => <span style={{ whiteSpace: 'nowrap' }}>{children}</span>
const kb = (b) => (b >= 1048576 ? `${(b / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`)
const Falta = ({ lista }) => (lista.length ? <span className="etiqueta observada">{lista.map((x) => CLASE[x]).join(' · ')}</span> : <span className="etiqueta aprobada">Completo</span>)

function Expediente({ id, alCambiar }) {
  const d = useDatos(`/contabilidad/expedientes/${id}`, null, [id])
  const [f, setF] = useState({ clase: 'orden_compra', numero: '', fecha: '', descripcion: '' })
  const [archivo, setArchivo] = useState(null)
  const [err, setErr] = useState(null)
  const c = d.datos
  if (!c) return <Error error={d.error} />
  const adjuntar = async () => {
    setErr(null)
    try {
      await subir(`/contabilidad/expedientes/${id}/sustentos`, Object.fromEntries(Object.entries(f).filter(([, v]) => v !== '')), archivo)
      setArchivo(null); setF({ ...f, numero: '', fecha: '', descripcion: '' }); d.cargar(); alCambiar()
    } catch (ex) { setErr(ex) }
  }
  const quitar = async (s) => {
    if (!window.confirm(`¿Quitar ${CLASE[s.clase].toLowerCase()} ${s.numero || s.nombre} del expediente?`)) return
    try { await api(`/contabilidad/expedientes/${id}/sustentos/${s.id}`, { metodo: 'DELETE' }); d.cargar(); alCambiar() } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>{TIPO[c.tipo]} {c.comprobante} · {c.tercero} (RUC {c.ruc}) · {c.lado === 'compra' ? 'compra' : 'venta'} de {c.periodo}</h3>
      <p>Emitida el {c.fecha} por {c.moneda === 'PEN' ? 'S/' : c.moneda} {soles(c.total)} · {c.estado} · <Falta lista={c.faltantes} /></p>
      <Error error={err} />
      <Tabla filas={c.archivos} columnas={[{ campo: 'clase', titulo: 'Sustento', ver: (s) => <b>{CLASE[s.clase]}</b> }, { campo: 'numero', titulo: 'Número', ver: (s) => <N>{s.numero}</N> },
        { campo: 'fecha', titulo: 'Fecha', ver: (s) => <N>{s.fecha}</N> }, { campo: 'nombre', titulo: 'Archivo' }, { campo: 'bytes', titulo: 'Tamaño', num: true, ver: (s) => kb(s.bytes) },
        { campo: 'descripcion', titulo: 'Descripción' }, { campo: 'en_otros', titulo: 'Ampara además', num: true, ver: (s) => (s.en_otros ? `${s.en_otros} comprob.` : '') },
        { campo: 'usuario', titulo: 'Subido por', ver: (s) => `${s.usuario} · ${s.registrado.slice(0, 16)}` },
        { campo: 'id', titulo: '', ver: (s) => <N><button className="secundario" onClick={() => descargar(`/contabilidad/expedientes/${id}/sustentos/${s.id}`)}>Descargar</button>{' '}
          <button className="secundario" onClick={() => quitar(s)}>Quitar</button></N> }]} />
      <div className="fila">
        <label>Sustento<select value={f.clase} onChange={(e) => setF({ ...f, clase: e.target.value })}>{CLASES.map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
        <label>Número (OC, guía, contrato)<input maxLength="40" value={f.numero} onChange={(e) => setF({ ...f, numero: e.target.value })} /></label>
        <label>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
        <label style={{ flex: 2 }}>Descripción<input maxLength="300" value={f.descripcion} onChange={(e) => setF({ ...f, descripcion: e.target.value })} /></label>
      </div>
      <div className="fila">
        <label style={{ flex: 2 }}>Archivo: PDF, foto, XML o correo (.eml, .msg), hasta 10 MB<input type="file" accept=".pdf,.jpg,.jpeg,.png,.xml,.eml,.msg"
          onChange={(e) => setArchivo(e.target.files[0] || null)} /></label>
        <button disabled={!archivo} onClick={adjuntar}>Adjuntar al expediente</button>
      </div>
    </div>
  )
}

function Exigidos() {
  const d = useDatos('/contabilidad/expedientes/exigidos', null, [])
  const [err, setErr] = useState(null)
  if (!d.datos) return <Error error={d.error} />
  const tiene = (lado, tipo, clase) => d.datos.some((r) => r.lado === lado && r.tipo === tipo && r.clase === clase)
  const cambiar = async (lado, tipo, clase) => {
    const reglas = tiene(lado, tipo, clase) ? d.datos.filter((r) => !(r.lado === lado && r.tipo === tipo && r.clase === clase)) : [...d.datos, { lado, tipo, clase }]
    setErr(null)
    try { await api('/contabilidad/expedientes/exigidos', { metodo: 'PUT', cuerpo: { reglas } }); d.cargar() } catch (ex) { setErr(ex) }
  }
  const filas = [['compra', '01'], ['compra', '02'], ['compra', '03'], ['compra', '07'], ['venta', '01'], ['venta', '03'], ['venta', '07']]
  return (
    <div className="tarjeta">
      <h3>Sustento que debe tener cada expediente</h3>
      <Error error={err} />
      <div className="tabla"><table>
        <thead><tr><th>Comprobante</th>{CLASES.map(([k, n]) => <th key={k}>{n}</th>)}</tr></thead>
        <tbody>{filas.map(([lado, tipo]) => <tr key={lado + tipo}><td><b>{TIPO[tipo]} de {lado}</b></td>
          {CLASES.map(([k]) => <td key={k}><input type="checkbox" checked={tiene(lado, tipo, k)} onChange={() => cambiar(lado, tipo, k)} /></td>)}</tr>)}</tbody>
      </table></div>
      <RubrosSinGuia />
    </div>
  )
}

// D-157 (P-83): rubros de servicios cuyo comprobante no lleva guía del remitente; en los demás, su falta queda como alerta
function RubrosSinGuia() {
  const d = useDatos('/contabilidad/expedientes/rubros-sin-guia', null, [])
  const [texto, setTexto] = useState(null)
  const [err, setErr] = useState(null)
  const actual = (d.datos || []).map((r) => r.codigo).join(', ')
  const guardar = async () => {
    setErr(null)
    const rubros = (texto ?? actual).split(/[\s,;]+/).map((x) => x.trim()).filter(Boolean)
    try { await api('/contabilidad/expedientes/rubros-sin-guia', { metodo: 'PUT', cuerpo: { rubros } }); setTexto(null); d.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <h3>Rubros que no llevan guía del remitente</h3>
      <p>Servicios como transporte o mantenimiento. Si todas las líneas del comprobante son de estos rubros, la guía no figura como faltante.</p>
      <Error error={err} />
      <div className="fila">
        <label style={{ flex: 3 }}>Códigos de rubro, separados por coma<input value={texto ?? actual} onChange={(e) => setTexto(e.target.value)} /></label>
        <button disabled={texto === null} onClick={guardar}>Guardar rubros</button>
      </div>
    </>
  )
}

export function Expedientes() {
  const [q, setQ] = useState({ periodo: periodoActual(), lado: '', buscar: '', incompletos: false })
  const params = { periodo: q.periodo || undefined, lado: q.lado || undefined, buscar: q.buscar.length >= 2 ? q.buscar : undefined, incompletos: q.incompletos || undefined }
  const lista = useDatos('/contabilidad/expedientes', params, [q.periodo, q.lado, q.buscar, q.incompletos])
  const [sel, setSel] = useState(null)
  const [pedido, setPedido] = useState('')
  const [ver, setVer] = useState(null)
  const [err, setErr] = useState(null)
  const filas = lista.datos || []
  const paquete = async (cuerpo) => { setErr(null); try { await descargar('/contabilidad/expedientes/paquete', null, cuerpo) } catch (ex) { setErr(ex) } }
  const porLista = () => {
    const comprobantes = pedido.split(/\n/).map((l) => l.trim().toUpperCase().split(/[\s;,\t]+/)).filter((x) => x.length >= 2).map(([ruc, comprobante]) => ({ ruc, comprobante }))
    paquete({ comprobantes })
  }
  return (
    <>
      <Encabezado titulo="Expediente tributario" descripcion="Cada comprobante de compra y de venta con su sustento: orden de compra, guías de remisión del remitente y del transportista, contrato, conformidad, correos, XML y constancias de pago y de detracción. Busque por número de comprobante, RUC, razón social o número de OC o guía. Cuando SUNAT lo pida, descargue el paquete del periodo o de la lista de comprobantes: una carpeta por comprobante y un índice en Excel de lo que tiene y lo que falta.">
        <button onClick={() => paquete({ periodo: q.periodo, ...(q.lado ? { lado: q.lado } : {}) })} disabled={!q.periodo}>Paquete del periodo (ZIP)</button>
        <button className="secundario" onClick={() => setVer(ver === 'lista' ? null : 'lista')}>Paquete por lista de SUNAT</button>
        <button className="secundario" onClick={() => setVer(ver === 'exigidos' ? null : 'exigidos')}>Sustento exigido</button>
      </Encabezado>
      <Error error={err || lista.error} />
      {ver === 'lista' && <div className="tarjeta">
        <label>Comprobantes que pide el requerimiento: un comprobante por línea, «RUC serie-número»<textarea rows="5" value={pedido} placeholder={'20131312955 F001-123\n20100047218 E001-45'}
          onChange={(e) => setPedido(e.target.value)} /></label>
        <button onClick={porLista} disabled={!pedido.trim()}>Descargar paquete (ZIP)</button>
      </div>}
      {ver === 'exigidos' && <Exigidos />}
      <div className="grilla">
        <Indicador valor={filas.length} rotulo="Comprobantes" />
        <Indicador valor={filas.filter((x) => !x.faltantes.length).length} rotulo="Con sustento completo" />
        <Indicador valor={filas.filter((x) => x.faltantes.length).length} rotulo="Les falta sustento" tono={filas.some((x) => x.faltantes.length) ? 'alerta' : ''} />
      </div>
      <div className="fila">
        <label>Periodo<input type="month" value={q.periodo} onChange={(e) => setQ({ ...q, periodo: e.target.value })} /></label>
        <label>Compra o venta<select value={q.lado} onChange={(e) => setQ({ ...q, lado: e.target.value })}><option value="">Ambas</option><option value="compra">Compras</option>
          <option value="venta">Ventas</option></select></label>
        <label style={{ flex: 2 }}>Buscar: comprobante, RUC, razón social, OC o guía<input value={q.buscar} maxLength="60" onChange={(e) => setQ({ ...q, buscar: e.target.value })} /></label>
        <label><span><input type="checkbox" checked={q.incompletos} onChange={(e) => setQ({ ...q, incompletos: e.target.checked })} /> Solo los incompletos</span></label>
      </div>
      {sel && <Expediente id={sel} alCambiar={lista.cargar} />}
      <Tabla filas={lista.datos} alClic={(x) => setSel(x.id)} columnas={[{ campo: 'periodo', titulo: 'Periodo' },
        { campo: 'lado', titulo: 'Lado', ver: (x) => (x.lado === 'compra' ? 'Compra' : 'Venta') }, { campo: 'tipo', titulo: 'Tipo', ver: (x) => TIPO[x.tipo] },
        { campo: 'comprobante', titulo: 'Comprobante', ver: (x) => <b>{x.comprobante}</b> }, { campo: 'ruc', titulo: 'RUC' }, { campo: 'tercero', titulo: 'Razón social' },
        { campo: 'fecha', titulo: 'Emisión', ver: (x) => <N>{x.fecha}</N> }, { campo: 'total', titulo: 'Total', num: true, ver: (x) => <N>{`${x.moneda === 'PEN' ? 'S/' : x.moneda} ${soles(x.total)}`}</N> },
        { campo: 'sustentos', titulo: 'Archivos', num: true }, { campo: 'faltantes', titulo: 'Falta', ver: (x) => <Falta lista={x.faltantes} /> }]} />
    </>
  )
}
