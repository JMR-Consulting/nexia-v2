// NEXIA Textil X.1 a X.6 (D-150 a D-154): ingreso de hilo por lote, partidas, tejido con rollos crudos auditados, teñido, lavado, liquidación, control de
// la factura del taller y tolerancias de merma.
import { useState } from 'react'
import { api, hoyLocal } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const kg = (v) => `${Number(v).toLocaleString('es-PE', { minimumFractionDigits: 3, maximumFractionDigits: 3 })} kg`
const ESTADO = { abierta: 'Abierta', en_proceso: 'En proceso', liquidada: 'Liquidada', anulada: 'Anulada' }
const ETAPA = { tejido: 'Tejido', tenido: 'Teñido', lavado: 'Lavado' }
const TALLER = { tejido: 'Tejeduría', tenido: 'Tintorería', lavado: 'Lavandería' }
const SALE = { tejido: 'Hilo enviado', tenido: 'Crudo enviado', lavado: 'Tela enviada' }
const VUELVE = { tejido: 'Crudo recibido', tenido: 'Teñido recibido', lavado: 'Lavado recibido' }
const DICTAMEN = { conforme: 'Conforme', observado: 'Observado', rechazado: 'Rechazado' }
const pct = (v) => (v === null || v === undefined ? '—' : `${Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2 })} %`)

export function IngresoHilo() {
  const lista = useDatos('/textil/hilos', null, [])
  const items = useDatos('/maestros/items', null, [])
  const hilos = { datos: (items.datos || []).filter((x) => x.tipo === 'hilo') }
  const [f, setF] = useState({ fecha: hoyLocal(), guia: '', ruc_remitente: '', dueno: 'propio', item_id: '', lote: '', bultos: '', conos: '', peso_bruto: '', tara: '0' })
  const [err, setErr] = useState(null)
  const campo = (k, t = 'text') => ({ type: t, value: f[k], onChange: (e) => setF({ ...f, [k]: e.target.value }) })
  const neto = (Number(f.peso_bruto) || 0) - (Number(f.tara) || 0)
  const guardar = async () => {
    setErr(null)
    try {
      await api('/textil/hilos', { metodo: 'POST', cuerpo: { ...f, bultos: Number(f.bultos), conos: f.conos ? Number(f.conos) : null, peso_bruto: String(f.peso_bruto), tara: String(f.tara || 0) } })
      setF({ ...f, guia: '', lote: '', bultos: '', conos: '', peso_bruto: '', tara: '0' }); lista.cargar()
    } catch (ex) { setErr(ex) }
  }
  const filas = lista.datos || []
  return (
    <>
      <Encabezado titulo="Ingreso de hilo" descripcion="El hilo entra con su guía de remisión, por lote y en kilos: peso bruto, tara y neto. Puede ser propio (comprado) o del cliente que encarga el servicio. Cada partida toma kilos de estos lotes." />
      <Error error={err || lista.error} />
      <div className="grilla">
        <Indicador valor={filas.length} rotulo="Lotes" />
        <Indicador valor={kg(filas.reduce((s, x) => s + Number(x.neto), 0))} rotulo="Kilos netos ingresados" />
        <Indicador valor={kg(filas.reduce((s, x) => s + Number(x.saldo), 0))} rotulo="Kilos por asignar a partidas" />
      </div>
      <div className="tarjeta">
        <h3>Nuevo ingreso</h3>
        <div className="fila">
          <label>Fecha<input {...campo('fecha', 'date')} /></label>
          <label>Guía de remisión<input maxLength="13" placeholder="T001-4587" {...campo('guia')} /></label>
          <label>RUC del remitente<input maxLength="11" {...campo('ruc_remitente')} /></label>
          <label>Dueño<select {...campo('dueno')}><option value="propio">Propio</option><option value="cliente">Del cliente</option></select></label>
        </div>
        <div className="fila">
          <label>Hilo<select {...campo('item_id')}><option value="">Elija…</option>{(hilos.datos || []).map((h) => <option key={h.id} value={h.id}>{h.codigo} · {h.descripcion}</option>)}</select></label>
          <label>Lote<input maxLength="40" {...campo('lote')} /></label>
          <label>Bultos<input min="1" {...campo('bultos', 'number')} /></label>
          <label>Conos<input min="1" {...campo('conos', 'number')} /></label>
          <label>Peso bruto (kg)<input step="0.001" {...campo('peso_bruto', 'number')} /></label>
          <label>Tara (kg)<input step="0.001" {...campo('tara', 'number')} /></label>
          <label>Neto<input readOnly value={neto > 0 ? kg(neto) : ''} /></label>
        </div>
        <button disabled={!f.item_id || !f.guia || !f.peso_bruto} onClick={guardar}>Registrar ingreso</button>
      </div>
      <Tabla filas={lista.datos} columnas={[{ campo: 'registro', titulo: 'Ingreso' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'guia', titulo: 'Guía' },
        { campo: 'remitente', titulo: 'Remitente' }, { campo: 'dueno', titulo: 'Dueño', ver: (x) => (x.dueno === 'propio' ? 'Propio' : 'Cliente') },
        { campo: 'hilo', titulo: 'Hilo' }, { campo: 'lote', titulo: 'Lote' }, { campo: 'bultos', titulo: 'Bultos', num: true },
        { campo: 'neto', titulo: 'Neto', num: true, ver: (x) => kg(x.neto) }, { campo: 'asignado', titulo: 'En partidas', num: true, ver: (x) => kg(x.asignado) },
        { campo: 'saldo', titulo: 'Saldo', num: true, ver: (x) => <b>{kg(x.saldo)}</b> }]} />
    </>
  )
}

