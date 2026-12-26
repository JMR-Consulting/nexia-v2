// Tesorería mínima (bloque 3.7, D-127): caja y bancos, cartera por cobrar y por pagar, cobros y pagos que cancelan un comprobante.
import { useState } from 'react'
import { api, hoyLocal, soles, subir } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const mon = (m, v) => `${m === 'PEN' ? 'S/' : 'US$'} ${soles(v)}`
const TIPO = { caja: 'Caja', banco: 'Banco', detracciones: 'Detracciones (Banco de la Nación)' }

export function CajaBancos() {
  const { datos, error, cargar } = useDatos('/tesoreria/cuentas', null, [])
  const [nueva, setNueva] = useState(null)
  const [err, setErr] = useState(null)
  const [mes, setMes] = useState(hoyLocal().slice(0, 7))
  const [cuenta, setCuenta] = useState('')
  const fin = new Date(Number(mes.slice(0, 4)), Number(mes.slice(5)), 0).getDate()
  const movs = useDatos('/tesoreria/movimientos', { desde: `${mes}-01`, hasta: `${mes}-${fin}`, ...(cuenta ? { cuenta_id: cuenta } : {}) }, [mes, cuenta])
  const crear = async (e) => {
    e.preventDefault(); setErr(null)
    try {
      await api('/tesoreria/cuentas', { metodo: 'POST', cuerpo: { codigo: nueva.codigo, nombre: nueva.nombre, tipo: nueva.tipo, moneda: nueva.moneda, saldo_inicial: nueva.saldo_inicial || '0.00',
        fecha_inicial: nueva.fecha_inicial, sobregiro: nueva.tipo === 'banco' && nueva.sobregiro, ...(nueva.cuenta_contable ? { cuenta_contable: nueva.cuenta_contable } : {}), ...(nueva.numero ? { numero: nueva.numero } : {}) } })
      setNueva(null); cargar()
    } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Caja y bancos" descripcion="Cuentas de caja, bancos y la cuenta de detracciones del Banco de la Nación, con su saldo según los cobros y pagos registrados. La cuenta contable es la que usa el asiento (104101, 101101, 107101…).">
        {!nueva && <button onClick={() => setNueva({ codigo: '', nombre: '', tipo: 'banco', moneda: 'PEN', cuenta_contable: '', numero: '', saldo_inicial: '', fecha_inicial: hoyLocal(), sobregiro: true })}>+ Nueva cuenta</button>}
      </Encabezado>
      <Error error={err || error} />
      {nueva && <form className="tarjeta" onSubmit={crear}>
        <div className="fila">
          <label style={{ maxWidth: 140 }}>Código<input required value={nueva.codigo} placeholder="BCP" onChange={(e) => setNueva({ ...nueva, codigo: e.target.value.toUpperCase() })} /></label>
          <label style={{ flex: 3 }}>Nombre<input required value={nueva.nombre} placeholder="BCP cuenta corriente soles" onChange={(e) => setNueva({ ...nueva, nombre: e.target.value })} /></label>
          <label>Tipo<select value={nueva.tipo} onChange={(e) => setNueva({ ...nueva, tipo: e.target.value, moneda: e.target.value === 'detracciones' ? 'PEN' : nueva.moneda })}>
            {Object.entries(TIPO).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          <label style={{ maxWidth: 120 }}>Moneda<select value={nueva.moneda} disabled={nueva.tipo === 'detracciones'} onChange={(e) => setNueva({ ...nueva, moneda: e.target.value })}>
            <option value="PEN">Soles</option><option value="USD">Dólares</option></select></label></div>
        <div className="fila">
          <label>Número de cuenta<input value={nueva.numero} onChange={(e) => setNueva({ ...nueva, numero: e.target.value })} /></label>
          <label style={{ maxWidth: 160 }}>Cuenta contable<input value={nueva.cuenta_contable} placeholder="104101" onChange={(e) => setNueva({ ...nueva, cuenta_contable: e.target.value })} /></label>
          <label style={{ maxWidth: 160 }}>Saldo inicial<input value={nueva.saldo_inicial} placeholder="0.00" onChange={(e) => setNueva({ ...nueva, saldo_inicial: e.target.value })} /></label>
          <label style={{ maxWidth: 190 }}>Al<input type="date" value={nueva.fecha_inicial} onChange={(e) => setNueva({ ...nueva, fecha_inicial: e.target.value })} /></label>
          {nueva.tipo === 'banco' && <label style={{ maxWidth: 170 }}>Sobregiro<select value={nueva.sobregiro ? 'si' : 'no'} onChange={(e) => setNueva({ ...nueva, sobregiro: e.target.value === 'si' })}>
            <option value="si">Con sobregiro</option><option value="no">Sin sobregiro</option></select></label>}
          <button>Guardar</button><button type="button" className="secundario" onClick={() => setNueva(null)}>Cancelar</button></div>
      </form>}
      {datos && <div className="grilla">{datos.map((c) => <Indicador key={c.id} valor={mon(c.moneda, c.saldo)} rotulo={`${c.codigo} · ${TIPO[c.tipo]}`} />)}</div>}
      <Tabla filas={datos} columnas={[{ campo: 'codigo', titulo: 'Código' }, { campo: 'nombre', titulo: 'Nombre' }, { campo: 'tipo', titulo: 'Tipo', ver: (c) => TIPO[c.tipo] },
        { campo: 'numero', titulo: 'N.° de cuenta' }, { campo: 'cuenta_contable', titulo: 'Cuenta contable' },
        { campo: 'sobregiro', titulo: 'Sobregiro', ver: (c) => (c.tipo === 'banco' ? (c.sobregiro ? 'Sí' : 'No') : '') },
        { campo: 'saldo_inicial', titulo: 'Saldo inicial', num: true, ver: (c) => mon(c.moneda, c.saldo_inicial) }, { campo: 'saldo', titulo: 'Saldo', num: true, ver: (c) => <b className={Number(c.saldo) < 0 ? 'texto-alerta' : ''}>{mon(c.moneda, c.saldo)}</b> }]} />
      <h3>Movimientos</h3>
      <div className="tarjeta"><div className="fila">
        <label style={{ maxWidth: 200 }}>Mes<input type="month" value={mes} onChange={(e) => setMes(e.target.value)} /></label>
        <label style={{ maxWidth: 320 }}>Cuenta<select value={cuenta} onChange={(e) => setCuenta(e.target.value)}><option value="">Todas</option>
          {(datos || []).map((c) => <option key={c.id} value={c.id}>{c.codigo} · {c.nombre}</option>)}</select></label></div></div>
      <Error error={movs.error} />
      <Tabla filas={movs.datos} columnas={[{ campo: 'registro', titulo: 'Registro' }, { campo: 'fecha', titulo: 'Fecha', ver: (m) => <span style={{ whiteSpace: 'nowrap' }}>{m.fecha}</span> }, { campo: 'cuenta', titulo: 'Cuenta' },
        { campo: 'tipo', titulo: 'Movimiento', ver: (m) => (m.tipo === 'cobro' ? 'Cobro' : m.concepto === 'detraccion' ? 'Detracción' : 'Pago') },
        { campo: 'comprobante', titulo: 'Comprobante' }, { campo: 'tercero', titulo: 'Tercero' },
        { campo: 'moneda', titulo: 'Mon.' }, { campo: 'importe', titulo: 'Entra', num: true, ver: (m) => (m.tipo === 'cobro' ? soles(m.importe) : '') },
        { campo: 'salida', titulo: 'Sale', num: true, ver: (m) => (m.tipo === 'pago' ? soles(m.importe) : '') },
        { campo: 'detraccion', titulo: 'Detracción', num: true, ver: (m) => (m.detraccion ? soles(m.detraccion) : '') },
        { campo: 'retencion', titulo: 'Retención', num: true, ver: (m) => (m.retencion ? soles(m.retencion) : '') },
        { campo: 'percepcion', titulo: 'Percepción', num: true, ver: (m) => (m.percepcion ? soles(m.percepcion) : '') }, { campo: 'operacion', titulo: 'Operación' }]} />
    </>
  )
}

const CLASES = { comprobante: 'Comprobante', remuneracion: 'Remuneración', destajo: 'Destajo o adelanto', recibo_simple: 'Destajo con recibo simple' }

export function Cartera({ lado }) {
  const cobrar = lado === 'cobrar'
  const { datos, error, cargar } = useDatos('/tesoreria/cartera', { lado }, [lado])
  const cuentas = useDatos('/tesoreria/cuentas', null, []).datos || []
  const [sel, setSel] = useState(null)
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const [aviso, setAviso] = useState(null)
  const [alerta, setAlerta] = useState(null)
  const elegir = (d) => {
    setErr(null); setAviso(null); setSel(d)
    const det = cobrar && d.detraccion_pendiente ? d.detraccion_pendiente : ''
    setF({ cuenta_id: '', fecha: hoyLocal(), concepto: 'cancelacion', importe: (Number(d.saldo) - Number(det || 0)).toFixed(2), detraccion: det, retencion: '', percepcion: '', tipo_cambio: '', operacion: '' })
  }
  const registrar = async (e) => {
    e.preventDefault(); setErr(null)
    try {
      const r = await api(cobrar ? '/tesoreria/cobros' : '/tesoreria/pagos', { metodo: 'POST', cuerpo: { cuenta_id: f.cuenta_id, documento_id: sel.id, fecha: f.fecha, importe: f.importe,
        ...(cobrar && f.detraccion ? { detraccion: f.detraccion } : {}), ...(!cobrar ? { concepto: f.concepto } : {}), ...(f.retencion ? { retencion: f.retencion } : {}),
        ...(cobrar && f.percepcion ? { percepcion: f.percepcion } : {}), ...(sel.moneda !== 'PEN' ? { tipo_cambio: f.tipo_cambio } : {}), ...(f.operacion ? { operacion: f.operacion } : {}) } })
      setAviso(`${r.registro} registrado: saldo de ${sel.comprobante} ${mon(sel.moneda, r.documento.saldo)}`); setAlerta(r.alerta); setSel(null); setF(null); cargar()
    } catch (ex) { setErr(ex) }
  }
  const total = (datos || []).reduce((s, d) => s + (d.moneda === 'PEN' ? Number(d.saldo) : 0), 0)
  const vencido = (datos || []).filter((d) => d.vencimiento && d.vencimiento < hoyLocal()).reduce((s, d) => s + (d.moneda === 'PEN' ? Number(d.saldo) : 0), 0)
  const deCuenta = cuentas.filter((c) => c.activa && c.tipo !== 'detracciones' && (!sel || c.moneda === sel.moneda))
  const origen = !cobrar && f && cuentas.find((c) => c.id === f.cuenta_id)
  const queda = origen ? Number(origen.saldo) - Number(f.importe || 0) : 0   // D-177: la caja paga y alerta; el banco sin sobregiro no queda en negativo
  return (
    <>
      <Encabezado titulo={cobrar ? 'Por cobrar' : 'Por pagar'} descripcion={cobrar
        ? 'Comprobantes de venta con saldo, ya descontadas sus notas de crédito. Al cobrar indique lo que entró al banco, la detracción que el cliente depositó en su cuenta del Banco de la Nación y la retención del IGV que le hizo.'
        : 'Comprobantes de compra con saldo (del recibo por honorarios, el neto de la retención) y lo que se debe al personal: el neto de la planilla, el destajo y los adelantos del taller. La detracción se paga aparte, depositándola en la cuenta del proveedor en el Banco de la Nación, en soles enteros.'} />
      <Error error={error} />
      {aviso && <div className="ok">{aviso}</div>}
      {alerta && <div className="error">ALERTA · {alerta}</div>}
      <div className="grilla"><Indicador valor={(datos || []).length} rotulo="Comprobantes con saldo" /><Indicador valor={`S/ ${soles(total)}`} rotulo={cobrar ? 'Por cobrar en soles' : 'Por pagar en soles'} />
        <Indicador valor={`S/ ${soles(vencido)}`} rotulo="Vencido" tono={vencido > 0 ? 'alerta' : undefined} /></div>
      <Tabla filas={datos} alClic={elegir} columnas={[{ campo: 'comprobante', titulo: 'Comprobante', ver: (d) => <b>{d.comprobante}</b> }, ...(cobrar ? [] : [{ campo: 'clase', titulo: 'Tipo', ver: (d) => CLASES[d.clase] }]),
        { campo: 'tercero', titulo: cobrar ? 'Cliente' : 'Proveedor o trabajador' },
        { campo: 'fecha', titulo: 'Emisión' }, { campo: 'vencimiento', titulo: 'Vence', ver: (d) => (d.vencimiento ? <span className={d.vencimiento < hoyLocal() ? 'texto-alerta' : ''}>{d.vencimiento}</span> : '—') },
        { campo: 'total', titulo: 'Total', num: true, ver: (d) => mon(d.moneda, d.total) }, { campo: 'notas', titulo: 'Notas', num: true, ver: (d) => (Number(d.notas) ? soles(d.notas) : '') },
        { campo: 'cancelado', titulo: cobrar ? 'Cobrado' : 'Pagado', num: true, ver: (d) => (Number(d.cancelado) ? soles(d.cancelado) : '') },
        { campo: 'saldo', titulo: 'Saldo', num: true, ver: (d) => <b>{mon(d.moneda, d.saldo)}</b> },
        { campo: 'detraccion_pendiente', titulo: 'Detracción pendiente', num: true, ver: (d) => (d.detraccion_pendiente && Number(d.detraccion_pendiente) ? `S/ ${soles(d.detraccion_pendiente)}` : '') }]} />
      {sel && f && <form className="tarjeta" onSubmit={registrar}>
        <h3 className="titulo-bloque" style={{ marginTop: 0 }}>{cobrar ? 'Cobro' : 'Pago'} de {sel.comprobante} · {sel.tercero} · saldo {mon(sel.moneda, sel.saldo)}</h3>
        <Error error={err} />
        <div className="fila">
          {!cobrar && <label style={{ minWidth: 230 }}>Concepto<select value={f.concepto} onChange={(e) => {
            const det = e.target.value === 'detraccion'
            setF({ ...f, concepto: e.target.value, importe: det ? String(Math.round(Number(sel.detraccion_pendiente || 0))) : (Number(sel.saldo) - Number(sel.detraccion_pendiente || 0)).toFixed(2) })
          }}><option value="cancelacion">Pago del comprobante</option>{sel.detraccion_pendiente && Number(sel.detraccion_pendiente) > 0 && <option value="detraccion">Depósito de la detracción</option>}</select></label>}
          <label style={{ minWidth: 240 }}>{cobrar ? 'Entra a' : 'Sale de'}<select required value={f.cuenta_id} onChange={(e) => setF({ ...f, cuenta_id: e.target.value })}>
            <option value="">{deCuenta.length ? 'Elija la cuenta' : `No hay cuentas en ${sel.moneda}`}</option>{deCuenta.map((c) => <option key={c.id} value={c.id}>{c.codigo} · {c.nombre}</option>)}</select></label>
          <label style={{ maxWidth: 190 }}>Fecha<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
          <label style={{ maxWidth: 160 }}>Importe<input required value={f.importe} onChange={(e) => setF({ ...f, importe: e.target.value })} /></label></div>
        <div className="fila">
          {cobrar && <label style={{ maxWidth: 200 }}>Detracción depositada<input value={f.detraccion} placeholder="0.00" onChange={(e) => setF({ ...f, detraccion: e.target.value })} /></label>}
          <label style={{ maxWidth: 200 }}>Retención del IGV<input value={f.retencion} placeholder="0.00" onChange={(e) => setF({ ...f, retencion: e.target.value })} /></label>
          {cobrar && sel.moneda === 'PEN' && <label style={{ maxWidth: 230 }} title="Como agente de percepción: incluida en el importe; va a 401132">Percepción cobrada (incluida en el importe)<input value={f.percepcion} placeholder="0.00" onChange={(e) => setF({ ...f, percepcion: e.target.value })} /></label>}
          {sel.moneda !== 'PEN' && <label style={{ maxWidth: 160 }}>Tipo de cambio<input required value={f.tipo_cambio} onChange={(e) => setF({ ...f, tipo_cambio: e.target.value })} /></label>}
          <label style={{ maxWidth: 220 }}>N.° de operación o constancia<input value={f.operacion} onChange={(e) => setF({ ...f, operacion: e.target.value })} /></label>
          <button>Registrar</button><button type="button" className="secundario" onClick={() => { setSel(null); setF(null) }}>Cancelar</button></div>
        {origen && queda < 0 && <p className="texto-alerta">{origen.tipo === 'caja' ? `La caja ${origen.codigo} cierra en negativo: ${mon(origen.moneda, queda.toFixed(2))}.`
          : origen.sobregiro ? `El banco ${origen.codigo} queda en sobregiro: ${mon(origen.moneda, queda.toFixed(2))}.`
          : `El banco ${origen.codigo} no tiene sobregiro y quedaría en ${mon(origen.moneda, queda.toFixed(2))}: no se registrará.`}</p>}
      </form>}
    </>
  )
}

// D-187: la cartera contra las cuentas 12 y 42 a una fecha de corte
export function ControlCartera() {
  const [f, setF] = useState({ fecha: hoyLocal(), solo_diferencias: true })
  const d = useDatos('/controles/cartera', f, [f.fecha, f.solo_diferencias])
  const x = d.datos
  const num = (v) => Number(v).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  return (
    <>
      <Encabezado titulo="Cartera contra contabilidad" descripcion="A la fecha de corte, el saldo de la cartera por tercero y moneda debe ser el saldo de la 12 (por cobrar) y de la 42 (por pagar) con su anexo. Una diferencia es un asiento manual sin cartera, un comprobante que no llegó a Tesorería o un cobro o pago registrado solo en uno de los dos." />
      <div className="fila">
        <label>Fecha de corte<input type="date" value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
        <label className="casilla"><input type="checkbox" checked={f.solo_diferencias} onChange={(e) => setF({ ...f, solo_diferencias: e.target.checked })} /> Solo diferencias</label>
      </div>
      <Error error={d.error} />
      {x && (
        <>
          <div className="grilla"><Indicador rotulo="Terceros con diferencia" valor={x.diferencias} /></div>
          <Tabla filas={x.lineas} columnas={[{ campo: 'cuenta', titulo: 'Cuenta' }, { campo: 'tercero_documento', titulo: 'RUC/DNI' }, { campo: 'tercero', titulo: 'Tercero' },
            { campo: 'moneda', titulo: 'Moneda' }, { campo: 'cartera', titulo: 'Cartera', num: true, ver: (y) => num(y.cartera) },
            { campo: 'contabilidad', titulo: 'Contabilidad', num: true, ver: (y) => num(y.contabilidad) },
            { campo: 'diferencia', titulo: 'Diferencia', num: true, ver: (y) => (Number(y.diferencia) ? <b className="alerta">{num(y.diferencia)}</b> : num(y.diferencia)) }]} />
        </>)}
    </>
  )
}


// D-196: conciliación bancaria. Se carga el extracto del banco (CSV o Excel), se concilia solo lo que coincide por número de operación
// o por importe y fecha cercana, y lo demás se concilia a mano; el resumen cuadra saldo según banco y según libros.
export function ConciliacionBancaria() {
  const cuentas = (useDatos('/tesoreria/cuentas', null, []).datos || []).filter((c) => c.tipo !== 'caja')
  const [cuenta, setCuenta] = useState('')
  const lista = useDatos(cuenta ? `/tesoreria/cuentas/${cuenta}/extractos` : null, null, [cuenta])
  const [vista, setVista] = useState(null)
  const [f, setF] = useState({ saldo_inicial: '', saldo_final: '', desde: '', hasta: '' })
  const [archivo, setArchivo] = useState(null)
  const [elegido, setElegido] = useState({})
  const [err, setErr] = useState(null)
  const abrir = async (id) => { setErr(null); try { setVista(await api(`/tesoreria/extractos/${id}`)) } catch (ex) { setErr(ex) } }
  const cargar = async (e) => {
    e.preventDefault(); setErr(null)
    const campos = Object.fromEntries(Object.entries(f).filter(([, v]) => v !== ''))
    try { setVista(await subir(`/tesoreria/cuentas/${cuenta}/extractos`, campos, archivo)); lista.cargar() } catch (ex) { setErr(ex) }
  }
  const conciliar = async (linea, movimiento_id) => {
    setErr(null)
    try { setVista(await api(`/tesoreria/extractos/${vista.id}/lineas/${linea}`, { metodo: 'PUT', cuerpo: { movimiento_id } })); lista.cargar() } catch (ex) { setErr(ex) }
  }
  // D-203: comisión, ITF o interés del banco que la empresa no tenía: se registra con su asiento y queda conciliada
  const registrar = async (l, concepto, igv) => {
    setErr(null)
    const tc = vista.moneda !== 'PEN' ? window.prompt(`Tipo de cambio del ${l.fecha}`) : null
    if (vista.moneda !== 'PEN' && !tc) return
    try { setVista(await api(`/tesoreria/extractos/${vista.id}/lineas/${l.linea}/registro`, { metodo: 'POST', cuerpo: { concepto, ...(igv === false ? { igv: false } : {}), ...(tc ? { tipo_cambio: tc } : {}) } })); lista.cargar() } catch (ex) { setErr(ex) }
  }
  const FORMA = { automatica: 'automática', manual: 'manual', registrada: 'registrada desde el extracto' }
  const quitar = async () => {
    if (!window.confirm('¿Quitar este extracto y sus conciliaciones? Los cobros y pagos no cambian.')) return
    try { await api(`/tesoreria/extractos/${vista.id}`, { metodo: 'DELETE' }); setVista(null); lista.cargar() } catch (ex) { setErr(ex) }
  }
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const r = vista?.resumen
  return (
    <>
      <Encabezado titulo="Conciliación bancaria" descripcion="Cargue el extracto del banco (CSV o Excel de la banca por internet) con sus saldos: NEX.IA concilia lo que coincide por número de operación o por importe y fecha, y deja el resto para conciliar a mano." />
      <Error error={err} />
      <div className="fila">
        <label>Cuenta<select value={cuenta} onChange={(e) => { setCuenta(e.target.value); setVista(null) }}><option value="">— elegir —</option>
          {cuentas.map((c) => <option key={c.id} value={c.id}>{c.codigo} · {c.nombre} ({c.moneda})</option>)}</select></label>
      </div>
      {cuenta && <form className="tarjeta" onSubmit={cargar}>
        <h3 className="titulo-bloque">Cargar extracto</h3>
        <div className="fila">
          <label>Archivo<input type="file" required accept=".csv,.txt,.xlsx" onChange={(e) => setArchivo(e.target.files[0] || null)} /></label>
          <label>Saldo inicial<input required value={f.saldo_inicial} placeholder="0.00" onChange={set('saldo_inicial')} /></label>
          <label>Saldo final<input required value={f.saldo_final} placeholder="0.00" onChange={set('saldo_final')} /></label>
          <label>Desde<input type="date" value={f.desde} onChange={set('desde')} /></label>
          <label>Hasta<input type="date" value={f.hasta} onChange={set('hasta')} /></label>
          <button>Cargar y conciliar</button>
        </div>
      </form>}
      {cuenta && <Tabla filas={lista.datos} columnas={[{ campo: 'desde', titulo: 'Desde' }, { campo: 'hasta', titulo: 'Hasta' }, { campo: 'archivo', titulo: 'Archivo' },
        { campo: 'saldo_final', titulo: 'Saldo final', num: true, ver: (x) => mon(x.moneda, x.saldo_final) },
        { campo: 'conciliadas', titulo: 'Conciliadas', ver: (x) => `${x.conciliadas} de ${x.operaciones}` },
        { campo: 'id', titulo: '', ver: (x) => <button className="secundario" onClick={() => abrir(x.id)}>Abrir</button> }]} />}
      {vista && <div className="tarjeta">
        <h3>Extracto {vista.cuenta} del {vista.desde} al {vista.hasta}</h3>
        <div className="grilla">
          <Indicador valor={mon(vista.moneda, r.saldo_banco)} rotulo={`Saldo según banco · sin registrar en la empresa ${soles(r.banco_sin_registrar)}`} />
          <Indicador valor={mon(vista.moneda, r.saldo_libros)} rotulo={`Saldo según libros · en tránsito ${soles(r.en_transito)}`} />
          <Indicador valor={mon(vista.moneda, r.diferencia)} rotulo={Number(r.diferencia) ? 'Diferencia por revisar' : 'Conciliación cuadrada'} />
        </div>
        <Tabla filas={vista.lineas} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'descripcion', titulo: 'Descripción' }, { campo: 'operacion', titulo: 'Operación' },
          { campo: 'importe', titulo: 'Importe', num: true, ver: (l) => soles(l.importe) },
          { campo: 'movimiento', titulo: 'Conciliada con', ver: (l) => (l.movimiento_id
            ? <>{l.movimiento} ({FORMA[l.forma]}) <button className="secundario" onClick={() => conciliar(l.linea, null)}>Deshacer</button></>
            : <>{(() => { const c = vista.en_transito.filter((m) => m.importe === l.importe); return c.length ? <>
              <select value={elegido[l.linea] || ''} onChange={(e) => setElegido({ ...elegido, [l.linea]: e.target.value })}><option value="">— cobro o pago —</option>
                {c.map((m) => <option key={m.id} value={m.id}>{m.registro} · {m.fecha} · {m.comprobante} · {m.tercero}</option>)}</select>
              <button className="secundario" disabled={!elegido[l.linea]} onClick={() => conciliar(l.linea, elegido[l.linea])}>Conciliar</button></> : <>
              Sin registrar en la empresa · registrar como {Number(l.importe) < 0 && <><button className="secundario" title="Comisión gravada: separa el IGV como crédito fiscal" onClick={() => registrar(l, 'comision')}>Comisión con IGV</button>
                <button className="secundario" onClick={() => registrar(l, 'comision', false)}>Comisión sin IGV</button>
                <button className="secundario" onClick={() => registrar(l, 'itf')}>ITF</button></>}
                <button className="secundario" onClick={() => registrar(l, 'interes')}>Interés</button></> })()}</>) }]} />
        {vista.en_transito.length > 0 && <><h4>Partidas en tránsito (registradas en la empresa, aún no en el banco)</h4>
          <Tabla filas={vista.en_transito} columnas={[{ campo: 'registro', titulo: 'Movimiento' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'comprobante', titulo: 'Comprobante' },
            { campo: 'tercero', titulo: 'Tercero' }, { campo: 'importe', titulo: 'Importe', num: true, ver: (m) => soles(m.importe) }]} /></>}
        <div className="fila"><button className="secundario" onClick={quitar}>Quitar extracto</button><button className="secundario" onClick={() => setVista(null)}>Cerrar</button></div>
      </div>}
    </>
  )
}

