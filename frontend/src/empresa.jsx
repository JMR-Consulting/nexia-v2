// D-202: datos generales de la empresa (domicilio fiscal, representante legal, régimen tributario, actividad y contacto) que usan todos los módulos
import { useState } from 'react'
import { api } from './api.js'
import { Encabezado, Error, useDatos } from './comunes.jsx'

const CAMPOS = ['nombre_comercial', 'domicilio', 'ubigeo', 'regimen_tributario', 'ciiu', 'representante', 'representante_documento', 'representante_cargo', 'telefono', 'correo']
const REGIMEN = { general: 'Régimen general', mype: 'Régimen MYPE tributario', especial: 'Régimen especial (RER)' }

export function DatosEmpresa() {
  const d = useDatos('/empresa/datos', null, [])
  const tasas = useDatos('/tasas-igv', null, [d.datos?.igv_tasa_especial])
  const [f, setF] = useState(null)
  const [err, setErr] = useState(null)
  const [ok, setOk] = useState(false)
  if (!d.datos) return <Error error={d.error} />
  const v = f || { ...Object.fromEntries(CAMPOS.map((c) => [c, d.datos[c] || (c === 'representante_cargo' ? 'Gerente General' : '')])), igv_tasa_especial: d.datos.igv_tasa_especial }
  const campo = (c) => (e) => setF({ ...v, [c]: c === 'representante_documento' ? e.target.value.toUpperCase() : e.target.value })
  const guardar = async (e) => {
    e.preventDefault(); setErr(null); setOk(false)
    try { await api('/empresa/datos', { metodo: 'PUT', cuerpo: { ...Object.fromEntries(CAMPOS.map((c) => [c, v[c] ? v[c] : null])), igv_tasa_especial: Boolean(v.igv_tasa_especial) } }); setF(null); setOk(true); d.cargar() } catch (ex) { setErr(ex) }
  }
  return (
    <form onSubmit={guardar}>
      <Encabezado titulo="Datos de la empresa" descripcion="Se registran una sola vez y los usan todos los módulos: el domicilio fiscal y el representante legal van en los contratos de trabajo y en los documentos impresos. El RUC, la razón social y la moneda funcional son los del alta de la empresa." />
      <Error error={err} />{ok && <div className="ok">Datos guardados.</div>}
      <div className="tarjeta">
        <div className="fila">
          <label style={{ maxWidth: 160 }}>RUC<input disabled value={d.datos.ruc} /></label>
          <label style={{ flex: 2 }}>Razón social<input disabled value={d.datos.razon_social} /></label>
          <label style={{ maxWidth: 140 }}>Moneda funcional<input disabled value={d.datos.moneda_funcional} /></label>
          <label style={{ flex: 2 }}>Nombre comercial<input maxLength="150" value={v.nombre_comercial} onChange={campo('nombre_comercial')} /></label></div>
        <div className="fila">
          <label style={{ flex: 3 }}>Domicilio fiscal<input required minLength="5" maxLength="200" value={v.domicilio} onChange={campo('domicilio')} /></label>
          <label style={{ maxWidth: 140 }}>Ubigeo<input pattern="[0-9]{6}" maxLength="6" value={v.ubigeo} onChange={campo('ubigeo')} /></label></div>
        <div className="fila">
          <label style={{ maxWidth: 280 }}>Régimen tributario<select value={v.regimen_tributario} onChange={campo('regimen_tributario')}>
            <option value="">Por definir</option>{Object.entries(REGIMEN).map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></label>
          <label style={{ maxWidth: 200 }}>Actividad (CIIU)<input pattern="[0-9]{4}" maxLength="4" value={v.ciiu} onChange={campo('ciiu')} /></label>
          <label style={{ maxWidth: 200 }}>Teléfono<input maxLength="20" value={v.telefono} onChange={campo('telefono')} /></label>
          <label style={{ flex: 2 }}>Correo<input type="email" maxLength="120" value={v.correo} onChange={campo('correo')} /></label></div>
        <div className="fila">
          <label style={{ flex: 2 }}>Representante legal<input required minLength="3" maxLength="150" value={v.representante} onChange={campo('representante')} /></label>
          <label style={{ maxWidth: 160 }}>Documento<input required pattern="[0-9A-Z]{8,12}" value={v.representante_documento} onChange={campo('representante_documento')} /></label>
          <label>Cargo<input required minLength="3" maxLength="80" value={v.representante_cargo} onChange={campo('representante_cargo')} /></label></div>
      </div>
      {/* D-271: Ley 31556 y Ley 32219 (tasa especial) y Ley 32387 (IPM por año) */}
      <div className="tarjeta">
        <h3>Tasa del IGV</h3>
        <label style={{ display: 'flex', gap: 8, alignItems: 'center' }}><input type="checkbox" checked={Boolean(v.igv_tasa_especial)} onChange={(e) => setF({ ...v, igv_tasa_especial: e.target.checked })} />
          La empresa es MYPE de restaurante, hotel o alojamiento turístico y aplica la tasa especial del IGV (Ley 31556)</label>
        <p className="nota">Con la opción activa, las ventas salen con la tasa especial vigente; en cada venta se puede elegir la general para una operación no comprendida. Se pierde si las ventas superan 1,700 UIT, si esas actividades bajan del 70 % de los ingresos o si hay vinculación con otras empresas.</p>
        {tasas.datos && <table className="tasas"><thead><tr><th>Hoy ({tasas.datos.fecha})</th><th className="n">IGV</th><th className="n">IPM</th><th className="n">Tasa del comprobante</th><th>Base legal</th></tr></thead><tbody>
          {[['General', tasas.datos.general], ['Especial (restaurantes y hoteles MYPE)', tasas.datos.especial]].filter(([, x]) => x).map(([n, x]) =>
            <tr key={n} className={(tasas.datos.aplica === 'especial') === n.startsWith('Especial') ? 'total' : ''}><td>{n}</td><td className="n">{x.igv} %</td><td className="n">{x.ipm} %</td><td className="n"><b>{x.total} %</b></td><td>{x.base_legal}</td></tr>)}
        </tbody></table>}
      </div>
      <div className="acciones pie"><button>Guardar</button></div>
    </form>
  )
}