function NuevaPartida({ alGuardar, alCancelar }) {
  const lotes = useDatos('/textil/hilos', { con_saldo: true }, [])
  const [f, setF] = useState({ fecha: hoyLocal(), dueno: 'propio', ruc_cliente: '', descripcion: '', tipo_tejido: 'jersey', galga: '', diametro: '', densidad: '', ancho: '', prenda: '', color: '' })
  const [kilos, setKilos] = useState({})
  const [err, setErr] = useState(null)
  const campo = (k, t = 'text') => ({ type: t, value: f[k], onChange: (e) => setF({ ...f, [k]: e.target.value }) })
  const disponibles = (lotes.datos || []).filter((x) => x.dueno === f.dueno && (f.dueno === 'propio' || x.ruc === f.ruc_cliente))
  const total = Object.values(kilos).reduce((s, v) => s + (Number(v) || 0), 0)
  const guardar = async () => {
    setErr(null)
    const n = (v) => (v === '' ? null : v)
    const cuerpo = { fecha: f.fecha, dueno: f.dueno, ruc_cliente: f.dueno === 'cliente' ? f.ruc_cliente : null, descripcion: f.descripcion, tipo_tejido: f.tipo_tejido,
      galga: f.galga ? Number(f.galga) : null, diametro: f.diametro ? Number(f.diametro) : null, densidad: n(f.densidad), ancho: n(f.ancho), prenda: n(f.prenda), color: n(f.color),
      lotes: Object.entries(kilos).filter(([, v]) => Number(v) > 0).map(([lote_id, v]) => ({ lote_id, kilos: String(v) })) }
    try { const p = await api('/textil/partidas', { metodo: 'POST', cuerpo }); alGuardar(p) } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>Nueva partida</h3>
      <Error error={err} />
      <div className="fila">
        <label>Fecha<input {...campo('fecha', 'date')} /></label>
        <label>Dueño<select {...campo('dueno')}><option value="propio">Propio</option><option value="cliente">Del cliente</option></select></label>
        {f.dueno === 'cliente' && <label>RUC del cliente<input maxLength="11" {...campo('ruc_cliente')} /></label>}
        <label style={{ flex: 2 }}>Descripción de la tela<input maxLength="120" {...campo('descripcion')} /></label>
      </div>
      <div className="fila">
        <label>Tipo de tejido<input maxLength="40" {...campo('tipo_tejido')} /></label>
        <label>Galga<input {...campo('galga', 'number')} /></label>
        <label>Diámetro (pulg.)<input {...campo('diametro', 'number')} /></label>
        <label>Densidad (g/m²)<input step="0.01" {...campo('densidad', 'number')} /></label>
        <label>Ancho (cm)<input step="0.01" {...campo('ancho', 'number')} /></label>
        <label>Prenda destino<input maxLength="80" {...campo('prenda')} /></label>
        <label>Color<input maxLength="60" {...campo('color')} /></label>
      </div>
      <h3>Hilo de la partida: kilos de cada lote</h3>
      <Tabla filas={disponibles} columnas={[{ campo: 'registro', titulo: 'Ingreso' }, { campo: 'hilo', titulo: 'Hilo' }, { campo: 'lote', titulo: 'Lote' },
        { campo: 'remitente', titulo: 'Remitente' }, { campo: 'saldo', titulo: 'Saldo', num: true, ver: (x) => kg(x.saldo) },
        { campo: 'id', titulo: 'Kilos a usar', ver: (x) => <input style={{ width: 110 }} type="number" step="0.001" min="0" max={x.saldo} value={kilos[x.id] || ''}
          onChange={(e) => setKilos({ ...kilos, [x.id]: e.target.value })} /> }]} />
      <div className="fila"><span>Total: <b>{kg(total)}</b></span>
        <button disabled={!total || !f.descripcion} onClick={guardar}>Registrar partida</button><button className="secundario" onClick={alCancelar}>Cancelar</button></div>
    </div>
  )
}

function RecepcionProceso({ partida, alGuardar }) {
  const etapas = Object.keys(ETAPA).filter((k) => partida[k].length > 0)
  const [f, setF] = useState({ fecha: hoyLocal(), etapa: etapas[etapas.length - 1], guia: '', destino: 'tercero', ruc_taller: '', cierra: false, kilos: '', segunda: '' })
  const [texto, setTexto] = useState('')
  const [err, setErr] = useState(null)
  const rollos = texto.split('\n').map((l) => l.trim().split(/[\s;,]+/)).filter((x) => x.length === 2 && x[0] && Number(x[1]) > 0)
    .map(([numero, kilos]) => ({ numero, kilos }))
  const crudo = f.etapa === 'tejido'
  const total = crudo ? rollos.reduce((s, x) => s + Number(x.kilos), 0) : Number(f.kilos) || 0
  const guardar = async () => {
    setErr(null)
    const cuerpo = { ...f, ruc_taller: f.destino === 'tercero' ? f.ruc_taller : null, rollos: crudo ? rollos : [], kilos: crudo ? null : String(f.kilos),
      segunda: f.etapa === 'tenido' && Number(f.segunda) > 0 ? String(f.segunda) : null }
    try {
      await api(`/textil/partidas/${partida.id}/recepciones`, { metodo: 'POST', cuerpo })
      setTexto(''); setF({ ...f, guia: '', cierra: false, kilos: '', segunda: '' }); alGuardar()
    } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>Recepción del taller</h3>
      <Error error={err} />
      <div className="fila">
        <label>Proceso<select value={f.etapa} onChange={(e) => setF({ ...f, etapa: e.target.value })}>{etapas.map((k) => <option key={k} value={k}>{ETAPA[k]}</option>)}</select></label>
        <label>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
        <label>Guía del taller<input maxLength="13" value={f.guia} onChange={(e) => setF({ ...f, guia: e.target.value })} /></label>
        <label>{TALLER[f.etapa]}<select value={f.destino} onChange={(e) => setF({ ...f, destino: e.target.value })}><option value="tercero">Taller tercero</option><option value="planta">Planta propia</option></select></label>
        {f.destino === 'tercero' && <label>RUC del taller<input maxLength="11" value={f.ruc_taller} onChange={(e) => setF({ ...f, ruc_taller: e.target.value })} /></label>}
        <label className="casilla"><input type="checkbox" checked={f.cierra} onChange={(e) => setF({ ...f, cierra: e.target.checked })} /> Última guía: cierra el {ETAPA[f.etapa].toLowerCase()}</label>
        {!crudo && <label>Kilos recibidos<input type="number" step="0.001" value={f.kilos} onChange={(e) => setF({ ...f, kilos: e.target.value })} /></label>}
        {f.etapa === 'tenido' && <label>De ellos, de segunda<input type="number" step="0.001" value={f.segunda} onChange={(e) => setF({ ...f, segunda: e.target.value })} /></label>}
      </div>
      {crudo && <label>Rollos: un rollo por línea, número y kilos (por ejemplo «R-1 19.85»)
        <textarea rows="5" value={texto} onChange={(e) => setTexto(e.target.value)} /></label>}
      <div className="fila"><span>{crudo ? `${rollos.length} rollos · ` : ''}<b>{kg(total)}</b></span>
        <button disabled={!f.guia || !total} onClick={guardar}>Registrar recepción</button></div>
    </div>
  )
}

