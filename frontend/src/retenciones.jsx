// Comprobante de retención electrónico (D-252): los pagos con retención del IGV que registra Tesorería llegan aquí; se agrupan por
// proveedor y fecha de pago, se genera y firma el comprobante (serie R) y se envía a SUNAT o a la OSE.
import { useState } from 'react'
import { api, descargar, periodoActual, soles } from './api.js'
import { Encabezado, Error, Tabla, useDatos } from './comunes.jsx'

const ESTADO = { firmado: 'Firmado, por enviar', aceptado: 'Aceptado', observado: 'Aceptado con observaciones', rechazado: 'Rechazado', error: 'Sin respuesta: reenviar', excepcion: 'Excepción: reenviar' }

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
