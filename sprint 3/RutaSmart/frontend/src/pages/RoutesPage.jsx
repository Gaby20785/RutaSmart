import { useCallback, useEffect, useState } from 'react'
import { api } from '../api.js'
import RouteMap from '../components/RouteMap.jsx'
import { fmt, formatDuration, hhmm, percent, routeColor, todayISO } from '../utils.js'

export default function RoutesPage() {
  const [date, setDate] = useState(todayISO())
  const [config, setConfig] = useState(null)
  const [plan, setPlan] = useState(null)
  const [pending, setPending] = useState([])
  const [highlight, setHighlight] = useState(null)
  const [expanded, setExpanded] = useState(null)
  const [availableDrivers, setAvailableDrivers] = useState({})
  const [assignments, setAssignments] = useState({})
  const [directions, setDirections] = useState({})
  const [evidence, setEvidence] = useState({})
  const [breakdownReasons, setBreakdownReasons] = useState({})
  const [customerNotices, setCustomerNotices] = useState({})
  const [balance, setBalance] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  useEffect(() => {
    api('/config').then(setConfig).catch((err) => setError(err.message))
  }, [])

  const load = useCallback(async () => {
    setError('')
    setHighlight(null)
    setExpanded(null)
    try {
      setPlan(await api(`/routes/plans?plan_date=${date}`))
      setPending([])
    } catch (err) {
      if (err.status !== 404) setError(err.message)
      setPlan(null)
      const orders = await api(`/orders?delivery_date=${date}`).catch(() => [])
      setPending(orders)
    }
  }, [date])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    let active = true
    if (!plan) {
      setAvailableDrivers({})
      setDirections({})
      return () => { active = false }
    }
    Promise.all(plan.routes.map(async (route) => {
      const [drivers, directionsForRoute] = await Promise.all([
        api(`/routes/available-drivers?plan_date=${date}&route_id=${route.id}`).catch(() => []),
        api(`/routes/${route.id}/directions`).catch(() => null),
      ])
      return [route.id, drivers, directionsForRoute]
    })).then((results) => {
      if (!active) return
      setAvailableDrivers(Object.fromEntries(results.map(([id, drivers]) => [id, drivers])))
      setDirections(Object.fromEntries(results.filter(([, , directionsForRoute]) => directionsForRoute).map(([id, , directionsForRoute]) => [id, directionsForRoute.geometry])))
      setAssignments((current) => {
        const next = { ...current }
        plan.routes.forEach((route) => { next[route.id] ??= route.driver?.id ?? '' })
        return next
      })
    })
    return () => { active = false }
  }, [date, plan])

  async function optimize() {
    setBusy(true)
    setError('')
    try {
      setPlan(await api('/routes/optimize', { method: 'POST', body: { plan_date: date, balance_workload: balance } }))
      setPending([])
      setHighlight(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function assign(route) {
    const driverId = Number(assignments[route.id])
    if (!driverId) return
    setBusy(true)
    setError('')
    try {
      await api(`/routes/${route.id}/assign`, { method: 'PUT', body: { driver_id: driverId } })
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function reportBreakdown(route) {
    const reason = breakdownReasons[route.id]?.trim()
    if (!reason || reason.length < 5) {
      setError('Describe la avería antes de confirmar.')
      return
    }
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const result = await api(`/routes/${route.id}/breakdown`, {
        method: 'POST',
        body: { reason },
      })
      setMessage(`Avería registrada en ${result.vehicle_plate}. ${result.moved_orders.length} paradas pendientes redistribuidas entre ${new Set(result.assignments.map((item) => item.route_id)).size} rutas.`)
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function viewEvidence(stop) {
    if (evidence[stop.id]) {
      setEvidence((current) => { const next = { ...current }; delete next[stop.id]; return next })
      return
    }
    try {
      const details = await api(`/routes/stops/${stop.id}/evidence`)
      setEvidence((current) => ({ ...current, [stop.id]: details }))
    } catch (err) {
      setError(err.message)
    }
  }

  async function loadCustomerNotices(routeId) {
    try {
      const notices = await api(`/routes/${routeId}/customer-notices`)
      setCustomerNotices((current) => ({ ...current, [routeId]: notices }))
    } catch {
      setCustomerNotices((current) => ({ ...current, [routeId]: [] }))
    }
  }

  const toggleRoute = (id) => {
    setHighlight(highlight === id ? null : id)
    setExpanded(expanded === id ? null : id)
    if (expanded !== id) loadCustomerNotices(id)
  }
  const executionLocked = plan?.routes.some((route) => route.status !== 'planned') ?? false

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Planificación de rutas</h1>
          <p className="muted">
            Salida y llegada: {config?.depot.name ?? '…'} · turno {hhmm(config?.shift_start)}–{hhmm(config?.shift_end)}
          </p>
        </div>
        <div className="toolbar">
          <label className="inline">
            Fecha
            <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          </label>
          <label className="checkbox" title="Reparte las paradas entre los conductores a cambio de algunos km más">
            <input type="checkbox" checked={balance} onChange={(e) => setBalance(e.target.checked)} />
            Equilibrar carga entre conductores
          </label>
          <button className="btn primary" onClick={optimize} disabled={busy || executionLocked} title={executionLocked ? 'El plan se protege una vez asignada la primera ruta.' : ''}>
            {busy ? 'Optimizando…' : executionLocked ? 'Plan asignado · protegido' : plan ? 'Volver a optimizar' : 'Optimizar rutas'}
          </button>
          <a className="btn ghost" href="/seguimiento">Abrir seguimiento</a>
        </div>
      </div>

      {error && <div className="alert error">{error}</div>}
      {message && <div className="alert success" role="status">{message}</div>}

      {plan && (
        <div className="kpis">
          <div className="kpi">
            <span>Distancia total</span>
            <strong>{fmt(plan.total_distance_km)} km</strong>
          </div>
          <div className="kpi">
            <span>Sin optimizar</span>
            <strong className="muted-strong">{fmt(plan.baseline_distance_km)} km</strong>
          </div>
          <div className="kpi accent">
            <span>Ahorro</span>
            <strong>{fmt(plan.savings_pct)} %</strong>
          </div>
          <div className="kpi">
            <span>Pedidos planificados</span>
            <strong>{plan.orders_planned}</strong>
          </div>
          <div className="kpi">
            <span>Vehículos usados</span>
            <strong>{plan.vehicles_used}</strong>
          </div>
          <div className={`kpi ${plan.unassigned.length ? 'warn' : ''}`}>
            <span>Sin asignar</span>
            <strong>{plan.unassigned.length}</strong>
          </div>
        </div>
      )}

      <div className="routes-layout">
        <RouteMap depot={config?.depot} routes={plan?.routes ?? []} orders={plan ? [] : pending} highlight={highlight} routeGeometry={directions} />

        <aside className="routes-list">
          {!plan && (
            <div className="card empty-state">
              <h3>Sin rutas para esta fecha</h3>
              <p className="muted">
                {pending.length
                  ? `Hay ${pending.length} pedidos pendientes. Pulsa «Optimizar rutas» para generar el reparto.`
                  : 'No hay pedidos para esta fecha. Cárgalos en la pantalla de Pedidos.'}
              </p>
            </div>
          )}

          {plan?.routes.map((route, i) => (
            <div
              key={route.id}
              className={`card route-card ${highlight === route.id ? 'selected' : ''}`}
              style={{ borderLeftColor: routeColor(i) }}
            >
              <button className="route-head" onClick={() => toggleRoute(route.id)}>
                <span className="dot" style={{ background: routeColor(i) }} />
                <div className="route-title">
                  <strong>{route.vehicle.plate}</strong>
                  <span className="muted">{route.driver?.full_name ?? 'Sin conductor asignado'}</span>
                </div>
                <span className="chevron">{expanded === route.id ? '▾' : '▸'}</span>
              </button>
              <div className="route-stats">
                <span>{route.stops.length} paradas</span>
                <span>{fmt(route.distance_km)} km</span>
                <span className={`badge ${route.status === 'completed' ? 'delivered' : route.status === 'cancelled' ? 'failed' : route.status === 'in_progress' ? 'arrived' : route.status === 'assigned' ? 'planned' : 'pending'}`}>
                  {({ planned: 'Por asignar', assigned: 'Asignada', in_progress: 'En reparto', completed: 'Completada', cancelled: 'Interrumpida por avería' })[route.status]}
                </span>
                <span>
                  {hhmm(route.start_time)}–{hhmm(route.end_time)} ({formatDuration(route.duration_min)})
                </span>
              </div>
              <div className="load">
                <div className="load-bar">
                  <div style={{ width: `${percent(route.load_kg, route.vehicle.capacity_kg)}%`, background: routeColor(i) }} />
                </div>
                <span className="muted">
                  Carga {fmt(route.load_kg, 0)} / {fmt(route.vehicle.capacity_kg, 0)} kg (
                  {percent(route.load_kg, route.vehicle.capacity_kg)} %) · {fmt(route.load_m3, 2)} /{' '}
                  {fmt(route.vehicle.capacity_m3, 1)} m³
                </span>
              </div>
              {route.status !== 'in_progress' && route.status !== 'completed' && (
                <div className="assignment-control">
                  <label>Conductor
                    <select aria-label={`Conductor de la ruta ${route.id}`} onChange={(event) => setAssignments((current) => ({ ...current, [route.id]: event.target.value }))} value={assignments[route.id] ?? route.driver?.id ?? ''}>
                      <option value="">Selecciona conductor</option>
                      {(availableDrivers[route.id] ?? []).map((driver) => (
                        <option disabled={!driver.is_available} key={driver.id} value={driver.id}>
                          {driver.full_name}{driver.is_available ? '' : ' · ya tiene ruta activa'}
                        </option>
                      ))}
                    </select>
                  </label>
                  <button className="btn primary" disabled={busy || !assignments[route.id] || route.driver?.id === Number(assignments[route.id])} onClick={() => assign(route)} type="button">
                    {route.driver?.id === Number(assignments[route.id]) ? 'Conductor asignado' : 'Asignar y notificar'}
                  </button>
                  <span className="muted demo-note">{availableDrivers[route.id]?.length ? 'SMS en modo demo si no hay proveedor configurado' : 'Cargando disponibilidad…'}</span>
                </div>
              )}
              {['assigned', 'in_progress'].includes(route.status) && (
                <div className="breakdown-control">
                  <label>Avería del vehículo
                    <input
                      maxLength="300"
                      onChange={(event) => setBreakdownReasons((current) => ({ ...current, [route.id]: event.target.value }))}
                      placeholder="Describe la incidencia (mín. 5 caracteres)"
                      value={breakdownReasons[route.id] ?? ''}
                    />
                  </label>
                  <button className="btn danger" disabled={busy || (breakdownReasons[route.id] ?? '').trim().length < 5} onClick={() => reportBreakdown(route)} type="button">
                    Marcar avería y reasignar pendientes
                  </button>
                </div>
              )}
              {expanded === route.id && (
                <ol className="stops">
                  {route.stops.map((s) => (
                    <li key={s.order.id}>
                      <span className="eta">{hhmm(s.eta)}</span>
                      <div>
                        <strong>{s.order.customer_name}</strong> <span className="muted mono">{s.order.reference}</span>
                        <br />
                        <span className="muted">
                          {s.order.address} · ventana {hhmm(s.order.window_start)}–{hhmm(s.order.window_end)}
                        </span>
                        <div className="stop-status-line">
                          <span className={`badge ${s.status}`}>{({ pending: 'Pendiente', arrived: 'En el lugar', delivered: 'Entregado', failed: 'Fallido' })[s.status]}</span>
                          {['delivered', 'failed'].includes(s.status) && <button className="btn ghost small" onClick={() => viewEvidence(s)} type="button">{evidence[s.id] ? 'Ocultar evidencia' : 'Ver evidencia'}</button>}
                        </div>
                        {evidence[s.id] && (
                          <div className="evidence-details">
                            {evidence[s.id].photo_data && <img alt={`Entrega ${s.order.reference}`} className="evidence-preview" src={evidence[s.id].photo_data} />}
                            {evidence[s.id].signature_data && <img alt={`Firma de ${s.order.customer_name}`} className="signature-thumb" src={evidence[s.id].signature_data} />}
                            {evidence[s.id].failure_reason && <p>Motivo: {evidence[s.id].failure_reason}</p>}
                            {evidence[s.id].notes && <p>Observaciones: {evidence[s.id].notes}</p>}
                            <small className="muted">Check-in: {s.arrived_lat?.toFixed(5)}, {s.arrived_lng?.toFixed(5)} · {s.arrived_at ? new Date(s.arrived_at).toLocaleString() : ''}</small>
                          </div>
                        )}
                      </div>
                    </li>
                  ))}
                </ol>
              )}
              {expanded === route.id && (customerNotices[route.id]?.length ?? 0) > 0 && (
                <details className="customer-notices">
                  <summary>Avisos a clientes · {customerNotices[route.id].length} SMS con ETA y enlace</summary>
                  <ul>
                    {customerNotices[route.id].map((notice) => (
                      <li key={notice.id}>
                        <span className="mono">{notice.reference}</span>
                        <span className="muted">{notice.phone_masked || 'sin teléfono'} · {notice.status === 'sent' ? 'SMS enviado' : 'SMS en modo demo'}</span>
                        <a className="btn ghost small" href={notice.tracking_url} rel="noreferrer" target="_blank">Ver como cliente</a>
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </div>
          ))}

          {plan?.unassigned.length > 0 && (
            <div className="card unassigned">
              <h3>Pedidos sin asignar</h3>
              <ul>
                {plan.unassigned.map((u) => (
                  <li key={u.order.id}>
                    <strong>{u.order.reference}</strong> — {u.reason}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </aside>
      </div>
    </div>
  )
}
