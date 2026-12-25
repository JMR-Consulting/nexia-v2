import { useEffect, useState } from 'react'
import { api, descargar, periodoActual, soles, hoyLocal } from './api.js'
import { Encabezado, Error, Etiqueta, Tabla, useDatos } from './comunes.jsx'

export function Tablero({ sesion }) {
  const [periodo, setPeriodo] = useState(periodoActual())
  const { datos, error } = useDatos('/tablero', { periodo }, [periodo])
  const activo = (m) => sesion.modulos.some((x) => x.codigo === m && x.habilitado)
  const ind = (rotulo, valor, alerta) => <div className={`tarjeta indicador ${alerta ? 'alerta' : ''}`}><div className="valor">{valor ?? '—'}</div><div className="rotulo">{rotulo}</div></div>
  const accesos = [['ventas', 'venta-nueva', 'Registrar venta', 'Factura, boleta o nota emitida'], ['compras', 'compra-nueva', 'Registrar compra', 'Comprobante del proveedor'],
    ['almacenes', 'existencias', 'Ver existencias', 'Stock valorizado por almacén'], ['costos', 'ordenes', 'Órdenes y proyectos', 'Costo acumulado por orden'],
    ['contabilidad', 'asientos', 'Asientos', 'Revisar y registrar asientos'], ['contabilidad', 'balance', 'Balance de comprobación', 'Saldos del periodo']].filter(([m]) => activo(m))
  return (
    <>
      <Encabezado titulo={`Hola, ${sesion.usuario.nombre.split(' ')[0]}`} descripcion={`${sesion.empresa.razon_social} · resumen del periodo y accesos directos a lo que más se usa.`}>
        <label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
      </Encabezado>
      <Error error={error} />
      {datos && (
        <div className="grilla">
          {ind('Asientos contabilizados', datos.asientos_periodo)}
          {ind('Documentos del periodo', datos.documentos_periodo)}
          {ind('Clientes y proveedores', datos.terceros)}
          {ind('Periodos contables abiertos', datos.periodos_abiertos)}
          {ind('Eventos pendientes o con error', datos.eventos_pendientes, datos.eventos_pendientes > 0)}
          {ind('Diferencias de conciliación', datos.diferencias_conciliacion, datos.diferencias_conciliacion > 0)}
        </div>
      )}
      <h3>Accesos directos</h3>
      <div className="accesos">{accesos.map(([, r, t, d]) => <a key={r} className="tarjeta acceso-directo" href={`#/${r}`}><b>{t}</b><span>{d}</span></a>)}</div>
      <div className="tarjeta">
        <h3 className="titulo-bloque">Módulos contratados</h3>
        <div>{sesion.modulos.filter((m) => m.capa === 'modulo' && m.habilitado).map((m) => <span key={m.codigo} className="etiqueta confirmado" style={{ marginRight: 6 }}>{m.nombre}</span>)}</div>
        <p className="nota" style={{ margin: '10px 0 0' }}>Núcleo y plataforma siempre activos. Los módulos no contratados no aparecen en el menú.</p>
      </div>
    </>
  )
}

// D-095: estado y condición del RUC según el padrón de SUNAT cargado; se avisa si no está ACTIVO o HABIDO
const observado = (estado, condicion) => estado !== 'ACTIVO' || condicion !== 'HABIDO'
const fechaPe = (iso) => (iso ? iso.split('-').reverse().join('/') : '')

function EstadoSunat({ t }) {
  if (t.tipo_documento !== '6') return null
  if (!t.sunat_estado) return <span className="etiqueta">No figura en el padrón</span>
  return <span title={t.aviso_sunat || ''} className={`etiqueta ${t.aviso_sunat ? 'observado' : 'habido'}`}>{t.sunat_estado} · {t.sunat_condicion}</span>
}

function ConsultaSunat({ form, setForm }) {
  const [sunat, setSunat] = useState(null)
  const ruc = form.tipo_documento === '6' && /^[0-9]{11}$/.test(form.numero_documento) ? form.numero_documento : null
  useEffect(() => {
    setSunat(null)
    if (!ruc) return
    let vigente = true
    api(`/sunat/ruc/${ruc}`).then((d) => {
      if (!vigente) return
      setSunat({ datos: d })
      if (!form.id) setForm((f) => (f.nombre ? f : { ...f, nombre: d.razon_social }))
    }).catch((ex) => vigente && setSunat({ error: ex }))
    return () => { vigente = false }
  }, [ruc])
  if (!ruc || !sunat) return null
  if (sunat.error) {
    const texto = sunat.error.estado === 404
      ? 'El RUC no figura en el padrón de SUNAT cargado: puede ser un RUC muy reciente o el padrón no está actualizado. Verifíquelo en la consulta RUC de SUNAT.'
      : sunat.error.message
    return <div className="aviso">{texto}</div>
  }
  const d = sunat.datos
  return (
    <div className={`aviso ${observado(d.estado, d.condicion) ? 'grave' : 'conforme'}`}>
      <b>SUNAT</b> (padrón al {fechaPe(d.padron_al)}): {d.razon_social} · <b>{d.estado}</b> · <b>{d.condicion}</b>
      {d.direccion && <> · {d.direccion}</>}
      {observado(d.estado, d.condicion) && <div>Contribuyente con RUC no activo o domicilio no habido: verifique antes de registrar operaciones con él.</div>}
      {form.nombre !== d.razon_social && <div><button type="button" className="secundario" onClick={() => setForm((f) => ({ ...f, nombre: d.razon_social }))}>Usar la razón social de SUNAT</button></div>}
    </div>
  )
}

