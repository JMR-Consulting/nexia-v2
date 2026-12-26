// Comprobante de retención electrónico (D-252): los pagos con retención del IGV que registra Tesorería llegan aquí; se agrupan por
// proveedor y fecha de pago, se genera y firma el comprobante (serie R) y se envía a SUNAT o a la OSE.
// D-255: comprobante de percepción (serie P) desde los cobros con percepción, y resumen de reversiones (RR) de ambos.
import { useState } from 'react'
import { api, descargar, periodoActual, soles } from './api.js'
import { Encabezado, Error, Tabla, useDatos } from './comunes.jsx'

const ESTADO = { firmado: 'Firmado, por enviar', aceptado: 'Aceptado', observado: 'Aceptado con observaciones', rechazado: 'Rechazado', error: 'Sin respuesta: reenviar', excepcion: 'Excepción: reenviar', revertido: 'Revertido' }
const ESTADO_RR = { ...ESTADO, enviado: 'Enviado: consultar ticket' }

export function ComprobantesRetencion() {
  const [periodo, setPeriodo] = useState(periodoActual())
  const pendientes = useDatos('/ventas/retenciones/pagos', null, [])
  const { datos, error, cargar } = useDatos('/ventas/retenciones', { periodo }, [periodo])
  const [marcados, setMarcados] = useState([])
  const [serie, setSerie] = useState('R001')
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(null)
  const generar = async () => {
    setErr(null); setOcupado('generar')
    try { await api('/ventas/retenciones', { metodo: 'POST', cuerpo: { serie, pagos: marcados } }); setMarcados([]); pendientes.cargar(); cargar() } catch (ex) { setErr(ex) } finally { setOcupado(null) }
  }
  const enviar = async (c) => {
    setErr(null); setOcupado(c.id)
    try { await api(`/ventas/retenciones/${c.id}/enviar`, { metodo: 'POST' }) } catch (ex) { setErr(ex) } finally { setOcupado(null); cargar() }
  }
  const marcar = (p) => setMarcados(marcados.includes(p.movimiento_id) ? marcados.filter((x) => x !== p.movimiento_id) : [...marcados, p.movimiento_id])
  return (
    <>
      <Encabezado titulo="Comprobantes de retención" descripcion="Como agente de retención del IGV, la empresa retiene el 3 % al pagar facturas y notas de débito (las sujetas a detracción no se retienen). Cada pago con retención registrado en Tesorería aparece aquí; marque los del mismo proveedor y la misma fecha y genere su comprobante de retención." />
      <Error error={pendientes.error || error || err} />
      <h3 className="titulo-bloque">Pagos con retención sin comprobante</h3>
      <Tabla filas={pendientes.datos} columnas={[
        { campo: 'marca', titulo: '', ver: (p) => <input type="checkbox" checked={marcados.includes(p.movimiento_id)} onChange={() => marcar(p)} /> },
        { campo: 'fecha_pago', titulo: 'Pago' }, { campo: 'proveedor_nombre', titulo: 'Proveedor' }, { campo: 'comprobante', titulo: 'Comprobante' },
        { campo: 'pagado', titulo: 'Pagado', num: true, ver: (p) => `${p.moneda} ${p.pagado}` }, { campo: 'retenido', titulo: 'Retenido (S/)', num: true, ver: (p) => soles(p.retenido) }]} />
      <div className="fila">
        <label>Serie<input pattern="R[A-Z0-9]{3}" value={serie} onChange={(e) => setSerie(e.target.value)} /></label>
        <button disabled={!marcados.length || ocupado === 'generar'} onClick={generar}>Generar y firmar comprobante de retención</button>
      </div>
      <h3 className="titulo-bloque">Comprobantes emitidos</h3>
      <label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
      <Tabla filas={datos} columnas={[
        { campo: 'comprobante', titulo: 'Comprobante' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'proveedor_nombre', titulo: 'Proveedor' },
        { campo: 'pagos', titulo: 'Comprobantes pagados', ver: (c) => c.pagos.map((p) => p.comprobante).join(', ') },
        { campo: 'total_retenido', titulo: 'Retenido (S/)', num: true, ver: (c) => soles(c.total_retenido) },
        { campo: 'estado', titulo: 'Estado', ver: (c) => <>{ESTADO[c.estado] || c.estado}{c.descripcion && ` · ${c.codigo ? `${c.codigo}: ` : ''}${c.descripcion}`}</> },
        { campo: 'acciones', titulo: '', ver: (c) => <div className="fila">
          {['firmado', 'excepcion', 'error'].includes(c.estado) && <button disabled={ocupado === c.id} onClick={() => enviar(c)}>Enviar</button>}
          <button className="secundario" onClick={() => descargar(`/ventas/retenciones/${c.id}/xml`)}>XML</button></div> }]} />
    </>
  )
}

