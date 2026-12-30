// D-260: Cobranza de cuotas, la segunda microapp. Para la junta del mercado (cuotas mensuales por puesto) y la empresa de taxis (cuota
// diaria por chofer). Pensada para el celular: quién debe, cobrar con un toque, recordatorio por WhatsApp y cobros del día.
import { useState } from 'react'
import { api, hoyLocal, soles } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const MEDIOS = [['efectivo', 'Efectivo'], ['yape', 'Yape'], ['plin', 'Plin']]
const NOMBRE_MEDIO = Object.fromEntries(MEDIOS)
const ASOCIADO = { puesto: 'Puesto', chofer: 'Chofer', socio: 'Socio' }
const GRUPO = { pabellon: 'Pabellón', paradero: 'Paradero', sector: 'Sector' }
const DIAS = [[1, 'Lun'], [2, 'Mar'], [3, 'Mié'], [4, 'Jue'], [5, 'Vie'], [6, 'Sáb'], [7, 'Dom']]

function enlaceWhatsApp(a, organizacion) {
  const texto = `${organizacion}: ${a.codigo} ${a.nombre}, tiene S/ ${soles(a.deuda)} pendientes desde el ${a.desde}. Puede pagar en efectivo, Yape o Plin. Gracias.`
  return `https://wa.me/${a.telefono}?text=${encodeURIComponent(texto)}`
}