export function Terceros() {
  const [buscar, setBuscar] = useState('')
  const { datos, error, cargar } = useDatos('/terceros', { buscar }, [buscar])
  const vacio = { tipo_documento: '6', numero_documento: '', nombre: '', es_cliente: false, es_proveedor: false, es_trabajador: false, es_taller: false }
  const [form, setForm] = useState(null)
  const [errForm, setErrForm] = useState(null)
  const guardar = async (e) => {
    e.preventDefault(); setErrForm(null)
    try {
      if (form.id) {
        const { nombre, es_cliente, es_proveedor, es_trabajador, es_taller } = form
        await api(`/terceros/${form.id}`, { metodo: 'PUT', cuerpo: { nombre, es_cliente, es_proveedor, es_trabajador, es_taller } })
      } else {
        const { id, sunat_estado, sunat_condicion, aviso_sunat, ...cuerpo } = form
        await api('/terceros', { metodo: 'POST', cuerpo })
      }
      setForm(null); cargar()
    } catch (ex) { setErrForm(ex) }
  }
  const casilla = (campo, rotulo) => <label key={campo} style={{ display: 'flex', gap: 6, alignItems: 'center' }}><input type="checkbox" checked={form[campo]} onChange={(e) => setForm({ ...form, [campo]: e.target.checked })} />{rotulo}</label>
  const roles = (t) => ['es_cliente', 'es_proveedor', 'es_trabajador', 'es_taller'].filter((k) => t[k]).map((k) => k.slice(3)).join(', ')
  return (
    <>
      <h2>Terceros</h2>
      <div className="fila">
        <label>Buscar<input value={buscar} onChange={(e) => setBuscar(e.target.value)} placeholder="Nombre o documento" /></label>
        <button onClick={() => setForm(vacio)}>Nuevo tercero</button>
      </div>
      {form && (
        <form className="tarjeta" onSubmit={guardar} style={{ marginBottom: 16 }}>
          <Error error={errForm} />
          <div className="fila">
            <label>Tipo<select disabled={!!form.id} value={form.tipo_documento} onChange={(e) => setForm({ ...form, tipo_documento: e.target.value })}>
              <option value="6">6 · RUC</option><option value="1">1 · DNI</option><option value="4">4 · Carné de extranjería</option><option value="7">7 · Pasaporte</option><option value="0">0 · Exterior</option><option value="A">A · Cédula diplomática</option></select></label>
            <label>Número<input disabled={!!form.id} value={form.numero_documento} onChange={(e) => setForm({ ...form, numero_documento: e.target.value })} required /></label>
            <label style={{ flex: 1 }}>Nombre o razón social<input value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} required /></label>
          </div>
          <ConsultaSunat form={form} setForm={setForm} />
          <div className="fila">{[casilla('es_cliente', 'Cliente'), casilla('es_proveedor', 'Proveedor'), casilla('es_trabajador', 'Trabajador'), casilla('es_taller', 'Taller')]}</div>
          <div className="fila"><button>Guardar</button><button type="button" className="secundario" onClick={() => setForm(null)}>Cancelar</button></div>
        </form>
      )}
      <Error error={error} />
      <Tabla filas={datos} alClic={(t) => setForm(t)} columnas={[{ campo: 'tipo_documento', titulo: 'Tipo' }, { campo: 'numero_documento', titulo: 'Documento' },
        { campo: 'nombre', titulo: 'Nombre' }, { campo: 'roles', titulo: 'Rol', ver: roles }, { campo: 'sunat', titulo: 'SUNAT', ver: (t) => <EstadoSunat t={t} /> }]} />
    </>
  )
}

// campos: [{ campo, titulo, tipo: 'texto' | 'opciones' | 'casilla', opciones: [[valor, texto]], alta: true si solo se fija al crear, requerido }]
export function Maestro({ nombre, titulo, columnas, campos, nota }) {
  const { datos, error, cargar } = useDatos(`/maestros/${nombre}`, null, [nombre])
  const [form, setForm] = useState(null)
  const [errForm, setErrForm] = useState(null)
  const visibles = (campos || []).filter((f) => !form?.id || !f.alta)
  const nuevo = () => setForm(Object.fromEntries((campos || []).map((f) => [f.campo, f.tipo === 'casilla' ? false : (f.defecto ?? '')])))
  const editar = (fila) => setForm(Object.fromEntries([['id', fila.id], ...campos.filter((f) => !f.alta).map((f) => [f.campo, fila[f.campo] ?? ''])]))
  const guardar = async (e) => {
    e.preventDefault(); setErrForm(null)
    const { id, ...resto } = form
    const cuerpo = Object.fromEntries(Object.entries(resto).map(([k, v]) => [k, v === '' ? null : v]).filter(([k, v]) => v !== null || !campos.find((f) => f.campo === k)?.requerido))
    try {
      await api(id ? `/maestros/${nombre}/${id}` : `/maestros/${nombre}`, { metodo: id ? 'PUT' : 'POST', cuerpo })
      setForm(null); cargar()
    } catch (ex) { setErrForm(ex) }
  }
  const control = (f) => {
    const v = form[f.campo]
    const cambiar = (x) => setForm({ ...form, [f.campo]: x })
    if (f.tipo === 'casilla') return <label key={f.campo} style={{ display: 'flex', gap: 6, alignItems: 'center' }}><input type="checkbox" checked={!!v} onChange={(e) => cambiar(e.target.checked)} />{f.titulo}</label>
    if (f.tipo === 'opciones') return <label key={f.campo}>{f.titulo}<select value={v} required={f.requerido} onChange={(e) => cambiar(e.target.value)}>{!f.requerido && <option value="">—</option>}{f.requerido && <option value="" disabled>— elegir —</option>}{f.opciones.map(([o, t]) => <option key={o} value={o}>{t}</option>)}</select></label>
    return <label key={f.campo} style={f.ancho ? { flex: 1 } : undefined}>{f.titulo}<input value={v} required={f.requerido} placeholder={f.ejemplo} pattern={f.patron} onChange={(e) => cambiar(e.target.value)} /></label>
  }
  const cols = campos ? [...columnas, { campo: 'editar', titulo: '', ver: (fila) => <button className="secundario" onClick={() => editar(fila)}>Editar</button> }] : columnas
  return (
    <>
      <h2>{titulo}</h2>
      {nota && <p className="nota">{nota}</p>}
      {campos && !form && <div className="fila"><button onClick={nuevo}>Nuevo</button></div>}
      {form && (
        <form className="tarjeta" onSubmit={guardar} style={{ marginBottom: 16 }}>
          <Error error={errForm} />
          <div className="fila">{visibles.map(control)}</div>
          <div className="fila"><button>{form.id ? 'Guardar cambios' : 'Guardar'}</button><button type="button" className="secundario" onClick={() => setForm(null)}>Cancelar</button></div>
        </form>
      )}
      <Error error={error} /><Tabla filas={datos} columnas={cols} />
    </>
  )
}