function VistoBuenoCalidad({ partida, alGuardar }) {
  const [f, setF] = useState({ fecha: hoyLocal(), etapa: partida.tenido.length ? 'tenido' : 'tejido', destino: 'tercero', ruc_taller: '', observacion: '' })
  const [err, setErr] = useState(null)
  const guardar = async () => {
    setErr(null)
    try {
      await api(`/textil/partidas/${partida.id}/vistos-buenos`, { metodo: 'POST', cuerpo: { ...f, ruc_taller: f.destino === 'tercero' ? f.ruc_taller : null, observacion: f.observacion || null } })
      setF({ ...f, observacion: '' }); alGuardar()
    } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>Visto bueno de calidad para despachar</h3>
      <Error error={err} />
      {partida.vistos_buenos.length > 0 && <Tabla filas={partida.vistos_buenos} columnas={[{ campo: 'etapa', titulo: 'Proceso', ver: (x) => ETAPA[x.etapa] },
        { campo: 'taller', titulo: 'Taller', ver: (x) => x.taller || 'Planta propia' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'auditor', titulo: 'Auditor' },
        { campo: 'observacion', titulo: 'Observación' }]} />}
      <div className="fila">
        <label>Proceso<select value={f.etapa} onChange={(e) => setF({ ...f, etapa: e.target.value })}><option value="tejido">Tejido</option><option value="tenido">Teñido</option></select></label>
        <label>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
        <label>Dónde<select value={f.destino} onChange={(e) => setF({ ...f, destino: e.target.value })}><option value="tercero">Taller tercero</option><option value="planta">Planta propia</option></select></label>
        {f.destino === 'tercero' && <label>RUC del taller<input maxLength="11" value={f.ruc_taller} onChange={(e) => setF({ ...f, ruc_taller: e.target.value })} /></label>}
        <label style={{ flex: 2 }}>Observación<input maxLength="200" value={f.observacion} onChange={(e) => setF({ ...f, observacion: e.target.value })} /></label>
        <button onClick={guardar}>Dar visto bueno</button>
      </div>
    </div>
  )
}

