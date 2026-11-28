// SUNAT SIRE (D-104, D-106): credenciales de la empresa y conciliación de la propuesta RCE (compras) o RVIE (ventas).
import { useState } from 'react'
import { api, periodoActual, soles, subir } from './api.js'
import { Error, Tabla, useDatos } from './comunes.jsx'

const ESTADOS = { conciliado: ['Conciliado', 'habido'], diferencia: ['Con diferencia', 'observado'], falta_en_nexia: ['Falta en NEX.IA', 'observado'],
  falta_en_sire: ['Falta en SIRE', ''] }

const LIBROS = {
  compras: { titulo: 'Conciliación con SIRE (compras)', registro: 'Registro de Compras Electrónico (RCE)', contraparte: 'Proveedor', id: 'compra',
    lista: 'Comprobantes de compra', ultima: 'del último comprobante del proveedor' },
  ventas: { titulo: 'Conciliación con SIRE (ventas)', registro: 'Registro de Ventas e Ingresos Electrónico (RVIE)', contraparte: 'Cliente', id: 'venta',
    lista: 'Comprobantes de venta', ultima: 'de la última venta al cliente' },
}

// D-104: propuesta SIRE (RCE o RVIE) contra lo registrado; lo que falta en NEX.IA pasa a borrador para revisión
export function SireConciliacion({ ir, libro }) {
  const L = LIBROS[libro]
  const [periodo, setPeriodo] = useState(periodoActual())
  const { datos, error, cargar } = useDatos(`/${libro}/sire/conciliacion`, { periodo }, [periodo, libro])
  const items = useDatos('/maestros/items', null, []).datos || []
  const centros = useDatos('/maestros/centros_costo', null, []).datos || []
  const [msg, setMsg] = useState(null)
  const [err, setErr] = useState(null)
  const [elegir, setElegir] = useState({})
  const [ocupado, setOcupado] = useState(false)
  const correr = async (f) => { setErr(null); setMsg(null); setOcupado(true); try { await f(); cargar() } catch (ex) { setErr(ex) } finally { setOcupado(false) } }
  const descargarSunat = () => correr(async () => { const r = await api('/sire/propuestas', { metodo: 'POST', cuerpo: { libro, periodo } }); setMsg(`SUNAT: ${r.leidos} comprobantes, ${r.nuevos} nuevos.`) })
  const subirArchivo = (e) => { const a = e.target.files[0]; e.target.value = ''; if (a) correr(async () => { const r = await subir('/sire/propuestas/archivo', { libro, periodo }, a); setMsg(`Archivo: ${r.leidos} comprobantes, ${r.nuevos} nuevos.`) }) }
  const borrador = (f) => correr(async () => {
    const x = elegir[f.sire_id] || {}
    await api(`/${libro}/sire/${f.sire_id}/borrador`, { metodo: 'POST', cuerpo: { ...(x.item_id ? { item_id: x.item_id } : {}), ...(x.centro_costo ? { centro_costo: x.centro_costo } : {}) } })
    setMsg(`Borrador creado: ${f.serie}-${f.numero}. Revíselo y confírmelo en «${L.lista}».`)
  })
  const r = datos?.resumen
  return (
    <>
      <h2>{L.titulo}</h2>
      <p className="nota">Propuesta del {L.registro} de SUNAT contra lo registrado en NEX.IA. Lo que falta en NEX.IA se crea en borrador con la sugerencia {L.ultima}; nada se contabiliza sin revisión.</p>
      <div className="fila"><label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
        <button disabled={ocupado} onClick={descargarSunat}>Descargar de SUNAT</button>
        <label className="secundario" style={{ cursor: 'pointer' }}>Subir archivo de la propuesta<input type="file" accept=".txt,.zip,.csv" style={{ display: 'none' }} onChange={subirArchivo} /></label>
        <button className="secundario" onClick={() => ir('sire-credenciales')}>Credenciales SIRE</button></div>
      {msg && <div className="aviso conforme">{msg}</div>}
      <Error error={error || err} />
      {r && <p>Conciliados <b>{r.conciliado}</b> · con diferencia <b>{r.diferencia}</b> · faltan en NEX.IA <b>{r.falta_en_nexia}</b> · faltan en SIRE <b>{r.falta_en_sire}</b></p>}
      <Tabla filas={datos?.comprobantes} columnas={[
        { campo: 'estado', titulo: 'Estado', ver: (f) => <span className={`etiqueta ${ESTADOS[f.estado][1]}`}>{ESTADOS[f.estado][0]}{f[`${L.id}_estado`] === 'borrador' ? ' · borrador' : ''}</span> },
        { campo: 'fecha_emision', titulo: 'Emisión' }, { campo: 'comprobante', titulo: 'Comprobante', ver: (f) => `${f.tipo_comprobante} ${f.serie}-${f.numero}` },
        { campo: 'contraparte', titulo: L.contraparte, ver: (f) => `${f.nombre_contraparte} (${f.documento_contraparte})` },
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
      <div className="fila"><button>Guardar</button><button type="button" className="secundario" onClick={() => window.history.back()}>Volver</button></div>
    </form>
  )
}
