// D-270: Visitas de campo. El visitador (auditor de talleres, vendedor) inicia su jornada en el celular, marca «Llegué» y «Salí» en cada lugar
// y, mientras la jornada está abierta y esta pantalla a la vista, el celular envía su posición cada pocos minutos. El supervisor ve en su PC el
// mapa del día, el recorrido, el tiempo en cada lugar, las marcas hechas lejos del lugar y los lugares de la ruta que no se visitaron.
import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { api, hoyLocal } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const CADA_MS = 3 * 60 * 1000                 // cada cuánto se envía la posición durante la jornada
const COLA = 'nexia-visitas-cola'             // puntos que no se pudieron enviar (sin señal); se reenvían después
const ESTADO = { correcta: 'En el lugar', lejos: 'Lejos del lugar', en_lugar: 'Ahí ahora', no_visitado: 'No visitado' }
const COLORES = ['#1F3864', '#BF8F00', '#2e7d32', '#b3261e', '#6a1b9a', '#00838f', '#ef6c00', '#5d4037']
const LIMA = [-12.0464, -77.0428]

// ---- GPS del celular ----
function ubicar() {
  return new Promise((ok, mal) => {
    if (!navigator.geolocation) { mal(new window.Error('Este celular no permite obtener la ubicación.')); return }
    navigator.geolocation.getCurrentPosition(
      (p) => ok({ latitud: Number(p.coords.latitude.toFixed(6)), longitud: Number(p.coords.longitude.toFixed(6)), precision_m: Math.round(p.coords.accuracy) }),
      (e) => mal(new window.Error(e.code === 1 ? 'Dé permiso de ubicación a NEX.IA en el navegador del celular.' : 'No se pudo obtener la ubicación; salga a un lugar abierto e intente otra vez.')),
      { enableHighAccuracy: true, timeout: 20000, maximumAge: 0 })
  })
}

const leerCola = () => { try { return JSON.parse(localStorage.getItem(COLA) || '[]') } catch { return [] } }
const guardarCola = (c) => { try { localStorage.setItem(COLA, JSON.stringify(c.slice(-500))) } catch { /* sin almacenamiento: se pierde el punto */ } }

async function enviarPunto(p) {
  const cola = [...leerCola(), p ? { ...p, momento: new Date().toISOString() } : null].filter(Boolean)
  if (!cola.length) return
  try {
    await api('/visitas-campo/posiciones', { metodo: 'POST', cuerpo: { puntos: cola.slice(-500) } })
    guardarCola([])
  } catch (e) {
    if (e.codigo === 'SIN_JORNADA') guardarCola([]); else guardarCola(cola)
  }
}

