// Compras con alcance registro (D-103): lista por periodo, registro de comprobantes recibidos y confirmación de borradores.
import { useState } from 'react'
import { api, periodoActual, soles, subir } from './api.js'
import { Error, Tabla, useDatos } from './comunes.jsx'

const hoy = () => new Date().toISOString().slice(0, 10)
const lineaVacia = { item_id: '', cantidad: '1', afectacion: '10', base: '', centro_costo: '' }

export function Compras({ ir }) {
  const [periodo, setPeriodo] = useState(periodoActual())
  const { datos, error, cargar } = useDatos('/compras', { periodo }, [periodo])
  const [msg, setMsg] = useState(null)
  const confirmar = async (c) => {
    setMsg(null)
    try { await api(`/compras/${c.id}/confirmar`, { metodo: 'POST' }); cargar() } catch (ex) { setMsg(ex) }
  }
  return (
    <>
      <h2>Compras</h2>
      <p className="nota">Registro de comprobantes recibidos con su asiento automático. El IGV, la detracción y la retención de cuarta categoría se calculan con las tasas vigentes.</p>
      <div className="fila"><label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
        <button onClick={() => ir('compra-nueva')}>Registrar compra</button></div>
      <Error error={error || msg} />
      <Tabla filas={datos} columnas={[
        { campo: 'fecha_emision', titulo: 'Emisión' }, { campo: 'tipo_nombre', titulo: 'Tipo' },
        { campo: 'comprobante', titulo: 'Comprobante', ver: (c) => `${c.serie}-${c.numero}` },
        { campo: 'proveedor', titulo: 'Proveedor', ver: (c) => `${c.proveedor_nombre} (${c.proveedor_documento})` },
        { campo: 'total', titulo: 'Total', num: true, ver: (c) => `${c.moneda === 'USD' ? 'US$ ' : ''}${soles(c.total)}` },
        { campo: 'detraccion_importe', titulo: 'Detracción', num: true, ver: (c) => (c.detraccion_importe ? soles(c.detraccion_importe) : '') },
        { campo: 'estado', titulo: 'Estado', ver: (c) => (c.estado === 'borrador'
          ? <button className="secundario" onClick={() => confirmar(c)}>Confirmar</button> : <>{c.estado} · {c.registro}</>) }]} />
    </>
  )
}

