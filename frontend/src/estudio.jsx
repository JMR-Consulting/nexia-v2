// D-216: estudio contable · panel de declaraciones del mes, clientes, tareas y calendario de vencimientos de SUNAT
import { useState } from 'react'
import { api, periodoActual, soles } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const ESTADO = { vencida: 'Vencida', por_vencer: 'Por vencer', pendiente: 'Pendiente', presentada_tarde: 'Presentada fuera de plazo', presentada: 'Presentada',
  sin_cronograma: 'Sin cronograma', hecha: 'Hecha' }
const COLOR = { vencida: 'var(--rojo, #b42318)', por_vencer: 'var(--ambar, #b54708)', presentada_tarde: 'var(--ambar, #b54708)', presentada: 'var(--verde, #067647)', hecha: 'var(--verde, #067647)' }
const OBLIGACION = { igv_renta: 'PDT 621 IGV-Renta', plame: 'PLAME', registros: 'Registros electrónicos (RVIE y RCE)' }
const REGIMEN = { general: 'General', mype: 'MYPE Tributario', especial: 'Especial', nrus: 'Nuevo RUS' }
const Estado = ({ e }) => <b style={{ color: COLOR[e] }}>{ESTADO[e] || e}</b>
const hoy = () => new Date().toISOString().slice(0, 10)
const mesAnterior = (p) => { const [a, m] = p.split('-').map(Number); return m === 1 ? `${a - 1}-12` : `${a}-${String(m - 1).padStart(2, '0')}` }

function Presentar({ x, alGuardar, alCancelar }) {
  const [f, setF] = useState({ presentada: hoy(), numero_orden: '', pagado: '0.00' })
  const [err, setErr] = useState(null)
  const [p, setP] = useState({ vence: '', base_legal: '' })
  const prorrogar = async () => {
    setErr(null)
    try { await api(`/estudio/clientes/${x.cliente_id}/prorroga`, { metodo: 'PUT', cuerpo: { obligacion: x.obligacion, periodo: x.periodo, ...p } }); alGuardar() } catch (ex) { setErr(ex) }
  }
  const enviar = async (ev) => {
    ev.preventDefault(); setErr(null)
    try { await api(`/estudio/clientes/${x.cliente_id}/declaraciones`, { metodo: 'POST', cuerpo: { obligacion: x.obligacion, periodo: x.periodo, ...f } }); alGuardar() } catch (ex) { setErr(ex) }
  }
  return (
    <form className="tarjeta" onSubmit={enviar}>
      <h3>{x.cliente} · {OBLIGACION[x.obligacion]} {x.periodo} · vence {x.vence || '—'}</h3>
      <Error error={err} />
      <div className="fila">
        <label style={{ maxWidth: 170 }}>Presentada el<input required type="date" max={hoy()} value={f.presentada} onChange={(e) => setF({ ...f, presentada: e.target.value })} /></label>
        <label style={{ maxWidth: 200 }}>N.° de orden de la constancia<input required pattern="[0-9]{6,12}" value={f.numero_orden} onChange={(e) => setF({ ...f, numero_orden: e.target.value })} /></label>
        <label style={{ maxWidth: 160 }}>Pagado (S/)<input required type="number" step="0.01" min="0" value={f.pagado} onChange={(e) => setF({ ...f, pagado: e.target.value })} /></label>
        <button>Registrar</button><button type="button" className="secundario" onClick={alCancelar}>Cancelar</button>
      </div>
      <div className="fila">
        <label style={{ maxWidth: 170 }}>Prorrogada al<input type="date" value={p.vence} onChange={(e) => setP({ ...p, vence: e.target.value })} /></label>
        <label>Base legal de la prórroga<input maxLength={200} placeholder="R.S. 051-2019/SUNAT, zona de emergencia" value={p.base_legal}
          onChange={(e) => setP({ ...p, base_legal: e.target.value })} /></label>
        <button type="button" className="secundario" disabled={!p.vence || p.base_legal.length < 5} onClick={prorrogar}>Registrar prórroga</button>
      </div>
    </form>
  )
}

