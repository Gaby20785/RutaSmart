import { useCallback, useEffect, useMemo, useState } from 'react'
import { api, getToken } from '../api.js'
import RouteMap from '../components/RouteMap.jsx'
import { p95, todayISO } from '../utils.js'

const STALE_AFTER_MS = 15_000
const LATENCY_LIMIT_MS = 5_000
const LATENCY_SAMPLES = 50

export default function OperationsPage() {
  const [date, setDate] = useState(todayISO())
  const [config, setConfig] = useState(null)
  const [plan, setPlan] = useState(null)
  const [positions, setPositions] = useState([])
  const [connection, setConnection] = useState('Conectando…')
  const [error, setError] = useState('')
  const [latencies, setLatencies] = useState([])

  const load = useCallback(async () => {
    try {
      const [nextPlan, nextConfig, nextPositions] = await Promise.all([
        api(`/routes/plans?plan_date=${date}`),
        api('/config'),
        api(`/routes/tracking?plan_date=${date}`),
      ])
      setPlan(nextPlan)
      setConfig(nextConfig)
      setPositions(nextPositions)
      setError('')
    } catch (err) {
      setPlan(null)
      setPositions([])
      setError(err.status === 404 ? 'No hay rutas planificadas para esta fecha.' : err.message)
    }
  }, [date])

  useEffect(() => { load() }, [load])

  useEffect(() => {
    let active = true
    let retryTimer
    let socket
    const token = getToken()
    if (!token) {
      setConnection('Inicia sesión para abrir el seguimiento')
      return undefined
    }

    function connect() {
      if (!active) return
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const url = `${protocol}//${window.location.host}/api/routes/stream`
      socket = new WebSocket(url, ['rutasmart', `bearer.${token}`])
      socket.onopen = () => { if (active) setConnection('Tiempo real conectado') }
      socket.onmessage = (event) => {
        const payload = JSON.parse(event.data)
        if (payload.type !== 'position' || payload.position.plan_date !== date) return
        // RF11: latencia = llegada al panel − hora de envío del teléfono (o del servidor).
        const sentAt = Date.parse(payload.position.client_sent_at || payload.position.updated_at)
        if (!Number.isNaN(sentAt)) {
          const latency = Math.max(0, Date.now() - sentAt)
          setLatencies((current) => [...current.slice(-(LATENCY_SAMPLES - 1)), latency])
        }
        setPositions((current) => [
          ...current.filter((position) => position.route_id !== payload.position.route_id),
          payload.position,
        ])
      }
      socket.onerror = () => socket?.close()
      socket.onclose = () => {
        if (!active) return
        setConnection('Reconectando…')
        retryTimer = window.setTimeout(connect, 3000)
      }
    }
    connect()
    const refresh = window.setInterval(load, 10_000)
    return () => {
      active = false
      window.clearInterval(refresh)
      window.clearTimeout(retryTimer)
      socket?.close()
    }
  }, [date, load])

  const activeRouteIds = useMemo(
    () => new Set((plan?.routes ?? []).filter((route) => ['assigned', 'in_progress'].includes(route.status)).map((route) => route.id)),
    [plan],
  )
  const visiblePositions = useMemo(() => positions
    .filter((position) => activeRouteIds.has(position.route_id))
    .map((position) => ({ ...position, stale: Date.now() - new Date(position.updated_at).getTime() > STALE_AFTER_MS })),
  [activeRouteIds, positions])

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <p className="eyebrow">CENTRO DE OPERACIONES</p>
          <h1>Seguimiento en vivo</h1>
          <p className="muted">Posiciones enviadas por la app del conductor cada 3 s · {connection}</p>
        </div>
        <label className="inline">Fecha<input type="date" value={date} onChange={(event) => setDate(event.target.value)} /></label>
      </div>
      {error && <div className={error.startsWith('No hay') ? 'alert warning' : 'alert error'}>{error}</div>}
      <section className="kpis tracking-summary">
        <div className="kpi"><span>Conductores activos</span><strong>{activeRouteIds.size}</strong></div>
        <div className="kpi accent"><span>Posiciones recientes</span><strong>{visiblePositions.filter((position) => !position.stale).length}</strong></div>
        <div className={`kpi ${visiblePositions.some((position) => position.stale) ? 'warn' : ''}`}><span>Posiciones desactualizadas</span><strong>{visiblePositions.filter((position) => position.stale).length}</strong></div>
        {(() => {
          const value = p95(latencies)
          return (
            <div className={`kpi ${value !== null && value > LATENCY_LIMIT_MS ? 'warn' : ''}`} title="Percentil 95 de las últimas 50 posiciones recibidas por WebSocket. Meta RF11: ≤ 5 s.">
              <span>Latencia p95 · meta ≤ 5 s</span>
              <strong>{value === null ? '—' : `${(value / 1000).toFixed(2)} s`}</strong>
            </div>
          )
        })()}
        <div className="kpi"><span>Paradas cerradas</span><strong>{plan?.routes.reduce((sum, route) => sum + route.stops.filter((stop) => ['delivered', 'failed'].includes(stop.status)).length, 0) ?? 0}</strong></div>
      </section>
      <div className="tracking-layout">
        <RouteMap depot={config?.depot} routes={plan?.routes ?? []} livePositions={visiblePositions} />
        <aside className="tracking-list">
          {!visiblePositions.length && <div className="card empty-state"><h3>Sin posiciones recientes</h3><p className="muted">El conductor debe abrir su app y habilitar la ubicación. Para ensayar sin GPS, puede enviar una ubicación de demostración desde Mis rutas.</p></div>}
          {visiblePositions.map((position) => (
            <article className={`card driver-position ${position.stale ? 'stale' : ''}`} key={position.route_id}>
              <div className="position-heading"><span className={`position-dot ${position.stale ? 'stale' : ''}`} /><div><strong>{position.driver_name}</strong><small>{position.vehicle_plate} · Ruta #{position.route_id}</small></div><span className={`badge ${position.stale ? 'failed' : 'delivered'}`}>{position.stale ? 'Desactualizada' : 'En vivo'}</span></div>
              <p className="muted">{position.lat.toFixed(5)}, {position.lng.toFixed(5)}{position.accuracy_m ? ` · ±${Math.round(position.accuracy_m)} m` : ''}</p>
              <small>Actualizada {new Date(position.updated_at).toLocaleTimeString()}</small>
            </article>
          ))}
        </aside>
      </div>
      <p className="muted tracking-footnote">Un indicador gris significa que no llega una posición hace más de 15 s. El seguimiento requiere permiso de ubicación y conexión; este MVP no garantiza rastreo en segundo plano con la app cerrada.</p>
    </div>
  )
}
