// Contabilidad · control tributario T.2 (D-209): requerimientos de SUNAT con su plazo y la lista de comprobantes cruzada con el expediente;
// T.3 parcial: compras de proveedores no habidos o con RUC no activo según el padrón de SUNAT
import { useState } from 'react'
import { api, descargar, periodoActual, soles } from './api.js'
import { Encabezado, Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const TIPOS = { requerimiento: 'Requerimiento', carta_inductiva: 'Carta inductiva', esquela: 'Esquela', resolucion: 'Resolución', otro: 'Otro' }
const SEMAFORO = { vencido: '🔴 Vencido', por_vencer: '🟠 Por vencer', en_plazo: '🟢 En plazo', atendido: '✔ Atendido' }
const FALTA = { orden_compra: 'OC', guia_remitente: 'guía remitente', guia_transportista: 'guía transportista', contrato: 'contrato', cotizacion: 'cotización',
  conformidad: 'conformidad', correo: 'correo', comprobante_xml: 'XML', constancia_pago: 'constancia de pago', detraccion: 'detracción', otro: 'otro' }
const hoy = () => new Date().toISOString().slice(0, 10)

function lista(texto) {
  // una línea por comprobante: RUC y serie-número separados por espacio, coma, punto y coma o tabulación
  return texto.split(/\r?\n/).map((l) => l.trim()).filter(Boolean).map((l) => {
    const [ruc, comprobante] = l.split(/[\s,;\t]+/)
    return { ruc, comprobante: (comprobante || '').toUpperCase() }
  })
}

function Nuevo({ alGuardar, alCancelar }) {
  const [f, setF] = useState({ tipo: 'requerimiento', numero: '', notificacion: hoy(), modo: 'plazo', plazo_habiles: '3', vencimiento: '', materia: '', responsable: '', pedido: '' })
  const [err, setErr] = useState(null)
  const campo = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const enviar = async (e) => {
    e.preventDefault(); setErr(null)
    const cuerpo = { tipo: f.tipo, numero: f.numero.toUpperCase(), notificacion: f.notificacion, materia: f.materia, comprobantes: lista(f.pedido),
      ...(f.modo === 'plazo' ? { plazo_habiles: Number(f.plazo_habiles) } : { vencimiento: f.vencimiento }), ...(f.responsable ? { responsable: f.responsable } : {}) }
    try { alGuardar(await api('/contabilidad/requerimientos', { metodo: 'POST', cuerpo })) } catch (ex) { setErr(ex) }
  }
  return (
    <form className="tarjeta" onSubmit={enviar}>
      <Error error={err} />
      <div className="fila">
        <label style={{ maxWidth: 170 }}>Tipo<select value={f.tipo} onChange={campo('tipo')}>{Object.entries(TIPOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        <label>Número<input required pattern="[0-9A-Za-z/-]{4,40}" value={f.numero} onChange={campo('numero')} /></label>
        <label style={{ maxWidth: 170 }}>Notificado el<input required type="date" value={f.notificacion} onChange={campo('notificacion')} /></label>
        <label style={{ maxWidth: 200 }}>Vence<select value={f.modo} onChange={campo('modo')}><option value="plazo">en días hábiles</option><option value="fecha">en la fecha que fija SUNAT</option></select></label>
        {f.modo === 'plazo' ? <label style={{ maxWidth: 120 }}>Días hábiles<input required type="number" min="1" max="90" value={f.plazo_habiles} onChange={campo('plazo_habiles')} /></label>
          : <label style={{ maxWidth: 170 }}>Fecha<input required type="date" min={f.notificacion} value={f.vencimiento} onChange={campo('vencimiento')} /></label>}
      </div>
      <div className="fila">
        <label>Materia (tributo, periodos, qué pide)<input required minLength={3} maxLength={200} value={f.materia} onChange={campo('materia')} /></label>
        <label style={{ maxWidth: 240 }}>Responsable<input minLength={3} maxLength={120} value={f.responsable} onChange={campo('responsable')} /></label>
      </div>
      <label>Comprobantes que pide (uno por línea: RUC y serie-número)<textarea rows={4} value={f.pedido} onChange={campo('pedido')} placeholder="20100047218 F001-77" /></label>
      <p className="nota">El plazo en días hábiles se cuenta desde el día siguiente a la notificación, sin sábados, domingos ni feriados nacionales. Los días no laborables del
        sector público no se descuentan: presente con margen.</p>
      <div className="fila"><button>Registrar</button><button type="button" className="secundario" onClick={alCancelar}>Cancelar</button></div>
    </form>
  )
}

function Detalle({ r, alCambiar, alVolver }) {
  const [p, setP] = useState({ vencimiento: '', motivo: '' })
  const [a, setA] = useState({ presentado: hoy(), escrito: '' })
  const [err, setErr] = useState(null)
  const enviar = (ruta, cuerpo) => async (e) => {
    e.preventDefault(); setErr(null)
    try { alCambiar(await api(`/contabilidad/requerimientos/${r.id}/${ruta}`, { metodo: 'PUT', cuerpo })) } catch (ex) { setErr(ex) }
  }
  const paquete = async () => {
    setErr(null)
    try { await descargar('/contabilidad/expedientes/paquete', null, { comprobantes: r.comprobantes.map(({ ruc, comprobante }) => ({ ruc, comprobante })) }) } catch (ex) { setErr(ex) }
  }
  return (
    <>
      <Encabezado titulo={`${TIPOS[r.tipo]} ${r.numero}`} descripcion={`${r.materia} · notificado el ${r.notificacion}${r.responsable ? ` · ${r.responsable}` : ''}`}>
        <button className="secundario" onClick={alVolver}>Volver</button>
        {r.comprobantes.length > 0 && <button onClick={paquete}>Paquete de la lista (ZIP)</button>}
      </Encabezado>
      <Error error={err} />
      <div className="grilla">
        <Indicador valor={SEMAFORO[r.semaforo]} rotulo={r.presentado ? `Presentado el ${r.presentado} · ${r.escrito}` : `Vence el ${r.vence}${r.prorroga ? ' (prorrogado)' : ''}`} />
        {r.dias_habiles != null && <Indicador valor={r.dias_habiles} rotulo="Días hábiles que quedan" />}
        <Indicador valor={`${r.registrados} de ${r.comprobantes.length}`} rotulo="Comprobantes registrados" />
        <Indicador valor={`${r.completos} de ${r.comprobantes.length}`} rotulo="Con su sustento completo" />
      </div>
      <Tabla filas={r.comprobantes} columnas={[{ campo: 'ruc', titulo: 'RUC' }, { campo: 'comprobante', titulo: 'Comprobante' }, { campo: 'tercero', titulo: 'Razón social', ver: (c) => c.tercero || 'No registrado' },
        { campo: 'periodo', titulo: 'Periodo' }, { campo: 'total', titulo: 'Total', num: true, ver: (c) => (c.total ? soles(c.total) : '') },
        { campo: 'sustentos', titulo: 'Sustentos', num: true }, { campo: 'faltantes', titulo: 'Le falta', ver: (c) => c.faltantes.map((x) => FALTA[x]).join(', ') }]} />
      {!r.presentado && <div className="fila">
        <form className="tarjeta" onSubmit={enviar('prorroga', p)}>
          <h3>Prórroga concedida</h3>
          <label>Nuevo vencimiento<input required type="date" min={r.vencimiento} value={p.vencimiento} onChange={(e) => setP({ ...p, vencimiento: e.target.value })} /></label>
          <label>Motivo<input required minLength={3} maxLength={300} value={p.motivo} onChange={(e) => setP({ ...p, motivo: e.target.value })} /></label>
          <button className="secundario">Registrar prórroga</button>
        </form>
        <form className="tarjeta" onSubmit={enviar('atencion', a)}>
          <h3>Atención</h3>
          <label>Presentado el<input required type="date" min={r.notificacion} value={a.presentado} onChange={(e) => setA({ ...a, presentado: e.target.value })} /></label>
          <label>N.° de escrito o expediente<input required minLength={3} maxLength={60} value={a.escrito} onChange={(e) => setA({ ...a, escrito: e.target.value })} /></label>
          <button>Registrar atención</button>
        </form>
      </div>}
    </>
  )
}

export function Requerimientos() {
  const [semaforo, setSemaforo] = useState('')
  const d = useDatos('/contabilidad/requerimientos', semaforo ? { semaforo } : {}, [semaforo])
  const [nuevo, setNuevo] = useState(false)
  const [sel, setSel] = useState(null)
  if (sel) return <Detalle r={sel} alVolver={() => { setSel(null); d.cargar() }} alCambiar={setSel} />
  return (
    <>
      <Encabezado titulo="Requerimientos de SUNAT" descripcion="Requerimientos, cartas inductivas y esquelas con su vencimiento, su prórroga y su atención; la lista de comprobantes que piden, cruzada con el expediente tributario.">
        <button onClick={() => setNuevo(true)}>Nuevo requerimiento</button>
      </Encabezado>
      <Error error={d.error} />
      {nuevo && <Nuevo alGuardar={(r) => { setNuevo(false); d.cargar(); setSel(r) }} alCancelar={() => setNuevo(false)} />}
      <div className="fila"><label style={{ maxWidth: 200 }}>Semáforo<select value={semaforo} onChange={(e) => setSemaforo(e.target.value)}><option value="">Todos</option>
        {Object.entries(SEMAFORO).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label></div>
      <Tabla filas={d.datos} alClic={async (x) => setSel(await api(`/contabilidad/requerimientos/${x.id}`))} columnas={[{ campo: 'semaforo', titulo: 'Estado', ver: (x) => SEMAFORO[x.semaforo] },
        { campo: 'tipo', titulo: 'Tipo', ver: (x) => TIPOS[x.tipo] }, { campo: 'numero', titulo: 'Número' }, { campo: 'materia', titulo: 'Materia' },
        { campo: 'notificacion', titulo: 'Notificado' }, { campo: 'vence', titulo: 'Vence' }, { campo: 'dias_habiles', titulo: 'Días hábiles', num: true },
        { campo: 'pedidos', titulo: 'Comprobantes', num: true }, { campo: 'responsable', titulo: 'Responsable' }]} />
    </>
  )
}

export function NoHabidos() {
  const [periodo, setPeriodo] = useState(periodoActual())
  const valido = /^[0-9]{4}-(0[1-9]|1[0-2])$/.test(periodo)
  const d = useDatos(valido ? '/contabilidad/controles/no-habidos' : null, { periodo }, [periodo])
  const x = d.error || !valido ? null : d.datos
  return (
    <>
      <Encabezado titulo="Proveedores no habidos" descripcion="Compras del periodo cuyo proveedor figura en el padrón de SUNAT como no habido, no hallado o con RUC no activo: revise el crédito fiscal y el medio de pago." />
      <div className="fila"><label style={{ maxWidth: 160 }}>Periodo<input value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label></div>
      <Error error={d.error} />
      {x && !x.padron && <p className="nota">No hay padrón de SUNAT cargado: el control necesita la carga del padrón reducido de RUC.</p>}
      {x && x.padron && <p className="nota">Padrón cargado el {x.padron}.</p>}
      {x && <Tabla filas={x.comprobantes} columnas={[{ campo: 'fecha', titulo: 'Emisión' }, { campo: 'comprobante', titulo: 'Comprobante' }, { campo: 'ruc', titulo: 'RUC' },
        { campo: 'proveedor', titulo: 'Proveedor' }, { campo: 'total', titulo: 'Total', num: true, ver: (c) => soles(c.total) }, { campo: 'estado', titulo: 'Estado' }, { campo: 'condicion', titulo: 'Condición' }]} />}
    </>
  )
}

// D-223: guías de remisión sin factura. Se pegan desde Excel (serie-número, fecha, motivo, RUC del destinatario, nombre) y se cruzan con las
// guías del remitente adjuntas al expediente de las facturas y boletas de venta
const ESTADO_GUIA = { sin_factura: '🔴 Sin comprobante', facturada: '✔ Con comprobante', no_requiere: '— No es venta' }
const fechaIso = (s) => { const m = s.match(/^(\d{2})\/(\d{2})\/(\d{4})$/); return m ? `${m[3]}-${m[2]}-${m[1]}` : s }

export function GuiasSinFactura() {
  const [periodo, setPeriodo] = useState(periodoActual())
  const [estado, setEstado] = useState('sin_factura')
  const [pegado, setPegado] = useState(null)
  const [err, setErr] = useState(null)
  const [version, setVersion] = useState(0)
  const valido = /^[0-9]{4}-(0[1-9]|1[0-2])$/.test(periodo)
  const d = useDatos(valido ? '/contabilidad/controles/guias-sin-factura' : null, { periodo, ...(estado ? { estado } : {}) }, [periodo, estado, version])
  const x = d.error || !valido ? null : d.datos
  const registrar = async (e) => {
    e.preventDefault(); setErr(null)
    const guias = pegado.split(/\r?\n/).map((l) => l.split('\t').map((c) => c.trim())).filter((c) => c[0])
      .map(([guia, fecha, motivo, destinatario, nombre]) => ({ guia: guia.toUpperCase(), fecha: fechaIso(fecha || ''), motivo: (motivo || '').padStart(2, '0'),
        ...(destinatario ? { destinatario } : {}), ...(nombre ? { nombre } : {}) }))
    try { await api('/contabilidad/guias', { metodo: 'POST', cuerpo: { guias } }); setPegado(null); setVersion(version + 1) } catch (ex) { setErr(ex) }
  }
  const quitar = async (g) => { setErr(null); try { await api(`/contabilidad/guias/${g.id}`, { metodo: 'DELETE' }); setVersion(version + 1) } catch (ex) { setErr(ex) } }
  return (
    <>
      <Encabezado titulo="Guías sin comprobante" descripcion="Guías de remisión de venta (motivos 01, 03, 09, 14 y 18 del catálogo 20) que no figuran en el expediente de ninguna factura o boleta: para SUNAT son ventas no declaradas.">
        <button className="secundario" onClick={() => setPegado('')}>+ Registrar guías</button>
      </Encabezado>
      {pegado !== null && <form className="tarjeta" onSubmit={registrar}>
        <p className="nota">Pegue desde Excel una guía por fila: serie-número, fecha, motivo (catálogo 20), RUC del destinatario y nombre (los dos últimos opcionales). Si una ya estaba registrada no se registra ninguna.</p>
        <textarea rows={8} required value={pegado} onChange={(e) => setPegado(e.target.value)} placeholder={'T001-55\t12/11/2026\t01\t20100047218\tCliente S.A.C.'} />
        <div className="fila"><button>Registrar</button><button type="button" className="secundario" onClick={() => setPegado(null)}>Cancelar</button></div></form>}
      <div className="fila"><label style={{ maxWidth: 160 }}>Periodo<input value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
        <label style={{ maxWidth: 220 }}>Estado<select value={estado} onChange={(e) => setEstado(e.target.value)}><option value="">Todas</option>
          {Object.entries(ESTADO_GUIA).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label></div>
      <Error error={err || d.error} />
      {x && <div className="grilla"><Indicador rotulo="Sin comprobante" valor={x.resumen.sin_factura} /><Indicador rotulo="Con comprobante" valor={x.resumen.facturada} />
        <Indicador rotulo="No son venta" valor={x.resumen.no_requiere} /></div>}
      {x && <Tabla nombre={`guias_${periodo}`} filas={x.guias} columnas={[{ campo: 'fecha', titulo: 'Emisión' }, { campo: 'guia', titulo: 'Guía' },
        { campo: 'motivo_nombre', titulo: 'Motivo', ver: (g) => `${g.motivo} ${g.motivo_nombre}` }, { campo: 'destinatario', titulo: 'Destinatario', ver: (g) => [g.destinatario, g.nombre].filter(Boolean).join(' · ') },
        { campo: 'dias', titulo: 'Días', num: true }, { campo: 'comprobantes', titulo: 'Comprobante', ver: (g) => g.comprobantes.join(', ') },
        { campo: 'estado', titulo: 'Estado', ver: (g) => ESTADO_GUIA[g.estado] }, { campo: 'id', titulo: '', ver: (g) => <button className="secundario" onClick={() => quitar(g)}>Quitar</button> }]} />}
    </>
  )
}

const PLAZO = { vencido: '🔴 Vencido', por_vencer: '🟠 Por vencer', en_plazo: '🟢 En plazo', sin_cronograma: '⚪ Sin cronograma' }
const OBLIGACIONES = [['igv_renta', 'PDT 621 IGV-Renta'], ['plame', 'PLAME'], ['registros', 'Registros electrónicos (RVIE y RCE)']]

export function MisVencimientos() {
  const [anio, setAnio] = useState(String(new Date().getFullYear()))
  const [buc, setBuc] = useState(false)
  const [oblig, setOblig] = useState(['igv_renta', 'plame', 'registros'])
  const valido = /^[0-9]{4}$/.test(anio) && oblig.length > 0
  const q = new URLSearchParams([['anio', anio], ['buen_contribuyente', String(buc)], ...oblig.map((o) => ['obligacion', o])]).toString()
  const d = useDatos(valido ? `/contabilidad/vencimientos?${q}` : null, {}, [q])
  const x = d.error || !valido ? null : d.datos
  const marcar = (o) => setOblig(oblig.includes(o) ? oblig.filter((y) => y !== o) : [...oblig, o])
  const cuenta = (p) => (x ? x.vencimientos.filter((v) => v.plazo === p).length : 0)
  return (
    <>
      <Encabezado titulo="Mis vencimientos" descripcion="Fechas de las declaraciones mensuales de la empresa según el cronograma de SUNAT por el último dígito del RUC (R.S. 281-2022/SUNAT). Marca el plazo, no si ya se presentó." />
      <div className="fila"><label style={{ maxWidth: 120 }}>Ejercicio<input value={anio} onChange={(e) => setAnio(e.target.value)} /></label>
        {OBLIGACIONES.map(([o, t]) => <label key={o} className="check"><input type="checkbox" checked={oblig.includes(o)} onChange={() => marcar(o)} /> {t}</label>)}
        <label className="check"><input type="checkbox" checked={buc} onChange={(e) => setBuc(e.target.checked)} /> Buen contribuyente</label></div>
      <Error error={d.error} />
      {x && <>
        <p className="nota">RUC {x.ruc} · columna del cronograma: {x.grupo === 'buc' ? 'buenos contribuyentes' : `último dígito ${x.grupo}`}</p>
        <div className="grilla"><Indicador rotulo="Por vencer" valor={cuenta('por_vencer')} /><Indicador rotulo="En plazo" valor={cuenta('en_plazo')} /><Indicador rotulo="Vencidos" valor={cuenta('vencido')} /></div>
        <Tabla nombre={`vencimientos_${anio}`} filas={x.vencimientos} columnas={[{ campo: 'periodo', titulo: 'Periodo' }, { campo: 'nombre', titulo: 'Obligación' },
          { campo: 'anexo', titulo: 'Anexo' }, { campo: 'vence', titulo: 'Vence', ver: (v) => (v.vence ? v.vence.split('-').reverse().join('/') : '—') },
          { campo: 'plazo', titulo: 'Plazo', ver: (v) => PLAZO[v.plazo] }]} />
      </>}
    </>
  )
}