export function PlanCuentas() {
  const { datos, error, cargar } = useDatos('/contabilidad/cuentas', null, [])
  const [form, setForm] = useState(null)
  const [errForm, setErrForm] = useState(null)
  const guardar = async (e) => {
    e.preventDefault(); setErrForm(null)
    try { await api('/contabilidad/cuentas', { metodo: 'POST', cuerpo: { ...form, pide_anexo: form.pide_anexo || null } }); setForm(null); cargar() } catch (ex) { setErrForm(ex) }
  }
  return (
    <>
      <h2>Plan de cuentas</h2>
      <div className="fila"><button onClick={() => setForm({ codigo: '', nombre: '', naturaleza: 'deudora', pide_anexo: '', pide_centro_costo: false })}>Nueva cuenta</button></div>
      {form && (
        <form className="tarjeta" onSubmit={guardar} style={{ marginBottom: 16 }}>
          <Error error={errForm} />
          <div className="fila">
            <label>Código<input value={form.codigo} onChange={(e) => setForm({ ...form, codigo: e.target.value })} pattern="[0-9]{2,6}" required /></label>
            <label style={{ flex: 1 }}>Nombre<input value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} required /></label>
            <label>Naturaleza<select value={form.naturaleza} onChange={(e) => setForm({ ...form, naturaleza: e.target.value })}><option>deudora</option><option>acreedora</option></select></label>
            <label>Anexo<select value={form.pide_anexo} onChange={(e) => setForm({ ...form, pide_anexo: e.target.value })}><option value="">—</option><option>tercero</option><option>objeto_costo</option><option>trabajador</option><option>documento</option></select></label>
            <label style={{ display: 'flex', gap: 6, alignItems: 'center' }}><input type="checkbox" checked={form.pide_centro_costo} onChange={(e) => setForm({ ...form, pide_centro_costo: e.target.checked })} />Centro de costo</label>
          </div>
          <div className="fila"><button>Guardar</button><button type="button" className="secundario" onClick={() => setForm(null)}>Cancelar</button></div>
        </form>
      )}
      <Error error={error} />
      <Tabla filas={datos} columnas={[{ campo: 'codigo', titulo: 'Cuenta', ver: (c) => c.imputable ? c.codigo : <b>{c.codigo}</b> },
        { campo: 'nombre', titulo: 'Nombre', ver: (c) => <span style={{ paddingLeft: (c.nivel - 2) * 12 }}>{c.imputable ? c.nombre : <b>{c.nombre}</b>}</span> },
        { campo: 'naturaleza', titulo: 'Naturaleza' }, { campo: 'pide_anexo', titulo: 'Anexo' }, { campo: 'cc', titulo: 'C. costo', ver: (c) => (c.pide_centro_costo ? 'sí' : '') },
        { campo: 'mov', titulo: 'Movimiento', ver: (c) => (c.imputable ? 'sí' : 'agrupa') },
        { campo: 'cif_fijo', titulo: 'CIF', ver: (c) => (c.imputable && c.codigo.startsWith('6') && !c.codigo.startsWith('69')
          ? <button type="button" className="secundario" title="En un centro CIF: fijo (alquiler, depreciación, supervisión) o variable" onClick={async () => { await api(`/contabilidad/cuentas/${c.codigo}/cif`, { metodo: 'PUT', cuerpo: { cif_fijo: !c.cif_fijo } }); cargar() }}>{c.cif_fijo ? 'Fijo' : 'Variable'}</button> : '') }]} />
    </>
  )
}

export function Periodos() {
  const { datos, error, cargar } = useDatos('/contabilidad/periodos', null, [])
  const [nuevo, setNuevo] = useState('')
  const [err, setErr] = useState(null)
  const accion = async (f) => { setErr(null); try { await f(); cargar() } catch (ex) { setErr(ex) } }
  return (
    <>
      <h2>Periodos contables</h2>
      <div className="fila">
        <label>Nuevo periodo<input type="month" value={nuevo} onChange={(e) => setNuevo(e.target.value)} /></label>
        <button disabled={!nuevo} onClick={() => accion(() => api('/contabilidad/periodos', { metodo: 'POST', cuerpo: { periodo: nuevo } }))}>Crear</button>
      </div>
      <Error error={err || error} />
      <Tabla filas={datos} columnas={[{ campo: 'periodo', titulo: 'Periodo' }, { campo: 'estado', titulo: 'Estado', ver: (p) => <Etiqueta valor={p.estado} /> },
        { campo: 'acc', titulo: '', ver: (p) => p.estado === 'abierto' && <button className="secundario" onClick={() => window.confirm(`¿Cerrar ${p.periodo}? Un periodo cerrado solo se reabre con aprobación.`) && accion(() => api(`/contabilidad/periodos/${p.periodo}/cierre`, { metodo: 'POST' }))}>Cerrar</button> }]} />
    </>
  )
}

export function Asientos({ ir }) {
  const [periodo, setPeriodo] = useState(periodoActual())
  const { datos, error } = useDatos('/contabilidad/asientos', { periodo }, [periodo])
  return (
    <>
      <h2>Asientos</h2>
      <div className="fila"><label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label><button onClick={() => ir('asiento-nuevo')}>Nuevo asiento manual</button></div>
      <Error error={error} />
      <Tabla filas={datos} alClic={(a) => ir(`asiento/${a.id}`)} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'doc', titulo: 'Documento', ver: (a) => `${a.serie ?? ''}-${a.numero ?? ''}` },
        { campo: 'glosa', titulo: 'Glosa' }, { campo: 'origen', titulo: 'Origen' }, { campo: 'estado', titulo: 'Estado', ver: (a) => <Etiqueta valor={a.estado} /> },
        { campo: 'total', titulo: 'Importe', num: true, ver: (a) => soles(a.total) }]} />
    </>
  )
}

// P-58: el anexo se elige por nombre o documento (terceros y trabajadores) o por código (órdenes y objetos de costo), no por su identificador
function SelectorAnexo({ tipo, valor, objetos, alElegir }) {
  const [texto, setTexto] = useState('')
  const [uid] = useState(() => Math.random().toString(36).slice(2))
  const persona = tipo === 'tercero' || tipo === 'trabajador'
  const lista = useDatos(persona && texto.length >= 2 ? '/terceros' : null, { buscar: texto, limite: 20 }, [texto, persona]).datos || []
  if (tipo === 'objeto_costo') {
    return <select value={valor} onChange={(e) => alElegir(e.target.value)} style={{ width: 200 }}><option value="">—</option>
      {objetos.map((o) => <option key={o.id} value={o.id}>{o.codigo} · {o.nombre}</option>)}</select>
  }
  if (!persona) return <input value={valor} onChange={(e) => alElegir(e.target.value)} placeholder="id del documento" style={{ width: 200 }} />
  const elegido = lista.find((t) => t.id === valor)
  return (
    <>
      <input list={`anexo-${uid}`} value={texto} placeholder={tipo === 'trabajador' ? 'Buscar trabajador' : 'Buscar por nombre o RUC/DNI'} style={{ width: 200 }}
        onChange={(e) => { const v = e.target.value; setTexto(v); const t = lista.find((x) => `${x.numero_documento} · ${x.nombre}` === v); alElegir(t ? t.id : '') }} />
      <datalist id={`anexo-${uid}`}>{lista.map((t) => <option key={t.id} value={`${t.numero_documento} · ${t.nombre}`} />)}</datalist>
      {valor && !elegido && texto && <span className="nota">elija de la lista</span>}
    </>
  )
}