// ---- pantalla del visitador (celular) ----
export function MiRutaVisitas() {
  const dia = useDatos('/visitas-campo/mi-dia', null, [])
  const [err, setErr] = useState(null)
  const [aviso, setAviso] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const [nota, setNota] = useState('')
  const [otro, setOtro] = useState('')
  const d = dia.datos
  const enJornada = Boolean(d?.jornada)
  useEffect(() => {                                           // mientras la jornada está abierta: posición cada 3 minutos y pantalla encendida
    if (!enJornada) return undefined
    let bloqueo = null
    const mantener = () => navigator.wakeLock?.request('screen').then((b) => { bloqueo = b }).catch(() => {})
    mantener()
    const reloj = setInterval(() => ubicar().then(enviarPunto).catch(() => enviarPunto(null)), CADA_MS)
    const volver = () => { if (document.visibilityState === 'visible') { mantener(); ubicar().then(enviarPunto).catch(() => {}) } }
    document.addEventListener('visibilitychange', volver)
    return () => { clearInterval(reloj); document.removeEventListener('visibilitychange', volver); bloqueo?.release?.() }
  }, [enJornada])
  const llamar = async (fn, exito) => {
    setErr(null); setAviso(null); setOcupado(true)
    try { const m = await fn(); setAviso(m || exito); dia.cargar() } catch (e) { setErr(e) } finally { setOcupado(false) }
  }
  const iniciar = () => llamar(async () => { await api('/visitas-campo/jornada/inicio', { metodo: 'POST', cuerpo: await ubicar() }) }, 'Jornada iniciada. Mantenga esta pantalla abierta mientras recorre.')
  const terminar = () => llamar(async () => { await enviarPunto(null); await api('/visitas-campo/jornada/fin', { metodo: 'POST' }) }, 'Jornada terminada. Ya no se registra su ubicación.')
  const llegar = (lugar) => llamar(async () => {
    const v = await api('/visitas-campo/visitas', { metodo: 'POST', cuerpo: { lugar_id: lugar.lugar_id || lugar.id, ...await ubicar() } })
    if (v.estado === 'lejos') return `Llegada registrada, pero a ${v.llegada_distancia_m} m de ${v.lugar} (el radio es ${v.radio_m} m). Si está en el lugar, avise a su supervisor.`
    return null
  }, `Llegada registrada en ${lugar.nombre}.`)
  const salir = () => llamar(async () => {
    const cuerpo = { ...await ubicar(), ...(nota.trim() ? { nota: nota.trim() } : {}) }
    await api(`/visitas-campo/visitas/${d.visita_abierta.id}/salida`, { metodo: 'POST', cuerpo }); setNota('')
  }, `Salida registrada de ${d?.visita_abierta?.lugar}.`)
  const abierta = d?.visita_abierta
  return (
    <div className="caja-negocio visitas">
      <Encabezado titulo="Mi ruta de hoy" descripcion="Inicie su jornada al salir, marque «Llegué» al entrar a cada lugar y «Salí» al irse. Al terminar el día, termine la jornada: desde ahí no se registra su ubicación." />
      <Error error={dia.error || err} />
      {aviso && <div className="aviso">{aviso}</div>}
      {d && !enJornada && <button type="button" className="grande" disabled={ocupado} onClick={iniciar}>{ocupado ? 'Ubicando…' : 'Iniciar jornada'}</button>}
      {d && enJornada && <div className="jornada">Jornada iniciada a las <b>{d.jornada.inicio}</b>. Mantenga esta pantalla abierta: el celular envía su ubicación cada 3 minutos.</div>}
      {abierta && <div className="tarjeta en-lugar">
        <h3>Está en {abierta.lugar}</h3><p>Llegó a las {abierta.llegada}{abierta.estado === 'lejos' ? ` · marcó a ${abierta.llegada_distancia_m} m del lugar` : ''}</p>
        <label>Lo que encontró (opcional)<textarea maxLength={300} value={nota} onChange={(e) => setNota(e.target.value)} placeholder="Ej.: OP 4521, 12 prendas con costura abierta" /></label>
        <button type="button" className="grande" disabled={ocupado} onClick={salir}>{ocupado ? 'Ubicando…' : 'Salí'}</button>
      </div>}
      {d && <>
        <h3>Lugares de su ruta</h3>
        {!d.ruta.length && <div className="vacio">Hoy no tiene ruta asignada. Puede marcar cualquier lugar abajo.</div>}
        {d.ruta.map((r) => {
          const hecha = r.visitas.find((v) => v.salida)
          const ahi = r.visitas.find((v) => !v.salida)
          return <div key={r.lugar_id} className="vuelve">
            <div><b>{r.orden}. {r.nombre}</b><small>{r.direccion || ''}{hecha ? ` · visitado ${hecha.llegada}–${hecha.salida} (${hecha.minutos} min)` : ahi ? ` · llegó ${ahi.llegada}` : ''}</small></div>
            <span className={`marca ${hecha || ahi ? 'aun-no' : 'le-toca'}`}>{ahi ? ESTADO.en_lugar : hecha ? ESTADO[hecha.estado] : 'Pendiente'}</span>
            <button type="button" disabled={ocupado || !enJornada || Boolean(abierta)} onClick={() => llegar(r)}>Llegué</button>
          </div>
        })}
        {d.otros_lugares.length > 0 && <div className="fila">
          <label>Otro lugar (fuera de su ruta)<select value={otro} onChange={(e) => setOtro(e.target.value)}>
            <option value="">— elija —</option>{d.otros_lugares.map((x) => <option key={x.id} value={x.id}>{x.nombre}</option>)}</select></label>
          <button type="button" disabled={!otro || ocupado || !enJornada || Boolean(abierta)} onClick={() => llegar(d.otros_lugares.find((x) => x.id === otro))}>Llegué</button>
        </div>}
        {d.fuera_de_ruta.length > 0 && <p className="nota">Fuera de ruta hoy: {d.fuera_de_ruta.map((v) => `${v.lugar} (${v.llegada}${v.salida ? `–${v.salida}` : ''})`).join(', ')}</p>}
        {enJornada && <button type="button" className="secundario grande" disabled={ocupado || Boolean(abierta)} onClick={terminar}>Terminar jornada</button>}
      </>}
    </div>
  )
}

