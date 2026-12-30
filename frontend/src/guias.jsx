// Guía de remisión electrónica remitente (D-250): se genera y firma en NEX.IA, se envía a la plataforma nueva GRE de SUNAT (API REST
// con token OAuth2) y se consulta su ticket. Aceptada, Contabilidad la registra para el cruce con los comprobantes de venta.
// Guía del transportista (D-251, serie V###): la emite la empresa de transporte por el servicio que presta. D-268: hasta dos vehículos y dos
// conductores secundarios y el transporte subcontratado con la empresa que subcontrata.
import { useEffect, useState } from 'react'
import { api, descargar, hoyLocal, periodoActual } from './api.js'
import { Encabezado, Error, Tabla, useDatos } from './comunes.jsx'

const MOTIVOS = [['01', 'Venta'], ['02', 'Compra'], ['03', 'Venta con entrega a terceros'], ['04', 'Traslado entre establecimientos de la empresa'], ['05', 'Consignación'],
  ['06', 'Devolución'], ['07', 'Recojo de bienes transformados'], ['08', 'Importación'], ['09', 'Exportación'], ['13', 'Otros'], ['14', 'Venta sujeta a confirmación del comprador'],
  ['17', 'Traslado de bienes para transformación'], ['18', 'Traslado emisor itinerante de comprobantes'], ['19', 'Traslado a zona primaria']]
const ESTADO = { firmado: 'Firmada, por enviar', enviado: 'Enviada, consulte el ticket', aceptado: 'Aceptada', observado: 'Aceptada con observaciones', rechazado: 'Rechazada', error: 'Error de envío', excepcion: 'Excepción' }
const lineaVacia = { item_id: '', cantidad: '1' }
const puntoVacio = { ubigeo: '', direccion: '', establecimiento: '' }
const sinVacios = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== '' && v !== null))