export function AsientoNuevo({ ir }) {
  const hoy = hoyLocal()
  const [cab, setCab] = useState({ fecha: hoy, glosa: '' })
  const linea = () => ({ cuenta: '', cargo: '', abono: '', centro_costo: '', anexo_tipo: '', anexo_id: '' })
  const [lineas, setLineas] = useState([linea(), linea()])
  const [error, setError] = useState(null)
  const cuentas = useDatos('/contabilidad/cuentas', null, []).datos || []
  const imputables = cuentas.filter((c) => c.imputable && c.activa)
  const objetos = useDatos('/costos/objetos', { estado: 'abierto' }, []).datos || []
  const tc = lineas.reduce((s, l) => s + Number(l.cargo || 0), 0), ta = lineas.reduce((s, l) => s + Number(l.abono || 0), 0)
  const cambiar = (i, campo, v) => setLineas(lineas.map((l, j) => (j === i ? { ...l, [campo]: v } : l)))
  const guardar = async () => {
    setError(null)
    const cuerpo = { ...cab, lineas: lineas.filter((l) => l.cuenta).map((l) => ({ cuenta: l.cuenta, ...(Number(l.cargo) > 0 ? { cargo: Number(l.cargo).toFixed(2) } : { abono: Number(l.abono || 0).toFixed(2) }),
      ...(l.centro_costo ? { centro_costo: l.centro_costo } : {}), ...(l.anexo_tipo && l.anexo_id ? { anexo_tipo: l.anexo_tipo, anexo_id: l.anexo_id } : {}) })) }
    try { const a = await api('/contabilidad/asientos', { metodo: 'POST', cuerpo, cabeceras: { 'Idempotency-Key': crypto.randomUUID() } }); ir(`asiento/${a.id}`) } catch (ex) { setError(ex) }
  }
  return (
    <>
      <h2>Nuevo asiento manual</h2>
      <Error error={error} />
      <div className="fila">
        <label>Fecha<input type="date" value={cab.fecha} onChange={(e) => setCab({ ...cab, fecha: e.target.value })} /></label>
        <label style={{ flex: 1 }}>Glosa<input value={cab.glosa} onChange={(e) => setCab({ ...cab, glosa: e.target.value })} /></label>
      </div>
      <datalist id="cuentas">{imputables.map((c) => <option key={c.codigo} value={c.codigo}>{c.nombre}</option>)}</datalist>
      <table>
        <thead><tr><th>Cuenta</th><th>Nombre</th><th className="n">Cargo</th><th className="n">Abono</th><th>C. costo</th><th>Anexo</th><th></th></tr></thead>
        <tbody>
          {lineas.map((l, i) => {
            const c = cuentas.find((x) => x.codigo === l.cuenta)
            return (
              <tr key={i}>
                <td><input list="cuentas" value={l.cuenta} onChange={(e) => cambiar(i, 'cuenta', e.target.value)} style={{ width: 90 }} /></td>
                <td>{c?.nombre}</td>
                <td className="n"><input type="number" step="0.01" min="0" value={l.cargo} onChange={(e) => cambiar(i, 'cargo', e.target.value)} style={{ width: 110 }} /></td>
                <td className="n"><input type="number" step="0.01" min="0" value={l.abono} onChange={(e) => cambiar(i, 'abono', e.target.value)} style={{ width: 110 }} /></td>
                <td>{c?.pide_centro_costo && <input value={l.centro_costo} onChange={(e) => cambiar(i, 'centro_costo', e.target.value)} style={{ width: 70 }} placeholder="PRO" />}</td>
                <td>{c?.pide_anexo && <SelectorAnexo tipo={c.pide_anexo} valor={l.anexo_id} objetos={objetos}
                  alElegir={(id) => setLineas((ls) => ls.map((x, j) => (j === i ? { ...x, anexo_id: id, anexo_tipo: c.pide_anexo } : x)))} />}</td>
                <td>{lineas.length > 2 && <button className="peligro" onClick={() => setLineas(lineas.filter((_, j) => j !== i))}>×</button>}</td>
              </tr>
            )
          })}
          <tr className="total"><td colSpan={2}>Totales {tc.toFixed(2) !== ta.toFixed(2) && <span className="etiqueta cerrado">descuadrado</span>}</td><td className="n">{soles(tc)}</td><td className="n">{soles(ta)}</td><td colSpan={3}></td></tr>
        </tbody>
      </table>
      <div className="fila" style={{ marginTop: 12 }}>
        <button className="secundario" onClick={() => setLineas([...lineas, linea()])}>Agregar línea</button>
        <button onClick={guardar} disabled={tc === 0 || tc.toFixed(2) !== ta.toFixed(2)}>Registrar y contabilizar</button>
        <button className="secundario" onClick={() => ir('asientos')}>Cancelar</button>
      </div>
    </>
  )
}