// D-210: control de bancarización (TUO de la Ley 28194, arts. 4 y 8): comprobantes desde S/ 2,000 o US$ 500 cancelados con efectivo de caja
export function Bancarizacion() {
  const [q, setQ] = useState({ periodo: new Date().toISOString().slice(0, 7), lado: '' })
  const valido = /^[0-9]{4}-(0[1-9]|1[0-2])$/.test(q.periodo)
  const d = useDatos(valido ? '/tesoreria/controles/bancarizacion' : null, q, [q.periodo, q.lado])
  const x = d.error || !valido ? null : d.datos
  return (
    <>
      <Encabezado titulo="Bancarización" descripcion="Comprobantes desde S/ 2,000 o US$ 500 (sobre el total de la obligación, no por cuota) cancelados en el mes con efectivo de caja. El pago al proveedor sin medio de pago no permite deducir el gasto o costo ni usar el crédito fiscal." />
      <div className="fila">
        <label style={{ maxWidth: 160 }}>Periodo<input value={q.periodo} onChange={(e) => setQ({ ...q, periodo: e.target.value })} /></label>
        <label style={{ maxWidth: 200 }}>Lado<select value={q.lado} onChange={(e) => setQ({ ...q, lado: e.target.value })}><option value="">Pagos y cobros</option><option value="pagar">Pagos a proveedores</option><option value="cobrar">Cobros a clientes</option></select></label>
      </div>
      <Error error={d.error} />
      {x && <Tabla filas={x.comprobantes} columnas={[{ campo: 'lado', titulo: 'Lado', ver: (c) => (c.lado === 'pagar' ? 'Pago' : 'Cobro') }, { campo: 'comprobante', titulo: 'Comprobante' },
        { campo: 'tercero', titulo: 'Tercero' }, { campo: 'fecha', titulo: 'Emisión' }, { campo: 'total', titulo: 'Total', num: true, ver: (c) => `${c.moneda} ${c.total}` },
        { campo: 'en_efectivo', titulo: 'En efectivo', num: true, ver: (c) => `${c.moneda} ${c.en_efectivo}` }, { campo: 'cajas', titulo: 'Caja' }, { campo: 'riesgo', titulo: 'Riesgo' }]} />}
    </>
  )
}

