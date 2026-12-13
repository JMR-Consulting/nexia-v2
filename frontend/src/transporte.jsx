// D-207: Transporte · unidades de la flota, viajes con su costo directo y liquidación mensual del costo por kilómetro
import { useState } from 'react'
import { api, soles } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const TIPOS = { tracto: 'Tracto', camion: 'Camión', furgon: 'Furgón', semirremolque: 'Semirremolque', camioneta: 'Camioneta', otro: 'Otro' }
const ESTADOS = { en_ruta: 'En ruta', cerrado: 'Cerrado', anulado: 'Anulado' }
const vacio = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, v === '' ? null : v]))
const hoy = () => new Date().toISOString().slice(0, 10)
const km = (x) => (x == null ? '' : Number(x).toLocaleString('es-PE', { minimumFractionDigits: 1, maximumFractionDigits: 1 }))
const tasa = (x) => (x == null ? '—' : `S/ ${Number(x).toFixed(4)}`)

function FormUnidad({ u, alGuardar, alCancelar }) {
  const nueva = !u
  const [f, setF] = useState(u ? { ...u, capacidad_t: u.capacidad_t || '' } : { placa: '', tipo: 'tracto', descripcion: '', capacidad_t: '', centro_costo: '', odometro: '0.0', activa: true })
  const [err, setErr] = useState(null)
  const campo = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    const comun = { tipo: f.tipo, descripcion: f.descripcion, capacidad_t: f.capacidad_t, centro_costo: f.centro_costo.toUpperCase() }
    try {
      if (nueva) await api('/transporte/unidades', { metodo: 'POST', cuerpo: vacio({ ...comun, placa: f.placa.toUpperCase(), odometro: f.odometro }) })
      else await api(`/transporte/unidades/${u.id}`, { metodo: 'PUT', cuerpo: vacio({ ...comun, activa: f.activa }) })
      alGuardar()
    } catch (ex) { setErr(ex) }
  }
  return (
    <form className="tarjeta" onSubmit={enviar}>
      <Error error={err} />
      <div className="fila">
        <label style={{ maxWidth: 140 }}>Placa<input required disabled={!nueva} pattern="[A-Za-z0-9-]{3,10}" value={f.placa} onChange={campo('placa')} /></label>
        <label style={{ maxWidth: 160 }}>Tipo<select value={f.tipo} onChange={campo('tipo')}>{Object.entries(TIPOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        <label>Descripción<input required minLength={2} maxLength={120} value={f.descripcion} onChange={campo('descripcion')} /></label>
      </div>
      <div className="fila">
        <label style={{ maxWidth: 150 }}>Capacidad (t)<input type="number" step="0.01" min="0.01" value={f.capacidad_t} onChange={campo('capacidad_t')} /></label>
        <label style={{ maxWidth: 190 }}>Centro de costo (CIF)<input required maxLength={12} value={f.centro_costo} onChange={campo('centro_costo')} /></label>
        {nueva && <label style={{ maxWidth: 170 }}>Odómetro actual (km)<input required type="number" step="0.1" min="0" value={f.odometro} onChange={campo('odometro')} /></label>}
        {!nueva && <label style={{ maxWidth: 150 }}>Estado<select value={f.activa ? 'si' : 'no'} onChange={(e) => setF({ ...f, activa: e.target.value === 'si' })}><option value="si">Activa</option><option value="no">De baja</option></select></label>}
      </div>
      <p className="nota">Cada unidad lleva su propio centro de costos indirectos (CIF). Contabilice con ese centro su depreciación, seguros, SOAT, mantenimiento y combustible a granel:
        al liquidar el mes se reparten entre sus viajes por kilómetro. Registre el bien en Activo fijo con la misma placa para que el recorrido de los viajes sea su lectura de uso.</p>
      <div className="fila"><button>Guardar</button><button type="button" className="secundario" onClick={alCancelar}>Cancelar</button></div>
    </form>
  )
}

export function UnidadesTransporte() {
  const d = useDatos('/transporte/unidades', {}, [])
  const [form, setForm] = useState(null)
  return (
    <>
      <Encabezado titulo="Unidades de la flota" descripcion="Tractos, camiones y furgones con su centro de costos indirectos y su última lectura de odómetro.">
        <button onClick={() => setForm('nueva')}>Nueva unidad</button>
      </Encabezado>
      <Error error={d.error} />
      {form && <FormUnidad u={form === 'nueva' ? null : form} alGuardar={() => { setForm(null); d.cargar() }} alCancelar={() => setForm(null)} />}
      <Tabla filas={d.datos} alClic={(u) => setForm(u)} columnas={[{ campo: 'placa', titulo: 'Placa' }, { campo: 'tipo', titulo: 'Tipo', ver: (u) => TIPOS[u.tipo] },
        { campo: 'descripcion', titulo: 'Descripción' }, { campo: 'capacidad_t', titulo: 'Capacidad (t)', num: true }, { campo: 'centro_costo', titulo: 'Centro de costo' },
        { campo: 'odometro', titulo: 'Odómetro (km)', num: true, ver: (u) => km(u.odometro) }, { campo: 'activa', titulo: 'Estado', ver: (u) => (u.activa ? 'Activa' : 'De baja') }]} />
    </>
  )
}

function FormViaje({ unidades, alGuardar, alCancelar }) {
  const [f, setF] = useState({ unidad_id: '', cliente_documento: '', conductor: '', origen: '', destino: '', carga: '', toneladas: '', flete: '', salida: hoy(), odometro_salida: '' })
  const [err, setErr] = useState(null)
  const campo = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const elegir = (e) => {
    const u = unidades.find((x) => x.id === e.target.value)
    setF({ ...f, unidad_id: e.target.value, odometro_salida: u ? u.odometro : '' })
  }
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api('/transporte/viajes', { metodo: 'POST', cuerpo: vacio(f) }); alGuardar() } catch (ex) { setErr(ex) }
  }
  return (
    <form className="tarjeta" onSubmit={enviar}>
      <Error error={err} />
      <div className="fila">
        <label style={{ maxWidth: 220 }}>Unidad<select required value={f.unidad_id} onChange={elegir}><option value="">Elija…</option>
          {unidades.filter((u) => u.activa).map((u) => <option key={u.id} value={u.id}>{u.placa} · {u.descripcion}</option>)}</select></label>
        <label>Conductor<input required minLength={3} maxLength={120} value={f.conductor} onChange={campo('conductor')} /></label>
        <label style={{ maxWidth: 170 }}>Cliente (RUC o DNI)<input pattern="[0-9]{8}|[0-9]{11}" value={f.cliente_documento} onChange={campo('cliente_documento')} /></label>
      </div>
      <div className="fila">
        <label>Origen<input required minLength={2} maxLength={80} value={f.origen} onChange={campo('origen')} /></label>
        <label>Destino<input required minLength={2} maxLength={80} value={f.destino} onChange={campo('destino')} /></label>
        <label>Carga<input minLength={2} maxLength={120} value={f.carga} onChange={campo('carga')} /></label>
        <label style={{ maxWidth: 120 }}>Toneladas<input type="number" step="0.01" min="0.01" value={f.toneladas} onChange={campo('toneladas')} /></label>
      </div>
      <div className="fila">
        <label style={{ maxWidth: 160 }}>Flete pactado (S/ sin IGV)<input required type="number" step="0.01" min="0" value={f.flete} onChange={campo('flete')} /></label>
        <label style={{ maxWidth: 160 }}>Salida<input required type="date" value={f.salida} onChange={campo('salida')} /></label>
        <label style={{ maxWidth: 170 }}>Odómetro de salida<input required type="number" step="0.1" min="0" value={f.odometro_salida} onChange={campo('odometro_salida')} /></label>
      </div>
      <p className="nota">El viaje nace con su objeto de costo: cargue a él los peajes, viáticos y el combustible del viaje desde Compras o con un vale de Almacén.</p>
      <div className="fila"><button>Registrar salida</button><button type="button" className="secundario" onClick={alCancelar}>Cancelar</button></div>
    </form>
  )
}