export function AsientoDetalle({ id, ir }) {
  const { datos: a, error, cargar } = useDatos(`/contabilidad/asientos/${id}`, null, [id])
  const [err, setErr] = useState(null)
  const extornar = async () => {
    const fecha = window.prompt('Fecha del extorno (AAAA-MM-DD)', hoyLocal()); if (!fecha) return
    const glosa = window.prompt('Motivo del extorno', `Extorno de ${a.glosa}`); if (!glosa) return
    setErr(null)
    try { const e = await api(`/contabilidad/asientos/${id}/extorno`, { metodo: 'POST', cuerpo: { fecha, glosa } }); ir(`asiento/${e.id}`) } catch (ex) { setErr(ex) }
  }
  if (!a) return <Error error={error} />
  return (
    <>
      <h2>Asiento {a.serie}-{a.numero} <Etiqueta valor={a.estado} /></h2>
      <Error error={err} />
      <p>{a.fecha} · {a.glosa} · origen {a.origen}{a.extorna_asiento_id && <> · extorna a <a href={`#/asiento/${a.extorna_asiento_id}`}>{a.extorna_asiento_id.slice(0, 8)}</a></>}</p>
      <Tabla filas={a.lineas} columnas={[{ campo: 'orden', titulo: '#' }, { campo: 'cuenta', titulo: 'Cuenta' }, { campo: 'nombre', titulo: 'Nombre' },
        { campo: 'centro_costo', titulo: 'C. costo' }, { campo: 'anexo', titulo: 'Anexo', ver: (l) => l.anexo || '' },
        { campo: 'cargo', titulo: 'Cargo', num: true, ver: (l) => soles(l.cargo) }, { campo: 'abono', titulo: 'Abono', num: true, ver: (l) => soles(l.abono) }]}
        total={{ nombre: 'Totales', cargo: soles(a.lineas.reduce((s, l) => s + Number(l.cargo), 0)), abono: soles(a.lineas.reduce((s, l) => s + Number(l.abono), 0)) }} />
      <div className="fila" style={{ marginTop: 12 }}>
        <button className="secundario" onClick={() => ir('asientos')}>Volver</button>
        {a.estado === 'contabilizado' && a.origen !== 'extorno' && <button className="peligro" onClick={extornar}>Extornar</button>}
        <button className="secundario" onClick={cargar}>Actualizar</button>
      </div>
    </>
  )
}

function Exportar({ ruta, params }) {
  const [err, setErr] = useState(null)
  const bajar = async (formato) => { setErr(null); try { await descargar(ruta, { ...params, formato }) } catch (ex) { setErr(ex) } }
  return <><button type="button" className="secundario" onClick={() => bajar('xlsx')}>Excel</button>
    <button type="button" className="secundario" onClick={() => bajar('pdf')}>PDF</button>{err && <Error error={err} />}</>
}

export function Diario() {
  const [periodo, setPeriodo] = useState(periodoActual())
  const { datos, error } = useDatos('/contabilidad/diario', { periodo }, [periodo])
  const t = (c) => soles((datos || []).reduce((s, l) => s + Number(l[c]), 0))
  const [ple, setPle] = useState(null)
  const [errPle, setErrPle] = useState(null)
  const [revisando, setRevisando] = useState(false)
  const validarPle = async () => {
    setRevisando(true); setErrPle(null); setPle(null)
    try { setPle(await Promise.all(['050100', '050300', '060100', '130100'].map((l) => api(`/contabilidad/ple/${periodo}/${l}/validacion`)))) } catch (ex) { setErrPle(ex) } finally { setRevisando(false) }
  }
  return (
    <>
      <h2>Libro diario</h2>
      <div className="fila"><label>Periodo<input type="month" value={periodo} onChange={(e) => { setPeriodo(e.target.value); setPle(null) }} /></label>
        <Exportar ruta="/contabilidad/diario" params={{ periodo }} />
        {/* D-192 (P-54): archivos de texto para el PLE de SUNAT */}
        {[['050100', 'PLE 5.1 Diario'], ['050300', 'PLE 5.3 Plan'], ['060100', 'PLE 6.1 Mayor'], ['130100', 'PLE 13.1 Inventario']].map(([l, t]) => (
          <button key={l} className="secundario" onClick={() => descargar(`/contabilidad/ple/${periodo}/${l}`).catch(() => {})}>{t}</button>))}
        <button className="secundario" onClick={validarPle} disabled={revisando}>{revisando ? 'Revisando…' : 'Validar PLE'}</button></div>
      <Error error={error || errPle} />
      {/* D-244: reglas del Anexo 2 antes de llevar los archivos al PLE de SUNAT */}
      {ple && <div className="tarjeta" style={{ marginBottom: 12 }}>
        {ple.map((x) => <p key={x.libro} style={{ margin: '4px 0' }}><b>{x.nombre_libro}</b> · {x.archivo} · {x.registros} registros · {x.observaciones.length
          ? <span className="error">{x.observaciones.length} observaciones</span> : 'sin observaciones: listo para el PLE'}</p>)}
        {ple.some((x) => x.observaciones.length > 0) && <Tabla filas={ple.flatMap((x) => x.observaciones.map((o) => ({ ...o, libro: x.libro })))}
          columnas={[{ campo: 'libro', titulo: 'Libro' }, { campo: 'registro', titulo: 'Registro', ver: (o) => o.registro || 'Archivo' },
            { campo: 'campo', titulo: 'Campo', ver: (o) => o.campo || '—' }, { campo: 'mensaje', titulo: 'Observación' }]} />}
      </div>}
      <Tabla filas={datos} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'comprobante', titulo: 'Comprobante' }, { campo: 'glosa', titulo: 'Glosa' }, { campo: 'cuenta', titulo: 'Cuenta' }, { campo: 'nombre', titulo: 'Denominación' },
        { campo: 'cargo', titulo: 'Cargo', num: true, ver: (l) => soles(l.cargo) }, { campo: 'abono', titulo: 'Abono', num: true, ver: (l) => soles(l.abono) }]}
        total={datos?.length ? { nombre: 'Totales', cargo: t('cargo'), abono: t('abono') } : null} />
    </>
  )
}

export function Mayor() {
  const [periodo, setPeriodo] = useState(periodoActual())
  const [cuenta, setCuenta] = useState('104101')
  const { datos, error } = useDatos('/contabilidad/mayor', { periodo, cuenta }, [periodo, cuenta])
  let saldo = Number(datos?.saldo_inicial || 0)
  const filas = (datos?.movimientos || []).map((m) => ({ ...m, saldo: (saldo += Number(m.cargo) - Number(m.abono)) }))
  return (
    <>
      <h2>Libro mayor</h2>
      <div className="fila"><label>Cuenta (2 a 6 dígitos)<input value={cuenta} onChange={(e) => setCuenta(e.target.value)} pattern="[0-9]{2,6}" /></label>
        <label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
        <Exportar ruta="/contabilidad/mayor" params={{ periodo, cuenta }} /></div>
      <Error error={error} />
      {datos && <p>Saldo inicial: <b>{soles(datos.saldo_inicial)}</b></p>}
      <Tabla filas={filas} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'comprobante', titulo: 'Comprobante' }, { campo: 'cuenta', titulo: 'Cuenta' }, { campo: 'glosa', titulo: 'Glosa' },
        { campo: 'cargo', titulo: 'Cargo', num: true, ver: (l) => soles(l.cargo) }, { campo: 'abono', titulo: 'Abono', num: true, ver: (l) => soles(l.abono) }, { campo: 'saldo', titulo: 'Saldo', num: true, ver: (l) => soles(l.saldo) }]} />
    </>
  )
}

