import { useEffect, useState } from 'react'
import { api } from './api.js'

// Carga datos de la API y expone estado de carga, error y recarga
export function useDatos(ruta, params, deps = []) {
  const [datos, setDatos] = useState(null)
  const [error, setError] = useState(null)
  const [cargando, setCargando] = useState(true)
  const cargar = () => {
    setCargando(true); setError(null)
    api(ruta, { params }).then(setDatos).catch(setError).finally(() => setCargando(false))
  }
  useEffect(cargar, deps)
  return { datos, error, cargando, cargar }
}

export function Error({ error }) {
  if (!error) return null
  return (
    <div className="error">
      {error.codigo && <b>{error.codigo}: </b>}{error.message}
      {error.detalle && <ul>{error.detalle.map((d, i) => <li key={i}>{d.campo}: {d.error}</li>)}</ul>}
    </div>
  )
}

export function Tabla({ columnas, filas, alClic, total }) {
  if (!filas) return null
  if (!filas.length) return <div className="vacio">Sin registros</div>
  return (
    <table>
      <thead><tr>{columnas.map((c) => <th key={c.campo} className={c.num ? 'n' : ''}>{c.titulo}</th>)}</tr></thead>
      <tbody>
        {filas.map((f, i) => (
          <tr key={f.id || i} className={alClic ? 'clic' : ''} onClick={alClic ? () => alClic(f) : undefined}>
            {columnas.map((c) => <td key={c.campo} className={c.num ? 'n' : ''}>{c.ver ? c.ver(f) : f[c.campo]}</td>)}
          </tr>
        ))}
        {total && <tr className="total">{columnas.map((c) => <td key={c.campo} className={c.num ? 'n' : ''}>{total[c.campo] ?? ''}</td>)}</tr>}
      </tbody>
    </table>
  )
}

export const Etiqueta = ({ valor }) => <span className={`etiqueta ${valor}`}>{valor}</span>