export function CompraNueva({ ir }) {
  const cat = useDatos('/compras/catalogos', null, []).datos
  const terceros = (useDatos('/terceros', { limite: 200 }, []).datos || []).filter((t) => t.es_proveedor)
  const items = useDatos('/maestros/items', null, []).datos || []
  const centros = useDatos('/maestros/centros_costo', null, []).datos || []
  const compras = useDatos('/compras', { periodo: periodoActual() }, []).datos || []
  const [f, setF] = useState({ tipo: '01', proveedor_id: '', serie: '', numero: '', fecha_emision: hoy(), fecha_vencimiento: '', moneda: 'PEN', tipo_cambio: '',
    detraccion_codigo: '', percepcion: '', suspension_cuarta: false, referencia_id: '', motivo: '', borrador: false })
  const [lineas, setLineas] = useState([{ ...lineaVacia }])
  const [err, setErr] = useState(null)
  const [hecha, setHecha] = useState(null)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const setLinea = (i, k) => (e) => setLineas(lineas.map((l, j) => (j === i ? { ...l, [k]: e.target.value } : l)))
  const nota = f.tipo === '07' || f.tipo === '08'
  const aviso = terceros.find((t) => t.id === f.proveedor_id)?.aviso_sunat
  const base = lineas.reduce((s, l) => s + (Number(l.base) || 0), 0)
  const igv = f.tipo === '02' ? 0 : lineas.reduce((s, l) => s + (l.afectacion === '10' ? Math.round((Number(l.base) || 0) * 18) / 100 : 0), 0)
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    const limpio = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== '' && v !== null))
    const cuerpo = limpio({ ...f, percepcion: f.tipo === '01' ? f.percepcion : '', suspension_cuarta: f.tipo === '02' ? f.suspension_cuarta : '',
      referencia_id: nota ? f.referencia_id : '', motivo: nota ? f.motivo : '', tipo_cambio: f.moneda === 'USD' ? f.tipo_cambio : '' })
    cuerpo.lineas = lineas.map(limpio)
    try { setHecha(await api('/compras', { metodo: 'POST', cuerpo })) } catch (ex) { setErr(ex) }
  }
  if (hecha) {
    return (
      <>
        <h2>Compra registrada: {hecha.serie}-{hecha.numero}</h2>
        {hecha.avisos.map((a) => <div key={a} className="aviso grave">{a}</div>)}
        <p>{hecha.tipo_nombre} de {hecha.proveedor_nombre} · total {soles(hecha.total)} · {hecha.estado}{hecha.registro ? ` · ${hecha.registro}` : ''}
          {hecha.detraccion_importe && <> · detracción {soles(hecha.detraccion_importe)}</>}{hecha.retencion_cuarta && <> · retención de cuarta {soles(hecha.retencion_cuarta)}</>}</p>
        <div className="fila">{hecha.asiento_id && <button onClick={() => ir(`asiento/${hecha.asiento_id}`)}>Ver asiento</button>}
          <button className="secundario" onClick={() => ir('compras')}>Volver a compras</button></div>
      </>
    )
  }
  return (
    <form onSubmit={enviar}>
      <h2>Registrar compra</h2>
      <Error error={err} />
      <div className="fila">
        <label>Tipo<select value={f.tipo} onChange={set('tipo')}>{(cat?.tipos || []).map((t) => <option key={t.codigo} value={t.codigo}>{t.codigo} · {t.descripcion}</option>)}</select></label>
        <label style={{ flex: 1 }}>Proveedor<select required value={f.proveedor_id} onChange={set('proveedor_id')}><option value="" disabled>— elegir —</option>
          {terceros.map((t) => <option key={t.id} value={t.id}>{t.aviso_sunat ? '⚠ ' : ''}{t.nombre} ({t.numero_documento})</option>)}</select></label>
        <label>Serie<input required value={f.serie} placeholder="F001" pattern="[A-Z0-9]{1,4}" onChange={(e) => setF({ ...f, serie: e.target.value.toUpperCase() })} /></label>
        <label>Número<input required value={f.numero} pattern="[0-9]{1,10}" onChange={set('numero')} /></label>
      </div>
      {aviso && <div className="aviso grave">{aviso}</div>}
      <div className="fila">
        <label>Emisión<input type="date" required value={f.fecha_emision} onChange={set('fecha_emision')} /></label>
        <label>Vencimiento<input type="date" value={f.fecha_vencimiento} onChange={set('fecha_vencimiento')} /></label>
        <label>Moneda<select value={f.moneda} onChange={set('moneda')}><option value="PEN">Soles</option><option value="USD">Dólares</option></select></label>
        {f.moneda === 'USD' && <label>Tipo de cambio<input required value={f.tipo_cambio} placeholder="3.750" onChange={set('tipo_cambio')} /></label>}
        <label>Detracción<select value={f.detraccion_codigo} onChange={set('detraccion_codigo')}><option value="">—</option>
          {(cat?.detracciones || []).map((d) => <option key={d.codigo} value={d.codigo}>{d.codigo} · {d.descripcion} ({Number(d.tasa) * 100} %)</option>)}</select></label>
        {f.tipo === '01' && <label>Percepción<input value={f.percepcion} placeholder="0.00" onChange={set('percepcion')} /></label>}
        {f.tipo === '02' && <label style={{ display: 'flex', gap: 6, alignItems: 'center' }}><input type="checkbox" checked={f.suspension_cuarta} onChange={set('suspension_cuarta')} />Constancia de suspensión de cuarta</label>}
      </div>
      {nota && (
        <div className="fila">
          <label style={{ flex: 1 }}>Comprobante que modifica<select required value={f.referencia_id} onChange={set('referencia_id')}><option value="" disabled>— elegir —</option>
            {compras.filter((c) => c.proveedor_id === f.proveedor_id && ['01', '03'].includes(c.tipo) && c.estado === 'confirmado')
              .map((c) => <option key={c.id} value={c.id}>{c.serie}-{c.numero} · {soles(c.total)}</option>)}</select></label>
          <label style={{ flex: 1 }}>Motivo<select required value={f.motivo} onChange={set('motivo')}><option value="" disabled>— elegir —</option>
            {((f.tipo === '07' ? cat?.motivos_nota_credito : cat?.motivos_nota_debito) || []).map((m) => <option key={m.codigo} value={m.codigo}>{m.codigo} · {m.descripcion}</option>)}</select></label>
        </div>
      )}
      <h3>Líneas</h3>
      {lineas.map((l, i) => (
        <div className="fila" key={i}>
          <label style={{ flex: 2 }}>Producto o servicio<select required value={l.item_id} onChange={setLinea(i, 'item_id')}><option value="" disabled>— elegir —</option>
            {items.map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label>
          <label>Cantidad<input required value={l.cantidad} onChange={setLinea(i, 'cantidad')} /></label>
          <label>Afectación<select value={l.afectacion} onChange={setLinea(i, 'afectacion')}>{(cat?.afectaciones || []).map((a) => <option key={a.codigo} value={a.codigo}>{a.codigo} · {a.descripcion}</option>)}</select></label>
          <label>Valor de venta<input required value={l.base} placeholder="0.00" onChange={setLinea(i, 'base')} /></label>
          <label>Centro de costo<select value={l.centro_costo} onChange={setLinea(i, 'centro_costo')}><option value="">—</option>
            {centros.map((c) => <option key={c.id} value={c.codigo}>{c.codigo} · {c.nombre}</option>)}</select></label>
          {lineas.length > 1 && <button type="button" className="secundario" onClick={() => setLineas(lineas.filter((_, j) => j !== i))}>Quitar</button>}
        </div>
      ))}
      <div className="fila"><button type="button" className="secundario" onClick={() => setLineas([...lineas, { ...lineaVacia }])}>Agregar línea</button></div>
      <p>Valor de venta {soles(base.toFixed(2))} · IGV estimado {soles(igv.toFixed(2))} · Total estimado <b>{soles((base + igv).toFixed(2))}</b></p>
      <div className="fila">
        <label style={{ display: 'flex', gap: 6, alignItems: 'center' }}><input type="checkbox" checked={f.borrador} onChange={set('borrador')} />Guardar como borrador (sin asiento)</label>
        <button>Registrar</button><button type="button" className="secundario" onClick={() => ir('compras')}>Cancelar</button>
      </div>
    </form>
  )
}

