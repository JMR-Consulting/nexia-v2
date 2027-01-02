// Ventas (D-103, D-107, D-234): lista por periodo, registro de comprobantes emitidos y confirmación de borradores; con el módulo completo se registran como operación.
// Emisión electrónica (D-194): XML UBL 2.1 firmado y envío a SUNAT o a la OSE. Factura de exportación desde el embarque (D-195).
// Comunicación de baja (D-248): desde el comprobante aceptado; se envía y se consulta en «Comunicaciones de baja».
import { useEffect, useState } from 'react'
import { activo, api, descargar, hoyLocal, periodoActual, soles } from './api.js'
import { Encabezado, Error, Tabla, useDatos } from './comunes.jsx'

const hoy = hoyLocal
const lineaVacia = { item_id: '', cantidad: '1', afectacion: '10', base: '', centro_costo: '', almacen: '', objeto_id: '' }

export function Ventas({ ir }) {
  const [periodo, setPeriodo] = useState(periodoActual())
  const { datos, error, cargar } = useDatos('/ventas', { periodo }, [periodo])
  const [msg, setMsg] = useState(null)
  const [cpe, setCpe] = useState(null)
  const confirmar = async (c) => {
    setMsg(null)
    try { await api(`/ventas/${c.id}/confirmar`, { metodo: 'POST' }); cargar() } catch (ex) { setMsg(ex) }
  }
  return (
    <>
      <h2>Ventas</h2>
      <p className="nota">Registro de comprobantes con su asiento automático (el ingreso va a la cuenta de venta del rubro). El IGV y la detracción se calculan con las tasas vigentes. «Electrónico» genera el XML UBL 2.1 firmado con el certificado de la empresa y lo envía a SUNAT o a la OSE.</p>
      <div className="fila"><label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
        <button onClick={() => ir('venta-nueva')}>Registrar venta</button><button className="secundario" onClick={() => ir('emision-electronica')}>Emisión electrónica</button></div>
      <Error error={error || msg} />
      <Tabla filas={datos} columnas={[
        { campo: 'fecha_emision', titulo: 'Emisión' }, { campo: 'tipo_nombre', titulo: 'Tipo' },
        { campo: 'comprobante', titulo: 'Comprobante', ver: (c) => `${c.serie}-${c.numero}` },
        { campo: 'cliente', titulo: 'Cliente', ver: (c) => `${c.cliente_nombre} (${c.cliente_documento})` },
        { campo: 'total', titulo: 'Total', num: true, ver: (c) => `${c.moneda === 'USD' ? 'US$ ' : ''}${soles(c.total)}` },
        { campo: 'detraccion_importe', titulo: 'Detracción', num: true, ver: (c) => (c.detraccion_importe ? soles(c.detraccion_importe) : '') },
        { campo: 'estado', titulo: 'Estado', ver: (c) => (c.estado === 'borrador'
          ? <button className="secundario" onClick={() => confirmar(c)}>Confirmar</button> : <>{c.estado} · {c.registro}</>) },
        { campo: 'cpe', titulo: 'Electrónico', ver: (c) => (c.estado === 'confirmado' && c.origen !== 'sire'
          ? <button className="secundario" onClick={() => setCpe(c)}>{cpe?.id === c.id ? 'Abierto' : 'Ver'}</button> : '') }]} />
      {cpe && <PanelCpe key={cpe.id} venta={cpe} ir={ir} alCerrar={() => setCpe(null)} />}
    </>
  )
}

const ESTADO_CPE = { firmado: 'Firmado, sin enviar', aceptado: 'Aceptado por SUNAT', observado: 'Aceptado con observaciones', rechazado: 'Rechazado',
  excepcion: 'Excepción: corregir y reenviar', error: 'Sin respuesta del proveedor: reenviar' }

