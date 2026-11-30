import { useEffect, useRef, useState } from 'react'
import { api } from './api.js'

// Carga datos de la API y expone estado de carga, error y recarga
export function useDatos(ruta, params, deps = []) {
  const [datos, setDatos] = useState(null)
  const [error, setError] = useState(null)
  const [cargando, setCargando] = useState(true)
  const pedido = useRef(0)                     // solo la última consulta actualiza el estado: una respuesta anterior que llega tarde se ignora
  const cargar = () => {
    const n = ++pedido.current
    if (!ruta) { setDatos(null); setError(null); setCargando(false); return }
    setCargando(true); setError(null)
    api(ruta, { params }).then((d) => { if (n === pedido.current) { setDatos(d); setError(null) } })
      .catch((e) => { if (n === pedido.current) setError(e) })
      .finally(() => { if (n === pedido.current) setCargando(false) })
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
    <div className="tabla"><table>
      <thead><tr>{columnas.map((c) => <th key={c.campo} className={c.num ? 'n' : ''}>{c.titulo}</th>)}</tr></thead>
      <tbody>
        {filas.map((f, i) => (
          <tr key={f.id || i} className={alClic ? 'clic' : ''} onClick={alClic ? () => alClic(f) : undefined}>
            {columnas.map((c) => <td key={c.campo} className={c.num ? 'n' : ''}>{c.ver ? c.ver(f) : f[c.campo]}</td>)}
          </tr>
        ))}
        {total && <tr className="total">{columnas.map((c) => <td key={c.campo} className={c.num ? 'n' : ''}>{total[c.campo] ?? ''}</td>)}</tr>}
      </tbody>
    </table></div>
  )
}

export const Etiqueta = ({ valor }) => <span className={`etiqueta ${valor}`}>{valor ? valor[0].toUpperCase() + valor.slice(1).replaceAll('_', ' ') : ''}</span>

// Encabezado de página: título, explicación breve en lenguaje del negocio y acciones a la derecha
export function Encabezado({ titulo, descripcion, children }) {
  return (
    <div className="encabezado">
      <div><h2>{titulo}</h2>{descripcion && <p>{descripcion}</p>}</div>
      {children && <div className="acciones">{children}</div>}
    </div>
  )
}

// Tarjeta de indicador: valor grande con su rótulo
export const Indicador = ({ valor, rotulo, tono }) => <div className={`tarjeta indicador ${tono || ''}`}><div className="valor">{valor}</div><div className="rotulo">{rotulo}</div></div>