export function Balance() {
  const [periodo, setPeriodo] = useState(periodoActual())
  const [nivel, setNivel] = useState(6)
  const { datos, error } = useDatos('/contabilidad/balance', { periodo, nivel }, [periodo, nivel])
  const t = (c) => soles((datos || []).reduce((s, l) => s + Number(l[c]), 0))
  const deudor = (x) => (Number(x.saldo_final) > 0 ? soles(x.saldo_final) : ''), acreedor = (x) => (Number(x.saldo_final) < 0 ? soles(-x.saldo_final) : '')
  return (
    <>
      <h2>Balance de comprobación</h2>
      <div className="fila"><label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
        <label>Nivel<select value={nivel} onChange={(e) => setNivel(Number(e.target.value))}>{[2, 3, 4, 5, 6].map((n) => <option key={n} value={n}>{n} dígitos</option>)}</select></label>
        <Exportar ruta="/contabilidad/balance" params={{ periodo, nivel }} /></div>
      <Error error={error} />
      <Tabla filas={datos} columnas={[{ campo: 'cuenta', titulo: 'Cuenta' }, { campo: 'nombre', titulo: 'Denominación' }, { campo: 'saldo_inicial', titulo: 'Saldo inicial', num: true, ver: (x) => soles(x.saldo_inicial) },
        { campo: 'cargos', titulo: 'Cargos', num: true, ver: (x) => soles(x.cargos) }, { campo: 'abonos', titulo: 'Abonos', num: true, ver: (x) => soles(x.abonos) },
        { campo: 'deudor', titulo: 'Saldo deudor', num: true, ver: deudor }, { campo: 'acreedor', titulo: 'Saldo acreedor', num: true, ver: acreedor }]}
        total={datos?.length ? { nombre: 'Totales', cargos: t('cargos'), abonos: t('abonos'), saldo_inicial: t('saldo_inicial'),
          deudor: soles(datos.reduce((s, x) => s + Math.max(Number(x.saldo_final), 0), 0)), acreedor: soles(datos.reduce((s, x) => s + Math.max(-Number(x.saldo_final), 0), 0)) } : null} />
    </>
  )
}

export function Documentos({ ir }) {
  const { datos, error } = useDatos('/documentos', { limite: 200 }, [])
  return (
    <>
      <h2>Documentos</h2>
      <Error error={error} />
      <Tabla filas={datos} alClic={(d) => ir(`documento/${d.id}`)} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'tipo', titulo: 'Tipo' }, { campo: 'modulo', titulo: 'Módulo' },
        { campo: 'num', titulo: 'Número', ver: (d) => (d.serie ? `${d.serie}-${d.numero}` : 'borrador') }, { campo: 'tercero', titulo: 'Tercero' }, { campo: 'estado', titulo: 'Estado', ver: (d) => <Etiqueta valor={d.estado} /> }]} />
    </>
  )
}

export function Trazabilidad({ id, ir }) {
  const { datos: d, error } = useDatos(`/documentos/${id}/trazabilidad`, null, [id])
  if (!d) return <Error error={error} />
  const sec = (titulo, filas, columnas, clic) => <div className="seccion"><h3>{titulo}</h3><Tabla filas={filas} columnas={columnas} alClic={clic} /></div>
  return (
    <>
      <h2>Trazabilidad · {d.tipo} {d.serie ? `${d.serie}-${d.numero}` : '(borrador)'} <Etiqueta valor={d.estado} /></h2>
      <p>Fecha {d.fecha} · {d.moneda}{d.tipo_cambio ? ` · TC ${d.tipo_cambio}` : ''} · máquina de estados v{d.maquina_version} · efectos obligatorios: {d.efectos.join(', ') || 'ninguno'}</p>
      {sec('Transiciones', d.transiciones, [{ campo: 'ocurrido_en', titulo: 'Cuándo' }, { campo: 'estado_anterior', titulo: 'De' }, { campo: 'estado_nuevo', titulo: 'A' }, { campo: 'usuario', titulo: 'Usuario' }, { campo: 'motivo', titulo: 'Motivo' }])}
      {sec('Eventos', d.eventos, [{ campo: 'secuencia', titulo: '#' }, { campo: 'tipo', titulo: 'Tipo' }, { campo: 'ocurrido_en', titulo: 'Cuándo' },
        { campo: 'entregas', titulo: 'Entregas', ver: (e) => (e.entregas || []).map((x) => `${x.suscriptor}: ${x.estado}`).join(' · ') }])}
      {sec('Kárdex', d.kardex, [{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'tipo', titulo: 'Tipo' }, { campo: 'lote', titulo: 'Lote' }, { campo: 'cantidad_base', titulo: 'Cantidad', num: true }, { campo: 'costo_total', titulo: 'Costo', num: true, ver: (k) => soles(k.costo_total) }])}
      {sec('Libro de costos', d.costos, [{ campo: 'tipo', titulo: 'Operación' }, { campo: 'objeto', titulo: 'Objeto' }, { campo: 'componente', titulo: 'Componente' }, { campo: 'importe', titulo: 'Importe', num: true, ver: (k) => soles(k.importe) }])}
      {sec('Asientos', d.asientos, [{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'glosa', titulo: 'Glosa' }, { campo: 'origen', titulo: 'Origen' }, { campo: 'estado', titulo: 'Estado', ver: (a) => <Etiqueta valor={a.estado} /> }, { campo: 'total', titulo: 'Total', num: true, ver: (a) => soles(a.total) }], (a) => ir(`asiento/${a.id}`))}
    </>
  )
}

export function Consulta({ titulo, ruta, conPeriodo, columnas, nota }) {
  const [periodo, setPeriodo] = useState(periodoActual())
  const { datos, error } = useDatos(ruta, conPeriodo ? { periodo } : null, [ruta, periodo])
  return (
    <>
      <h2>{titulo}</h2>
      {conPeriodo && <div className="fila"><label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label></div>}
      {nota && <p style={{ color: '#66708a' }}>{nota}</p>}
      <Error error={error} />
      <Tabla filas={datos} columnas={columnas} />
    </>
  )
}