// ---- mapa con Leaflet y OpenStreetMap ----
function Mapa({ lugares = [], visitadores = [], alClic, altura = 460, punto }) {
  const caja = useRef(null)
  const mapa = useRef(null)
  const capa = useRef(null)
  useEffect(() => {
    mapa.current = L.map(caja.current, { zoomControl: true }).setView(LIMA, 12)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '© colaboradores de OpenStreetMap' }).addTo(mapa.current)
    capa.current = L.layerGroup().addTo(mapa.current)
    return () => mapa.current.remove()
  }, [])
  useEffect(() => {
    if (!alClic) return undefined
    const f = (e) => alClic({ latitud: Number(e.latlng.lat.toFixed(6)), longitud: Number(e.latlng.lng.toFixed(6)) })
    mapa.current.on('click', f)
    return () => mapa.current.off('click', f)
  }, [alClic])
  useEffect(() => {
    const g = capa.current
    g.clearLayers()
    const puntos = []
    for (const l of lugares) {
      L.circle([l.latitud, l.longitud], { radius: l.radio_m, color: '#1F3864', weight: 1, fillOpacity: 0.08 }).addTo(g)
      L.circleMarker([l.latitud, l.longitud], { radius: 5, color: '#1F3864', fillOpacity: 1 }).bindTooltip(l.nombre).addTo(g)
      puntos.push([l.latitud, l.longitud])
    }
    visitadores.forEach((v, i) => {
      const color = COLORES[i % COLORES.length]
      const ruta = v.recorrido.map((p) => [p.latitud, p.longitud])
      if (ruta.length > 1) L.polyline(ruta, { color, weight: 3, opacity: 0.7 }).addTo(g)
      if (v.ultima) {
        L.circleMarker([v.ultima.latitud, v.ultima.longitud], { radius: 9, color: '#fff', weight: 2, fillColor: color, fillOpacity: 1 })
          .bindTooltip(`${v.nombre} · ${v.ultima.hora}${v.en_lugar ? ` · en ${v.en_lugar}` : ''}`, { permanent: true, direction: 'top', offset: [0, -8] }).addTo(g)
        puntos.push([v.ultima.latitud, v.ultima.longitud])
      }
    })
    if (punto) { L.circleMarker([punto.latitud, punto.longitud], { radius: 8, color: '#b3261e', fillOpacity: 1 }).addTo(g); puntos.push([punto.latitud, punto.longitud]) }
    if (puntos.length) mapa.current.fitBounds(puntos, { padding: [30, 30], maxZoom: 16 })
  }, [lugares, visitadores, punto])
  return <div ref={caja} className="mapa" style={{ height: altura }} />
}