const REGIMENES = [['01', '01 · Venta interna (2 %)'], ['02', '02 · Combustible (1 %)'], ['03', '03 · Cliente agente de percepción (0.5 %)']]

export function ComprobantesPercepcion() {
  const [periodo, setPeriodo] = useState(periodoActual())
  const pendientes = useDatos('/ventas/percepciones/cobros', null, [])
  const { datos, error, cargar } = useDatos('/ventas/percepciones', { periodo }, [periodo])
  const [marcados, setMarcados] = useState([])
  const [serie, setSerie] = useState('P001')
  const [regimen, setRegimen] = useState('01')
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(null)
  const generar = async () => {
    setErr(null); setOcupado('generar')
    try { await api('/ventas/percepciones', { metodo: 'POST', cuerpo: { serie, regimen, cobros: marcados } }); setMarcados([]); pendientes.cargar(); cargar() } catch (ex) { setErr(ex) } finally { setOcupado(null) }
  }
  const enviar = async (c) => {
    setErr(null); setOcupado(c.id)
    try { await api(`/ventas/percepciones/${c.id}/enviar`, { metodo: 'POST' }) } catch (ex) { setErr(ex) } finally { setOcupado(null); cargar() }
  }
  const marcar = (p) => setMarcados(marcados.includes(p.movimiento_id) ? marcados.filter((x) => x !== p.movimiento_id) : [...marcados, p.movimiento_id])
  return (
    <>
      <Encabezado titulo="Comprobantes de percepción" descripcion="Como agente de percepción del IGV, la empresa cobra al cliente la percepción además del comprobante (2 % en la venta interna, 1 % en combustible, 0.5 % si el cliente es agente de percepción). Cada cobro con percepción registrado en Tesorería aparece aquí; marque los del mismo cliente y la misma fecha y genere su comprobante." />
      <Error error={pendientes.error || error || err} />
      <h3 className="titulo-bloque">Cobros con percepción sin comprobante</h3>
      <Tabla filas={pendientes.datos} columnas={[
        { campo: 'marca', titulo: '', ver: (p) => <input type="checkbox" checked={marcados.includes(p.movimiento_id)} onChange={() => marcar(p)} /> },
        { campo: 'fecha_cobro', titulo: 'Cobro' }, { campo: 'cliente_nombre', titulo: 'Cliente' }, { campo: 'comprobante', titulo: 'Comprobante' },
        { campo: 'cobrado', titulo: 'Cobrado (S/)', num: true, ver: (p) => soles(p.cobrado) }, { campo: 'percibido', titulo: 'Percibido (S/)', num: true, ver: (p) => soles(p.percibido) }]} />
      <div className="fila">
        <label>Serie<input pattern="P[A-Z0-9]{3}" value={serie} onChange={(e) => setSerie(e.target.value)} /></label>
        <label>Régimen (catálogo 22)<select value={regimen} onChange={(e) => setRegimen(e.target.value)}>{REGIMENES.map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
        <button disabled={!marcados.length || ocupado === 'generar'} onClick={generar}>Generar y firmar comprobante de percepción</button>
      </div>
      <h3 className="titulo-bloque">Comprobantes emitidos</h3>
      <label>Periodo<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
      <Tabla filas={datos} columnas={[
        { campo: 'comprobante', titulo: 'Comprobante' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'cliente_nombre', titulo: 'Cliente' },
        { campo: 'cobros', titulo: 'Comprobantes cobrados', ver: (c) => c.cobros.map((p) => p.comprobante).join(', ') },
        { campo: 'total_percibido', titulo: 'Percibido (S/)', num: true, ver: (c) => soles(c.total_percibido) },
        { campo: 'estado', titulo: 'Estado', ver: (c) => <>{ESTADO[c.estado] || c.estado}{c.descripcion && ` · ${c.codigo ? `${c.codigo}: ` : ''}${c.descripcion}`}</> },
        { campo: 'acciones', titulo: '', ver: (c) => <div className="fila">
          {['firmado', 'excepcion', 'error'].includes(c.estado) && <button disabled={ocupado === c.id} onClick={() => enviar(c)}>Enviar</button>}
          <button className="secundario" onClick={() => descargar(`/ventas/percepciones/${c.id}/xml`)}>XML</button></div> }]} />
    </>
  )
}

export function ReversionesCre() {
  const [periodo, setPeriodo] = useState(periodoActual())
  const ret = useDatos('/ventas/retenciones', { periodo }, [periodo])
  const per = useDatos('/ventas/percepciones', { periodo }, [periodo])
  const { datos, error, cargar } = useDatos('/ventas/reversiones', null, [])
  const [marcados, setMarcados] = useState([])
  const [motivo, setMotivo] = useState('')
  const [err, setErr] = useState(null)
  const [ocupado, setOcupado] = useState(null)
  const revertibles = [...(ret.datos || []).map((c) => ({ ...c, tipo: '20', clase: 'Retención', tercero: c.proveedor_nombre, importe: c.total_retenido })),
    ...(per.datos || []).map((c) => ({ ...c, tipo: '40', clase: 'Percepción', tercero: c.cliente_nombre, importe: c.total_percibido }))]
    .filter((c) => ['aceptado', 'observado'].includes(c.estado))
  const clave = (c) => `${c.tipo}:${c.id}`
  const marcar = (c) => setMarcados(marcados.includes(clave(c)) ? marcados.filter((x) => x !== clave(c)) : [...marcados, clave(c)])
  const generar = async () => {
    setErr(null); setOcupado('generar')
    try {
      await api('/ventas/reversiones', { metodo: 'POST', cuerpo: { comprobantes: marcados.map((k) => ({ tipo: k.slice(0, 2), comprobante_id: k.slice(3), motivo })) } })
      setMarcados([]); setMotivo(''); cargar()
    } catch (ex) { setErr(ex) } finally { setOcupado(null) }
  }
  const accion = async (r, que) => {
    setErr(null); setOcupado(r.id)
    try { await api(`/ventas/reversiones/${r.id}/${que}`, { metodo: 'POST' }) } catch (ex) { setErr(ex) } finally { setOcupado(null); cargar(); ret.cargar(); per.cargar() }
  }
  return (
    <>
      <Encabezado titulo="Reversión de retenciones y percepciones" descripcion="Un comprobante de retención o de percepción aceptado que se emitió por error se revierte con el resumen diario de reversiones (RR), que agrupa comprobantes emitidos el mismo día. Se envía hasta el sétimo día calendario desde que se informó la reversión al receptor. Con la aceptación de SUNAT, el comprobante queda revertido y sus pagos o cobros vuelven a estar pendientes de un nuevo comprobante; los asientos de Tesorería no cambian." />
      <Error error={ret.error || per.error || error || err} />
      <label>Periodo de los comprobantes<input type="month" value={periodo} onChange={(e) => setPeriodo(e.target.value)} /></label>
      <Tabla filas={revertibles} columnas={[
        { campo: 'marca', titulo: '', ver: (c) => <input type="checkbox" checked={marcados.includes(clave(c))} onChange={() => marcar(c)} /> },
        { campo: 'clase', titulo: 'Tipo' }, { campo: 'comprobante', titulo: 'Comprobante' }, { campo: 'fecha', titulo: 'Fecha' }, { campo: 'tercero', titulo: 'Proveedor o cliente' },
        { campo: 'importe', titulo: 'Importe (S/)', num: true, ver: (c) => soles(c.importe) }]} />
      <div className="fila">
        <label>Motivo de la reversión<input maxLength={100} value={motivo} onChange={(e) => setMotivo(e.target.value)} /></label>
        <button disabled={!marcados.length || !motivo.trim() || ocupado === 'generar'} onClick={generar}>Generar y firmar resumen de reversiones</button>
      </div>
      <h3 className="titulo-bloque">Resúmenes de reversiones</h3>
      <Tabla filas={datos} columnas={[
        { campo: 'identificador', titulo: 'Resumen' }, { campo: 'fecha_referencia', titulo: 'Emitidos el' },
        { campo: 'lineas', titulo: 'Comprobantes', ver: (r) => r.lineas.map((l) => `${l.comprobante} (${l.motivo})`).join(', ') },
        { campo: 'estado', titulo: 'Estado', ver: (r) => <>{ESTADO_RR[r.estado] || r.estado}{r.aplicada && ' · aplicado'}{r.descripcion && ` · ${r.descripcion}`}</> },
        { campo: 'acciones', titulo: '', ver: (r) => <div className="fila">
          {['firmado', 'excepcion', 'error'].includes(r.estado) && <button disabled={ocupado === r.id} onClick={() => accion(r, 'enviar')}>Enviar</button>}
          {r.estado === 'enviado' && <button disabled={ocupado === r.id} onClick={() => accion(r, 'consultar')}>Consultar ticket</button>}
          {['aceptado', 'observado'].includes(r.estado) && !r.aplicada && <button disabled={ocupado === r.id} onClick={() => accion(r, 'aplicar')}>Aplicar</button>}
          <button className="secundario" onClick={() => descargar(`/ventas/reversiones/${r.id}/xml`)}>XML</button></div> }]} />
    </>
  )
}