function Viaje({ v, alCambiar, alVolver }) {
  const [c, setC] = useState({ llegada: hoy(), odometro_llegada: '' })
  const [err, setErr] = useState(null)
  const cerrar = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api(`/transporte/viajes/${v.id}/cierre`, { metodo: 'POST', cuerpo: c }); alCambiar() } catch (ex) { setErr(ex) }
  }
  const anular = async () => {
    if (!window.confirm(`¿Anular el viaje ${v.registro}?`)) return
    setErr(null)
    try { await api(`/transporte/viajes/${v.id}/anulacion`, { metodo: 'POST' }); alCambiar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo={`Viaje ${v.registro} · ${v.placa}`} descripcion={`${v.origen} → ${v.destino} · ${v.conductor}${v.cliente ? ` · ${v.cliente}` : ''} · objeto de costo ${v.objeto}`}>
        <button className="secundario" onClick={alVolver}>Volver</button>{v.estado === 'en_ruta' && <button className="secundario" onClick={anular}>Anular</button>}
      </Encabezado>
      <Error error={err} />
      <div className="grilla">
        <Indicador valor={ESTADOS[v.estado]} rotulo="Estado" />
        <Indicador valor={v.km == null ? '—' : `${km(v.km)} km`} rotulo="Recorrido" />
        <Indicador valor={soles(v.flete)} rotulo="Flete" />
        <Indicador valor={soles(v.costo_directo)} rotulo="Costo directo" />
        <Indicador valor={soles(v.costo_unidad)} rotulo="Costo de la unidad (por km)" />
        <Indicador valor={soles(v.margen)} rotulo="Margen sobre el flete pactado" />
        <Indicador valor={soles(v.facturado)} rotulo="Facturado (neto de notas de crédito)" />
        <Indicador valor={v.margen_facturado == null ? '—' : soles(v.margen_facturado)} rotulo="Margen sobre lo facturado" />
        <Indicador valor={tasa(v.costo_km)} rotulo="Costo por km" />
        <Indicador valor={tasa(v.costo_tkm)} rotulo="Costo por t-km" />
      </div>
      {v.estado === 'en_ruta' && <form className="tarjeta" onSubmit={cerrar}>
        <div className="fila">
          <label style={{ maxWidth: 160 }}>Llegada<input required type="date" min={v.salida} value={c.llegada} onChange={(e) => setC({ ...c, llegada: e.target.value })} /></label>
          <label style={{ maxWidth: 180 }}>Odómetro de llegada<input required type="number" step="0.1" min={v.odometro_salida} value={c.odometro_llegada} onChange={(e) => setC({ ...c, odometro_llegada: e.target.value })} /></label>
          <button>Cerrar viaje</button>
        </div>
        <p className="nota">Salió con {km(v.odometro_salida)} km. El recorrido pasa a Activo fijo como lectura del mes de la unidad que se deprecia por kilómetro.</p>
      </form>}
    </>
  )
}

