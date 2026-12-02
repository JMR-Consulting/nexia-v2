// NEXIA Manufactura M.5 (D-165): acabado de la OP — distribución por color y talla, empaque por rangos de cajas iguales (formato del packing
// list) y saldos de primera (D-022).
import { useState } from 'react'
import { api, hoyLocal } from './api.js'
import { Error, Indicador, Tabla, useDatos } from './comunes.jsx'

const num = (v) => Number(v).toLocaleString('es-PE', { maximumFractionDigits: 3 })
const CAJA = { desde: '', hasta: '', color: '', talla: '', prendas_caja: '', peso_neto: '', peso_bruto: '', largo: '', ancho: '', alto: '' }

export function AcabadoOP({ op, alCambiar }) {
  const d = useDatos(`/manufactura/ops/${op.id}/acabado`, null, [op.id])
  const [tallas, setTallas] = useState([{ color: '', talla: '', cantidad: '' }])
  const [caja, setCaja] = useState(CAJA)
  const [fecha, setFecha] = useState(hoyLocal())
  const [saldo, setSaldo] = useState({ color: '', talla: '', cantidad: '', motivo: '' })
  const [err, setErr] = useState(null)
  const x = d.datos
  if (!x) return <Error error={d.error} />
  const vigente = ['abierta', 'en_proceso'].includes(op.estado)
  const enviar = async (ruta, metodo, cuerpo, limpiar) => {
    setErr(null)
    try { await api(`/manufactura/ops/${op.id}/${ruta}`, { metodo, cuerpo }); limpiar && limpiar(); d.cargar(); alCambiar && alCambiar() } catch (ex) { setErr(ex) }
  }
  const cambiarTalla = (i, k, v) => setTallas(tallas.map((t, j) => (j === i ? { ...t, [k]: v } : t)))
  const sinCajas = x.cajas.length === 0 && x.saldos.length === 0
  return (
    <>
      <h4>Acabado y empaque</h4>
      <Error error={err} />
      {x.tallas.length > 0 && <>
        <div className="grilla">
          <Indicador valor={num(x.totales.empacado)} rotulo={`Empacadas en ${num(x.totales.cajas)} cajas`} />
          <Indicador valor={num(x.totales.saldo)} rotulo="Saldos de primera" />
          <Indicador valor={num(x.totales.falta)} rotulo={`Faltan de ${num(x.totales.programado)} programadas`} />
        </div>
        <Tabla filas={x.tallas} columnas={[{ campo: 'color', titulo: 'Color' }, { campo: 'talla', titulo: 'Talla' }, { campo: 'programado', titulo: 'Programado', num: true },
          { campo: 'empacado', titulo: 'Empacado', num: true }, { campo: 'cajas', titulo: 'Cajas', num: true }, { campo: 'saldo', titulo: 'Saldo', num: true },
          { campo: 'falta', titulo: 'Falta', num: true }]} />
      </>}
      {vigente && sinCajas && <>
        <p>Distribución de la OP por color y talla (debe sumar {num(op.cantidad)}):</p>
        {tallas.map((t, i) => (
          <div className="fila" key={i}>
            <label>Color<input maxLength="40" value={t.color} onChange={(e) => cambiarTalla(i, 'color', e.target.value.toUpperCase())} /></label>
            <label>Talla<input maxLength="10" style={{ width: 80 }} value={t.talla} onChange={(e) => cambiarTalla(i, 'talla', e.target.value.toUpperCase())} /></label>
            <label>Cantidad<input type="number" style={{ width: 100 }} value={t.cantidad} onChange={(e) => cambiarTalla(i, 'cantidad', e.target.value)} /></label>
            <button className="secundario" onClick={() => setTallas(tallas.filter((_, j) => j !== i))}>Quitar</button>
          </div>))}
        <div className="fila">
          <button className="secundario" onClick={() => setTallas([...tallas, { color: tallas[tallas.length - 1]?.color || '', talla: '', cantidad: '' }])}>Agregar talla</button>
          <button disabled={tallas.some((t) => !t.color || !t.talla || !t.cantidad)} onClick={() => enviar('tallas', 'PUT', { tallas: tallas.map((t) => ({ ...t, cantidad: Number(t.cantidad) })) })}>
            Guardar distribución</button>
        </div>
      </>}
      {vigente && x.tallas.length > 0 && <>
        <p>Rango de cajas iguales:</p>
        <div className="fila">
          <label>Fecha<input type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} /></label>
          {[['desde', 'Caja desde', 80], ['hasta', 'hasta', 80]].map(([k, n, w]) =>
            <label key={k}>{n}<input type="number" style={{ width: w }} value={caja[k]} onChange={(e) => setCaja({ ...caja, [k]: e.target.value })} /></label>)}
          <label>Color y talla<select value={`${caja.color}|${caja.talla}`} onChange={(e) => { const [color, talla] = e.target.value.split('|'); setCaja({ ...caja, color, talla }) }}>
            <option value="|">Elija…</option>{x.tallas.map((t) => <option key={`${t.color}|${t.talla}`} value={`${t.color}|${t.talla}`}>{t.color} {t.talla} (faltan {t.falta})</option>)}</select></label>
          {[['prendas_caja', 'Prendas por caja'], ['peso_neto', 'Neto kg'], ['peso_bruto', 'Bruto kg'], ['largo', 'Largo cm'], ['ancho', 'Ancho cm'], ['alto', 'Alto cm']].map(([k, n]) =>
            <label key={k}>{n}<input type="number" step="0.001" style={{ width: 80 }} value={caja[k]} onChange={(e) => setCaja({ ...caja, [k]: e.target.value })} /></label>)}
          <button disabled={Object.values(caja).some((v) => !v)} onClick={() => enviar('cajas', 'POST', { fecha, cajas: [{ ...caja, desde: Number(caja.desde), hasta: Number(caja.hasta),
            prendas_caja: Number(caja.prendas_caja), peso_neto: String(caja.peso_neto), peso_bruto: String(caja.peso_bruto), largo: String(caja.largo), ancho: String(caja.ancho),
            alto: String(caja.alto) }] }, () => setCaja({ ...caja, desde: Number(caja.hasta) + 1, hasta: '' }))}>Empacar</button>
        </div>
        <p>Saldo de primera (excedente que no se embarca):</p>
        <div className="fila">
          <label>Color y talla<select value={`${saldo.color}|${saldo.talla}`} onChange={(e) => { const [color, talla] = e.target.value.split('|'); setSaldo({ ...saldo, color, talla }) }}>
            <option value="|">Elija…</option>{x.tallas.map((t) => <option key={`${t.color}|${t.talla}`} value={`${t.color}|${t.talla}`}>{t.color} {t.talla}</option>)}</select></label>
          <label>Cantidad<input type="number" style={{ width: 100 }} value={saldo.cantidad} onChange={(e) => setSaldo({ ...saldo, cantidad: e.target.value })} /></label>
          <label style={{ flex: 2 }}>Motivo<input maxLength="200" value={saldo.motivo} onChange={(e) => setSaldo({ ...saldo, motivo: e.target.value })} /></label>
          <button disabled={!saldo.color || !saldo.cantidad} onClick={() => enviar('saldos', 'POST', { fecha, color: saldo.color, talla: saldo.talla, cantidad: Number(saldo.cantidad),
            motivo: saldo.motivo || null }, () => setSaldo({ ...saldo, cantidad: '', motivo: '' }))}>Registrar saldo</button>
        </div>
      </>}
      {x.cajas.length > 0 && <Tabla filas={x.cajas} columnas={[{ campo: 'desde', titulo: 'Cajas', ver: (c) => (c.desde === c.hasta ? c.desde : `${c.desde}–${c.hasta}`) },
        { campo: 'fecha', titulo: 'Fecha' }, { campo: 'color', titulo: 'Color' }, { campo: 'talla', titulo: 'Talla' }, { campo: 'prendas_caja', titulo: 'Por caja', num: true },
        { campo: 'prendas', titulo: 'Prendas', num: true }, { campo: 'peso_neto', titulo: 'Neto kg', num: true }, { campo: 'peso_bruto', titulo: 'Bruto kg', num: true },
        { campo: 'largo', titulo: 'Medidas cm', ver: (c) => `${num(c.largo)} × ${num(c.ancho)} × ${num(c.alto)}` }]} />}
    </>
  )
}