export function CobranzaCuotas() {
  const [fecha, setFecha] = useState(hoyLocal())
  const [medio, setMedio] = useState('efectivo')
  const [grupo, setGrupo] = useState('')
  const [err, setErr] = useState(null)
  const [aviso, setAviso] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const cfg = useDatos('/cobranza-cuotas/configuracion', null, [])
  const grupos = useDatos('/cobranza-cuotas/grupos', null, [])
  const estado = useDatos('/cobranza-cuotas/estado', grupo ? { grupo_id: grupo } : null, [grupo])
  const cobros = useDatos('/cobranza-cuotas/cobros', { fecha }, [fecha])
  const revisiones = useDatos('/cobranza-cuotas/revisiones', grupo ? { fecha, grupo_id: grupo } : { fecha }, [fecha, grupo])
  const c = cfg.datos || {}
  const recargar = () => { estado.cargar(); cobros.cargar() }
  const llamar = async (fn) => { setErr(null); setAviso(null); setOcupado(true); try { await fn() } catch (ex) { setErr(ex) } finally { setOcupado(false) } }
  const generar = () => llamar(async () => {
    const r = await api('/cobranza-cuotas/cargos/generacion', { metodo: 'POST', cuerpo: { fecha } })
    setAviso(`Cuotas generadas: ${r.mensuales} del mes y ${r.diarias} del día.`); recargar()
  })
  const cobrar = (a) => {
    const v = window.prompt(`Cobrar a ${a.codigo} ${a.nombre} por ${NOMBRE_MEDIO[medio]}. Debe S/ ${soles(a.deuda)}. ¿Cuánto paga?`, a.deuda)
    if (!v) return
    llamar(async () => { await api('/cobranza-cuotas/cobros', { metodo: 'POST', cuerpo: { asociado_id: a.id, fecha, medio, importe: v.trim().replace(',', '.') } }); recargar() })
  }
  const anular = (x) => {
    const motivo = window.prompt(`Anular el cobro de S/ ${soles(x.importe)} a ${x.codigo}. Motivo:`)
    if (motivo) llamar(async () => { await api(`/cobranza-cuotas/cobros/${x.id}/anulacion`, { metodo: 'POST', cuerpo: { motivo } }); recargar() })
  }
  // D-263: revisión diaria del chofer y del auto (taxis); volver a tocar corrige la marca del día
  const revisar = (x, que, valor) => {
    const cuerpo = { chofer: x.chofer, auto: x.auto, [que]: valor }
    if (valor === false) {
      const o = window.prompt(`${x.codigo} ${x.nombre}: ¿qué se observó? (opcional)`, x.observacion || '')
      if (o === null) return
      if (o.trim().length >= 3) cuerpo.observacion = o.trim()
    } else if (x.observacion && (que === 'chofer' ? x.auto : x.chofer) === false) cuerpo.observacion = x.observacion
    llamar(async () => { await api(`/cobranza-cuotas/revisiones/${x.asociado_id}/${fecha}`, { metodo: 'PUT', cuerpo }); revisiones.cargar() })
  }
  const marca = (x, que) => <span className="rev">
    <button type="button" className={x[que] === true ? 'si' : 'secundario'} disabled={ocupado} onClick={() => revisar(x, que, true)}>Sí</button>
    <button type="button" className={x[que] === false ? 'no' : 'secundario'} disabled={ocupado} onClick={() => revisar(x, que, false)}>No</button></span>
  const rv = revisiones.datos
  const e = estado.datos
  const cobradoHoy = (cobros.datos || []).filter((x) => !x.anulado).reduce((s, x) => s + Number(x.importe), 0)
  return (
    <div className="caja-negocio">
      <Encabezado titulo={c.nombre || 'Cobranza de cuotas'} descripcion="Genere las cuotas del mes o del día, elija cómo le pagan y toque «Cobrar» en quien paga. El cobro cancela primero lo más antiguo." />
      <Error error={cfg.error || estado.error || cobros.error || err} />
      {aviso && <div className="aviso">{aviso}</div>}
      {cfg.datos && !c.nombre && <div className="aviso">Configure primero la organización en «Configurar la cobranza».</div>}
      <div className="fila">
        <label>Día<input type="date" value={fecha} max={hoyLocal()} onChange={(ev) => setFecha(ev.target.value)} /></label>
        <label>{GRUPO[c.grupo] || 'Grupo'}<select value={grupo} onChange={(ev) => setGrupo(ev.target.value)}><option value="">Todos</option>
          {(grupos.datos || []).map((g) => <option key={g.id} value={g.id}>{g.nombre}</option>)}</select></label>
        <button type="button" className="secundario" disabled={ocupado} onClick={generar}>Generar cuotas</button>
      </div>
      {e && <div className="grilla">
        <Indicador valor={`S/ ${soles(cobradoHoy)}`} rotulo="Cobrado el día" tono="destacado" />
        <Indicador valor={`S/ ${soles(e.deuda_total)}`} rotulo="Por cobrar" />
        <Indicador valor={e.al_dia} rotulo="Al día" />
        <Indicador valor={e.deben} rotulo="Deben" tono={e.deben ? 'alerta' : ''} />
        {c.asociado === 'chofer' && rv && <Indicador valor={rv.observados} rotulo="Observados en revisión" tono={rv.observados ? 'alerta' : ''} />}
      </div>}
      <h3 className="titulo-bloque">¿Cómo le pagan?</h3>
      <div className="botones-grandes">{MEDIOS.map(([k, n]) => <button key={k} type="button" className={medio === k ? '' : 'secundario'} onClick={() => setMedio(k)}>{n}</button>)}</div>
      <h3 className="titulo-bloque">Quién debe</h3>
      <Tabla nombre="cobranza-estado" filas={e?.asociados || []} columnas={[
        { campo: 'codigo', titulo: ASOCIADO[c.asociado] || 'Asociado', ver: (a) => <span><b>{a.codigo}</b> {a.nombre}<br /><small>{a.grupo || ''}</small></span> },
        { campo: 'deuda', titulo: 'Debe (S/)', ver: (a) => (Number(a.deuda) ? <b style={{ color: 'var(--rojo)' }}>{soles(a.deuda)}</b> : <span style={{ color: 'var(--verde)' }}>Al día</span>) },
        { campo: 'accion', titulo: '', ver: (a) => (Number(a.deuda) ? <span className="fila" style={{ gap: 6, margin: 0 }}>
          <button type="button" disabled={ocupado} onClick={() => cobrar(a)}>Cobrar</button>
          {a.telefono && <a className="boton secundario" href={enlaceWhatsApp(a, c.nombre || '')} target="_blank" rel="noreferrer">WhatsApp</a>}</span> : '') }]} />
      {c.asociado === 'chofer' && <>
        <h3 className="titulo-bloque">Revisión del día: chofer y auto</h3>
        {rv && <p className="nota">{rv.en_orden} en orden · {rv.observados} observados · {rv.sin_revisar} sin revisar</p>}
        <Error error={revisiones.error} />
        <Tabla nombre="revision-choferes" filas={rv?.asociados || []} columnas={[
          { campo: 'codigo', titulo: 'Chofer', ver: (x) => <span><b>{x.codigo}</b> {x.nombre}<br /><small>{x.grupo || ''}{x.observacion ? ` · ${x.observacion}` : ''}</small></span> },
          { campo: 'chofer', titulo: 'Presentable', ver: (x) => marca(x, 'chofer') },
          { campo: 'auto', titulo: 'Auto en orden', ver: (x) => marca(x, 'auto') }]} />
      </>}
      <h3 className="titulo-bloque">Cobros del día</h3>
      <Tabla nombre="cobranza-cobros" filas={cobros.datos || []} columnas={[{ campo: 'hora', titulo: 'Hora' },
        { campo: 'codigo', titulo: ASOCIADO[c.asociado] || 'Asociado', ver: (x) => <span style={x.anulado ? { textDecoration: 'line-through' } : null}><b>{x.codigo}</b> {x.nombre}<br /><small>{NOMBRE_MEDIO[x.medio]} · {x.cuotas.map((q) => `${q.cuota} ${q.fecha.slice(0, 7)}`).join(', ')}</small></span> },
        { campo: 'importe', titulo: 'S/', ver: (x) => soles(x.importe) },
        { campo: 'accion', titulo: '', ver: (x) => (x.anulado ? <span className="nota">Anulado: {x.motivo_anulacion}</span>
          : <button type="button" className="secundario" disabled={ocupado} onClick={() => anular(x)}>Anular</button>) }]} />
    </div>
  )
}