export function PanelEstudio() {
  const [periodo, setPeriodo] = useState(mesAnterior(periodoActual()))
  const d = useDatos('/estudio/panel', { periodo }, [periodo])
  const [sel, setSel] = useState(null)
  const r = d.datos?.resumen || {}
  return (
    <>
      <Encabezado titulo="Panel del estudio" descripcion="Declaraciones del periodo de cada cliente contra el cronograma de SUNAT por último dígito del RUC (prórrogas incluidas)." />
      <Error error={d.error} />
      <div className="fila"><label style={{ maxWidth: 180 }}>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label></div>
      {d.datos && <div className="grilla">
        <Indicador valor={r.vencida} rotulo="Vencidas" /><Indicador valor={r.por_vencer} rotulo="Por vencer (3 días hábiles)" /><Indicador valor={r.pendiente} rotulo="Pendientes" />
        <Indicador valor={r.presentada + r.presentada_tarde} rotulo={`Presentadas (${r.presentada_tarde} fuera de plazo)`} />
        <Indicador valor={d.datos.clientes} rotulo="Clientes activos" /><Indicador valor={soles(d.datos.honorarios)} rotulo="Honorarios del mes" />
      </div>}
      {sel && <Presentar x={sel} alCancelar={() => setSel(null)} alGuardar={() => { setSel(null); d.cargar() }} />}
      <Tabla nombre={`panel-${periodo}`} filas={d.datos?.declaraciones} alClic={(x) => !x.presentada && setSel(x)} columnas={[{ campo: 'cliente', titulo: 'Cliente' }, { campo: 'ruc', titulo: 'RUC' },
        { campo: 'obligacion', titulo: 'Declaración', ver: (x) => OBLIGACION[x.obligacion] }, { campo: 'vence', titulo: 'Vence' }, { campo: 'estado', titulo: 'Estado', ver: (x) => <Estado e={x.estado} /> },
        { campo: 'presentada', titulo: 'Presentada' }, { campo: 'numero_orden', titulo: 'N.° de orden' }, { campo: 'responsable', titulo: 'Responsable' },
        { campo: 'prorroga', titulo: 'Prórroga' }]} />
      <p className="nota">Elija una declaración pendiente para registrar su presentación con el número de orden de la constancia de SUNAT.</p>
      <h3>Cobranza de honorarios</h3>
      <Tabla filas={d.datos?.cobranzas} columnas={[{ campo: 'cliente', titulo: 'Cliente' }, { campo: 'moneda', titulo: 'Moneda' },
        { campo: 'comprobantes', titulo: 'Comprobantes', num: true }, { campo: 'facturado', titulo: 'Facturado', num: true }, { campo: 'notas_credito', titulo: 'Notas de crédito', num: true },
        { campo: 'cobrado', titulo: 'Cobrado', num: true }, { campo: 'por_cobrar', titulo: 'Por cobrar', num: true },
        { campo: 'vencido', titulo: 'Vencido', num: true, ver: (x) => <b style={{ color: Number(x.vencido) > 0 ? COLOR.vencida : undefined }}>{x.vencido}</b> },
        { campo: 'detraccion_pendiente', titulo: 'Detracción por depositar', num: true }]} />
      <p className="nota">Honorarios facturados en Ventas a los clientes del estudio y cobrados en Tesorería; el vencido es al día de hoy y neto de notas de crédito.</p>
    </>
  )
}

const CLIENTE = { ruc: '', nombre: '', regimen: 'general', buen_contribuyente: false, obligaciones: ['igv_renta', 'plame'], responsable: '', honorario: '' }

function ClaveSol({ c, alGuardar, alCancelar }) {
  const [f, setF] = useState({ usuario_sol: c.usuario_sol || '', clave_sol: '' })
  const [err, setErr] = useState(null)
  const enviar = async (ev) => {
    ev.preventDefault(); setErr(null)
    try { await api(`/estudio/clientes/${c.cliente_id}/clave-sol`, { metodo: 'PUT', cuerpo: f }); alGuardar() } catch (ex) { setErr(ex) }
  }
  return (
    <form className="tarjeta" onSubmit={enviar} autoComplete="off">
      <h3>Clave SOL de {c.cliente} · {c.ruc}</h3>
      <Error error={err} />
      <div className="fila">
        <label style={{ maxWidth: 200 }}>Usuario SOL<input required pattern="[A-Za-z0-9]{3,20}" value={f.usuario_sol} onChange={(e) => setF({ ...f, usuario_sol: e.target.value })} /></label>
        <label style={{ maxWidth: 220 }}>Clave SOL<input required type="password" autoComplete="new-password" minLength={4} maxLength={60} value={f.clave_sol}
          onChange={(e) => setF({ ...f, clave_sol: e.target.value })} /></label>
        <button>Guardar cifrada</button><button type="button" className="secundario" onClick={alCancelar}>Cancelar</button>
      </div>
      <p className="nota">Se guarda cifrada con la llave del servidor y no se vuelve a mostrar. Se usará para leer el buzón SOL y la casilla de SUNAFIL del cliente.</p>
    </form>
  )
}