export function Roles() {
  const { datos, error, cargar } = useDatos('/seguridad/roles', null, [])
  const permisos = useDatos('/seguridad/permisos', null, []).datos || []
  const [nuevo, setNuevo] = useState('')
  const [otorgar, setOtorgar] = useState({ rol: '', permiso: '', aprobacion_id: '' })
  const [err, setErr] = useState(null)
  const accion = async (f) => { setErr(null); try { await f(); cargar() } catch (ex) { setErr(ex) } }
  return (
    <>
      <h2>Roles y permisos</h2>
      <p className="nota">Nadie amplía un rol que tiene asignado. Un permiso sensible exige la aprobación de otro usuario (su identificador va en «Aprobación»).</p>
      <div className="fila">
        <label>Nuevo rol<input value={nuevo} placeholder="almacenero" onChange={(e) => setNuevo(e.target.value)} /></label>
        <button disabled={!nuevo} onClick={() => accion(async () => { await api('/seguridad/roles', { metodo: 'POST', cuerpo: { codigo: nuevo } }); setNuevo('') })}>Crear rol</button>
      </div>
      <div className="fila">
        <label>Rol<select value={otorgar.rol} onChange={(e) => setOtorgar({ ...otorgar, rol: e.target.value })}><option value="">—</option>{(datos || []).map((r) => <option key={r.id} value={r.id}>{r.codigo}</option>)}</select></label>
        <label>Permiso<input list="catalogo-permisos" value={otorgar.permiso} placeholder="contabilidad.asiento.registrar" onChange={(e) => setOtorgar({ ...otorgar, permiso: e.target.value })} /></label>
        <datalist id="catalogo-permisos">{permisos.map((p) => <option key={p.codigo} value={p.codigo}>{p.descripcion}{p.sensible ? ' · sensible' : ''}</option>)}</datalist>
        <label>Aprobación<input value={otorgar.aprobacion_id} placeholder="solo permisos sensibles" onChange={(e) => setOtorgar({ ...otorgar, aprobacion_id: e.target.value })} /></label>
        <button disabled={!otorgar.rol || !otorgar.permiso} onClick={() => accion(async () => {
          await api(`/seguridad/roles/${otorgar.rol}/permisos`, { metodo: 'POST', cuerpo: { permiso: otorgar.permiso, ...(otorgar.aprobacion_id ? { aprobacion_id: otorgar.aprobacion_id } : {}) } })
          setOtorgar({ ...otorgar, permiso: '', aprobacion_id: '' })
        })}>Otorgar</button>
      </div>
      <Error error={err || error} />
      <Tabla filas={datos} columnas={[{ campo: 'codigo', titulo: 'Rol' }, { campo: 'usuarios', titulo: 'Usuarios', num: true },
        { campo: 'permisos', titulo: 'Permisos', ver: (r) => (r.permisos.length ? r.permisos.map((p) => (
          <span key={p} className="chip">{p}<button title={`Revocar ${p}`} aria-label={`Revocar ${p} de ${r.codigo}`}
            onClick={() => accion(() => api(`/seguridad/roles/${r.id}/permisos/${p}`, { metodo: 'DELETE' }))}>×</button></span>)) : '—') }]} />
    </>
  )
}

export function Usuarios() {
  const { datos, error, cargar } = useDatos('/seguridad/usuarios', null, [])
  const roles = useDatos('/seguridad/roles', null, []).datos || []
  const [asignar, setAsignar] = useState({ usuario: '', rol_id: '', aprobacion_id: '' })
  const vacio = { correo: '', nombre: '', clave: '', rol_id: '' }
  const [alta, setAlta] = useState(vacio)
  const [existente, setExistente] = useState({ correo: '', rol_id: '', aprobacion_id: '' })
  const [clave, setClave] = useState({ usuario: '', nueva: '' })
  const [aviso, setAviso] = useState(null)
  const [err, setErr] = useState(null)
  const idRol = (codigo) => roles.find((r) => r.codigo === codigo)?.id
  const accion = async (f) => { setErr(null); setAviso(null); try { await f(); cargar() } catch (ex) { setErr(ex) } }
  return (
    <>
      <h2>Usuarios</h2>
      <p className="nota">Nadie se asigna roles a sí mismo. Un rol con permisos sensibles exige la aprobación de otro usuario.</p>
      <h3>Nuevo usuario</h3>
      <div className="fila">
        <label>Correo<input type="email" value={alta.correo} onChange={(e) => setAlta({ ...alta, correo: e.target.value })} /></label>
        <label>Nombre<input value={alta.nombre} onChange={(e) => setAlta({ ...alta, nombre: e.target.value })} /></label>
        <label>Clave inicial<input type="password" autoComplete="new-password" value={alta.clave} placeholder="10 caracteres o más" onChange={(e) => setAlta({ ...alta, clave: e.target.value })} /></label>
        <label>Rol<select value={alta.rol_id} onChange={(e) => setAlta({ ...alta, rol_id: e.target.value })}><option value="">—</option>{roles.map((r) => <option key={r.id} value={r.id}>{r.codigo}</option>)}</select></label>
        <button disabled={!alta.correo || !alta.nombre || alta.clave.length < 10 || !alta.rol_id}
          onClick={() => accion(async () => { await api('/seguridad/usuarios', { metodo: 'POST', cuerpo: alta }); setAlta(vacio) })}>Crear usuario</button>
      </div>
      <h3>Sumar un usuario que ya está en NEX.IA</h3>
      <p className="nota">Para quien ya trabaja en otra empresa (p. ej. el contador externo): se le asigna un rol por su correo y entra con su misma clave, eligiendo la empresa.</p>
      <div className="fila">
        <label>Correo<input type="email" value={existente.correo} onChange={(e) => setExistente({ ...existente, correo: e.target.value })} /></label>
        <label>Rol<select value={existente.rol_id} onChange={(e) => setExistente({ ...existente, rol_id: e.target.value })}><option value="">—</option>{roles.map((r) => <option key={r.id} value={r.id}>{r.codigo}</option>)}</select></label>
        <label>Aprobación<input value={existente.aprobacion_id} placeholder="solo roles sensibles" onChange={(e) => setExistente({ ...existente, aprobacion_id: e.target.value })} /></label>
        <button disabled={!existente.correo || !existente.rol_id}
          onClick={() => accion(async () => { await api('/seguridad/usuarios/asignacion', { metodo: 'POST', cuerpo: { correo: existente.correo, rol_id: existente.rol_id,
            ...(existente.aprobacion_id ? { aprobacion_id: existente.aprobacion_id } : {}) } }); setExistente({ correo: '', rol_id: '', aprobacion_id: '' }) })}>Sumar a la empresa</button>
      </div>
      <h3>Restablecer clave</h3>
      <p className="nota">Para quien olvidó su clave. Se le cierran todas las sesiones. No aplica a quien también entra a otra empresa: esa clave la cambia él mismo.</p>
      <div className="fila">
        <label>Usuario<select value={clave.usuario} onChange={(e) => setClave({ ...clave, usuario: e.target.value })}><option value="">—</option>{(datos || []).map((u) => <option key={u.id} value={u.id}>{u.correo}</option>)}</select></label>
        <label>Clave nueva<input type="password" autoComplete="new-password" value={clave.nueva} placeholder="10 caracteres o más" onChange={(e) => setClave({ ...clave, nueva: e.target.value })} /></label>
        <button disabled={!clave.usuario || clave.nueva.length < 10}
          onClick={() => accion(async () => { await api(`/seguridad/usuarios/${clave.usuario}/clave`, { metodo: 'POST', cuerpo: { nueva: clave.nueva } }); setClave({ usuario: '', nueva: '' }); setAviso('Clave restablecida; el usuario debe volver a ingresar.') })}>Restablecer clave</button>
      </div>
      {aviso && <p className="nota">{aviso}</p>}
      <h3>Asignar rol</h3>
      <div className="fila">
        <label>Usuario<select value={asignar.usuario} onChange={(e) => setAsignar({ ...asignar, usuario: e.target.value })}><option value="">—</option>{(datos || []).map((u) => <option key={u.id} value={u.id}>{u.correo}</option>)}</select></label>
        <label>Rol<select value={asignar.rol_id} onChange={(e) => setAsignar({ ...asignar, rol_id: e.target.value })}><option value="">—</option>{roles.map((r) => <option key={r.id} value={r.id}>{r.codigo}</option>)}</select></label>
        <label>Aprobación<input value={asignar.aprobacion_id} placeholder="solo roles sensibles" onChange={(e) => setAsignar({ ...asignar, aprobacion_id: e.target.value })} /></label>
        <button disabled={!asignar.usuario || !asignar.rol_id} onClick={() => accion(() => api(`/seguridad/usuarios/${asignar.usuario}/roles`, { metodo: 'POST', cuerpo: { rol_id: asignar.rol_id, ...(asignar.aprobacion_id ? { aprobacion_id: asignar.aprobacion_id } : {}) } }))}>Asignar rol</button>
      </div>
      <Error error={err || error} />
      <Tabla filas={datos} columnas={[{ campo: 'correo', titulo: 'Correo' }, { campo: 'nombre', titulo: 'Nombre' }, { campo: 'activo', titulo: 'Activo', ver: (u) => (u.activo ? 'sí' : 'no') },
        { campo: 'roles', titulo: 'Roles', ver: (u) => (u.roles.length ? u.roles.map((c) => (
          <span key={c} className="chip">{c}<button title={`Quitar ${c}`} aria-label={`Quitar ${c} a ${u.correo}`} disabled={!idRol(c)}
            onClick={() => accion(() => api(`/seguridad/usuarios/${u.id}/roles/${idRol(c)}`, { metodo: 'DELETE' }))}>×</button></span>)) : '—') }]} />
    </>
  )
}