function Credenciales() {
  const d = useDatos('/ventas/guias/credenciales', null, [])
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(false)
  const [ocupado, setOcupado] = useState(false)
  useEffect(() => { if (d.datos) setF({ client_id: d.datos.client_id || '', client_secret: '', url_token: d.datos.url_token, url_api: d.datos.url_api }) }, [d.datos])
  if (!f) return <Error error={d.error} />
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const guardar = async (e) => {
    e.preventDefault(); setErr(null); setOk(false); setOcupado(true)
    try { await api('/ventas/guias/credenciales', { metodo: 'PUT', cuerpo: sinVacios(f) }); setOk(true); d.cargar() } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  return (
    <form className="tarjeta" onSubmit={guardar}>
      <h3 className="titulo-bloque">Credenciales de API de SUNAT</h3>
      <p className="nota">El client_id y el client_secret se generan en el menú SOL (Empresas › Credenciales de API). El envío usa además el usuario y la clave SOL de «Emisión electrónica». El secreto se guarda cifrado y nunca se muestra; déjelo en blanco para conservar el registrado.</p>
      <Error error={err} />
      {ok && <div className="aviso">Guardado.</div>}
      <div className="fila">
        <label style={{ flex: 1 }}>client_id<input required pattern="[0-9A-Za-z-]{8,64}" value={f.client_id} onChange={set('client_id')} /></label>
        <label>client_secret<input type="password" autoComplete="new-password" required={!d.datos.configurado} minLength="8" value={f.client_secret} onChange={set('client_secret')} /></label>
      </div>
      <div className="fila">
        <label style={{ flex: 1 }}>Servicio de token<input type="url" pattern="https://.*" value={f.url_token} onChange={set('url_token')} /></label>
        <label style={{ flex: 1 }}>Servicio de envío<input type="url" pattern="https://.*" value={f.url_api} onChange={set('url_api')} /></label>
      </div>
      <button disabled={ocupado}>Guardar credenciales</button>
    </form>
  )
}

function Punto({ titulo, valor, cambiar, interno }) {
  const set = (k) => (e) => cambiar({ ...valor, [k]: e.target.value })
  return (
    <div className="fila">
      <strong style={{ minWidth: 70 }}>{titulo}</strong>
      <label>Ubigeo<input required pattern="[0-9]{6}" value={valor.ubigeo} onChange={set('ubigeo')} /></label>
      <label style={{ flex: 2 }}>Dirección<input required minLength="3" maxLength="500" value={valor.direccion} onChange={set('direccion')} /></label>
      <label>Establecimiento anexo<input required={interno} pattern="[0-9]{4}" value={valor.establecimiento} onChange={set('establecimiento')} /></label>
    </div>
  )
}

function GuiaNueva({ alGenerar }) {
  const terceros = useDatos('/terceros', { limite: 200 }, []).datos || []
  const items = useDatos('/maestros/items', null, []).datos || []
  const ventas = (useDatos('/ventas', { periodo: periodoActual() }, []).datos || []).filter((v) => ['01', '03'].includes(v.tipo))
  const [f, setF] = useState({ serie: 'T001', motivo: '01', descripcion_motivo: '', destinatario_id: '', venta_id: '', peso_bruto: '', unidad_peso: 'KGM', modalidad: '02',
    fecha_traslado: hoyLocal(), placa: '', observacion: '' })
  const [tr, setTr] = useState({ ruc: '', nombre: '', mtc: '' })
  const [co, setCo] = useState({ tipo: '1', numero: '', nombres: '', apellidos: '', licencia: '' })
  const [partida, setPartida] = useState({ ...puntoVacio })
  const [llegada, setLlegada] = useState({ ...puntoVacio })
  const [lineas, setLineas] = useState([{ ...lineaVacia }])
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const interno = f.motivo === '04'
  const publico = f.modalidad === '01'
  const setLinea = (i, k) => (e) => setLineas(lineas.map((l, j) => (j === i ? { ...l, [k]: e.target.value } : l)))
  const generar = async (e) => {
    e.preventDefault(); setErr(null); setOcupado(true)
    const cuerpo = { ...sinVacios(f), partida: sinVacios(partida), llegada: sinVacios(llegada), lineas: lineas.map(sinVacios) }
    if (interno) delete cuerpo.destinatario_id
    if (publico) { cuerpo.transportista = sinVacios(tr); delete cuerpo.placa } else cuerpo.conductor = co
    try { await api('/ventas/guias', { metodo: 'POST', cuerpo }); alGenerar() } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  return (
    <form className="tarjeta" onSubmit={generar}>
      <h3 className="titulo-bloque">Nueva guía de remisión remitente</h3>
      <Error error={err} />
      <div className="fila">
        <label>Serie<input required pattern="T[A-Z0-9]{3}" value={f.serie} onChange={set('serie')} /></label>
        <label style={{ flex: 1 }}>Motivo de traslado<select value={f.motivo} onChange={set('motivo')}>{MOTIVOS.map(([c, n]) => <option key={c} value={c}>{c} · {n}</option>)}</select></label>
        {f.motivo === '13' && <label style={{ flex: 1 }}>Descripción del motivo<input required maxLength="100" value={f.descripcion_motivo} onChange={set('descripcion_motivo')} /></label>}
        <label>Inicio del traslado<input type="date" required min={hoyLocal()} value={f.fecha_traslado} onChange={set('fecha_traslado')} /></label>
      </div>
      <div className="fila">
        {!interno && <label style={{ flex: 1 }}>Destinatario<select required value={f.destinatario_id} onChange={set('destinatario_id')}><option value="">—</option>
          {terceros.map((t) => <option key={t.id} value={t.id}>{t.numero_documento} · {t.nombre}</option>)}</select></label>}
        {['01', '14'].includes(f.motivo) && <label>Comprobante relacionado<select value={f.venta_id} onChange={set('venta_id')}><option value="">—</option>
          {ventas.map((v) => <option key={v.id} value={v.id}>{v.serie}-{v.numero}</option>)}</select></label>}
        <label>Peso bruto<input required type="number" min="0.001" step="0.001" value={f.peso_bruto} onChange={set('peso_bruto')} /></label>
        <label>Unidad<select value={f.unidad_peso} onChange={set('unidad_peso')}><option value="KGM">Kilogramos</option><option value="TNE">Toneladas</option></select></label>
      </div>
      <div className="fila">
        <label>Modalidad<select value={f.modalidad} onChange={set('modalidad')}><option value="02">02 · Transporte privado</option><option value="01">01 · Transporte público</option></select></label>
        {publico ? <>
          <label>RUC del transportista<input required pattern="(10|15|17|20)[0-9]{9}" value={tr.ruc} onChange={(e) => setTr({ ...tr, ruc: e.target.value })} /></label>
          <label style={{ flex: 1 }}>Razón social<input required minLength="2" value={tr.nombre} onChange={(e) => setTr({ ...tr, nombre: e.target.value })} /></label>
          <label>Registro MTC<input pattern="[0-9A-Z-]{1,20}" value={tr.mtc} onChange={(e) => setTr({ ...tr, mtc: e.target.value })} /></label>
        </> : <>
          <label>Placa<input required pattern="[A-Za-z0-9-]{6,9}" value={f.placa} onChange={set('placa')} /></label>
          <label>Doc. conductor<select value={co.tipo} onChange={(e) => setCo({ ...co, tipo: e.target.value })}><option value="1">DNI</option><option value="4">Carné de extranjería</option><option value="7">Pasaporte</option></select></label>
          <label>Número<input required pattern="[0-9A-Z]{8,15}" value={co.numero} onChange={(e) => setCo({ ...co, numero: e.target.value })} /></label>
          <label>Nombres<input required minLength="2" value={co.nombres} onChange={(e) => setCo({ ...co, nombres: e.target.value })} /></label>
          <label>Apellidos<input required minLength="2" value={co.apellidos} onChange={(e) => setCo({ ...co, apellidos: e.target.value })} /></label>
          <label>Licencia<input required pattern="[0-9A-Z]{9,10}" value={co.licencia} onChange={(e) => setCo({ ...co, licencia: e.target.value })} /></label>
        </>}
      </div>
      <Punto titulo="Partida" valor={partida} cambiar={setPartida} interno={interno} />
      <Punto titulo="Llegada" valor={llegada} cambiar={setLlegada} interno={interno} />
      {lineas.map((l, i) => (
        <div className="fila" key={i}>
          <label style={{ flex: 2 }}>Bien<select required value={l.item_id} onChange={setLinea(i, 'item_id')}><option value="">—</option>
            {items.map((x) => <option key={x.id} value={x.id}>{x.codigo} · {x.descripcion}</option>)}</select></label>
          <label>Cantidad<input required type="number" min="0.000001" step="any" value={l.cantidad} onChange={setLinea(i, 'cantidad')} /></label>
          {lineas.length > 1 && <button type="button" className="secundario" onClick={() => setLineas(lineas.filter((_, j) => j !== i))}>Quitar</button>}
        </div>))}
      <div className="fila">
        <button type="button" className="secundario" onClick={() => setLineas([...lineas, { ...lineaVacia }])}>Agregar bien</button>
        <label style={{ flex: 1 }}>Observación<input maxLength="250" value={f.observacion} onChange={set('observacion')} /></label>
      </div>
      <button disabled={ocupado}>Generar y firmar guía</button>
    </form>
  )
}

const DOCUMENTOS = [['09', 'Guía de remisión remitente'], ['01', 'Factura'], ['03', 'Boleta'], ['04', 'Liquidación de compra'], ['31', 'Guía de remisión transportista'],
  ['50', 'DAM'], ['52', 'Declaración simplificada'], ['80', 'Constancia de depósito de detracción'], ['81', 'Código SCOP'], ['12', 'Ticket'], ['48', 'Comprobante de operaciones'], ['49', 'Constancia IVAP']]
const INDICADORES = [['TrasladoTotal', 'Traslado total de los bienes'], ['RetornoVehiculoVacio', 'Retorno del vehículo vacío'],
  ['RetornoVehiculoEnvaseVacio', 'Retorno con envases vacíos'], ['TransbordoProgramado', 'Transbordo programado'], ['TrasporteSubcontratado', 'Transporte subcontratado']]
const conductorVacio = { tipo: '1', numero: '', nombres: '', apellidos: '', licencia: '' }

// D-268: un conductor (principal o secundario) en una fila
function FilaConductor({ titulo, valor, cambiar, quitar }) {
  const set = (k) => (e) => cambiar({ ...valor, [k]: e.target.value })
  return (
    <div className="fila">
      <label>{titulo}<select value={valor.tipo} onChange={set('tipo')}><option value="1">DNI</option><option value="4">Carné de extranjería</option><option value="7">Pasaporte</option></select></label>
      <label>Número<input required pattern="[0-9A-Z]{8,15}" value={valor.numero} onChange={set('numero')} /></label>
      <label>Nombres<input required minLength="2" value={valor.nombres} onChange={set('nombres')} /></label>
      <label>Apellidos<input required minLength="2" value={valor.apellidos} onChange={set('apellidos')} /></label>
      <label>Licencia<input required pattern="[0-9A-Z]{9,10}" value={valor.licencia} onChange={set('licencia')} /></label>
      {quitar && <button type="button" className="secundario" onClick={quitar}>Quitar</button>}
    </div>
  )
}

function GuiaTransportista({ alGenerar }) {
  const terceros = useDatos('/terceros', { limite: 200 }, []).datos || []
  const [f, setF] = useState({ serie: 'V001', remitente_id: '', destinatario_id: '', pagador: 'remitente', pagador_id: '', registro_mtc: '', peso_bruto: '', unidad_peso: 'KGM',
    fecha_traslado: hoyLocal(), placa: '', tuce: '', observacion: '' })
  const [co, setCo] = useState({ ...conductorVacio })
  const [conductores, setConductores] = useState([])
  const [vehiculos, setVehiculos] = useState([])
  const [subcontratador, setSubcontratador] = useState('')
  const [partida, setPartida] = useState({ ...puntoVacio })
  const [llegada, setLlegada] = useState({ ...puntoVacio })
  const [indicadores, setIndicadores] = useState([])
  const subcontratado = indicadores.includes('TrasporteSubcontratado')
  const [docs, setDocs] = useState([{ tipo: '09', numero: '', emisor_ruc: '' }])
  const [bienes, setBienes] = useState([{ descripcion: '', cantidad: '1', unidad: 'NIU' }])
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const fila = (lista, cambiar) => (i, k) => (e) => cambiar(lista.map((x, j) => (j === i ? { ...x, [k]: e.target.value } : x)))
  const setDoc = fila(docs, setDocs)
  const setBien = fila(bienes, setBienes)
  const opcionesTercero = terceros.map((t) => <option key={t.id} value={t.id}>{t.numero_documento} · {t.nombre}</option>)
  const generar = async (e) => {
    e.preventDefault(); setErr(null); setOcupado(true)
    const cuerpo = { ...sinVacios(f), conductor: co, partida: sinVacios(partida), llegada: sinVacios(llegada), indicadores, documentos: docs.map(sinVacios), lineas: bienes,
      vehiculos_secundarios: vehiculos.map(sinVacios), conductores_secundarios: conductores }
    if (f.pagador !== 'tercero') delete cuerpo.pagador_id
    if (subcontratado) cuerpo.subcontratador_id = subcontratador
    try { await api('/ventas/guias/transportista', { metodo: 'POST', cuerpo }); alGenerar() } catch (ex) { setErr(ex) } finally { setOcupado(false) }
  }
  return (
    <form className="tarjeta" onSubmit={generar}>
      <h3 className="titulo-bloque">Nueva guía de remisión transportista</h3>
      <Error error={err} />
      <div className="fila">
        <label>Serie<input required pattern="V[A-Z0-9]{3}" value={f.serie} onChange={set('serie')} /></label>
        <label style={{ flex: 1 }}>Remitente (cliente del servicio)<select required value={f.remitente_id} onChange={set('remitente_id')}><option value="">—</option>{opcionesTercero}</select></label>
        <label style={{ flex: 1 }}>Destinatario<select required value={f.destinatario_id} onChange={set('destinatario_id')}><option value="">—</option>{opcionesTercero}</select></label>
      </div>
      <div className="fila">
        <label>Paga el flete<select value={f.pagador} onChange={set('pagador')}><option value="remitente">El remitente</option><option value="tercero">Un tercero</option>
          {subcontratado && <option value="subcontratador">La empresa que subcontrata</option>}</select></label>
        {f.pagador === 'tercero' && <label style={{ flex: 1 }}>Tercero que paga<select required value={f.pagador_id} onChange={set('pagador_id')}><option value="">—</option>{opcionesTercero}</select></label>}
        <label>Registro MTC de la empresa<input pattern="[0-9A-Z-]{1,20}" value={f.registro_mtc} onChange={set('registro_mtc')} /></label>
        <label>Inicio del traslado<input type="date" required min={hoyLocal()} value={f.fecha_traslado} onChange={set('fecha_traslado')} /></label>
        <label>Peso bruto<input required type="number" min="0.001" step="0.001" value={f.peso_bruto} onChange={set('peso_bruto')} /></label>
        <label>Unidad<select value={f.unidad_peso} onChange={set('unidad_peso')}><option value="KGM">Kilogramos</option><option value="TNE">Toneladas</option></select></label>
      </div>
      <div className="fila">
        <label>Placa<input required pattern="[A-Za-z0-9-]{6,9}" value={f.placa} onChange={set('placa')} /></label>
        <label>TUC o certificado de habilitación<input pattern="[0-9A-Z-]{1,15}" value={f.tuce} onChange={set('tuce')} /></label>
      </div>
      {vehiculos.map((v, i) => (
        <div className="fila" key={`v${i}`}>
          <label>Placa del vehículo secundario {i + 1}<input required pattern="[A-Za-z0-9-]{6,9}" value={v.placa} onChange={(e) => setVehiculos(vehiculos.map((x, j) => (j === i ? { ...x, placa: e.target.value } : x)))} /></label>
          <label>TUC o certificado<input pattern="[0-9A-Z-]{1,15}" value={v.tuce} onChange={(e) => setVehiculos(vehiculos.map((x, j) => (j === i ? { ...x, tuce: e.target.value } : x)))} /></label>
          <button type="button" className="secundario" onClick={() => setVehiculos(vehiculos.filter((_, j) => j !== i))}>Quitar</button>
        </div>))}
      <FilaConductor titulo="Conductor principal" valor={co} cambiar={setCo} />
      {conductores.map((c, i) => <FilaConductor key={`c${i}`} titulo={`Conductor secundario ${i + 1}`} valor={c}
        cambiar={(nuevo) => setConductores(conductores.map((x, j) => (j === i ? nuevo : x)))} quitar={() => setConductores(conductores.filter((_, j) => j !== i))} />)}
      <div className="fila">
        {vehiculos.length < 2 && <button type="button" className="secundario" onClick={() => setVehiculos([...vehiculos, { placa: '', tuce: '' }])}>Agregar vehículo secundario</button>}
        {conductores.length < 2 && <button type="button" className="secundario" onClick={() => setConductores([...conductores, { ...conductorVacio }])}>Agregar conductor secundario</button>}
      </div>
      <Punto titulo="Partida" valor={partida} cambiar={setPartida} interno={false} />
      <Punto titulo="Llegada" valor={llegada} cambiar={setLlegada} interno={false} />
      <div className="fila">{INDICADORES.map(([c, n]) => <label key={c}><input type="checkbox" checked={indicadores.includes(c)}
        onChange={(e) => setIndicadores(e.target.checked ? [...indicadores, c] : indicadores.filter((x) => x !== c))} /> {n}</label>)}</div>
      {subcontratado && <div className="fila">
        <label style={{ flex: 1 }}>Empresa que subcontrata el transporte<select required value={subcontratador} onChange={(e) => setSubcontratador(e.target.value)}><option value="">—</option>{opcionesTercero}</select></label>
      </div>}
      {docs.map((d, i) => (
        <div className="fila" key={`d${i}`}>
          <label>Documento relacionado<select value={d.tipo} onChange={setDoc(i, 'tipo')}>{DOCUMENTOS.map(([c, n]) => <option key={c} value={c}>{c} · {n}</option>)}</select></label>
          <label>Número<input required pattern="[0-9A-Z-]{1,30}" value={d.numero} onChange={setDoc(i, 'numero')} /></label>
          <label>RUC del emisor<input pattern="(10|15|17|20)[0-9]{9}" value={d.emisor_ruc} onChange={setDoc(i, 'emisor_ruc')} /></label>
          {docs.length > 1 && <button type="button" className="secundario" onClick={() => setDocs(docs.filter((_, j) => j !== i))}>Quitar</button>}
        </div>))}
      <button type="button" className="secundario" onClick={() => setDocs([...docs, { tipo: '01', numero: '', emisor_ruc: '' }])}>Agregar documento</button>
      {bienes.map((b, i) => (
        <div className="fila" key={`b${i}`}>
          <label style={{ flex: 2 }}>Bien trasladado<input required maxLength="500" value={b.descripcion} onChange={setBien(i, 'descripcion')} /></label>
          <label>Cantidad<input required type="number" min="0.000001" step="any" value={b.cantidad} onChange={setBien(i, 'cantidad')} /></label>
          <label>Unidad SUNAT<input required pattern="[A-Z0-9]{1,3}" value={b.unidad} onChange={setBien(i, 'unidad')} /></label>
          {bienes.length > 1 && <button type="button" className="secundario" onClick={() => setBienes(bienes.filter((_, j) => j !== i))}>Quitar</button>}
        </div>))}
      <div className="fila">
        <button type="button" className="secundario" onClick={() => setBienes([...bienes, { descripcion: '', cantidad: '1', unidad: 'NIU' }])}>Agregar bien</button>
        <label style={{ flex: 1 }}>Observación<input maxLength="250" value={f.observacion} onChange={set('observacion')} /></label>
      </div>
      <button disabled={ocupado}>Generar y firmar guía del transportista</button>
    </form>
  )
}

export function GuiasRemision() {
  const [periodo, setPeriodo] = useState(periodoActual())
  const { datos, error, cargar } = useDatos('/ventas/guias', { periodo }, [periodo])
  const [nueva, setNueva] = useState(null)
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(null)
  const accion = async (g, ruta) => {
    setErr(null); setOcupado(g.id)
    try { await api(`/ventas/guias/${g.id}/${ruta}`, { metodo: 'POST' }) } catch (ex) { setErr(ex) } finally { setOcupado(null); cargar() }
  }
  return (
    <>
      <Encabezado titulo="Guías de remisión" descripcion="Guía de remisión electrónica remitente (serie T) y transportista (serie V): se emiten con la fecha del día, se firman con el certificado de la empresa y se envían a la plataforma GRE de SUNAT. Aceptada, la guía del remitente pasa a Contabilidad para cruzarla con las ventas; la del transportista se relaciona con la factura del flete (027)." />
      <Credenciales />
      <div className="fila">
        <label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
        <button className="secundario" onClick={() => setNueva(nueva === '09' ? null : '09')}>{nueva === '09' ? 'Cerrar' : 'Nueva guía del remitente'}</button>
        <button className="secundario" onClick={() => setNueva(nueva === '31' ? null : '31')}>{nueva === '31' ? 'Cerrar' : 'Nueva guía del transportista'}</button>
      </div>
      {nueva === '09' && <GuiaNueva alGenerar={() => { setNueva(null); cargar() }} />}
      {nueva === '31' && <GuiaTransportista alGenerar={() => { setNueva(null); cargar() }} />}
      <Error error={error || err} />
      <Tabla filas={datos} columnas={[
        { campo: 'guia', titulo: 'Guía', ver: (g) => `${g.guia} · ${g.tipo === '31' ? 'transportista' : 'remitente'}` }, { campo: 'fecha_emision', titulo: 'Emisión' }, { campo: 'fecha_traslado', titulo: 'Traslado' },
        { campo: 'motivo', titulo: 'Motivo o remitente', ver: (g) => (g.tipo === '31' ? `Remitente: ${g.remitente_nombre}` : `${g.motivo} · ${(MOTIVOS.find(([c]) => c === g.motivo) || [, ''])[1]}`) },
        { campo: 'destinatario_nombre', titulo: 'Destinatario', ver: (g) => g.destinatario_nombre || 'La propia empresa' },
        { campo: 'comprobante', titulo: 'Comprobante' },
        { campo: 'transporte', titulo: 'Transporte', ver: (g) => (g.tipo === '31' ? `Placa ${g.placa}` : g.modalidad === '01' ? `Público · ${g.transportista_nombre}` : `Privado · ${g.placa}`) },
        { campo: 'estado', titulo: 'Estado', ver: (g) => <>{ESTADO[g.estado] || g.estado}{g.ticket && ` · ticket ${g.ticket}`}{g.descripcion && ` · ${g.codigo ? `${g.codigo}: ` : ''}${g.descripcion}`}</> },
        { campo: 'acciones', titulo: '', ver: (g) => <div className="fila">
          {['firmado', 'excepcion', 'error'].includes(g.estado) && <button disabled={ocupado === g.id} onClick={() => accion(g, 'enviar')}>Enviar</button>}
          {g.estado === 'enviado' && <button disabled={ocupado === g.id} onClick={() => accion(g, 'consultar')}>Consultar ticket</button>}
          <button className="secundario" onClick={() => descargar(`/ventas/guias/${g.id}/xml`)}>XML</button></div> }]} />
    </>
  )
}
