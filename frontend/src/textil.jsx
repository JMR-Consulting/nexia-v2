// NEXIA Textil X.1 y X.2 (D-150, D-151): ingreso de hilo por lote, partidas con su envío a tejeduría y tolerancias de merma.
import { useState } from 'react'
import { api, hoyLocal } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const kg = (v) => `${Number(v).toLocaleString('es-PE', { minimumFractionDigits: 3, maximumFractionDigits: 3 })} kg`
const ESTADO = { abierta: 'Abierta', en_proceso: 'En proceso', liquidada: 'Liquidada', anulada: 'Anulada' }
const ETAPA = { tejido: 'Tejido', tenido: 'Teñido', lavado: 'Lavado' }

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

function DetallePartida({ id, alCambiar }) {
  const d = useDatos(`/textil/partidas/${id}`, null, [id])
  const [env, setEnv] = useState({ fecha: hoyLocal(), guia: '', destino: 'tercero', ruc_taller: '', kilos: '' })
  const [err, setErr] = useState(null)
  const p = d.datos
  if (!p) return <Error error={d.error} />
  const pendiente = Number(p.kilos_hilo) - Number(p.enviado_tejer)
  const enviar = async () => {
    setErr(null)
    try {
      await api(`/textil/partidas/${id}/envios`, { metodo: 'POST', cuerpo: { ...env, ruc_taller: env.destino === 'tercero' ? env.ruc_taller : null, kilos: String(env.kilos) } })
      setEnv({ ...env, guia: '', kilos: '' }); d.cargar(); alCambiar()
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
        <Indicador valor={kg(pendiente)} rotulo="Por enviar" />
      </div>
      <Tabla filas={p.lotes} columnas={[{ campo: 'registro', titulo: 'Ingreso' }, { campo: 'hilo', titulo: 'Hilo' }, { campo: 'lote', titulo: 'Lote' },
        { campo: 'kilos', titulo: 'Kilos', num: true, ver: (x) => kg(x.kilos) }]} />
      {p.movimientos.length > 0 && <Tabla filas={p.movimientos} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'etapa', titulo: 'Etapa', ver: (x) => ETAPA[x.etapa] },
        { campo: 'tipo', titulo: 'Movimiento', ver: (x) => (x.tipo === 'envio' ? 'Envío' : 'Recepción') }, { campo: 'guia', titulo: 'Guía' },
        { campo: 'taller', titulo: 'Taller', ver: (x) => x.taller || 'Planta propia' }, { campo: 'kilos', titulo: 'Kilos', num: true, ver: (x) => kg(x.kilos) }]} />}
      {pendiente > 0 && ['abierta', 'en_proceso'].includes(p.estado) && <div className="fila">
        <label>Fecha<input type="date" value={env.fecha} onChange={(e) => setEnv({ ...env, fecha: e.target.value })} /></label>
        <label>Guía<input maxLength="13" value={env.guia} onChange={(e) => setEnv({ ...env, guia: e.target.value })} /></label>
        <label>Tejeduría<select value={env.destino} onChange={(e) => setEnv({ ...env, destino: e.target.value })}><option value="tercero">Taller tercero</option><option value="planta">Planta propia</option></select></label>
        {env.destino === 'tercero' && <label>RUC del taller<input maxLength="11" value={env.ruc_taller} onChange={(e) => setEnv({ ...env, ruc_taller: e.target.value })} /></label>}
        <label>Kilos de hilo<input type="number" step="0.001" max={pendiente} value={env.kilos} onChange={(e) => setEnv({ ...env, kilos: e.target.value })} /></label>
        <button disabled={!env.guia || !env.kilos} onClick={enviar}>Enviar a tejer</button>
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
    </>
  )
}