function AuditarRollo({ rollo, defectos, alGuardar, alCancelar }) {
  const [dictamen, setDictamen] = useState(rollo.dictamen || 'conforme')
  const [cant, setCant] = useState(Object.fromEntries((rollo.defectos || []).map((x) => [x.codigo, x.cantidad])))
  const [obs, setObs] = useState(rollo.observacion || '')
  const [nc, setNc] = useState({ nota_credito: '', descuento: '' })
  const [err, setErr] = useState(null)
  const guardar = async () => {
    setErr(null)
    const lista = Object.entries(cant).filter(([, v]) => Number(v) > 0).map(([codigo, v]) => ({ codigo, cantidad: Number(v) }))
    try { await api(`/textil/rollos/${rollo.id}/auditoria`, { metodo: 'PUT', cuerpo: { dictamen, defectos: lista, observacion: obs || null } }); alGuardar() } catch (ex) { setErr(ex) }
  }
  const atender = async () => {
    setErr(null)
    try { await api(`/textil/rollos/${rollo.id}/reclamo`, { metodo: 'PUT', cuerpo: { nota_credito: nc.nota_credito, descuento: String(nc.descuento) } }); alGuardar() } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>Auditoría del rollo {rollo.numero} · {kg(rollo.kilos)} · {rollo.taller || 'Planta propia'}</h3>
      <Error error={err} />
      {!defectos.length && <p>La tabla de defectos está vacía: regístrela en Textil › Tabla de defectos.</p>}
      <div className="fila">
        <label>Dictamen<select value={dictamen} onChange={(e) => setDictamen(e.target.value)}>{Object.entries(DICTAMEN).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
        <label style={{ flex: 2 }}>Observación<input maxLength="200" value={obs} onChange={(e) => setObs(e.target.value)} /></label>
      </div>
      <div className="fila">{defectos.map((d) => (
        <label key={d.codigo}>{d.codigo} · {d.nombre}<input type="number" min="0" style={{ width: 80 }} value={cant[d.codigo] || ''}
          onChange={(e) => setCant({ ...cant, [d.codigo]: e.target.value })} /></label>))}</div>
      <div className="fila">
        {rollo.reclamo !== 'atendido' && <button onClick={guardar}>Guardar auditoría</button>}
        <button className="secundario" onClick={alCancelar}>Cerrar</button>
      </div>
      {rollo.reclamo === 'pendiente' && <div className="fila">
        <span>Reclamo al taller pendiente. Nota de crédito recibida:</span>
        <label>Serie y número<input maxLength="13" placeholder="FC01-88" value={nc.nota_credito} onChange={(e) => setNc({ ...nc, nota_credito: e.target.value })} /></label>
        <label>Descuento (S/)<input type="number" step="0.01" value={nc.descuento} onChange={(e) => setNc({ ...nc, descuento: e.target.value })} /></label>
        <button disabled={!nc.nota_credito || nc.descuento === ''} onClick={atender}>Registrar nota de crédito</button>
      </div>}
    </div>
  )
}

function Reposicion({ partida, alGuardar }) {
  const lotes = useDatos('/textil/hilos', { con_saldo: true }, [])
  const [f, setF] = useState({ lote_id: '', kilos: '' })
  const [err, setErr] = useState(null)
  const disponibles = (lotes.datos || []).filter((x) => x.dueno === partida.dueno && (partida.dueno === 'propio' || x.ruc === partida.ruc_cliente))
  const guardar = async () => {
    setErr(null)
    try { await api(`/textil/partidas/${partida.id}/hilos`, { metodo: 'POST', cuerpo: { lote_id: f.lote_id, kilos: String(f.kilos) } }); setF({ lote_id: '', kilos: '' }); alGuardar() } catch (ex) { setErr(ex) }
  }
  return (
    <div className="fila">
      <Error error={err} />
      <span>Reposición de lo rechazado en planta: más hilo para la partida</span>
      <label>Lote<select value={f.lote_id} onChange={(e) => setF({ ...f, lote_id: e.target.value })}><option value="">Elija…</option>
        {disponibles.map((x) => <option key={x.id} value={x.id}>{x.registro} · {x.hilo} · {x.lote} · saldo {kg(x.saldo)}</option>)}</select></label>
      <label>Kilos<input type="number" step="0.001" value={f.kilos} onChange={(e) => setF({ ...f, kilos: e.target.value })} /></label>
      <button disabled={!f.lote_id || !f.kilos} onClick={guardar}>Agregar hilo</button>
    </div>
  )
}

function Liquidacion({ partida, alGuardar }) {
  const liq = useDatos(`/textil/partidas/${partida.id}/liquidacion`, null, [partida.id, partida.estado])
  const talleres = useDatos(`/textil/partidas/${partida.id}/talleres`, null, [partida.id])
  const items = useDatos('/maestros/items', null, [])
  const [f, setF] = useState({ fecha: hoyLocal(), item_id: '', almacen: 'PRINCIPAL', metros: '', observacion: '' })
  const [err, setErr] = useState(null)
  const liquidar = async () => {
    setErr(null)
    const propia = partida.dueno === 'propio'
    try {
      await api(`/textil/partidas/${partida.id}/liquidacion`, { metodo: 'POST', cuerpo: { fecha: f.fecha, item_id: propia ? f.item_id : null, almacen: propia ? f.almacen : null,
        metros: f.metros ? String(f.metros) : null, observacion: f.observacion || null } })
      alGuardar()
    } catch (ex) { setErr(ex) }
  }
  const x = liq.datos
  const sol = (v) => `S/ ${Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 4 })}`
  return (
    <div className="tarjeta">
      <h3>Talleres: kilos que cobran contra su factura</h3>
      <Tabla filas={talleres.datos} columnas={[{ campo: 'taller', titulo: 'Taller' }, { campo: 'etapas', titulo: 'Procesos', ver: (t) => t.etapas.map((e) => ETAPA[e]).join(', ') },
        { campo: 'kilos_cobrables', titulo: 'Kilos que cobra', num: true, ver: (t) => kg(t.kilos_cobrables) }, { campo: 'pactado', titulo: 'Valor pactado', num: true, ver: (t) => (t.pactado === null ? 'Sin precio' : sol(t.pactado)) },
        { campo: 'kilos_facturados', titulo: 'Kilos facturados', num: true, ver: (t) => kg(t.kilos_facturados) }, { campo: 'facturado', titulo: 'Facturado', num: true, ver: (t) => sol(t.facturado) },
        { campo: 'por_facturar', titulo: 'Por facturar', num: true, ver: (t) => kg(t.por_facturar) },
        { campo: 'alertas', titulo: 'Alertas', ver: (t) => t.alertas.map((a) => <div key={a}><b className="alerta">{a}</b></div>) }]} />
      {x ? <>
        <h3>Liquidación {x.registro} · {x.fecha}</h3>
        <div className="grilla">
          <Indicador valor={kg(x.kilos.acabado)} rotulo="Tela acabada" />
          <Indicador valor={`${Number(x.rendimiento_pct).toFixed(2)} %`} rotulo={`Rendimiento sobre ${kg(x.kilos.hilo)} de hilo`} />
          <Indicador valor={sol(x.costo_kilo)} rotulo={`Costo por kilo · total ${sol(x.costo.total)}`} />
          {x.metros_kilo_teorico && <Indicador valor={`${x.metros_kilo ?? '—'} m/kg`} rotulo={`Metros por kilo (teórico ${x.metros_kilo_teorico})`} />}
        </div>
        <Tabla filas={[x.merma]} columnas={[{ campo: 'tejido', titulo: 'Merma tejido', num: true, ver: (m) => kg(m.tejido) }, { campo: 'tenido', titulo: 'Merma teñido', num: true, ver: (m) => kg(m.tenido) },
          { campo: 'lavado', titulo: 'Merma lavado', num: true, ver: (m) => kg(m.lavado) }, { campo: 'invisible', titulo: 'Merma invisible', num: true, ver: (m) => <b>{kg(m.invisible)}</b> },
          { campo: 'visible', titulo: 'Merma visible (rollos rechazados)', num: true, ver: (m) => kg(m.visible) }, { campo: 'total', titulo: 'Merma total', num: true, ver: (m) => `${kg(m.total)} · ${pct(m.total_pct)}` }]} />
        <Tabla filas={[x.costo]} columnas={[{ campo: 'material', titulo: 'Material (hilo)', num: true, ver: (c) => sol(c.material) }, { campo: 'servicio', titulo: 'Servicios de talleres', num: true, ver: (c) => sol(c.servicio) },
          { campo: 'mano_obra', titulo: 'Mano de obra', num: true, ver: (c) => sol(c.mano_obra) }, { campo: 'cif_variable', titulo: 'CIF variable', num: true, ver: (c) => sol(c.cif_variable) },
          { campo: 'cif_fijo', titulo: 'CIF fijo', num: true, ver: (c) => sol(c.cif_fijo) }, { campo: 'total', titulo: 'Costo total', num: true, ver: (c) => <b>{sol(c.total)}</b> }]} />
        <p>{x.tela ? `La tela ${x.tela.item} entró al almacén ${x.tela.almacen} (cuenta 24) con ${kg(x.tela.kilos)} a ${sol(x.tela.costo)}.` : 'Tela del cliente: se devuelve; el servicio se factura en Ventas.'}
          {x.observacion ? ` ${x.observacion}` : ''}</p>
      </> : partida.estado === 'en_proceso' && <>
        <h3>Liquidar la partida</h3>
        <p>Con todos los procesos cerrados y los rollos auditados, Costos cierra la partida con el hilo, los servicios de los talleres y los costos de planta: toda la merma queda en el costo. La tela propia entra a la 24.</p>
        <Error error={err} />
        <div className="fila">
          <label>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
          {partida.dueno === 'propio' && <label>Tela acabada<select value={f.item_id} onChange={(e) => setF({ ...f, item_id: e.target.value })}><option value="">Elija…</option>
            {(items.datos || []).filter((i) => i.tipo === 'tela').map((i) => <option key={i.id} value={i.id}>{i.codigo} · {i.descripcion}</option>)}</select></label>}
          {partida.dueno === 'propio' && <label>Almacén<input maxLength="20" value={f.almacen} onChange={(e) => setF({ ...f, almacen: e.target.value.toUpperCase() })} /></label>}
          <label>Metros medidos<input type="number" step="0.01" value={f.metros} onChange={(e) => setF({ ...f, metros: e.target.value })} /></label>
          <label style={{ flex: 2 }}>Observación<input maxLength="300" value={f.observacion} onChange={(e) => setF({ ...f, observacion: e.target.value })} /></label>
        </div>
        <button disabled={partida.dueno === 'propio' && !f.item_id} onClick={liquidar}>Liquidar partida</button>
      </>}
    </div>
  )
}

function AcordarDescuento({ reclamo, alGuardar }) {
  const [f, setF] = useState({ nota_credito: '', descuento: '' })
  const [err, setErr] = useState(null)
  const guardar = async () => {
    setErr(null)
    try { await api(`/textil/reclamos-merma/${reclamo.id}`, { metodo: 'PUT', cuerpo: { nota_credito: f.nota_credito, descuento: String(f.descuento) } }); alGuardar() } catch (ex) { setErr(ex) }
  }
  return (
    <span className="fila"><Error error={err} />
      <input style={{ width: 110 }} placeholder="NC FC01-90" maxLength="13" value={f.nota_credito} onChange={(e) => setF({ ...f, nota_credito: e.target.value })} />
      <input style={{ width: 90 }} type="number" step="0.01" placeholder="S/" value={f.descuento} onChange={(e) => setF({ ...f, descuento: e.target.value })} />
      <button disabled={!f.nota_credito || f.descuento === ''} onClick={guardar}>Acordar</button></span>
  )
}

function DetallePartida({ id, alCambiar }) {
  const d = useDatos(`/textil/partidas/${id}`, null, [id])
  const defectos = useDatos('/textil/defectos', null, [])
  const [rollo, setRollo] = useState(null)
  const tol = useDatos('/textil/tolerancias', null, [])
  const [env, setEnv] = useState({ fecha: hoyLocal(), etapa: 'tejido', guia: '', destino: 'tercero', ruc_taller: '', kilos: '', clase: 'general', color: '', ruc_origen: '', precio_kilo: '' })
  const [err, setErr] = useState(null)
  const p = d.datos
  if (!p) return <Error error={d.error} />
  const pendiente = Number(p.kilos_hilo) - Number(p.enviado_tejer)
  const vigente = ['abierta', 'en_proceso'].includes(p.estado)
  const recargar = () => { d.cargar(); alCambiar() }
  const porReponer = p.rollos.some((x) => x.accion === 'reposicion')
  const reclamar = async (etapa, ruc) => {
    setErr(null)
    try { await api(`/textil/partidas/${id}/reclamos-merma`, { metodo: 'POST', cuerpo: { fecha: hoyLocal(), etapa, ruc_taller: ruc } }); recargar() } catch (ex) { setErr(ex) }
  }
  const enviar = async () => {
    setErr(null)
    try {
      await api(`/textil/partidas/${id}/envios`, { metodo: 'POST', cuerpo: { ...env, ruc_taller: env.destino === 'tercero' ? env.ruc_taller : null, kilos: String(env.kilos),
        color: env.etapa === 'tenido' ? env.color : null, ruc_origen: env.etapa !== 'tejido' && env.ruc_origen ? env.ruc_origen : null,
        precio_kilo: env.destino === 'tercero' && env.precio_kilo ? String(env.precio_kilo) : null } })
      setEnv({ ...env, guia: '', kilos: '' }); recargar()
    } catch (ex) { setErr(ex) }
  }
  return (
    <div className="tarjeta">
      <h3>{p.registro} · {p.descripcion} <span className={`etiqueta ${p.estado}`}>{ESTADO[p.estado]}</span></h3>
      <p>{p.tipo_tejido}{p.galga ? ` · galga ${p.galga}` : ''}{p.diametro ? ` · ${p.diametro}"` : ''}{p.densidad ? ` · ${p.densidad} g/m²` : ''}{p.ancho ? ` · ${p.ancho} cm` : ''}
        {p.prenda ? ` · para ${p.prenda}` : ''}{p.color ? ` · color ${p.color}` : ''}{p.cliente ? ` · tela de ${p.cliente}` : ' · tela propia'}</p>
      <Error error={err} />
      <div className="grilla">
        <Indicador valor={kg(p.kilos_hilo)} rotulo="Hilo de la partida" />
        <Indicador valor={kg(p.enviado_tejer)} rotulo="Enviado a tejer" />
        <Indicador valor={kg(pendiente)} rotulo="Hilo por enviar a tejer" />
      </div>
      <Tabla filas={p.lotes} columnas={[{ campo: 'registro', titulo: 'Ingreso' }, { campo: 'hilo', titulo: 'Hilo' }, { campo: 'lote', titulo: 'Lote' },
        { campo: 'kilos', titulo: 'Kilos', num: true, ver: (x) => kg(x.kilos) }]} />
      {p.movimientos.length > 0 && <Tabla filas={p.movimientos} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'etapa', titulo: 'Etapa', ver: (x) => ETAPA[x.etapa] },
        { campo: 'tipo', titulo: 'Movimiento', ver: (x) => (x.tipo === 'envio' ? 'Envío' : 'Recepción') }, { campo: 'guia', titulo: 'Guía' },
        { campo: 'origen', titulo: 'Sale de', ver: (x) => (x.tipo === 'envio' ? x.origen || 'Almacén' : '') },
        { campo: 'taller', titulo: 'Taller', ver: (x) => x.taller || 'Planta propia' }, { campo: 'color', titulo: 'Color', ver: (x) => x.color || '' },
        { campo: 'kilos', titulo: 'Kilos', num: true, ver: (x) => kg(x.kilos) },
        { campo: 'cierra', titulo: '', ver: (x) => (x.cierra ? 'Última guía' : '') }]} />}
      {Object.keys(ETAPA).filter((k) => p[k].length > 0).map((k) => <div key={k}><h3>Merma de {ETAPA[k].toLowerCase()} por {TALLER[k].toLowerCase()}</h3>
        <Tabla filas={p[k]} columnas={[{ campo: 'taller', titulo: TALLER[k], ver: (x) => x.taller || 'Planta propia' }, { campo: 'clase', titulo: 'Clase' },
          { campo: 'enviado', titulo: SALE[k], num: true, ver: (x) => kg(x.enviado) }, { campo: 'recibido', titulo: VUELVE[k], num: true, ver: (x) => kg(x.recibido) },
          { campo: 'merma', titulo: 'Merma', num: true, ver: (x) => `${kg(x.merma)} · ${pct(x.merma_pct)}` },
          { campo: 'tolerancia_pct', titulo: 'Tolerancia', num: true, ver: (x) => (x.tolerancia_pct === null ? 'Sin tabla' : `${pct(x.tolerancia_min)} a ${pct(x.tolerancia_pct)}`) },
          { campo: 'exceso', titulo: 'Exceso sobre tolerancia', num: true, ver: (x) => (x.cerrado ? (Number(x.exceso) > 0 ? <b className="alerta">{kg(x.exceso)}</b> : kg(x.exceso ?? 0)) : 'Proceso abierto') },
          ...(k === 'tejido' ? [{ campo: 'rechazado', titulo: 'Rollos rechazados', num: true, ver: (x) => kg(x.rechazado) }] : []),
          { campo: 'cobrable', titulo: 'Kilos que cobra el taller', num: true, ver: (x) => (x.cobrable === null ? 'Planta' : kg(x.cobrable)) },
          { campo: 'reclamo', titulo: '', ver: (x) => (vigente && x.cerrado && Number(x.exceso) > 0 && x.ruc_taller && !p.reclamos_merma.some((r) => r.etapa === k && r.ruc_taller === x.ruc_taller)
            ? <button className="secundario" onClick={() => reclamar(k, x.ruc_taller)}>Reclamar exceso</button> : '') }]} /></div>)}
      {p.reclamos_merma.length > 0 && <><h3>Reclamos por mayor merma</h3>
        <Tabla filas={p.reclamos_merma} columnas={[{ campo: 'etapa', titulo: 'Proceso', ver: (x) => ETAPA[x.etapa] }, { campo: 'taller', titulo: 'Taller' }, { campo: 'fecha', titulo: 'Fecha' },
          { campo: 'kilos', titulo: 'Exceso reclamado', num: true, ver: (x) => kg(x.kilos) },
          { campo: 'nota_credito', titulo: 'Descuento acordado', ver: (x) => (x.nota_credito ? `NC ${x.nota_credito} · S/ ${x.descuento}` : <AcordarDescuento reclamo={x} alGuardar={recargar} />) }]} /></>}
      {p.rollos.length > 0 && <><h3>Rollos crudos</h3>
        <Tabla filas={p.rollos} alClic={setRollo} columnas={[{ campo: 'numero', titulo: 'Rollo' }, { campo: 'guia', titulo: 'Guía' }, { campo: 'taller', titulo: 'Tejeduría', ver: (x) => x.taller || 'Planta propia' },
          { campo: 'kilos', titulo: 'Kilos', num: true, ver: (x) => kg(x.kilos) }, { campo: 'dictamen', titulo: 'Auditoría', ver: (x) => (x.dictamen ? DICTAMEN[x.dictamen] : 'Por auditar') },
          { campo: 'defectos', titulo: 'Defectos', ver: (x) => x.defectos.map((y) => `${y.codigo}×${y.cantidad}`).join(', ') },
          { campo: 'accion', titulo: 'Acción', ver: (x) => (x.accion === 'reclamo' ? (x.reclamo === 'atendido' ? `NC ${x.nota_credito} · S/ ${x.descuento}` : 'Reclamo pendiente') : x.accion === 'reposicion' ? 'Reponer en planta' : '') }]} /></>}
      {rollo && <AuditarRollo key={rollo.id} rollo={rollo} defectos={defectos.datos || []} alCancelar={() => setRollo(null)} alGuardar={() => { setRollo(null); recargar() }} />}
      {vigente && Number(p.enviado_tejer) > 0 && <RecepcionProceso key={p.tenido.length + p.lavado.length} partida={p} alGuardar={recargar} />}
      {vigente && (p.tejido.length > 0 || p.tenido.length > 0) && <VistoBuenoCalidad partida={p} alGuardar={recargar} />}
      {p.segunda.length > 0 && <Tabla filas={p.segunda} columnas={[{ campo: 'guia', titulo: 'Guía de teñido' }, { campo: 'fecha', titulo: 'Fecha' },
        { campo: 'recibido', titulo: 'Recibido', num: true, ver: (x) => kg(x.recibido) }, { campo: 'segunda', titulo: 'De segunda', num: true, ver: (x) => kg(x.segunda) }]} />}
      {vigente && porReponer && <Reposicion partida={p} alGuardar={recargar} />}
      {p.movimientos.length > 0 && <Liquidacion partida={p} alGuardar={recargar} />}
      {vigente && <div className="fila">
        <label>Proceso<select value={env.etapa} onChange={(e) => setEnv({ ...env, etapa: e.target.value, clase: 'general' })}>{Object.entries(ETAPA).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
        <label>Fecha<input type="date" value={env.fecha} onChange={(e) => setEnv({ ...env, fecha: e.target.value })} /></label>
        <label>Guía<input maxLength="13" value={env.guia} onChange={(e) => setEnv({ ...env, guia: e.target.value })} /></label>
        <label>{TALLER[env.etapa]}<select value={env.destino} onChange={(e) => setEnv({ ...env, destino: e.target.value })}><option value="tercero">Taller tercero</option><option value="planta">Planta propia</option></select></label>
        {env.destino === 'tercero' && <label>RUC del taller<input maxLength="11" value={env.ruc_taller} onChange={(e) => setEnv({ ...env, ruc_taller: e.target.value })} /></label>}
        {env.destino === 'tercero' && <label>Precio pactado (S/ por kg)<input type="number" step="0.0001" value={env.precio_kilo} onChange={(e) => setEnv({ ...env, precio_kilo: e.target.value })} /></label>}
        {env.etapa !== 'tejido' && <label>Clase de merma<select value={env.clase} onChange={(e) => setEnv({ ...env, clase: e.target.value })}>
          {(tol.datos || []).filter((x) => x.etapa === env.etapa).map((x) => <option key={x.clase} value={x.clase}>{x.clase} ({x.minima} % a {x.maxima} %)</option>)}</select></label>}
        {env.etapa !== 'tejido' && <label>Sale de (RUC del taller anterior; vacío: almacén)<input maxLength="11" value={env.ruc_origen} onChange={(e) => setEnv({ ...env, ruc_origen: e.target.value })} /></label>}
        {env.etapa === 'tenido' && <label>Color aprobado<input maxLength="60" value={env.color} onChange={(e) => setEnv({ ...env, color: e.target.value })} /></label>}
        <label>Kilos<input type="number" step="0.001" value={env.kilos} onChange={(e) => setEnv({ ...env, kilos: e.target.value })} /></label>
        <button disabled={!env.guia || !env.kilos || (env.etapa === 'tenido' && !env.color)} onClick={enviar}>Enviar a {{ tejido: 'tejer', tenido: 'teñir', lavado: 'lavar' }[env.etapa]}</button>
      </div>}
    </div>
  )
}