const ESTADOS = { conciliado: ['Conciliado', 'habido'], diferencia: ['Con diferencia', 'observado'], falta_en_nexia: ['Falta en NEX.IA', 'observado'],
  falta_en_sire: ['Falta en SIRE', ''] }

// D-104: propuesta SIRE (RCE) contra lo registrado; lo que falta en NEX.IA pasa a borrador para revisión
export function SireCompras({ ir }) {
  const [periodo, setPeriodo] = useState(periodoActual())
  const { datos, error, cargar } = useDatos('/compras/sire/conciliacion', { periodo }, [periodo])
  const items = useDatos('/maestros/items', null, []).datos || []
  const centros = useDatos('/maestros/centros_costo', null, []).datos || []
  const [msg, setMsg] = useState(null)
  const [err, setErr] = useState(null)
  const [elegir, setElegir] = useState({})
  const [ocupado, setOcupado] = useState(false)
  const correr = async (f) => { setErr(null); setMsg(null); setOcupado(true); try { await f(); cargar() } catch (ex) { setErr(ex) } finally { setOcupado(false) } }
  const descargarSunat = () => correr(async () => { const r = await api('/sire/propuestas', { metodo: 'POST', cuerpo: { libro: 'compras', periodo } }); setMsg(`SUNAT: ${r.leidos} comprobantes, ${r.nuevos} nuevos.`) })
  const subirArchivo = (e) => { const a = e.target.files[0]; e.target.value = ''; if (a) correr(async () => { const r = await subir('/sire/propuestas/archivo', { libro: 'compras', periodo }, a); setMsg(`Archivo: ${r.leidos} comprobantes, ${r.nuevos} nuevos.`) }) }
  const borrador = (f) => correr(async () => {
    const x = elegir[f.sire_id] || {}
    await api(`/compras/sire/${f.sire_id}/borrador`, { metodo: 'POST', cuerpo: { ...(x.item_id ? { item_id: x.item_id } : {}), ...(x.centro_costo ? { centro_costo: x.centro_costo } : {}) } })
    setMsg(`Borrador creado: ${f.serie}-${f.numero}. Revíselo y confírmelo en «Comprobantes de compra».`)
  })
  const r = datos?.resumen
  return (
    <>
      <h2>Conciliación con SIRE (compras)</h2>
      <p className="nota">Propuesta del Registro de Compras Electrónico de SUNAT contra lo registrado en NEX.IA. Lo que falta en NEX.IA se crea en borrador con la sugerencia del último comprobante del proveedor; nada se contabiliza sin revisión.</p>
      <div className="fila"><label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
        <button disabled={ocupado} onClick={descargarSunat}>Descargar de SUNAT</button>
        <label className="secundario" style={{ cursor: 'pointer' }}>Subir archivo de la propuesta<input type="file" accept=".txt,.zip,.csv" style={{ display: 'none' }} onChange={subirArchivo} /></label>
        <button className="secundario" onClick={() => ir('sire-credenciales')}>Credenciales SIRE</button></div>
      {msg && <div className="aviso conforme">{msg}</div>}
      <Error error={error || err} />
      {r && <p>Conciliados <b>{r.conciliado}</b> · con diferencia <b>{r.diferencia}</b> · faltan en NEX.IA <b>{r.falta_en_nexia}</b> · faltan en SIRE <b>{r.falta_en_sire}</b></p>}
      <Tabla filas={datos?.comprobantes} columnas={[
        { campo: 'estado', titulo: 'Estado', ver: (f) => <span className={`etiqueta ${ESTADOS[f.estado][1]}`}>{ESTADOS[f.estado][0]}{f.compra_estado === 'borrador' ? ' · borrador' : ''}</span> },
        { campo: 'fecha_emision', titulo: 'Emisión' }, { campo: 'comprobante', titulo: 'Comprobante', ver: (f) => `${f.tipo_comprobante} ${f.serie}-${f.numero}` },
        { campo: 'proveedor', titulo: 'Proveedor', ver: (f) => `${f.nombre_contraparte} (${f.documento_contraparte})` },
        { campo: 'total_sire', titulo: 'Total SIRE', num: true, ver: (f) => (f.total_sire ? soles(f.total_sire) : '') },
        { campo: 'total_nexia', titulo: 'Total NEX.IA', num: true, ver: (f) => (f.total_nexia ? soles(f.total_nexia) : '') },
        { campo: 'accion', titulo: '', ver: (f) => (f.estado === 'falta_en_nexia'
          ? <span style={{ display: 'flex', gap: 4 }}>
              <select value={elegir[f.sire_id]?.item_id || ''} onChange={(e) => setElegir({ ...elegir, [f.sire_id]: { ...elegir[f.sire_id], item_id: e.target.value } })}>
                <option value="">Sugerido</option>{items.map((x) => <option key={x.id} value={x.id}>{x.codigo}</option>)}</select>
              <select value={elegir[f.sire_id]?.centro_costo || ''} onChange={(e) => setElegir({ ...elegir, [f.sire_id]: { ...elegir[f.sire_id], centro_costo: e.target.value } })}>
                <option value="">C. costo</option>{centros.map((c) => <option key={c.id} value={c.codigo}>{c.codigo}</option>)}</select>
              <button className="secundario" disabled={ocupado} onClick={() => borrador(f)}>Crear borrador</button></span>
          : f.diferencias.join(' · ')) }]} />
    </>
  )
}