export function ViajesTransporte() {
  const [filtro, setFiltro] = useState({ estado: '', periodo: '' })
  const d = useDatos('/transporte/viajes', filtro, [filtro.estado, filtro.periodo])
  const u = useDatos('/transporte/unidades', {}, [])
  const [nuevo, setNuevo] = useState(false)
  const [sel, setSel] = useState(null)
  if (sel) return <Viaje v={sel} alVolver={() => setSel(null)} alCambiar={async () => { setSel(await api(`/transporte/viajes/${sel.id}`)); d.cargar() }} />
  return (
    <>
      <Encabezado titulo="Viajes" descripcion="Salida con el odómetro, cierre con la llegada; el costo directo llega de Compras y Almacén, el de la unidad con la liquidación del mes.">
        <button onClick={() => setNuevo(true)}>Nuevo viaje</button>
      </Encabezado>
      <Error error={d.error || u.error} />
      {nuevo && u.datos && <FormViaje unidades={u.datos} alGuardar={() => { setNuevo(false); d.cargar(); u.cargar() }} alCancelar={() => setNuevo(false)} />}
      <div className="fila">
        <label style={{ maxWidth: 160 }}>Estado<select value={filtro.estado} onChange={(e) => setFiltro({ ...filtro, estado: e.target.value })}><option value="">Todos</option>
          {Object.entries(ESTADOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        <label style={{ maxWidth: 160 }}>Mes (AAAA-MM)<input pattern="[0-9]{4}-(0[1-9]|1[0-2])" value={filtro.periodo} onChange={(e) => setFiltro({ ...filtro, periodo: e.target.value })} /></label>
      </div>
      <Tabla filas={d.datos} alClic={setSel} columnas={[{ campo: 'registro', titulo: 'Viaje' }, { campo: 'placa', titulo: 'Unidad' }, { campo: 'salida', titulo: 'Salida' },
        { campo: 'llegada', titulo: 'Llegada' }, { campo: 'origen', titulo: 'Ruta', ver: (v) => `${v.origen} → ${v.destino}` }, { campo: 'estado', titulo: 'Estado', ver: (v) => ESTADOS[v.estado] },
        { campo: 'km', titulo: 'Km', num: true, ver: (v) => km(v.km) }, { campo: 'flete', titulo: 'Flete', num: true, ver: (v) => soles(v.flete) },
        { campo: 'costo_total', titulo: 'Costo', num: true, ver: (v) => soles(v.costo_total) }, { campo: 'margen', titulo: 'Margen', num: true, ver: (v) => soles(v.margen) },
        { campo: 'costo_km', titulo: 'S/ por km', num: true, ver: (v) => tasa(v.costo_km) }]} />
    </>
  )
}

export function CostoKilometro() {
  const mesAnterior = () => { const f = new Date(); f.setDate(0); return f.toISOString().slice(0, 7) }
  const [periodo, setPeriodo] = useState(mesAnterior())
  const valido = /^[0-9]{4}-(0[1-9]|1[0-2])$/.test(periodo)
  const d = useDatos(valido ? `/transporte/liquidaciones/${periodo}` : null, {}, [periodo])
  const [err, setErr] = useState(null)
  const liquidar = async () => {
    if (!window.confirm(`¿Liquidar el costo de transporte de ${periodo}? Se reparte el CIF de cada unidad entre sus viajes cerrados del mes por kilómetro.`)) return
    setErr(null)
    try { await api('/transporte/liquidaciones', { metodo: 'POST', cuerpo: { periodo } }); d.cargar() } catch (ex) { setErr(ex) }
  }
  const x = d.error || !valido ? null : d.datos
  return (
    <>
      <Encabezado titulo="Costo por kilómetro" descripcion="Liquidación del mes: el CIF de cada unidad (depreciación, seguros, mantenimiento) a sus viajes por kilómetro, el costo por km y el resultado por viaje.">
        {!x && valido && !d.cargando && <button onClick={liquidar}>Liquidar el mes</button>}
      </Encabezado>
      <div className="fila"><label style={{ maxWidth: 160 }}>Mes<input pattern="[0-9]{4}-(0[1-9]|1[0-2])" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label></div>
      <Error error={err} />
      {!x && d.error?.codigo === 'NO_EXISTE' && <p className="nota">El mes aún no está liquidado. Antes, lleve el CIF del mes a Costos desde Contabilidad.</p>}
      {!x && d.error?.codigo !== 'NO_EXISTE' && <Error error={d.error} />}
      {x && <>
        <div className="grilla">
          <Indicador valor={`${km(x.km)} km`} rotulo={`Recorrido · ${x.registro}`} />
          <Indicador valor={soles(x.flete)} rotulo="Flete de los viajes" />
          <Indicador valor={soles(x.costo)} rotulo="Costo de los viajes" />
          <Indicador valor={soles(x.margen)} rotulo="Margen sobre el flete pactado" />
          <Indicador valor={soles(x.facturado)} rotulo="Facturado" />
          <Indicador valor={soles(x.margen_facturado)} rotulo="Margen sobre lo facturado" />
          <Indicador valor={soles(x.no_absorbido)} rotulo="CIF de unidades sin recorrido (gasto)" />
        </div>
        <h3>Por unidad</h3>
        <Tabla filas={x.unidades} columnas={[{ campo: 'placa', titulo: 'Unidad' }, { campo: 'viajes', titulo: 'Viajes', num: true }, { campo: 'km', titulo: 'Km', num: true, ver: (u) => km(u.km) },
          { campo: 'costo_centro', titulo: 'CIF de la unidad', num: true, ver: (u) => soles(u.costo_centro) }, { campo: 'costo_directo', titulo: 'Directo de sus viajes', num: true, ver: (u) => soles(u.costo_directo) },
          { campo: 'no_absorbido', titulo: 'No absorbido', num: true, ver: (u) => soles(u.no_absorbido) }, { campo: 'costo_km', titulo: 'S/ por km', num: true, ver: (u) => tasa(u.costo_km) }]} />
        <h3>Por viaje</h3>
        <Tabla filas={x.viajes} columnas={[{ campo: 'registro', titulo: 'Viaje' }, { campo: 'placa', titulo: 'Unidad' }, { campo: 'origen', titulo: 'Ruta', ver: (v) => `${v.origen} → ${v.destino}` },
          { campo: 'cliente', titulo: 'Cliente' }, { campo: 'km', titulo: 'Km', num: true, ver: (v) => km(v.km) }, { campo: 'flete', titulo: 'Flete', num: true, ver: (v) => soles(v.flete) },
          { campo: 'costo_directo', titulo: 'Directo', num: true, ver: (v) => soles(v.costo_directo) }, { campo: 'costo_unidad', titulo: 'Unidad', num: true, ver: (v) => soles(v.costo_unidad) },
          { campo: 'margen', titulo: 'Margen', num: true, ver: (v) => soles(v.margen) }, { campo: 'costo_km', titulo: 'S/ por km', num: true, ver: (v) => tasa(v.costo_km) },
          { campo: 'costo_tkm', titulo: 'S/ por t-km', num: true, ver: (v) => tasa(v.costo_tkm) }]} />
      </>}
    </>
  )
}

// D-211: tarifario por ruta (el viaje sin flete toma la tarifa vigente) y mantenimiento preventivo por km o por días
export function TarifasTransporte() {
  const d = useDatos('/transporte/tarifas', {}, [])
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const campo = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api('/transporte/tarifas', { metodo: 'POST', cuerpo: vacio(f) }); setF(null); d.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Tarifas por ruta" descripcion="Flete por viaje o por tonelada, general o del cliente, con su fecha de inicio. El viaje registrado sin flete toma la tarifa vigente a su salida (primero la del cliente).">
        <button onClick={() => setF({ origen: '', destino: '', cliente_documento: '', modalidad: 'tonelada', precio: '', desde: hoy() })}>Nueva tarifa</button>
      </Encabezado>
      <Error error={d.error || err} />
      {f && <form className="tarjeta" onSubmit={enviar}>
        <div className="fila">
          <label>Origen<input required minLength={2} maxLength={80} value={f.origen} onChange={campo('origen')} /></label>
          <label>Destino<input required minLength={2} maxLength={80} value={f.destino} onChange={campo('destino')} /></label>
          <label style={{ maxWidth: 180 }}>Cliente (RUC o DNI, opcional)<input pattern="[0-9]{8}|[0-9]{11}" value={f.cliente_documento} onChange={campo('cliente_documento')} /></label>
        </div>
        <div className="fila">
          <label style={{ maxWidth: 160 }}>Por<select value={f.modalidad} onChange={campo('modalidad')}><option value="tonelada">Tonelada</option><option value="viaje">Viaje</option></select></label>
          <label style={{ maxWidth: 160 }}>Precio (S/ sin IGV)<input required type="number" step="0.01" min="0.01" value={f.precio} onChange={campo('precio')} /></label>
          <label style={{ maxWidth: 160 }}>Desde<input required type="date" value={f.desde} onChange={campo('desde')} /></label>
          <button>Guardar</button><button type="button" className="secundario" onClick={() => setF(null)}>Cancelar</button>
        </div>
      </form>}
      <Tabla filas={d.datos} columnas={[{ campo: 'origen', titulo: 'Ruta', ver: (x) => `${x.origen} → ${x.destino}` }, { campo: 'cliente', titulo: 'Cliente', ver: (x) => x.cliente || 'General' },
        { campo: 'modalidad', titulo: 'Por', ver: (x) => (x.modalidad === 'viaje' ? 'Viaje' : 'Tonelada') }, { campo: 'precio', titulo: 'Precio', num: true, ver: (x) => soles(x.precio) },
        { campo: 'desde', titulo: 'Desde' }]} />
    </>
  )
}

const MANT = { vencido: '🔴 Vencido', por_vencer: '🟠 Por vencer', al_dia: '🟢 Al día' }

export function MantenimientoTransporte() {
  const [estado, setEstado] = useState('')
  const d = useDatos('/transporte/mantenimientos', estado ? { estado } : {}, [estado])
  const u = useDatos('/transporte/unidades', {}, [])
  const [f, setF] = useState(null)
  const [hecho, setHecho] = useState(null)
  const [err, setErr] = useState(null)
  const campo = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const guardar = async (e) => {
    e.preventDefault(); setErr(null)
    const cuerpo = vacio(f)
    if (cuerpo.cada_dias) cuerpo.cada_dias = Number(cuerpo.cada_dias)
    try { await api('/transporte/mantenimientos', { metodo: 'POST', cuerpo }); setF(null); d.cargar() } catch (ex) { setErr(ex) }
  }
  const registrar = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api(`/transporte/mantenimientos/${hecho.id}/realizado`, { metodo: 'POST', cuerpo: { fecha: hecho.fecha, odometro: hecho.odometro } }); setHecho(null); d.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Mantenimiento preventivo" descripcion="Cada tarea de cada unidad cada tantos km o días, contra el odómetro que dejan los viajes. Por vencer: 10 % o menos del intervalo, o 7 días o menos.">
        <button onClick={() => setF({ unidad_id: '', tarea: '', cada_km: '', cada_dias: '', ultimo_km: '', ultima_fecha: hoy() })}>Nueva tarea</button>
      </Encabezado>
      <Error error={d.error || err} />
      {f && u.datos && <form className="tarjeta" onSubmit={guardar}>
        <div className="fila">
          <label style={{ maxWidth: 220 }}>Unidad<select required value={f.unidad_id} onChange={campo('unidad_id')}><option value="">Elija…</option>
            {u.datos.filter((x) => x.activa).map((x) => <option key={x.id} value={x.id}>{x.placa} · {x.descripcion}</option>)}</select></label>
          <label>Tarea<input required minLength={3} maxLength={80} value={f.tarea} onChange={campo('tarea')} placeholder="Cambio de aceite y filtros" /></label>
          <label style={{ maxWidth: 130 }}>Cada (km)<input type="number" step="0.1" min="0.1" value={f.cada_km} onChange={campo('cada_km')} /></label>
          <label style={{ maxWidth: 130 }}>Cada (días)<input type="number" min="1" value={f.cada_dias} onChange={campo('cada_dias')} /></label>
        </div>
        <div className="fila">
          <label style={{ maxWidth: 170 }}>Última vez (km)<input required type="number" step="0.1" min="0" value={f.ultimo_km} onChange={campo('ultimo_km')} /></label>
          <label style={{ maxWidth: 170 }}>Última vez (fecha)<input required type="date" value={f.ultima_fecha} onChange={campo('ultima_fecha')} /></label>
          <button>Guardar</button><button type="button" className="secundario" onClick={() => setF(null)}>Cancelar</button>
        </div>
      </form>}
      {hecho && <form className="tarjeta" onSubmit={registrar}>
        <p className="nota">{hecho.placa} · {hecho.tarea}: registre cuándo se hizo.</p>
        <div className="fila">
          <label style={{ maxWidth: 170 }}>Fecha<input required type="date" value={hecho.fecha} onChange={(e) => setHecho({ ...hecho, fecha: e.target.value })} /></label>
          <label style={{ maxWidth: 170 }}>Odómetro<input required type="number" step="0.1" min={hecho.ultimo_km} max={hecho.odometro} value={hecho.odometro} onChange={(e) => setHecho({ ...hecho, odometro: e.target.value })} /></label>
          <button>Registrar</button><button type="button" className="secundario" onClick={() => setHecho(null)}>Cancelar</button>
        </div>
      </form>}
      <div className="fila"><label style={{ maxWidth: 180 }}>Estado<select value={estado} onChange={(e) => setEstado(e.target.value)}><option value="">Todos</option>
        {Object.entries(MANT).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label></div>
      <Tabla filas={d.datos} alClic={(m) => setHecho({ ...m, fecha: hoy(), odometro: m.odometro })} columnas={[{ campo: 'estado', titulo: 'Estado', ver: (m) => MANT[m.estado] },
        { campo: 'placa', titulo: 'Unidad' }, { campo: 'tarea', titulo: 'Tarea' }, { campo: 'cada_km', titulo: 'Cada', ver: (m) => [m.cada_km && `${km(m.cada_km)} km`, m.cada_dias && `${m.cada_dias} días`].filter(Boolean).join(' o ') },
        { campo: 'ultima_fecha', titulo: 'Última vez', ver: (m) => `${m.ultima_fecha} · ${km(m.ultimo_km)} km` }, { campo: 'odometro', titulo: 'Odómetro', num: true, ver: (m) => km(m.odometro) },
        { campo: 'faltan_km', titulo: 'Faltan (km)', num: true, ver: (m) => km(m.faltan_km) }, { campo: 'faltan_dias', titulo: 'Faltan (días)', num: true }]} />
    </>
  )
}