export function ConfigCobranzaCuotas() {
  const cfg = useDatos('/cobranza-cuotas/configuracion', null, [])
  const grupos = useDatos('/cobranza-cuotas/grupos', null, [])
  const asociados = useDatos('/cobranza-cuotas/asociados', null, [])
  const cuotas = useDatos('/cobranza-cuotas/cuotas', null, [])
  const [f, setF] = useState(null)
  const [grupo, setGrupo] = useState('')
  const [a, setA] = useState({ codigo: '', nombre: '', grupo_id: '', telefono: '' })
  const [q, setQ] = useState({ nombre: '', importe: '', periodicidad: 'mensual', dias: [1, 2, 3, 4, 5, 6] })
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const c = f ?? (cfg.datos && { nombre: cfg.datos.nombre || '', asociado: cfg.datos.asociado || 'puesto', grupo: cfg.datos.grupo || 'pabellon' })
  const llamar = async (fn) => { setErr(null); setOcupado(true); try { await fn() } catch (ex) { setErr(ex) } finally { setOcupado(false) } }
  const enviar = (fn) => (ev) => { ev.preventDefault(); llamar(fn) }
  const guardar = enviar(async () => { await api('/cobranza-cuotas/configuracion', { metodo: 'PUT', cuerpo: c }); setF(null); cfg.cargar() })
  const agregarGrupo = enviar(async () => { await api('/cobranza-cuotas/grupos', { metodo: 'POST', cuerpo: { nombre: grupo } }); setGrupo(''); grupos.cargar() })
  const agregarAsociado = enviar(async () => {
    await api('/cobranza-cuotas/asociados', { metodo: 'POST', cuerpo: { codigo: a.codigo, nombre: a.nombre, grupo_id: a.grupo_id || null, telefono: a.telefono || null } })
    setA({ ...a, codigo: '', nombre: '', telefono: '' }); asociados.cargar()
  })
  const agregarCuota = enviar(async () => {
    await api('/cobranza-cuotas/cuotas', { metodo: 'POST', cuerpo: { nombre: q.nombre, importe: q.importe.replace(',', '.'), periodicidad: q.periodicidad,
      dias: q.periodicidad === 'diaria' ? q.dias : null } })
    setQ({ ...q, nombre: '', importe: '' }); cuotas.cargar()
  })
  const alternarAsociado = (x) => llamar(async () => { await api(`/cobranza-cuotas/asociados/${x.id}`, { metodo: 'PUT', cuerpo: { codigo: x.codigo, nombre: x.nombre, grupo_id: x.grupo_id, telefono: x.telefono, activo: !x.activo } }); asociados.cargar() })
  const alternarCuota = (x) => llamar(async () => { await api(`/cobranza-cuotas/cuotas/${x.id}`, { metodo: 'PUT', cuerpo: { nombre: x.nombre, importe: x.importe, activo: !x.activo } }); cuotas.cargar() })
  const dia = (n) => setQ({ ...q, dias: q.dias.includes(n) ? q.dias.filter((x) => x !== n) : [...q.dias, n] })
  const nombreGrupo = GRUPO[c?.grupo] || 'Grupo'
  return (
    <>
      <Encabezado titulo="Configurar la cobranza" descripcion="La organización, sus grupos (pabellones o paraderos), quienes pagan y las cuotas: mensuales (mantenimiento, vigilancia) o diarias con sus días de cobro (taxis: seis días a la semana)." />
      <Error error={cfg.error || grupos.error || asociados.error || cuotas.error || err} />
      {c && <form onSubmit={guardar}><div className="fila">
        <label>Nombre<input required minLength={2} maxLength={80} value={c.nombre} onChange={(ev) => setF({ ...c, nombre: ev.target.value })} /></label>
        <label>Quien paga es un<select value={c.asociado} onChange={(ev) => setF({ ...c, asociado: ev.target.value })}><option value="puesto">Puesto</option><option value="chofer">Chofer</option><option value="socio">Socio</option></select></label>
        <label>Se agrupan por<select value={c.grupo} onChange={(ev) => setF({ ...c, grupo: ev.target.value })}><option value="pabellon">Pabellón</option><option value="paradero">Paradero</option><option value="sector">Sector</option></select></label>
        <button disabled={ocupado}>Guardar</button></div></form>}
      <h3 className="titulo-bloque">{nombreGrupo}s</h3>
      <form onSubmit={agregarGrupo}><div className="fila"><label>Nombre<input required maxLength={60} value={grupo} onChange={(ev) => setGrupo(ev.target.value)} /></label><button disabled={ocupado}>Agregar</button></div></form>
      <p className="nota">{(grupos.datos || []).map((g) => g.nombre).join(' · ') || 'Sin grupos.'}</p>
      <h3 className="titulo-bloque">Quienes pagan</h3>
      <form onSubmit={agregarAsociado}><div className="fila">
        <label>Código<input required maxLength={20} value={a.codigo} onChange={(ev) => setA({ ...a, codigo: ev.target.value })} /></label>
        <label>Nombre<input required minLength={2} maxLength={80} value={a.nombre} onChange={(ev) => setA({ ...a, nombre: ev.target.value })} /></label>
        <label>{nombreGrupo}<select value={a.grupo_id} onChange={(ev) => setA({ ...a, grupo_id: ev.target.value })}><option value="">—</option>{(grupos.datos || []).filter((g) => g.activo).map((g) => <option key={g.id} value={g.id}>{g.nombre}</option>)}</select></label>
        <label>WhatsApp (51 y número)<input inputMode="numeric" pattern="[1-9][0-9]{7,14}" value={a.telefono} onChange={(ev) => setA({ ...a, telefono: ev.target.value })} /></label>
        <button disabled={ocupado}>Agregar</button></div></form>
      <Tabla nombre="asociados" filas={asociados.datos || []} columnas={[{ campo: 'codigo', titulo: 'Código' }, { campo: 'nombre', titulo: 'Nombre' }, { campo: 'grupo', titulo: nombreGrupo },
        { campo: 'telefono', titulo: 'WhatsApp' }, { campo: 'activo', titulo: '', ver: (x) => <button type="button" className="secundario" disabled={ocupado} onClick={() => alternarAsociado(x)}>{x.activo ? 'Desactivar' : 'Activar'}</button> }]} />
      <h3 className="titulo-bloque">Cuotas</h3>
      <form onSubmit={agregarCuota}><div className="fila">
        <label>Nombre<input required minLength={2} maxLength={60} value={q.nombre} onChange={(ev) => setQ({ ...q, nombre: ev.target.value })} /></label>
        <label>Importe (S/)<input required inputMode="decimal" value={q.importe} onChange={(ev) => setQ({ ...q, importe: ev.target.value })} /></label>
        <label>Se cobra<select value={q.periodicidad} onChange={(ev) => setQ({ ...q, periodicidad: ev.target.value })}><option value="mensual">Cada mes</option><option value="diaria">Cada día</option></select></label>
        {q.periodicidad === 'diaria' && <span className="fila" style={{ margin: 0, gap: 4 }}>{DIAS.map(([n, t]) => <label key={n} style={{ minWidth: 0 }}><input type="checkbox" checked={q.dias.includes(n)} onChange={() => dia(n)} /> {t}</label>)}</span>}
        <button disabled={ocupado}>Agregar</button></div></form>
      <Tabla nombre="cuotas" filas={cuotas.datos || []} columnas={[{ campo: 'nombre', titulo: 'Cuota' }, { campo: 'importe', titulo: 'S/', ver: (x) => soles(x.importe) },
        { campo: 'periodicidad', titulo: 'Se cobra', ver: (x) => (x.periodicidad === 'mensual' ? 'Cada mes' : `Cada día: ${DIAS.filter(([n]) => x.dias.includes(n)).map(([, t]) => t).join(', ')}`) },
        { campo: 'activo', titulo: '', ver: (x) => <button type="button" className="secundario" disabled={ocupado} onClick={() => alternarCuota(x)}>{x.activo ? 'Desactivar' : 'Activar'}</button> }]} />
    </>
  )
}