function PanelCpe({ venta, ir, alCerrar }) {
  const [c, setC] = useState(null)
  const [motivo, setMotivo] = useState('')
  const [baja, setBaja] = useState(null)
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const leer = async () => { try { setC(await api(`/ventas/${venta.id}/cpe`)) } catch (ex) { if (ex.codigo !== 'NO_EXISTE') setErr(ex); setC(false) } }
  useEffect(() => { leer() }, [venta.id])
  // D-251: la factura del transporte de carga (027) se emite con el tipo de operación 1004 y los datos del servicio
  const carga = venta.detraccion_codigo === '027'
  const [tc, setTc] = useState({ guia_id: '', origen_ubigeo: '', origen_direccion: '', destino_ubigeo: '', destino_direccion: '', detalle: '', valor_carga_efectiva: '', valor_carga_util: '' })
  const guias = (useDatos(carga ? '/ventas/guias' : null, { periodo: periodoActual() }, [carga]).datos || []).filter((g) => g.tipo === '31' && ['aceptado', 'observado'].includes(g.estado))
  const setT = (k) => (e) => setTc({ ...tc, [k]: e.target.value })
  const servicio = () => {
    const lugar = (p) => (tc[`${p}_ubigeo`] ? { ubigeo: tc[`${p}_ubigeo`], direccion: tc[`${p}_direccion`] } : undefined)
    return Object.fromEntries(Object.entries({ guia_id: tc.guia_id || undefined, origen: lugar('origen'), destino: lugar('destino'), detalle: tc.detalle,
      valor_carga_efectiva: tc.valor_carga_efectiva, valor_carga_util: tc.valor_carga_util }).filter(([, v]) => v !== undefined))
  }
  const accion = async (ruta) => {
    setErr(null); setOcupado(true)
    const cuerpo = carga && ruta === 'cpe' ? servicio() : undefined
    try { setC(await api(`/ventas/${venta.id}/${ruta}`, { metodo: 'POST', cuerpo })) } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  // D-248: factura o nota de serie F aceptada, no entregada al cliente: comunicación de baja hasta el sétimo día desde la CDR
  const darDeBaja = async (e) => {
    e.preventDefault(); setErr(null); setOcupado(true)
    try { setBaja(await api('/ventas/cpe/bajas', { metodo: 'POST', cuerpo: { documentos: [{ venta_id: venta.id, motivo }] } })) } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  const bajable = c && ['aceptado', 'observado'].includes(c.estado) && ['01', '07', '08'].includes(venta.tipo) && venta.serie.startsWith('F')
  if (c === null) return null
  const regenerable = !c || ['firmado', 'rechazado', 'excepcion', 'error'].includes(c.estado)
  return (
    <div className="tarjeta">
      <h3>Comprobante electrónico {venta.serie}-{venta.numero} · {venta.cliente_nombre}</h3>
      <Error error={err} />
      {c ? <>
        <p><b>{ESTADO_CPE[c.estado]}</b> · {c.nombre}.xml · valor resumen {c.resumen}{c.intentos > 0 && <> · {c.intentos} envío(s), el último {c.enviado_en?.slice(0, 16).replace('T', ' ')}</>}</p>
        {c.codigo !== null && <p>Respuesta {c.codigo}: {c.descripcion}</p>}
        {c.descripcion && c.codigo === null && <p>{c.descripcion}</p>}
        {c.observaciones.length > 0 && <ul>{c.observaciones.map((o) => <li key={o}>{o}</li>)}</ul>}
      </> : <p>Aún no se genera el XML de esta venta.</p>}
      {carga && regenerable && <div className="tarjeta">
        <p className="nota">Transporte de carga (027): la factura se emite con el tipo de operación 1004. Indique la guía del transportista aceptada (se toman su partida y llegada) o el origen y el destino, el detalle del viaje y los valores referenciales; el valor referencial del servicio es el registrado en la venta.</p>
        <div className="fila">
          <label>Guía del transportista<select value={tc.guia_id} onChange={setT('guia_id')}><option value="">—</option>{guias.map((g) => <option key={g.id} value={g.id}>{g.guia} · {g.remitente_nombre}</option>)}</select></label>
          <label style={{ flex: 1 }}>Detalle del viaje<input required maxLength="500" value={tc.detalle} onChange={setT('detalle')} placeholder="Lima - Arequipa, 20 TM de cemento" /></label>
        </div>
        {!tc.guia_id && <div className="fila">
          <label>Ubigeo de origen<input pattern="[0-9]{6}" value={tc.origen_ubigeo} onChange={setT('origen_ubigeo')} /></label>
          <label style={{ flex: 1 }}>Dirección de origen<input maxLength="200" value={tc.origen_direccion} onChange={setT('origen_direccion')} /></label>
          <label>Ubigeo de destino<input pattern="[0-9]{6}" value={tc.destino_ubigeo} onChange={setT('destino_ubigeo')} /></label>
          <label style={{ flex: 1 }}>Dirección de destino<input maxLength="200" value={tc.destino_direccion} onChange={setT('destino_direccion')} /></label>
        </div>}
        <div className="fila">
          <label>Valor referencial sobre la carga efectiva (S/)<input type="number" min="0.01" step="0.01" value={tc.valor_carga_efectiva} onChange={setT('valor_carga_efectiva')} /></label>
          <label>Valor referencial sobre la carga útil nominal (S/)<input type="number" min="0.01" step="0.01" value={tc.valor_carga_util} onChange={setT('valor_carga_util')} /></label>
        </div>
      </div>}
      <div className="fila">
        {regenerable && <button disabled={ocupado} onClick={() => accion('cpe')}>{c ? 'Volver a generar y firmar' : 'Generar y firmar XML'}</button>}
        {c && ['firmado', 'excepcion', 'error'].includes(c.estado) && <button disabled={ocupado} onClick={() => accion('cpe/enviar')}>Enviar a SUNAT / OSE</button>}
        {c && <button className="secundario" onClick={() => descargar(`/ventas/${venta.id}/cpe/xml`)}>Descargar XML</button>}
        <button className="secundario" onClick={alCerrar}>Cerrar</button>
      </div>
      {bajable && !baja && <form className="fila" onSubmit={darDeBaja}>
        <label style={{ flex: 1 }}>Motivo de la baja (no se entregó al cliente)<input required maxLength={100} value={motivo} onChange={(e) => setMotivo(e.target.value)} placeholder="Error en el RUC del cliente" /></label>
        <button disabled={ocupado} className="secundario">Generar comunicación de baja</button></form>}
      {baja && <p>Comunicación {baja.identificador} generada y firmada. <button className="secundario" onClick={() => ir('bajas')}>Enviarla en «Comunicaciones de baja»</button></p>}
    </div>
  )
}

const ESTADO_BAJA = { firmado: 'Firmada, sin enviar', enviado: 'Enviada: consultar el ticket', aceptado: 'Aceptada por SUNAT', observado: 'Aceptada con observaciones',
  rechazado: 'Rechazada', excepcion: 'Excepción: corregir y reenviar', error: 'Sin respuesta del proveedor: reenviar' }

export function ComunicacionesBaja() {
  const { datos, error, cargar } = useDatos('/ventas/cpe/bajas', null, [])
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(null)
  const accion = async (b, ruta) => {
    setErr(null); setOcupado(b.id)
    try { await api(`/ventas/cpe/bajas/${b.id}/${ruta}`, { metodo: 'POST' }) } catch (ex) { setErr(ex) } finally { setOcupado(null); cargar() }
  }
  return (
    <>
      <Encabezado titulo="Comunicaciones de baja" descripcion="Facturas y notas de serie F aceptadas y no entregadas al cliente, dadas de baja ante SUNAT hasta el sétimo día desde su CDR (pasado el plazo se emite una nota de crédito). Se generan desde el comprobante electrónico de la venta; aquí se envían, se consulta su ticket y, aceptadas, la venta se revierte con su asiento espejo, el reingreso al almacén y la cuenta por cobrar." />
      <Error error={error || err} />
      <Tabla filas={datos} columnas={[
        { campo: 'identificador', titulo: 'Comunicación' }, { campo: 'fecha_referencia', titulo: 'Emisión de los comprobantes' },
        { campo: 'lineas', titulo: 'Comprobantes', ver: (b) => b.lineas.map((l) => `${l.comprobante} · ${l.cliente} · ${soles(l.total)} · ${l.motivo}${l.documento ? ` (${l.documento})` : ''}`).join(' | ') },
        { campo: 'estado', titulo: 'Estado', ver: (b) => <>{ESTADO_BAJA[b.estado]}{b.ticket && ` · ticket ${b.ticket}`}{b.descripcion && ` · ${b.codigo ? `${b.codigo}: ` : ''}${b.descripcion}`}{['aceptado', 'observado'].includes(b.estado) && (b.aplicada ? ' · revertida en NEX.IA' : ' · falta revertir en NEX.IA')}</> },
        { campo: 'acciones', titulo: '', ver: (b) => <div className="fila">
          {['firmado', 'excepcion', 'error'].includes(b.estado) && <button disabled={ocupado === b.id} onClick={() => accion(b, 'enviar')}>Enviar</button>}
          {b.estado === 'enviado' && <button disabled={ocupado === b.id} onClick={() => accion(b, 'consultar')}>Consultar ticket</button>}
          {['aceptado', 'observado'].includes(b.estado) && !b.aplicada && <button disabled={ocupado === b.id} onClick={() => accion(b, 'aplicar')}>Revertir en NEX.IA</button>}
          <button className="secundario" onClick={() => descargar(`/ventas/cpe/bajas/${b.id}/xml`)}>XML</button></div> }]} />
    </>
  )
}

const aBase64 = (archivo) => new Promise((ok, mal) => {
  const r = new FileReader()
  r.onload = () => ok(String(r.result).split(',')[1])
  r.onerror = () => mal(r.error)
  r.readAsDataURL(archivo)
})

export function EmisionElectronica({ ir }) {
  const d = useDatos('/ventas/cpe/emisor', null, [])
  const [f, setF] = useState(null)
  const [pfx, setPfx] = useState(null)
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(false)
  useEffect(() => {
    if (d.datos) setF({ establecimiento: d.datos.establecimiento, nombre_comercial: d.datos.nombre_comercial || '', cuenta_detracciones: d.datos.cuenta_detracciones || '',
      url: d.datos.url || '', usuario: d.datos.usuario || '', clave: '', certificado_clave: '' })
  }, [d.datos])
  if (!f) return <Error error={d.error} />
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const guardar = async (e) => {
    e.preventDefault(); setErr(null); setOk(false)
    const cuerpo = Object.fromEntries(Object.entries({ ...f, certificado_clave: pfx ? f.certificado_clave : '' }).filter(([, v]) => v !== ''))
    try {
      if (pfx) cuerpo.certificado_pfx = await aBase64(pfx)
      await api('/ventas/cpe/emisor', { metodo: 'PUT', cuerpo }); setPfx(null); setOk(true); d.cargar()
    } catch (ex) { setErr(ex) }
  }
  const e = d.datos
  return (
    <form onSubmit={guardar}>
      <Encabezado titulo="Emisión electrónica" descripcion="Datos del emisor, certificado digital y proveedor (SUNAT o la OSE contratada). La clave y el certificado se guardan cifrados con la llave del servidor y nunca se muestran." />
      <Error error={err} />
      {ok && <div className="aviso">Guardado.</div>}
      <div className="tarjeta">
        <h3 className="titulo-bloque">Emisor</h3>
        <div className="fila">
          <label>Código de establecimiento<input required pattern="[0-9]{4}" value={f.establecimiento} onChange={set('establecimiento')} /></label>
          <label style={{ flex: 1 }}>Nombre comercial<input maxLength="150" value={f.nombre_comercial} onChange={set('nombre_comercial')} /></label>
          <label>Cuenta de detracciones (Banco de la Nación)<input pattern="[0-9-]{6,20}" value={f.cuenta_detracciones} onChange={set('cuenta_detracciones')} /></label>
        </div>
      </div>
      <div className="tarjeta">
        <h3 className="titulo-bloque">Certificado digital</h3>
        <p>{e.certificado_titular ? <>Registrado: {e.certificado_titular} · vence el {e.certificado_vence}</> : 'Sin certificado: no se puede firmar.'}</p>
        <div className="fila">
          <label>Archivo .pfx o .p12<input type="file" accept=".pfx,.p12" onChange={(x) => setPfx(x.target.files[0] || null)} /></label>
          {pfx && <label>Clave del certificado<input type="password" required autoComplete="new-password" value={f.certificado_clave} onChange={set('certificado_clave')} /></label>}
        </div>
      </div>
      <div className="tarjeta">
        <h3 className="titulo-bloque">Proveedor de envío</h3>
        <p className="nota">Dirección del servicio sendBill de SUNAT o de la OSE, y el usuario SOL secundario (o el que da la OSE) sin el RUC. Deje la clave en blanco para conservar la registrada.</p>
        <div className="fila">
          <label style={{ flex: 2 }}>Dirección (https)<input type="url" pattern="https://.*" value={f.url} onChange={set('url')} /></label>
          <label>Usuario<input value={f.usuario} onChange={set('usuario')} /></label>
          <label>Clave<input type="password" autoComplete="new-password" value={f.clave} onChange={set('clave')} /></label>
        </div>
      </div>
      <div className="fila"><button>Guardar</button><button type="button" className="secundario" onClick={() => ir('ventas')}>Volver a ventas</button></div>
    </form>
  )
}

export function VentaNueva({ ir, embarque }) {
  const cat = useDatos('/ventas/catalogos', null, []).datos
  const terceros = (useDatos('/terceros', { limite: 200 }, []).datos || []).filter((t) => t.es_cliente)
  const items = useDatos('/maestros/items', null, []).datos || []
  const centros = useDatos('/maestros/centros_costo', null, []).datos || []
  const viajes = useDatos(activo('transporte') ? '/transporte/viajes' : null, null, []).datos || []   // D-215: flete facturado por viaje
  const almacenes = useDatos('/maestros/almacenes', null, []).datos || []
  const ventas = useDatos('/ventas', { periodo: periodoActual() }, []).datos || []
  const [f, setF] = useState({ tipo: '01', cliente_id: '', serie: '', numero: '', fecha_emision: hoy(), fecha_vencimiento: '', moneda: 'PEN', tipo_cambio: '',
    detraccion_codigo: '', detraccion_valor_referencial: '', referencia_id: '', motivo: '', tasa: '', borrador: false })
  const [lineas, setLineas] = useState([{ ...lineaVacia }])
  const [err, setErr] = useState(null)
  const [hecha, setHecha] = useState(null)
  const propuesta = useDatos(embarque ? `/comercial/embarques/${embarque}/factura-exportacion` : null, null, [embarque]).datos
  useEffect(() => {
    if (!propuesta) return
    setF((x) => ({ ...x, tipo: '01', cliente_id: propuesta.cliente_id, moneda: propuesta.moneda, embarque_id: propuesta.embarque_id, serie: x.serie || 'F001' }))
    setLineas(propuesta.lineas.map((l) => ({ ...lineaVacia, descripcion: l.descripcion, cantidad: String(l.cantidad), afectacion: '40', base: l.valor })))
  }, [propuesta])
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const setLinea = (i, k) => (e) => setLineas(lineas.map((l, j) => (j === i ? { ...l, [k]: e.target.value } : l)))
  const nota = f.tipo === '07' || f.tipo === '08'
  const aviso = terceros.find((t) => t.id === f.cliente_id)?.aviso_sunat
  const base = lineas.reduce((s, l) => s + (Number(l.base) || 0), 0)
  const tasas = useDatos(f.fecha_emision ? '/tasas-igv' : null, { fecha: f.fecha_emision }, [f.fecha_emision])
  const puedeEspecial = !nota && tasas.datos?.aplica === 'especial'
  const pct = Number(puedeEspecial && f.tasa !== 'general' ? tasas.datos.especial.total : 18)
  const igv = lineas.reduce((s, l) => s + (l.afectacion === '10' ? Math.round((Number(l.base) || 0) * pct) / 100 : 0), 0)
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    const limpio = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== '' && v !== null))
    const { tasa, ...resto } = f
    const cuerpo = limpio({ ...resto, igv_tasa_especial: puedeEspecial && tasa === 'general' ? false : '', detraccion_codigo: f.tipo === '01' ? f.detraccion_codigo : '', detraccion_valor_referencial: f.tipo === '01' && f.detraccion_codigo === '027' ? f.detraccion_valor_referencial : '', referencia_id: nota ? f.referencia_id : '', motivo: nota ? f.motivo : '', tipo_cambio: f.moneda === 'USD' ? f.tipo_cambio : '' })
    cuerpo.lineas = lineas.map(limpio)
    try { setHecha(await api('/ventas', { metodo: 'POST', cuerpo })) } catch (ex) { setErr(ex) }
  }
  if (hecha) {
    return (
      <div className="tarjeta exito">
        <h2>Venta registrada: {hecha.serie}-{hecha.numero}</h2>
        {hecha.avisos.map((a) => <div key={a} className="aviso grave">{a}</div>)}
        <p>{hecha.tipo_nombre} a {hecha.cliente_nombre} · total {soles(hecha.total)} · {hecha.estado}{hecha.registro ? ` · ${hecha.registro}` : ''}
          {hecha.detraccion_importe && <> · detracción {soles(hecha.detraccion_importe)}</>}</p>
        <div className="fila">{hecha.asiento_id && <button onClick={() => ir(`asiento/${hecha.asiento_id}`)}>Ver asiento</button>}
          <button className="secundario" onClick={() => ir('ventas')}>Volver a ventas</button></div>
      </div>
    )
  }
  return (
    <form onSubmit={enviar}>
      <Encabezado titulo={propuesta ? `Factura de exportación del embarque ${propuesta.embarque}` : 'Registrar venta'} descripcion="Comprobante emitido al cliente: el ingreso va a la cuenta de venta del rubro y, si el bien sale del almacén, se registra también su costo de ventas." />
      {propuesta && <div className="aviso">Pedido {propuesta.po_numero} · {propuesta.incoterm} · {propuesta.moneda} {soles(propuesta.total)} (FOB {soles(propuesta.fob)}). Elija el producto de cada línea y la serie de la factura; las líneas van como exportación (afectación 40).</div>}
      <Error error={err} />
      <div className="tarjeta">
      <h3 className="titulo-bloque">Comprobante</h3>
      <div className="fila">
        <label>Tipo<select value={f.tipo} onChange={set('tipo')}>{(cat?.tipos || []).map((t) => <option key={t.codigo} value={t.codigo}>{t.codigo} · {t.descripcion}</option>)}</select></label>
        <label style={{ flex: 1 }}>Cliente<select required value={f.cliente_id} onChange={set('cliente_id')}><option value="" disabled>— elegir —</option>
          {terceros.map((t) => <option key={t.id} value={t.id}>{t.aviso_sunat ? '⚠ ' : ''}{t.nombre} ({t.numero_documento})</option>)}</select></label>
        <label>Serie<input required value={f.serie} placeholder="F001" pattern="[A-Z0-9]{4}" onChange={(e) => setF({ ...f, serie: e.target.value.toUpperCase() })} /></label>
        <label>Número<input required value={f.numero} pattern="[0-9]{1,8}" onChange={set('numero')} /></label>
      </div>
      {aviso && <div className="aviso grave">{aviso}</div>}
      <div className="fila">
        <label>Emisión<input type="date" required value={f.fecha_emision} onChange={set('fecha_emision')} /></label>
        <label>Vencimiento<input type="date" value={f.fecha_vencimiento} onChange={set('fecha_vencimiento')} /></label>
        <label>Moneda<select value={f.moneda} onChange={set('moneda')}><option value="PEN">Soles</option><option value="USD">Dólares</option></select></label>
        {f.moneda === 'USD' && <label>Tipo de cambio<input required value={f.tipo_cambio} placeholder="3.750" onChange={set('tipo_cambio')} /></label>}
        {puedeEspecial && <label title="Ley 31556 y Ley 32219: MYPE de restaurante, hotel o alojamiento">Tasa del IGV<select value={f.tasa} onChange={set('tasa')}>
          <option value="">Especial ({tasas.datos.especial.total} %)</option><option value="general">General ({tasas.datos.general.total} %)</option></select></label>}
        {f.tipo === '01' && <label>Detracción<select value={f.detraccion_codigo} onChange={set('detraccion_codigo')}><option value="">—</option>
          {(cat?.detracciones || []).map((d) => <option key={d.codigo} value={d.codigo}>{d.codigo} · {d.descripcion} ({Number(d.tasa) * 100} %)</option>)}</select></label>}
        {f.tipo === '01' && f.detraccion_codigo === '027' && <label title="Carga efectiva por el valor por TM de la ruta (D.S. 020-2021-MTC); la detracción va sobre el mayor entre este y el importe">
          Valor referencial S/<input inputMode="decimal" placeholder="opcional" value={f.detraccion_valor_referencial} onChange={set('detraccion_valor_referencial')} /></label>}
      </div>
      {nota && (
        <div className="fila">
          <label style={{ flex: 1 }}>Comprobante que modifica<select required value={f.referencia_id} onChange={set('referencia_id')}><option value="" disabled>— elegir —</option>
            {ventas.filter((c) => c.cliente_id === f.cliente_id && ['01', '03'].includes(c.tipo) && c.estado === 'confirmado')
              .map((c) => <option key={c.id} value={c.id}>{c.serie}-{c.numero} · {soles(c.total)}</option>)}</select></label>
          <label style={{ flex: 1 }}>Motivo<select required value={f.motivo} onChange={set('motivo')}><option value="" disabled>— elegir —</option>
            {((f.tipo === '07' ? cat?.motivos_nota_credito : cat?.motivos_nota_debito) || []).map((m) => <option key={m.codigo} value={m.codigo}>{m.codigo} · {m.descripcion}</option>)}</select></label>
        </div>
      )}
      </div>
      <div className="tarjeta">
      <h3 className="titulo-bloque">Detalle</h3>
      {lineas.map((l, i) => (
        <div className="fila" key={i}>
          {l.descripcion && <label style={{ flex: 2 }}>Descripción<input maxLength="250" value={l.descripcion} onChange={setLinea(i, 'descripcion')} /></label>}
          <label style={{ flex: 2 }}>Producto o servicio<select required value={l.item_id} onChange={setLinea(i, 'item_id')}><option value="" disabled>— elegir —</option>
            {items.map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label>
          <label>Cantidad<input required value={l.cantidad} onChange={setLinea(i, 'cantidad')} /></label>
          <label>Afectación<select value={l.afectacion} onChange={setLinea(i, 'afectacion')}>{(cat?.afectaciones || []).map((a) => <option key={a.codigo} value={a.codigo}>{a.codigo} · {a.descripcion}</option>)}</select></label>
          <label>Valor de venta<input required value={l.base} placeholder="0.00" onChange={setLinea(i, 'base')} /></label>
          <label>Centro de costo<select value={l.centro_costo} onChange={setLinea(i, 'centro_costo')}><option value="">—</option>
            {centros.map((c) => <option key={c.id} value={c.codigo}>{c.codigo} · {c.nombre}</option>)}</select></label>
          {activo('transporte') && <label>Viaje<select value={l.objeto_id} onChange={setLinea(i, 'objeto_id')}><option value="">—</option>
            {viajes.filter((v) => v.estado !== 'anulado').map((v) => <option key={v.id} value={v.objeto_id}>{v.registro} · {v.placa} · {v.origen} - {v.destino}</option>)}</select></label>}
          {activo('almacenes') && <label>Almacén<select value={l.almacen} onChange={setLinea(i, 'almacen')}><option value="">—</option>
            {almacenes.map((a) => <option key={a.id} value={a.codigo}>{a.codigo} · {a.nombre}</option>)}</select></label>}
          {lineas.length > 1 && <button type="button" className="secundario" onClick={() => setLineas(lineas.filter((_, j) => j !== i))}>Quitar</button>}
        </div>
      ))}
      <div className="fila"><button type="button" className="secundario" onClick={() => setLineas([...lineas, { ...lineaVacia }])}>+ Agregar línea</button></div>
      </div>
      <div className="totales"><span>Valor de venta <b>{soles(base.toFixed(2))}</b></span><span>IGV <b>{soles(igv.toFixed(2))}</b></span>
        <span className="total">Total <b>{soles((base + igv).toFixed(2))}</b></span></div>
      <div className="fila">
        <label style={{ display: 'flex', gap: 6, alignItems: 'center' }}><input type="checkbox" checked={f.borrador} onChange={set('borrador')} />Guardar como borrador (sin asiento)</label>
        <button>Registrar</button><button type="button" className="secundario" onClick={() => ir('ventas')}>Cancelar</button>
      </div>
    </form>
  )
}
