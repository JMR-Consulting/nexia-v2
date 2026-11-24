import { useState } from 'react'
import { api, fijarToken } from './api.js'
import { Error } from './comunes.jsx'

export function Login({ alEntrar }) {
  const [correo, setCorreo] = useState('')
  const [clave, setClave] = useState('')
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const entrar = async (e) => {
    e.preventDefault(); setError(null); setEnviando(true)
    try {
      const r = await api('/auth/login', { metodo: 'POST', cuerpo: { correo, clave } })
      fijarToken(r.token)
      alEntrar(r.empresas)
    } catch (ex) { setError(ex) } finally { setEnviando(false) }
  }
  return (
    <div className="acceso">
      <form className="tarjeta" onSubmit={entrar}>
        <h1 className="marca">NEX<b>.</b>IA <small style={{ fontWeight: 400, fontSize: 14, color: '#66708a' }}>v2</small></h1>
        <p style={{ color: '#66708a', marginTop: 0 }}>ERP modular · textil, confección y exportación</p>
        <Error error={error} />
        <div style={{ display: 'grid', gap: 12 }}>
          <label>Correo<input type="email" autoComplete="username" value={correo} onChange={(e) => setCorreo(e.target.value)} required /></label>
          <label>Clave<input type="password" autoComplete="current-password" value={clave} onChange={(e) => setClave(e.target.value)} required minLength={8} /></label>
          <button disabled={enviando}>{enviando ? 'Ingresando…' : 'Ingresar'}</button>
        </div>
      </form>
    </div>
  )
}

export function SelectorEmpresa({ empresas, alElegir, alCancelar }) {
  const [error, setError] = useState(null)
  const elegir = async (e) => {
    setError(null)
    try {
      if (!e.actual) {
        const r = await api('/auth/empresa', { metodo: 'POST', cuerpo: { ruc: e.ruc } })
        fijarToken(r.token)
      }
      alElegir()
    } catch (ex) { setError(ex) }
  }
  return (
    <div className="acceso">
      <div className="tarjeta empresas">
        <h1 className="marca">Elija la empresa</h1>
        <Error error={error} />
        {empresas.map((e) => <button key={e.id} onClick={() => elegir(e)}><b>{e.razon_social}</b><br /><small>RUC {e.ruc}</small></button>)}
        <button className="secundario" onClick={alCancelar}>Salir</button>
      </div>
    </div>
  )
}