export function Items() {
  const rubros = useDatos('/maestros/rubros', null, []).datos || []
  const unidades = useDatos('/maestros/unidades', null, []).datos || []
  const c = (campo, titulo) => ({ campo, titulo })
  return <Maestro nombre="items" titulo="Productos y servicios" nota="La unidad y el rubro se fijan al crear: cambiarlos alteraría el kárdex ya valorizado."
    columnas={[c('codigo', 'Código'), c('descripcion', 'Descripción'), c('tipo', 'Tipo'), c('unidad_base', 'Unidad'), c('rubro', 'Rubro')]}
    campos={[{ campo: 'codigo', titulo: 'Código', alta: true, requerido: true, ejemplo: 'SRV-AUD' }, { campo: 'descripcion', titulo: 'Descripción', requerido: true, ancho: true },
      { campo: 'tipo', titulo: 'Tipo', tipo: 'opciones', alta: true, requerido: true,
        opciones: [['servicio', 'Servicio'], ['suministro', 'Suministro'], ['hilo', 'Hilo'], ['tela', 'Tela'], ['avio', 'Avío'], ['prenda', 'Prenda'], ['agricola', 'Producto agrícola'], ['otro', 'Otro']] },
      { campo: 'unidad_base', titulo: 'Unidad', tipo: 'opciones', alta: true, requerido: true, opciones: unidades.map((u) => [u.codigo, `${u.codigo} · ${u.nombre}`]) },
      { campo: 'rubro_id', titulo: 'Rubro', tipo: 'opciones', alta: true, requerido: true, opciones: rubros.map((r) => [r.id, `${r.codigo} · ${r.nombre}`]) }]} />
}

export function MiClave({ alCambiar }) {
  const [f, setF] = useState({ actual: '', nueva: '', repetir: '' })
  const [err, setErr] = useState(null)
  const valida = f.actual && f.nueva.length >= 10 && f.nueva === f.repetir && f.nueva !== f.actual
  const cambiar = async (e) => {
    e.preventDefault(); setErr(null)
    try { await api('/auth/clave', { metodo: 'POST', cuerpo: { actual: f.actual, nueva: f.nueva } }); alCambiar() } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <h2>Cambiar mi clave</h2>
      <p className="nota">Al cambiarla se cierran todas sus sesiones, también esta: vuelva a ingresar con la clave nueva.</p>
      <form className="fila" onSubmit={cambiar}>
        <label>Clave actual<input type="password" autoComplete="current-password" value={f.actual} onChange={(e) => setF({ ...f, actual: e.target.value })} /></label>
        <label>Clave nueva<input type="password" autoComplete="new-password" value={f.nueva} placeholder="10 caracteres o más" onChange={(e) => setF({ ...f, nueva: e.target.value })} /></label>
        <label>Repetir la nueva<input type="password" autoComplete="new-password" value={f.repetir} onChange={(e) => setF({ ...f, repetir: e.target.value })} /></label>
        <button disabled={!valida}>Cambiar clave</button>
      </form>
      {f.repetir && f.nueva !== f.repetir && <p className="nota">Las claves nuevas no coinciden.</p>}
      <Error error={err} />
    </>
  )
}