// D-266: hoja de control de las cuotas diarias (taxis): la semana o el mes por chofer y día, con su resumen para WhatsApp, Excel o PDF.
const MARCA = { pagado: (x) => soles(x.importe), parcial: (x) => `${soles(x.importe)}*`, debe: () => '✕', libre: () => 'L', '': () => '' }

export function HojaCobranza() {
  const [periodo, setPeriodo] = useState('semana')
  const [fecha, setFecha] = useState(hoyLocal())
  const [grupo, setGrupo] = useState('')
  const cfg = useDatos('/cobranza-cuotas/configuracion', null, [])
  const grupos = useDatos('/cobranza-cuotas/grupos', null, [])
  const h = useDatos('/cobranza-cuotas/hoja', grupo ? { periodo, fecha, grupo_id: grupo } : { periodo, fecha }, [periodo, fecha, grupo])
  const c = cfg.datos || {}
  const nombreGrupo = c.grupo === 'pabellon' ? 'Pabellón' : c.grupo === 'sector' ? 'Sector' : 'Paradero'
  const d = h.datos
  const columnas = d ? [{ campo: 'n', titulo: 'N°' }, { campo: 'nombre', titulo: 'Nombre' },
    ...d.dias.map((x, j) => ({ campo: x.fecha, titulo: x.rotulo, num: true, ver: (f) => MARCA[f.celdas[j].estado](f.celdas[j]) })),
    { campo: 'total', titulo: 'Total S/', num: true, ver: (f) => soles(f.total) }] : []
  const total = d ? { nombre: 'Total', total: soles(d.total), ...Object.fromEntries(d.dias.map((x, j) => [x.fecha, Number(d.totales_dia[j]) ? soles(d.totales_dia[j]) : ''])) } : null
  return (
    <div className="hoja-cobranza">
      <Encabezado titulo="Hoja de control" descripcion="La semana o el mes de las cuotas diarias por chofer y día: lo pagado, L libre (no es día de cobro), ✕ no pagó. Envíela por WhatsApp o sáquela en Excel o PDF." />
      <Error error={cfg.error || grupos.error || h.error} />
      <div className="fila no-imprimir">
        <div className="alternar">
          {[['semana', 'Semana'], ['mes', 'Mes']].map(([k, n]) => <button key={k} type="button" className={periodo === k ? '' : 'secundario'} onClick={() => setPeriodo(k)}>{n}</button>)}
        </div>
        <label>Día<input type="date" value={fecha} max={hoyLocal()} onChange={(e) => setFecha(e.target.value)} /></label>
        <label>{nombreGrupo}<select value={grupo} onChange={(e) => setGrupo(e.target.value)}><option value="">Todos</option>
          {(grupos.datos || []).filter((g) => g.activo).map((g) => <option key={g.id} value={g.id}>{g.nombre}</option>)}</select></label>
      </div>
      {d && <>
        <h3 className="titulo-bloque">{d.titulo}</h3>
        <div className="fila no-imprimir">
          <a className="boton" href={`https://wa.me/?text=${encodeURIComponent(d.texto)}`} target="_blank" rel="noreferrer">Enviar por WhatsApp</a>
          <button type="button" className="secundario" onClick={() => window.print()}>PDF / imprimir</button>
        </div>
        <Tabla nombre={`hoja-control-${d.desde}`} filas={d.filas} columnas={columnas} total={total} />
        <p className="nota">L = libre · ✕ = no pagó · * = pagó una parte · vacío = sin cuota cargada o por venir. Total del periodo: S/ {soles(d.total)}.</p>
      </>}
    </div>
  )
}