export function ClientesEstudio() {
  const d = useDatos('/estudio/clientes', {}, [])
  const claves = useDatos('/estudio/claves-sol', {}, [])
  const [clave, setClave] = useState(null)
  const conClave = Object.fromEntries((claves.datos || []).map((k) => [k.cliente_id, k]))
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const marcar = (o) => setF({ ...f, obligaciones: f.obligaciones.includes(o) ? f.obligaciones.filter((x) => x !== o) : [...f.obligaciones, o] })
  const enviar = async (ev) => {
    ev.preventDefault(); setErr(null)
    const cuerpo = Object.fromEntries(Object.entries(f).filter(([k, v]) => v !== '' && k !== 'id' && !(f.id && ['ruc', 'nombre'].includes(k))))
    try { await api(f.id ? `/estudio/clientes/${f.id}` : '/estudio/clientes', { metodo: f.id ? 'PUT' : 'POST', cuerpo }); setF(null); d.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Clientes del estudio" descripcion="Régimen, obligaciones mensuales, responsable y honorario de cada cliente.">
        {!f && <button onClick={() => setF({ ...CLIENTE })}>Nuevo cliente</button>}
      </Encabezado>
      <Error error={d.error} />
      {f && <form className="tarjeta" onSubmit={enviar}>
        <Error error={err} />
        <div className="fila">
          {!f.id && <label style={{ maxWidth: 160 }}>RUC<input required pattern="(10|15|17|20)[0-9]{9}" value={f.ruc} onChange={(e) => setF({ ...f, ruc: e.target.value })} /></label>}
          {!f.id && <label>Razón social (si es nuevo)<input maxLength={200} value={f.nombre} onChange={(e) => setF({ ...f, nombre: e.target.value })} /></label>}
          <label style={{ maxWidth: 180 }}>Régimen<select value={f.regimen} onChange={(e) => setF({ ...f, regimen: e.target.value })}>
            {Object.entries(REGIMEN).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          <label style={{ maxWidth: 160 }}>Buen contribuyente<input type="checkbox" checked={f.buen_contribuyente} onChange={(e) => setF({ ...f, buen_contribuyente: e.target.checked })} /></label>
        </div>
        <div className="fila">
          {Object.entries(OBLIGACION).map(([k, v]) => <label key={k} style={{ maxWidth: 170 }}>{v}<input type="checkbox" checked={f.obligaciones.includes(k)} onChange={() => marcar(k)} /></label>)}
          <label>Responsable (correo del usuario)<input type="email" value={f.responsable || ''} onChange={(e) => setF({ ...f, responsable: e.target.value })} /></label>
          <label style={{ maxWidth: 160 }}>Honorario mensual (S/)<input type="number" step="0.01" min="0.01" value={f.honorario || ''} onChange={(e) => setF({ ...f, honorario: e.target.value })} /></label>
          {f.id && <label style={{ maxWidth: 100 }}>Activo<input type="checkbox" checked={f.activo} onChange={(e) => setF({ ...f, activo: e.target.checked })} /></label>}
        </div>
        <div className="fila"><button>Guardar</button><button type="button" className="secundario" onClick={() => setF(null)}>Cancelar</button></div>
      </form>}
      {clave && <ClaveSol c={clave} alCancelar={() => setClave(null)} alGuardar={() => { setClave(null); claves.cargar() }} />}
      <Tabla filas={d.datos} alClic={(c) => setF({ id: c.id, regimen: c.regimen, buen_contribuyente: c.buen_contribuyente, obligaciones: c.obligaciones, responsable: c.responsable || '',
        honorario: c.honorario || '', activo: c.activo })} columnas={[{ campo: 'nombre', titulo: 'Cliente' }, { campo: 'ruc', titulo: 'RUC' },
        { campo: 'regimen', titulo: 'Régimen', ver: (c) => REGIMEN[c.regimen] + (c.buen_contribuyente ? ' · buen contribuyente' : '') },
        { campo: 'obligaciones', titulo: 'Declara', ver: (c) => c.obligaciones.map((o) => OBLIGACION[o]).join(', ') }, { campo: 'responsable_nombre', titulo: 'Responsable' },
        { campo: 'honorario', titulo: 'Honorario', num: true, ver: (c) => c.honorario ? soles(c.honorario) : '' }, { campo: 'activo', titulo: 'Activo', ver: (c) => (c.activo ? 'Sí' : 'No') },
        { campo: 'id', titulo: 'Clave SOL', ver: (c) => conClave[c.id] && <button className="secundario" onClick={(e) => { e.stopPropagation(); setClave(conClave[c.id]) }}>
          {conClave[c.id].configurada ? `Registrada · ${conClave[c.id].usuario_sol}` : 'Registrar'}</button> }]} />
    </>
  )
}

export function TareasEstudio() {
  const [estado, setEstado] = useState('pendiente')
  const d = useDatos('/estudio/tareas', estado ? { estado } : {}, [estado])
  const clientes = useDatos('/estudio/clientes', { activo: true }, []).datos || []
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const enviar = async (ev) => {
    ev.preventDefault(); setErr(null)
    try { await api('/estudio/tareas', { metodo: 'POST', cuerpo: Object.fromEntries(Object.entries(f).filter(([, v]) => v !== '')) }); setF(null); d.cargar() } catch (ex) { setErr(ex) }
  }
  const hecha = async (t) => { setErr(null); try { await api(`/estudio/tareas/${t.id}/hecha`, { metodo: 'POST' }); d.cargar() } catch (ex) { setErr(ex) } }
  return (
    <>
      <Encabezado titulo="Tareas del estudio" descripcion="Encargos del equipo por cliente, con responsable y fecha.">
        {!f && <button onClick={() => setF({ titulo: '', detalle: '', cliente_id: '', responsable: '', vence: hoy() })}>Nueva tarea</button>}
      </Encabezado>
      <Error error={d.error || err} />
      {f && <form className="tarjeta" onSubmit={enviar}><div className="fila">
        <label>Tarea<input required minLength={3} maxLength={120} value={f.titulo} onChange={(e) => setF({ ...f, titulo: e.target.value })} /></label>
        <label>Cliente<select value={f.cliente_id} onChange={(e) => setF({ ...f, cliente_id: e.target.value })}><option value="">— del estudio —</option>
          {clientes.map((c) => <option key={c.id} value={c.id}>{c.nombre}</option>)}</select></label>
        <label>Responsable (correo)<input required type="email" value={f.responsable} onChange={(e) => setF({ ...f, responsable: e.target.value })} /></label>
        <label style={{ maxWidth: 170 }}>Vence<input required type="date" value={f.vence} onChange={(e) => setF({ ...f, vence: e.target.value })} /></label>
      </div><div className="fila"><label>Detalle<input maxLength={1000} value={f.detalle} onChange={(e) => setF({ ...f, detalle: e.target.value })} /></label>
        <button>Guardar</button><button type="button" className="secundario" onClick={() => setF(null)}>Cancelar</button></div></form>}
      <div className="fila"><label style={{ maxWidth: 200 }}>Ver<select value={estado} onChange={(e) => setEstado(e.target.value)}><option value="pendiente">Pendientes</option>
        <option value="hecha">Hechas</option><option value="">Todas</option></select></label></div>
      <Tabla filas={d.datos} columnas={[{ campo: 'vence', titulo: 'Vence' }, { campo: 'titulo', titulo: 'Tarea' }, { campo: 'cliente', titulo: 'Cliente' },
        { campo: 'responsable_nombre', titulo: 'Responsable' }, { campo: 'estado', titulo: 'Estado', ver: (t) => <Estado e={t.estado === 'pendiente' && t.vence < hoy() ? 'vencida' : t.estado} /> },
        { campo: 'id', titulo: '', ver: (t) => t.estado === 'pendiente' && <button className="secundario" onClick={() => hecha(t)}>Marcar hecha</button> }]} />
    </>
  )
}

export function CalendarioEstudio() {
  const [mes, setMes] = useState(periodoActual())
  const d = useDatos('/estudio/calendario', { mes }, [mes])
  return (
    <>
      <Encabezado titulo="Calendario del estudio" descripcion="Vencimientos de SUNAT de cada cliente y tareas del equipo, día por día." />
      <Error error={d.error} />
      <div className="fila"><label style={{ maxWidth: 180 }}>Mes<input type="month" value={mes} onChange={(e) => setMes(e.target.value)} /></label></div>
      <Tabla filas={d.datos} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'tipo', titulo: 'Tipo', ver: (x) => (x.tipo === 'tarea' ? 'Tarea' : 'Declaración') },
        { campo: 'cliente', titulo: 'Cliente' }, { campo: 'detalle', titulo: 'Detalle' }, { campo: 'responsable', titulo: 'Responsable' },
        { campo: 'estado', titulo: 'Estado', ver: (x) => <Estado e={x.estado} /> }]} />
    </>
  )
}