// ---- mapa del día (PC del supervisor) ----
export function MapaVisitas() {
  const [fecha, setFecha] = useState(hoyLocal())
  const t = useDatos('/visitas-campo/tablero', { fecha }, [fecha])
  useEffect(() => { if (fecha !== hoyLocal()) return undefined; const r = setInterval(t.cargar, 60000); return () => clearInterval(r) }, [fecha])
  const d = t.datos
  const vis = d?.visitadores || []
  const enCampo = vis.filter((v) => v.jornada && !v.jornada.fin).length
  const lejos = vis.reduce((s, v) => s + v.visitas.filter((x) => x.estado === 'lejos').length, 0)
  const pendientes = vis.reduce((s, v) => s + v.sin_visitar.length, 0)
  return (
    <div className="visitas">
      <Encabezado titulo="Mapa del día" descripcion="Dónde está cada visitador, su recorrido, el tiempo en cada lugar y lo que falta visitar. Hoy se actualiza cada minuto.">
        <label>Día<input type="date" value={fecha} max={hoyLocal()} onChange={(e) => setFecha(e.target.value)} /></label>
      </Encabezado>
      <Error error={t.error} />
      {d && <div className="grilla">
        <Indicador valor={`${enCampo} de ${vis.length}`} rotulo="Visitadores en jornada" />
        <Indicador valor={vis.reduce((s, v) => s + v.visitas.length, 0)} rotulo="Visitas marcadas" />
        <Indicador valor={lejos} rotulo="Marcadas lejos del lugar" tono={lejos ? 'alerta' : ''} />
        <Indicador valor={pendientes} rotulo="Lugares de la ruta sin visitar" tono={pendientes ? 'alerta' : ''} />
      </div>}
      <Mapa lugares={d?.lugares} visitadores={vis} />
      {d && <Tabla nombre={`visitas-${fecha}`} filas={vis.map((v) => ({ ...v, id: v.usuario_id }))} columnas={[
        { campo: 'nombre', titulo: 'Visitador' },
        { campo: 'jornada', titulo: 'Jornada', ver: (v) => (v.jornada ? `${v.jornada.inicio}–${v.jornada.fin || 'en curso'}` : 'No inició') },
        { campo: 'ultima', titulo: 'Última ubicación', ver: (v) => (v.ultima ? `${v.ultima.hora}${v.en_lugar ? ` · en ${v.en_lugar}` : ''}` : '—') },
        { campo: 'visitas', titulo: 'Visitas', ver: (v) => v.visitas.map((x) => `${x.lugar} ${x.llegada}${x.salida ? `–${x.salida} (${x.minutos} min)` : ''}${x.estado === 'lejos' ? ` ⚠ a ${x.llegada_distancia_m} m` : ''}`).join(' · ') || '—' },
        { campo: 'sin_visitar', titulo: 'Sin visitar', ver: (v) => v.sin_visitar.join(', ') || '—' }]} />}
    </div>
  )
}

// ---- rutas del día ----
export function RutasVisitas() {
  const manana = (() => { const x = new Date(`${hoyLocal()}T12:00:00`); x.setDate(x.getDate() + 1); return x.toISOString().slice(0, 10) })()
  const [fecha, setFecha] = useState(manana)
  const [usuario, setUsuario] = useState('')
  const [sel, setSel] = useState([])
  const [err, setErr] = useState(null)
  const [aviso, setAviso] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const vis = useDatos('/visitas-campo/visitadores', null, [])
  const lug = useDatos('/visitas-campo/lugares', null, [])
  const tab = useDatos('/visitas-campo/tablero', { fecha }, [fecha])
  const rutaActual = (tab.datos?.visitadores || []).find((v) => v.usuario_id === usuario)
  useEffect(() => { setSel([]); setAviso(null) }, [usuario, fecha])
  const activos = (lug.datos || []).filter((l) => l.activo)
  const alternar = (id) => setSel(sel.includes(id) ? sel.filter((x) => x !== id) : [...sel, id])
  const guardar = async () => {
    setErr(null); setAviso(null); setOcupado(true)
    try {
      const r = await api(`/visitas-campo/rutas/${fecha}/${usuario}`, { metodo: 'PUT', cuerpo: { lugares: sel } })
      setAviso(`Ruta guardada: ${r.ruta.map((x) => `${x.orden}. ${x.nombre}`).join(', ') || 'sin lugares'}.`); tab.cargar()
    } catch (e) { setErr(e) } finally { setOcupado(false) }
  }
  return (
    <div className="visitas">
      <Encabezado titulo="Rutas del día" descripcion="Elija el día y el visitador, y marque los lugares en el orden en que debe visitarlos. Guardar reemplaza la ruta de ese día." />
      <Error error={vis.error || lug.error || err} />
      {aviso && <div className="aviso">{aviso}</div>}
      <div className="fila">
        <label>Día<input type="date" value={fecha} min={hoyLocal()} onChange={(e) => setFecha(e.target.value)} /></label>
        <label>Visitador<select value={usuario} onChange={(e) => setUsuario(e.target.value)}>
          <option value="">— elija —</option>{(vis.datos || []).map((v) => <option key={v.usuario_id} value={v.usuario_id}>{v.nombre}</option>)}</select></label>
      </div>
      {vis.datos && !vis.datos.length && <div className="aviso">Aún no hay visitadores: en «Usuarios» asigne el rol «visitador» a quienes salen a los talleres.</div>}
      {usuario && <>
        {rutaActual && (rutaActual.visitas.length > 0 || rutaActual.sin_visitar.length > 0) && <p className="nota">Ruta guardada de ese día: se reemplaza al guardar.</p>}
        <div className="lista-ruta">{activos.map((l) => {
          const n = sel.indexOf(l.id)
          return <button type="button" key={l.id} className={n >= 0 ? 'elegido' : 'secundario'} onClick={() => alternar(l.id)}>{n >= 0 ? `${n + 1}. ` : ''}{l.nombre}</button>
        })}</div>
        <button type="button" disabled={ocupado} onClick={guardar}>{ocupado ? 'Guardando…' : `Guardar ruta (${sel.length} lugares)`}</button>
      </>}
    </div>
  )
}