// D-232: pago del PDT 621, la PLAME o una boleta 1662 con su salida del banco y su asiento (plantilla tesoreria.pago_tributo)
const FORMULARIOS = { 621: ['PDT 621 IGV-Renta', ['igv', 'renta_tercera']], 601: ['PLAME (PDT 601)', ['essalud', 'onp', 'renta_quinta', 'renta_cuarta']],
  1662: ['Boleta de pago 1662', ['igv', 'renta_tercera', 'renta_cuarta', 'renta_quinta', 'essalud', 'onp']] }
const CONCEPTOS = { igv: 'IGV', renta_tercera: 'Renta de tercera (pago a cuenta)', renta_cuarta: 'Retenciones de cuarta', renta_quinta: 'Renta de quinta', essalud: 'EsSalud', onp: 'ONP' }

export function PagoTributos() {
  const hoy = hoyLocal()
  const vacio = { cuenta_id: '', fecha: hoy, formulario: '621', periodo: hoy.slice(0, 7), numero_orden: '', operacion: '', conceptos: {} }
  const [f, setF] = useState(vacio)
  const [periodo, setPeriodo] = useState('')
  const [err, setErr] = useState(null)
  const [hecho, setHecho] = useState(null)
  const cuentas = useDatos('/tesoreria/cuentas', null, [])
  const lista = useDatos(`/tesoreria/tributos${periodo ? `?periodo=${periodo}` : ''}`, null, [periodo])
  const soles_ = (cuentas.datos || []).filter((c) => c.moneda === 'PEN' && c.activa !== false)
  // D-233: SUNAT cobra cada tributo en soles enteros; la diferencia con el libro va a 659902 o 759904
  const libro = Object.values(f.conceptos).reduce((a, v) => a + (Number(v) || 0), 0)
  const total = Object.values(f.conceptos).reduce((a, v) => a + Math.round(Number(v) || 0), 0)
  const redondeo = total - libro
  const pagar = async (e) => {
    e.preventDefault(); setErr(null); setHecho(null)
    const conceptos = Object.fromEntries(Object.entries(f.conceptos).filter(([, v]) => Number(v) > 0))
    try {
      const r = await api('/tesoreria/tributos', { metodo: 'POST', cuerpo: { cuenta_id: f.cuenta_id, fecha: f.fecha, formulario: f.formulario, periodo: f.periodo, conceptos,
        ...(f.numero_orden ? { numero_orden: f.numero_orden } : {}), ...(f.operacion ? { operacion: f.operacion } : {}) } })
      setHecho(`Pago registrado: ${FORMULARIOS[r.formulario][0]} ${r.periodo} por S/ ${soles(r.total)}, con su asiento.`); setF({ ...vacio, cuenta_id: f.cuenta_id }); lista.cargar(); cuentas.cargar()
    } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo="Pago de tributos" descripcion="Pago del PDT 621, la PLAME o una boleta 1662 desde una cuenta en soles. Registre cada concepto con el importe del libro: SUNAT cobra soles enteros y el redondeo va a 659902 o 759904. Las cuentas se cambian en las plantillas de asiento." />
      <form onSubmit={pagar}>
        <div className="fila">
          <label>Cuenta<select required value={f.cuenta_id} onChange={(e) => setF({ ...f, cuenta_id: e.target.value })}><option value="">—</option>
            {soles_.map((c) => <option key={c.id} value={c.id}>{c.codigo} · {c.nombre} (S/ {soles(c.saldo)})</option>)}</select></label>
          <label style={{ maxWidth: 170 }}>Fecha de pago<input type="date" required value={f.fecha} onChange={(e) => setF({ ...f, fecha: e.target.value })} /></label>
          <label>Formulario<select value={f.formulario} onChange={(e) => setF({ ...f, formulario: e.target.value, conceptos: {} })}>
            {Object.entries(FORMULARIOS).map(([k, [t]]) => <option key={k} value={k}>{t}</option>)}</select></label>
          <label style={{ maxWidth: 150 }}>Periodo<input type="month" required value={f.periodo} onChange={(e) => setF({ ...f, periodo: e.target.value })} /></label>
          <label style={{ maxWidth: 170 }}>N.° de orden<input value={f.numero_orden} inputMode="numeric" onChange={(e) => setF({ ...f, numero_orden: e.target.value.replace(/\D/g, '') })} /></label>
        </div>
        <div className="fila">
          {FORMULARIOS[f.formulario][1].map((c) => <label key={c} style={{ maxWidth: 200 }}>{CONCEPTOS[c]}<input inputMode="decimal" value={f.conceptos[c] || ''} placeholder="0.00"
            onChange={(e) => setF({ ...f, conceptos: { ...f.conceptos, [c]: e.target.value } })} /></label>)}
          <button disabled={!f.cuenta_id || total <= 0}>Pagar S/ {soles(total.toFixed(2))}</button>
          {Math.abs(redondeo) >= 0.005 && <span className="nota">Redondeo SUNAT: {redondeo > 0 ? '+' : '−'}{soles(Math.abs(redondeo).toFixed(2))} ({redondeo > 0 ? '659902' : '759904'})</span>}
        </div>
      </form>
      {hecho && <p className="nota">{hecho}</p>}
      <Error error={err || cuentas.error || lista.error} />
      <h3>Pagos registrados</h3>
      <div className="fila"><label style={{ maxWidth: 170 }}>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label></div>
      <Tabla nombre="pagos_de_tributos" filas={lista.datos || []} columnas={[{ campo: 'fecha', titulo: 'Fecha' }, { campo: 'formulario', titulo: 'Formulario', ver: (x) => FORMULARIOS[x.formulario][0] },
        { campo: 'periodo', titulo: 'Periodo' }, { campo: 'numero_orden', titulo: 'N.° de orden' },
        { campo: 'conceptos', titulo: 'Conceptos', ver: (x) => Object.entries(x.conceptos).map(([k, v]) => `${CONCEPTOS[k]} ${soles(v)}`).join(' · ') },
        { campo: 'total', titulo: 'Pagado', ver: (x) => soles(x.total), num: true }, { campo: 'redondeo', titulo: 'Redondeo', ver: (x) => soles(x.redondeo), num: true }, { campo: 'cuenta', titulo: 'Cuenta' }]} />
    </>
  )
}