// D-256: avisos de vencimiento por correo y por WhatsApp (un solo número de NEX.IA para todos los estudios, P-103)
const TIPO_AVISO = { por_vencer: 'Por vencer', vence_hoy: 'Vence hoy', vencida: 'Vencida' }

export function AvisosEstudio() {
  const conf = useDatos('/estudio/avisos/configuracion', null, [])
  const hoy = useDatos('/estudio/avisos', null, [])
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(false)
  const [ocupado, setOcupado] = useState(false)
  const c = f ?? (conf.datos && { ...conf.datos, correos: conf.datos.correos_generales.join(', '), telefonos: conf.datos.telefonos.map(({ responsable, telefono }) => ({ responsable, telefono })) })
  const guardar = async (e) => {
    e.preventDefault(); setErr(null); setOk(false); setOcupado(true)
    try {
      await api('/estudio/avisos/configuracion', { metodo: 'PUT', cuerpo: { por_correo: c.por_correo, por_whatsapp: c.por_whatsapp,
        correos_generales: c.correos.split(',').map((x) => x.trim()).filter(Boolean), telefonos: c.telefonos } })
      setF(null); conf.cargar(); hoy.cargar(); setOk(true)
    } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  const setT = (i, k) => (e) => setF({ ...c, telefonos: c.telefonos.map((x, j) => (j === i ? { ...x, [k]: e.target.value } : x)) })
  return (
    <>
      <Encabezado titulo="Avisos de vencimiento" descripcion="Cada día NEX.IA avisa a cada responsable las declaraciones de sus clientes que vencen en tres días hábiles o menos, las que vencen hoy (alerta) y las vencidas sin presentar. Por correo desde la cuenta de alertas de NEX.IA y por WhatsApp desde el número de NEX.IA. Las de clientes sin responsable van a los correos generales. Cada aviso se envía una sola vez." />
      <Error error={conf.error || hoy.error || err} />
      {ok && <div className="aviso">Guardado.</div>}
      {c && <form onSubmit={guardar}>
        <div className="fila">
          <label><input type="checkbox" checked={c.por_correo} onChange={(e) => setF({ ...c, por_correo: e.target.checked })} /> Avisar por correo</label>
          <label><input type="checkbox" checked={c.por_whatsapp} onChange={(e) => setF({ ...c, por_whatsapp: e.target.checked })} /> Avisar por WhatsApp</label>
          <label style={{ minWidth: 320 }}>Correos generales (separados por coma)<input value={c.correos} onChange={(e) => setF({ ...c, correos: e.target.value })} /></label>
        </div>
        <h3 className="titulo-bloque">WhatsApp de los responsables</h3>
        <Tabla filas={c.telefonos.map((x, i) => ({ ...x, i }))} columnas={[
          { campo: 'responsable', titulo: 'Correo del responsable', ver: (x) => <input type="email" value={x.responsable} onChange={setT(x.i, 'responsable')} /> },
          { campo: 'telefono', titulo: 'WhatsApp (código de país y número, sin +)', ver: (x) => <input inputMode="numeric" pattern="[1-9][0-9]{7,14}" placeholder="51987654321" value={x.telefono} onChange={setT(x.i, 'telefono')} /> },
          { campo: 'quitar', titulo: '', ver: (x) => <button type="button" className="secundario" onClick={() => setF({ ...c, telefonos: c.telefonos.filter((_, j) => j !== x.i) })}>Quitar</button> }]} />
        <div className="fila">
          <button type="button" className="secundario" onClick={() => setF({ ...c, telefonos: [...c.telefonos, { responsable: '', telefono: '51' }] })}>Agregar número</button>
          <button disabled={ocupado}>Guardar configuración</button>
        </div>
      </form>}
      <h3 className="titulo-bloque">Avisos de hoy</h3>
      {hoy.datos && !hoy.datos.destinatarios.length && <p className="nota">No hay declaraciones por vencer ni vencidas para avisar hoy.</p>}
      {hoy.datos?.destinatarios.map((d) => (
        <div key={`${d.canal}-${d.destinatario}`}>
          <p><b>{d.canal === 'correo' ? 'Correo' : 'WhatsApp'} · {d.destinatario}</b></p>
          <Tabla filas={d.avisos} columnas={[{ campo: 'cliente', titulo: 'Cliente' }, { campo: 'obligacion', titulo: 'Obligación', ver: (a) => (a.obligacion === 'plame' ? 'PLAME' : 'IGV-Renta') },
            { campo: 'periodo', titulo: 'Periodo' }, { campo: 'vence', titulo: 'Vence' }, { campo: 'tipo', titulo: 'Aviso', ver: (a) => TIPO_AVISO[a.tipo] },
            { campo: 'enviado', titulo: 'Estado', ver: (a) => (a.enviado ? 'Enviado' : 'Por enviar') }]} />
        </div>))}
    </>
  )
}