// ---- lugares a visitar ----
const VACIO = { nombre: '', direccion: '', latitud: '', longitud: '', radio_m: '150', activo: true }

export function LugaresVisitas() {
  const lug = useDatos('/visitas-campo/lugares', null, [])
  const [f, setF] = useState(VACIO)
  const [editando, setEditando] = useState(null)
  const [err, setErr] = useState(null)
  const [aviso, setAviso] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const punto = f.latitud !== '' && f.longitud !== '' ? { latitud: Number(f.latitud), longitud: Number(f.longitud) } : null
  const guardar = async (ev) => {
    ev.preventDefault(); setErr(null); setAviso(null); setOcupado(true)
    try {
      const cuerpo = { nombre: f.nombre, latitud: Number(f.latitud), longitud: Number(f.longitud), radio_m: Number(f.radio_m), ...(f.direccion.trim() ? { direccion: f.direccion.trim() } : {}) }
      if (editando) await api(`/visitas-campo/lugares/${editando}`, { metodo: 'PUT', cuerpo: { ...cuerpo, activo: f.activo } })
      else await api('/visitas-campo/lugares', { metodo: 'POST', cuerpo })
      setAviso(`Lugar ${f.nombre} guardado.`); setF(VACIO); setEditando(null); lug.cargar()
    } catch (e) { setErr(e) } finally { setOcupado(false) }
  }
  const aqui = async () => { setErr(null); try { const p = await ubicar(); setF({ ...f, latitud: p.latitud, longitud: p.longitud }) } catch (e) { setErr(e) } }
  const editar = (l) => { setEditando(l.id); setF({ nombre: l.nombre, direccion: l.direccion || '', latitud: l.latitud, longitud: l.longitud, radio_m: String(l.radio_m), activo: l.activo }) }
  return (
    <div className="visitas">
      <Encabezado titulo="Lugares a visitar" descripcion="Talleres o clientes con su ubicación. Toque el mapa para ubicar el lugar o, estando en él, use «Estoy aquí». El radio es la distancia dentro de la cual la marca cuenta como hecha en el lugar." />
      <Error error={lug.error || err} />
      {aviso && <div className="aviso">{aviso}</div>}
      <form onSubmit={guardar} className="tarjeta">
        <div className="fila">
          <label>Nombre<input required minLength={2} maxLength={80} value={f.nombre} onChange={(e) => setF({ ...f, nombre: e.target.value })} /></label>
          <label>Dirección<input maxLength={200} value={f.direccion} onChange={(e) => setF({ ...f, direccion: e.target.value })} /></label>
          <label>Radio (m)<input inputMode="numeric" value={f.radio_m} onChange={(e) => setF({ ...f, radio_m: e.target.value })} /></label>
        </div>
        <div className="fila">
          <label>Latitud<input required inputMode="decimal" value={f.latitud} onChange={(e) => setF({ ...f, latitud: e.target.value })} /></label>
          <label>Longitud<input required inputMode="decimal" value={f.longitud} onChange={(e) => setF({ ...f, longitud: e.target.value })} /></label>
          <button type="button" className="secundario" onClick={aqui}>Estoy aquí</button>
          {editando && <label className="check"><input type="checkbox" checked={f.activo} onChange={(e) => setF({ ...f, activo: e.target.checked })} />Activo</label>}
        </div>
        <Mapa altura={300} lugares={(lug.datos || []).filter((l) => l.activo)} punto={punto} alClic={(p) => setF((x) => ({ ...x, ...p }))} />
        <button type="submit" disabled={ocupado}>{ocupado ? 'Guardando…' : editando ? 'Guardar cambios' : 'Agregar lugar'}</button>
        {editando && <button type="button" className="secundario" onClick={() => { setEditando(null); setF(VACIO) }}>Cancelar</button>}
      </form>
      <Tabla nombre="lugares-visita" filas={lug.datos} alClic={editar} columnas={[
        { campo: 'nombre', titulo: 'Lugar' }, { campo: 'direccion', titulo: 'Dirección' },
        { campo: 'latitud', titulo: 'Latitud', num: true }, { campo: 'longitud', titulo: 'Longitud', num: true },
        { campo: 'radio_m', titulo: 'Radio (m)', num: true }, { campo: 'activo', titulo: 'Estado', ver: (l) => (l.activo ? 'Activo' : 'Inactivo') }]} />
    </div>
  )
}