export function Partidas() {
  const lista = useDatos('/textil/partidas', null, [])
  const [sel, setSel] = useState(null)
  const [nueva, setNueva] = useState(false)
  return (
    <>
      <Encabezado titulo="Partidas" descripcion="La partida es la unidad de control y de costo de la tela, siempre en kilos. Toma hilo de uno o más lotes del mismo dueño y lleva la especificación técnica. El hilo sale a tejer, a planta o a un taller tercero, con su guía; después siguen el crudo, el teñido y el lavado.">
        <button onClick={() => { setNueva(true); setSel(null) }}>Nueva partida</button>
      </Encabezado>
      <Error error={lista.error} />
      {nueva && <NuevaPartida alCancelar={() => setNueva(false)} alGuardar={(p) => { setNueva(false); lista.cargar(); setSel(p.id) }} />}
      {sel && <DetallePartida id={sel} alCambiar={lista.cargar} />}
      <Tabla filas={lista.datos} alClic={(x) => { setSel(x.id); setNueva(false) }} columnas={[{ campo: 'registro', titulo: 'Partida' }, { campo: 'fecha', titulo: 'Fecha' },
        { campo: 'descripcion', titulo: 'Tela' }, { campo: 'tipo_tejido', titulo: 'Tejido' }, { campo: 'cliente', titulo: 'Dueño', ver: (x) => x.cliente || 'Propia' },
        { campo: 'kilos_hilo', titulo: 'Hilo', num: true, ver: (x) => kg(x.kilos_hilo) }, { campo: 'enviado_tejer', titulo: 'Enviado a tejer', num: true, ver: (x) => kg(x.enviado_tejer) },
        { campo: 'estado', titulo: 'Estado', ver: (x) => <span className={`etiqueta ${x.estado}`}>{ESTADO[x.estado]}</span> }]} />
    </>
  )
}