export function SireCredenciales({ ir }) {
  const { datos, error, cargar } = useDatos('/sire/credenciales', null, [])
  const [f, setF] = useState({ usuario_sol: '', clave_sol: '', client_id: '', client_secret: '' })
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(false)
  const guardar = async (e) => {
    e.preventDefault(); setErr(null); setOk(false)
    try { await api('/sire/credenciales', { metodo: 'PUT', cuerpo: f }); setF({ usuario_sol: '', clave_sol: '', client_id: '', client_secret: '' }); setOk(true); cargar() } catch (ex) { setErr(ex) }
  }
  // los nombres y autocomplete evitan que el navegador rellene el correo y la clave de NEX.IA en estos campos
  const campo = (k, t, tipo, extra = {}) => <label key={k}>{t}<input name={`sire_${k}`} type={tipo} required value={f[k]}
    autoComplete={tipo === 'password' ? 'new-password' : 'off'} onChange={(e) => setF({ ...f, [k]: e.target.value })} {...extra} /></label>
  return (
    <form onSubmit={guardar} autoComplete="off">
      <h2>Credenciales SIRE de la empresa</h2>
      <p className="nota">Usuario SOL secundario con perfil SIRE y las credenciales de «Credenciales de API SUNAT» del Menú SOL. Se guardan cifradas con la llave del servidor y nunca se vuelven a mostrar.</p>
      <Error error={error || err} />
      <p className="nota">Las credenciales son de la empresa abierta (RUC del encabezado): SUNAT valida el usuario SOL contra ese RUC.</p>
      {datos && <p>Estado: <b>{datos.configuradas ? `configuradas (usuario ${datos.usuario_sol}, client_id ${datos.client_id})` : 'sin configurar'}</b></p>}
      {ok && <div className="aviso conforme">Credenciales guardadas.</div>}
      <div className="fila">{[campo('usuario_sol', 'Usuario SOL (sin el RUC)', 'text', { pattern: '[A-Za-z0-9]{3,20}', placeholder: 'p. ej. SIREJMR1', title: 'Solo letras y números, de 3 a 20; sin el RUC ni el correo' }),
        campo('clave_sol', 'Clave SOL', 'password'),
        campo('client_id', 'client_id (ID de la aplicación)', 'text', { placeholder: 'xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx', title: 'El ID que SUNAT entrega al registrar la aplicación en Credenciales de API SUNAT; no es el RUC' }),
        campo('client_secret', 'client_secret (clave de la aplicación)', 'password')]}</div>
      <div className="fila"><button>Guardar</button><button type="button" className="secundario" onClick={() => ir('sire-compras')}>Volver</button></div>
    </form>
  )
}