// ---- reporte de visitas ----
export function ReporteVisitas() {
  const [desde, setDesde] = useState(hoyLocal().slice(0, 8) + '01')
  const [hasta, setHasta] = useState(hoyLocal())
  const r = useDatos('/visitas-campo/reporte', { desde, hasta }, [desde, hasta])
  const s = r.datos?.resumen
  return (
    <div className="visitas">
      <Encabezado titulo="Reporte de visitas" descripcion="Cada visita con su hora de llegada y salida, el tiempo en el lugar y la distancia de la marca; también los lugares de la ruta que no se visitaron. Hasta 93 días.">
        <label>Desde<input type="date" value={desde} onChange={(e) => setDesde(e.target.value)} /></label>
        <label>Hasta<input type="date" value={hasta} max={hoyLocal()} onChange={(e) => setHasta(e.target.value)} /></label>
      </Encabezado>
      <Error error={r.error} />
      {s && <div className="grilla">
        <Indicador valor={s.visitas} rotulo="Visitas" /><Indicador valor={s.correctas} rotulo="En el lugar" />
        <Indicador valor={s.lejos} rotulo="Lejos del lugar" tono={s.lejos ? 'alerta' : ''} />
        <Indicador valor={s.no_visitados} rotulo="No visitados" tono={s.no_visitados ? 'alerta' : ''} />
        <Indicador valor={`${Math.floor(s.minutos / 60)} h ${s.minutos % 60} min`} rotulo="Tiempo en los lugares" />
      </div>}
      <Tabla nombre={`reporte-visitas-${desde}-${hasta}`} filas={r.datos?.filas} columnas={[
        { campo: 'fecha', titulo: 'Fecha' }, { campo: 'visitador', titulo: 'Visitador' }, { campo: 'lugar', titulo: 'Lugar' },
        { campo: 'en_ruta', titulo: 'En ruta', ver: (x) => (x.en_ruta ? 'Sí' : 'No') }, { campo: 'llegada', titulo: 'Llegada' }, { campo: 'salida', titulo: 'Salida' },
        { campo: 'minutos', titulo: 'Minutos', num: true }, { campo: 'llegada_distancia_m', titulo: 'Distancia (m)', num: true },
        { campo: 'estado', titulo: 'Estado', ver: (x) => ESTADO[x.estado] }, { campo: 'nota', titulo: 'Nota' }]} />
    </div>
  )
}