export function ToleranciasMerma() {
  const d = useDatos('/textil/tolerancias', null, [])
  const [reglas, setReglas] = useState(null)
  const [err, setErr] = useState(null)
  const filas = reglas || d.datos || []
  const cambiar = (i, k, v) => setReglas(filas.map((x, j) => (j === i ? { ...x, [k]: v } : x)))
  const guardar = async () => { setErr(null); try { await api('/textil/tolerancias', { metodo: 'PUT', cuerpo: { reglas: filas } }); setReglas(null); d.cargar() } catch (ex) { setErr(ex) } }
  return (
    <>
      <Encabezado titulo="Tolerancias de merma" descripcion="Merma admitida en cada etapa, en porcentaje de los kilos enviados. Se puede separar por clase (por ejemplo, color claro u oscuro en el teñido). Lo que pase el máximo es merma anormal." />
      <Error error={err || d.error} />
      <div className="tabla"><table>
        <thead><tr><th>Etapa</th><th>Clase</th><th className="n">Mínima %</th><th className="n">Máxima %</th><th /></tr></thead>
        <tbody>{filas.map((x, i) => (
          <tr key={i}>
            <td><select value={x.etapa} onChange={(e) => cambiar(i, 'etapa', e.target.value)}>{Object.entries(ETAPA).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></td>
            <td><input value={x.clase} onChange={(e) => cambiar(i, 'clase', e.target.value)} /></td>
            <td className="n"><input style={{ width: 80 }} type="number" step="0.01" value={x.minima} onChange={(e) => cambiar(i, 'minima', e.target.value)} /></td>
            <td className="n"><input style={{ width: 80 }} type="number" step="0.01" value={x.maxima} onChange={(e) => cambiar(i, 'maxima', e.target.value)} /></td>
            <td><button className="secundario" onClick={() => setReglas(filas.filter((_, j) => j !== i))}>Quitar</button></td>
          </tr>))}</tbody>
      </table></div>
      <div className="fila">
        <button className="secundario" onClick={() => setReglas([...filas, { etapa: 'lavado', clase: 'general', minima: '0', maxima: '0' }])}>Agregar</button>
        <button disabled={!reglas} onClick={guardar}>Guardar tolerancias</button>
      </div>
      <ConfiguracionTextil />
    </>
  )
}

export function DefectosTextil() {
  const d = useDatos('/textil/defectos', null, [])
  const [filas, setFilas] = useState(null)
  const [err, setErr] = useState(null)
  const lista = filas || d.datos || []
  const cambiar = (i, k, v) => setFilas(lista.map((x, j) => (j === i ? { ...x, [k]: v } : x)))
  const guardar = async () => { setErr(null); try { await api('/textil/defectos', { metodo: 'PUT', cuerpo: { defectos: lista } }); setFilas(null); d.cargar() } catch (ex) { setErr(ex) } }
  return (
    <>
      <Encabezado titulo="Tabla de defectos" descripcion="Defectos con los que el auditor califica cada rollo crudo. El auditor decide el dictamen (conforme, observado o rechazado) según los defectos que cuenta en el rollo. Un defecto ya anotado en un rollo no se puede quitar." />
      <Error error={err || d.error} />
      <div className="tabla"><table>
        <thead><tr><th>Código</th><th>Defecto</th><th /></tr></thead>
        <tbody>{lista.map((x, i) => (
          <tr key={i}>
            <td><input style={{ width: 110 }} maxLength="10" value={x.codigo} onChange={(e) => cambiar(i, 'codigo', e.target.value)} /></td>
            <td><input maxLength="60" value={x.nombre} onChange={(e) => cambiar(i, 'nombre', e.target.value)} /></td>
            <td><button className="secundario" onClick={() => setFilas(lista.filter((_, j) => j !== i))}>Quitar</button></td>
          </tr>))}</tbody>
      </table></div>
      <div className="fila">
        <button className="secundario" onClick={() => setFilas([...lista, { codigo: '', nombre: '' }])}>Agregar</button>
        <button disabled={!filas} onClick={guardar}>Guardar tabla</button>
      </div>
    </>
  )
}

// D-159: tablero textil
export function TableroTextil() {
  const hoy = hoyLocal()
  const [rango, setRango] = useState({ desde: `${hoy.slice(0, 7)}-01`, hasta: hoy })
  const d = useDatos('/textil/tablero', rango, [rango.desde, rango.hasta])
  const x = d.datos
  const sol = (v) => (v === null ? '—' : `S/ ${Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 4 })}`)
  return (
    <>
      <Encabezado titulo="Tablero textil" descripcion="Partidas en proceso y dónde está su tela, partidas liquidadas con su rendimiento, merma invisible y costo por kilo, y la merma de cada taller por proceso." />
      <div className="fila">
        <label>Desde<input type="date" value={rango.desde} onChange={(e) => setRango({ ...rango, desde: e.target.value })} /></label>
        <label>Hasta<input type="date" value={rango.hasta} onChange={(e) => setRango({ ...rango, hasta: e.target.value })} /></label>
      </div>
      <Error error={d.error} />
      {x && <>
        <div className="grilla">
          <Indicador valor={x.resumen.en_proceso} rotulo={`Partidas en proceso · ${kg(x.resumen.en_talleres)} en talleres`} />
          <Indicador valor={x.resumen.liquidadas} rotulo={`Liquidadas · ${kg(x.resumen.acabado)} de tela`} />
          <Indicador valor={x.resumen.rendimiento_pct === null ? '—' : `${x.resumen.rendimiento_pct} %`} rotulo={`Rendimiento sobre ${kg(x.resumen.hilo)} de hilo`} />
          <Indicador valor={kg(x.resumen.merma_invisible)} rotulo="Merma invisible" />
          <Indicador valor={sol(x.resumen.costo_kilo)} rotulo="Costo promedio por kilo" />
        </div>
        <h3>En proceso</h3>
        <Tabla filas={x.en_proceso} columnas={[{ campo: 'registro', titulo: 'Partida' }, { campo: 'descripcion', titulo: 'Tela' }, { campo: 'color', titulo: 'Color' },
          { campo: 'dueno', titulo: 'Dueño' }, { campo: 'proceso', titulo: 'Último proceso', ver: (r) => (r.proceso ? ETAPA[r.proceso] : 'Sin enviar') },
          { campo: 'hilo', titulo: 'Hilo', num: true, ver: (r) => kg(r.hilo) }, { campo: 'en_talleres', titulo: 'En talleres', num: true, ver: (r) => kg(r.en_talleres) },
          { campo: 'rollos_por_auditar', titulo: 'Rollos por auditar', num: true }, { campo: 'reclamos_pendientes', titulo: 'Reclamos pendientes', num: true,
            ver: (r) => (r.reclamos_pendientes ? <b className="alerta">{r.reclamos_pendientes}</b> : 0) }]} />
        <h3>Liquidadas en el rango</h3>
        <Tabla filas={x.liquidadas} columnas={[{ campo: 'registro', titulo: 'Partida' }, { campo: 'descripcion', titulo: 'Tela' }, { campo: 'fecha', titulo: 'Liquidada' },
          { campo: 'hilo', titulo: 'Hilo', num: true, ver: (r) => kg(r.hilo) }, { campo: 'acabado', titulo: 'Tela acabada', num: true, ver: (r) => kg(r.acabado) },
          { campo: 'rendimiento_pct', titulo: 'Rendimiento', num: true, ver: (r) => `${r.rendimiento_pct} %` },
          { campo: 'merma_invisible', titulo: 'Merma invisible', num: true, ver: (r) => kg(r.merma_invisible) }, { campo: 'merma_visible', titulo: 'Merma visible', num: true, ver: (r) => kg(r.merma_visible) },
          { campo: 'costo', titulo: 'Costo', num: true, ver: (r) => sol(r.costo) }, { campo: 'costo_kilo', titulo: 'Costo por kilo', num: true, ver: (r) => <b>{sol(r.costo_kilo)}</b> }]} />
        <h3>Talleres</h3>
        <Tabla filas={x.talleres} columnas={[{ campo: 'taller', titulo: 'Taller' }, { campo: 'etapa', titulo: 'Proceso', ver: (r) => ETAPA[r.etapa] }, { campo: 'partidas', titulo: 'Partidas', num: true },
          { campo: 'enviado', titulo: 'Enviado', num: true, ver: (r) => kg(r.enviado) }, { campo: 'recibido', titulo: 'Devuelto', num: true, ver: (r) => kg(r.recibido) },
          { campo: 'en_taller', titulo: 'En su poder', num: true, ver: (r) => kg(r.en_taller) }, { campo: 'merma', titulo: 'Merma (procesos cerrados)', num: true, ver: (r) => `${kg(r.merma)} · ${pct(r.merma_pct)}` },
          { campo: 'facturado', titulo: 'Kilos facturados', num: true, ver: (r) => kg(r.facturado) }]} />
      </>}
    </>
  )
}

function ConfiguracionTextil() {
  const d = useDatos('/textil/configuracion', null, [])
  const [err, setErr] = useState(null)
  const cambiar = async (v) => { setErr(null); try { await api('/textil/configuracion', { metodo: 'PUT', cuerpo: { visto_bueno_despacho: v } }); d.cargar() } catch (ex) { setErr(ex) } }
  if (!d.datos) return <Error error={d.error} />
  return (
    <div className="tarjeta">
      <h3>Despacho de los talleres</h3>
      <Error error={err} />
      <label className="casilla"><input type="checkbox" checked={d.datos.visto_bueno_despacho} onChange={(e) => cambiar(e.target.checked)} /> El tejido y el teñido de un taller tercero
        no se reciben sin el visto bueno de calidad</label>
    </div>
  )
}
