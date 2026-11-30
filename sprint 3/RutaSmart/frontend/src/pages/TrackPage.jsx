import L from 'leaflet'
import { useEffect, useMemo, useState } from 'react'
import { MapContainer, Marker, TileLayer, useMap } from 'react-leaflet'
import { useParams } from 'react-router-dom'
import { hhmm } from '../utils.js'

const REFRESH_MS = 10_000

const homeIcon = L.divIcon({ className: 'depot-icon', html: '<span>⌂</span>', iconSize: [30, 30], iconAnchor: [15, 15] })
const vanIcon = L.divIcon({ className: 'vehicle-icon', html: '<span style="background:#1570ef">●</span>', iconSize: [30, 30], iconAnchor: [15, 15] })

function FitPoints({ points }) {
  const map = useMap()
  useEffect(() => {
    if (points.length > 1) map.fitBounds(points, { padding: [40, 40] })
    else if (points.length === 1) map.setView(points[0], 14)
  }, [map, points])
  return null
}

/** RF10 · Página pública de seguimiento para el cliente final (sin inicio de sesión). */
export default function TrackPage() {
  const { token } = useParams()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    async function load() {
      try {
        const response = await fetch(`/api/public/tracking/${encodeURIComponent(token)}`)
        const body = await response.json().catch(() => null)
        if (!active) return
        if (!response.ok) {
          setError(body?.detail || 'No pudimos cargar el seguimiento.')
          return
        }
        setData(body)
        setError('')
      } catch {
        if (active) setError('Sin conexión. Reintentaremos en unos segundos.')
      }
    }
    load()
    const timer = window.setInterval(load, REFRESH_MS)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [token])

  const points = useMemo(() => {
    if (!data) return []
    const list = [[data.destination_lat, data.destination_lng]]
    if (data.vehicle_position) list.push([data.vehicle_position.lat, data.vehicle_position.lng])
    return list
  }, [data])

  const closed = data && ['delivered', 'failed'].includes(data.status)

  return (
    <main className="track-page">
      <header className="track-header">
        <strong>RutaSmart</strong>
        <span>Seguimiento de tu pedido</span>
      </header>
      {error && <div className="alert error" role="alert">{error}</div>}
      {!data && !error && <div className="card">Cargando…</div>}
      {data && (
        <>
          <section className={`card track-status ${data.status}`}>
            <span className="muted">Pedido {data.reference} · {new Date(`${data.delivery_date}T12:00:00`).toLocaleDateString()}</span>
            <h1>{data.status_label}</h1>
            {data.eta_from && (
              <p className="track-eta">Llegada estimada <strong>{hhmm(data.eta_from)} – {hhmm(data.eta_to)}</strong></p>
            )}
            {data.stops_before !== null && data.stops_before > 0 && (
              <p>{data.stops_before === 1 ? 'Queda 1 entrega antes de la tuya.' : `Quedan ${data.stops_before} entregas antes de la tuya.`}</p>
            )}
            {data.stops_before === 0 && !closed && <p>¡Eres la próxima entrega!</p>}
            {data.driver_first_name && !closed && <p className="muted">Te visita {data.driver_first_name}.</p>}
            {closed && data.completed_at && <p className="muted">Cerrado a las {new Date(data.completed_at).toLocaleTimeString()}.</p>}
          </section>
          {!closed && (
            <MapContainer className="map track-map" center={points[0]} zoom={13} scrollWheelZoom={false}>
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              <FitPoints points={points} />
              <Marker position={points[0]} icon={homeIcon} />
              {data.vehicle_position && <Marker position={[data.vehicle_position.lat, data.vehicle_position.lng]} icon={vanIcon} />}
            </MapContainer>
          )}
          <p className="muted track-footnote">
            {data.vehicle_position
              ? `Última posición del repartidor: ${new Date(data.vehicle_position.updated_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} ·`
              : 'La posición del repartidor aparecerá cuando inicie la ruta ·'}{' '}
            Esta página se actualiza sola cada 10 segundos. Tu dirección se muestra de forma aproximada.
          </p>
        </>
      )}
    </main>
  )
}
