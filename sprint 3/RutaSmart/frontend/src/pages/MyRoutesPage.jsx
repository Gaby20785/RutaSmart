import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import RouteMap from '../components/RouteMap.jsx'
import { fmt, hhmm, todayISO } from '../utils.js'

const DONE = new Set(['delivered', 'failed'])
const GLOVE_KEY = 'rutasmart_glove_mode'

function initialGloveMode() {
  try {
    return localStorage.getItem(GLOVE_KEY) !== 'off'
  } catch {
    return true
  }
}

function SignaturePad({ onChange }) {
  const canvasRef = useRef(null)
  const drawing = useRef(false)
  const hasInk = useRef(false)
  const [signed, setSigned] = useState(false)

  function point(event) {
    const canvas = canvasRef.current
    const bounds = canvas.getBoundingClientRect()
    return {
      x: ((event.clientX - bounds.left) / bounds.width) * canvas.width,
      y: ((event.clientY - bounds.top) / bounds.height) * canvas.height,
    }
  }

  function start(event) {
    event.preventDefault()
    const canvas = canvasRef.current
    canvas.setPointerCapture(event.pointerId)
    const context = canvas.getContext('2d')
    const { x, y } = point(event)
    context.beginPath()
    context.moveTo(x, y)
    context.lineWidth = 4
    context.lineCap = 'round'
    context.strokeStyle = '#172b4d'
    drawing.current = true
  }

  function move(event) {
    if (!drawing.current) return
    event.preventDefault()
    const context = canvasRef.current.getContext('2d')
    const { x, y } = point(event)
    context.lineTo(x, y)
    context.stroke()
    hasInk.current = true
  }

  function stop() {
    drawing.current = false
    if (hasInk.current) {
      setSigned(true)
      onChange(canvasRef.current.toDataURL('image/png'))
    }
  }

  function clear() {
    const canvas = canvasRef.current
    canvas.getContext('2d').clearRect(0, 0, canvas.width, canvas.height)
    hasInk.current = false
    setSigned(false)
    onChange('')
  }

  return (
    <div className="signature-field">
      <canvas
        aria-label="Área para firmar con el dedo"
        className="signature-pad"
        height="180"
        onPointerCancel={stop}
        onPointerDown={start}
        onPointerMove={move}
        onPointerUp={stop}
        ref={canvasRef}
        width="640"
      />
      <div className="row signature-tools">
        <span className="muted">{signed ? 'Firma capturada' : 'Firma aquí con el dedo'}</span>
        <button className="btn ghost small" onClick={clear} type="button">Limpiar firma</button>
      </div>
    </div>
  )
}

async function compressPhoto(file) {
  if (!file.type.startsWith('image/')) throw new Error('Selecciona una imagen')
  const image = await new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => {
      const photo = new Image()
      photo.onload = () => resolve(photo)
      photo.onerror = reject
      photo.src = reader.result
    }
    reader.onerror = reject
    reader.readAsDataURL(file)
  })
  const scale = Math.min(1, 1280 / image.width, 1280 / image.height)
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(image.width * scale)
  canvas.height = Math.round(image.height * scale)
  canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height)
  const data = canvas.toDataURL('image/jpeg', 0.76)
  if (data.length > 2_800_000) throw new Error('La foto es demasiado grande. Intenta tomarla con menor resolución.')
  return data
}

function positionForStop(stop) {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error('Este dispositivo no ofrece ubicación. Puedes usar la ubicación de demostración.'))
      return
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => resolve({ lat: coords.latitude, lng: coords.longitude }),
      () => reject(new Error(`No se obtuvo GPS. Puedes usar la ubicación de demostración de ${stop.order.address}.`)),
      { enableHighAccuracy: true, timeout: 8000, maximumAge: 10_000 },
    )
  })
}

export default function MyRoutesPage() {
  const [date, setDate] = useState(todayISO())
  const [config, setConfig] = useState(null)
  const [routes, setRoutes] = useState([])
  const [directions, setDirections] = useState({})
  const [notifications, setNotifications] = useState([])
  const [permission, setPermission] = useState('default')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busyStop, setBusyStop] = useState(null)
  const [locationFallback, setLocationFallback] = useState(null)
  const [gpsState, setGpsState] = useState('')
  const [evidence, setEvidence] = useState({})
  const [notes, setNotes] = useState({})
  const [failureReasons, setFailureReasons] = useState({})
  const [photos, setPhotos] = useState({})
  const [signatures, setSignatures] = useState({})
  const [gloveMode, setGloveMode] = useState(initialGloveMode)

  function toggleGloveMode() {
    setGloveMode((current) => {
      const next = !current
      try { localStorage.setItem(GLOVE_KEY, next ? 'on' : 'off') } catch { /* sin almacenamiento */ }
      return next
    })
  }

  const loadRoutes = useCallback(async () => {
    setError('')
    try {
      const [nextRoutes, nextConfig] = await Promise.all([
        api(`/routes/mine?plan_date=${date}`),
        api('/config'),
      ])
      setRoutes(nextRoutes)
      setConfig(nextConfig)
      const nextDirections = await Promise.all(
        nextRoutes.map(async (route) => {
          try {
            return [route.id, await api(`/routes/${route.id}/directions`)]
          } catch {
            return [route.id, null]
          }
        }),
      )
      setDirections(Object.fromEntries(nextDirections.filter(([, value]) => value)))
    } catch (err) {
      setError(err.message)
      setRoutes([])
    }
  }, [date])

  useEffect(() => { loadRoutes() }, [loadRoutes])

  useEffect(() => {
    const activeRoutes = routes.filter((route) => ['assigned', 'in_progress'].includes(route.status))
    if (!activeRoutes.length) {
      setGpsState('')
      return undefined
    }
    if (!navigator.geolocation) {
      setGpsState('GPS no disponible; puedes enviar una posición de demo desde cada ruta.')
      return undefined
    }
    let latest = null
    setGpsState('Solicitando permiso de ubicación…')
    const watch = navigator.geolocation.watchPosition(
      ({ coords }) => {
        latest = { lat: coords.latitude, lng: coords.longitude, accuracy_m: coords.accuracy }
        setGpsState('Ubicación GPS activa · envío cada 3 s')
      },
      () => setGpsState('Ubicación no autorizada · usa el botón de posición demo'),
      { enableHighAccuracy: true, maximumAge: 0, timeout: 10_000 },
    )
    const timer = window.setInterval(() => {
      if (!latest) return
      activeRoutes.forEach((route) => {
        api(`/routes/${route.id}/position`, { method: 'PUT', body: { ...latest, client_sent_at: new Date().toISOString() } }).catch(() => {
          setGpsState('No se pudo sincronizar la posición; comprueba la conexión')
        })
      })
    }, 3000)
    return () => {
      navigator.geolocation.clearWatch(watch)
      window.clearInterval(timer)
    }
  }, [routes])

  const loadNotifications = useCallback(async (initial = false) => {
    try {
      const incoming = await api('/routes/notifications/mine')
      setNotifications((current) => {
        const known = new Set(current.map((item) => item.id))
        const fresh = incoming.filter((item) => !known.has(item.id) && !item.read_at)
        if (!initial && fresh.length && permission === 'granted' && 'Notification' in window) {
          fresh.forEach((item) => new Notification('RutaSmart · nueva ruta', { body: item.message }))
        }
        return incoming
      })
    } catch {
      // La planificación de la ruta sigue disponible aunque falle el servicio de avisos.
    }
  }, [permission])

  useEffect(() => {
    loadNotifications(true)
    const timer = window.setInterval(() => loadNotifications(false), 5000)
    return () => window.clearInterval(timer)
  }, [loadNotifications])

  async function enableNotifications() {
    if (!('Notification' in window)) {
      setMessage('El navegador no admite avisos del sistema; los avisos dentro de la aplicación siguen activos.')
      return
    }
    const result = await Notification.requestPermission()
    setPermission(result)
    setMessage(result === 'granted' ? 'Avisos del navegador activados para esta sesión.' : 'Usaremos los avisos dentro de la aplicación.')
  }

  async function markRead(item) {
    if (item.read_at) return
    try {
      const updated = await api(`/routes/notifications/${item.id}/read`, { method: 'POST' })
      setNotifications((items) => items.map((current) => current.id === updated.id ? updated : current))
    } catch (err) {
      setError(err.message)
    }
  }

  async function registerArrival(stop, useDemoLocation = false) {
    setBusyStop(stop.id)
    setError('')
    try {
      const location = useDemoLocation
        ? { lat: stop.order.lat, lng: stop.order.lng }
        : await positionForStop(stop)
      const updatedRoute = await api(`/routes/stops/${stop.id}/arrive`, { method: 'POST', body: location })
      setRoutes((current) => current.map((route) => route.id === updatedRoute.id ? updatedRoute : route))
      setLocationFallback(null)
      setMessage(useDemoLocation ? 'Check-in registrado con la ubicación de demostración del pedido.' : 'Llegada registrada con GPS.')
    } catch (err) {
      if (!useDemoLocation && err.message.includes('demostración')) setLocationFallback(stop.id)
      else setError(err.message)
    } finally {
      setBusyStop(null)
    }
  }

  async function sendDemoPosition(route) {
    const next = route.stops.find((stop) => !DONE.has(stop.status))
    const stop = next ?? route.stops[0]
    if (!stop) return
    try {
      await api(`/routes/${route.id}/position`, {
        method: 'PUT',
        body: { lat: stop.order.lat, lng: stop.order.lng, accuracy_m: 0, client_sent_at: new Date().toISOString() },
      })
      setGpsState('Posición sintética enviada · dato de demostración')
    } catch (err) {
      setError(err.message)
    }
  }

  async function completeStop(stop, outcome) {
    const body = { status: outcome, notes: notes[stop.id] || null }
    if (outcome === 'delivered') {
      body.signature_data = signatures[stop.id]
      body.photo_data = photos[stop.id]
      if (!body.signature_data || !body.photo_data) {
        setError('Para confirmar la entrega captura la firma y la foto.')
        return
      }
    } else {
      body.failure_reason = failureReasons[stop.id]
      if (!body.failure_reason?.trim()) {
        setError('Indica el motivo de la entrega fallida.')
        return
      }
    }
    setBusyStop(stop.id)
    setError('')
    try {
      const updatedRoute = await api(`/routes/stops/${stop.id}/complete`, { method: 'POST', body })
      setRoutes((current) => current.map((route) => route.id === updatedRoute.id ? updatedRoute : route))
      setEvidence((current) => ({ ...current, [stop.id]: body }))
      setMessage(outcome === 'delivered' ? 'Entrega guardada con firma, foto y observaciones.' : 'Incidencia de entrega registrada.')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusyStop(null)
    }
  }

  const unread = notifications.filter((item) => !item.read_at)
  const activeRoute = routes.find((route) => ['assigned', 'in_progress'].includes(route.status))
  const nextActiveStop = activeRoute?.stops.find((stop) => !DONE.has(stop.status))

  return (
    <div className={`page driver-page ${gloveMode ? 'glove-mode' : ''}`}>
      <div className="page-header driver-header">
        <div>
          <p className="eyebrow">APP DEL REPARTIDOR</p>
          <h1>Mis rutas</h1>
          <p className="muted">Paradas, navegación y registro seguro de entregas.</p>
        </div>
        <div className="toolbar">
          <label className="inline">Fecha<input type="date" value={date} onChange={(event) => setDate(event.target.value)} /></label>
          <button className="btn ghost" onClick={enableNotifications} type="button">Activar avisos</button>
          <button aria-pressed={gloveMode} className={`btn ${gloveMode ? 'primary' : 'ghost'}`} onClick={toggleGloveMode} type="button">
            🧤 Modo guantes {gloveMode ? 'activado' : 'desactivado'}
          </button>
        </div>
      </div>

      {unread.length > 0 && (
        <section aria-label="Notificaciones nuevas" className="notification-list">
          {unread.map((item) => (
            <button className="notification-item" key={item.id} onClick={() => markRead(item)} type="button">
              <strong>🔔 Nueva ruta asignada</strong><span>{item.message}</span>
              <small>{item.status === 'sent' ? 'SMS enviado' : 'Aviso de demostración · SMS real por configurar'}</small>
            </button>
          ))}
        </section>
      )}

      {error && <div className="alert error" role="alert">{error}</div>}
      {message && <div className="alert success" onClick={() => setMessage('')} role="status">{message}</div>}
      {gpsState && <div className="alert info" role="status">{gpsState}</div>}

      {routes.length === 0 ? (
        <div className="card empty-state"><h3>No tienes rutas para esta fecha</h3><p className="muted">Cuando el despachador te asigne una ruta, aparecerá aquí.</p></div>
      ) : routes.map((route) => {
        const finished = route.stops.filter((stop) => DONE.has(stop.status)).length
        const nextStop = route.stops.find((stop) => !DONE.has(stop.status))
        const direction = directions[route.id]
        const directionMap = direction ? { [route.id]: direction.geometry } : {}
        return (
          <article className="driver-route" key={route.id}>
            <div className="driver-route-heading">
              <div>
                <span className={`badge ${route.status === 'completed' ? 'delivered' : route.status === 'cancelled' ? 'failed' : route.status === 'in_progress' ? 'arrived' : 'planned'}`}>
                  {route.status === 'completed' ? 'Ruta finalizada' : route.status === 'cancelled' ? 'Ruta interrumpida por avería' : route.status === 'in_progress' ? 'En reparto' : 'Asignada'}
                </span>
                <h2>Ruta #{route.id} · {route.vehicle.plate}</h2>
                <p className="muted">{route.stops.length} paradas · {fmt(route.distance_km)} km · salida {hhmm(route.start_time)}</p>
                {['assigned', 'in_progress'].includes(route.status) && <button className="btn ghost small" onClick={() => sendDemoPosition(route)} type="button">Enviar ubicación de demo</button>}
              </div>
              <strong className="driver-progress">{finished}/{route.stops.length}<small> completadas</small></strong>
            </div>
            <RouteMap depot={config?.depot} routes={[route]} routeGeometry={directionMap} />
            {direction?.steps?.length > 0 && (
              <details className="directions-details">
                <summary>Navegación paso a paso · {direction.provider === 'mapbox' ? 'Mapbox' : 'modo demostración'}</summary>
                <ol>{direction.steps.map((step, index) => <li key={`${index}-${step}`}>{step}</li>)}</ol>
              </details>
            )}
            {route.status === 'completed' && <div className="alert success">Todas las paradas de esta ruta están cerradas.</div>}
            {route.status === 'cancelled' && <div className="alert warning">Ruta interrumpida; las paradas pendientes se transfirieron a otros conductores.</div>}
            <ol className="driver-stops">
              {route.stops.map((stop) => {
                const terminal = DONE.has(stop.status)
                const isNext = nextStop?.id === stop.id
                const storedEvidence = evidence[stop.id]
                const mapsUrl = `https://www.google.com/maps/dir/?api=1&destination=${stop.order.lat},${stop.order.lng}&travelmode=driving`
                return (
                  <li className={`driver-stop ${stop.status}`} id={`stop-${stop.id}`} key={stop.id}>
                    <div className="stop-number">{stop.sequence}</div>
                    <div className="stop-body">
                      <div className="stop-title-row">
                        <div>
                          <span className="muted">ETA {hhmm(stop.eta)} · {stop.order.reference}</span>
                          <h3>{stop.order.customer_name}</h3>
                          <p>{stop.order.address}</p>
                        </div>
                        <span className={`badge ${stop.status}`}>{({ pending: 'Pendiente', arrived: 'En el lugar', delivered: 'Entregado', failed: 'Fallido' })[stop.status]}</span>
                      </div>
                      <div className="stop-actions">
                        <a className="btn ghost" href={mapsUrl} rel="noreferrer" target="_blank">Abrir navegación</a>
                        {stop.status === 'pending' && (
                          <>
                            <button className="btn primary touch-button" disabled={!isNext || busyStop === stop.id} onClick={() => registerArrival(stop)} type="button">He llegado</button>
                            {locationFallback === stop.id && <button className="btn ghost" onClick={() => registerArrival(stop, true)} type="button">Usar ubicación demo</button>}
                          </>
                        )}
                      </div>
                      {stop.status === 'arrived' && (
                        <div className="delivery-form">
                          <label>Observaciones<textarea maxLength="1000" onChange={(event) => setNotes((current) => ({ ...current, [stop.id]: event.target.value }))} placeholder="Indicaciones para el cliente o el despacho" rows="2" value={notes[stop.id] ?? ''} /></label>
                          <label>Foto de la entrega
                            <input accept="image/*" capture="environment" onChange={async (event) => {
                              const file = event.target.files?.[0]
                              if (!file) return
                              try {
                                const data = await compressPhoto(file)
                                setPhotos((current) => ({ ...current, [stop.id]: data }))
                                setError('')
                              } catch (err) { setError(err.message) }
                            }} type="file" />
                          </label>
                          {photos[stop.id] && <img alt="Vista previa de la evidencia fotográfica" className="evidence-preview" src={photos[stop.id]} />}
                          <label>Firma del cliente<SignaturePad onChange={(data) => setSignatures((current) => ({ ...current, [stop.id]: data }))} /></label>
                          <button className="btn primary touch-button" disabled={busyStop === stop.id} onClick={() => completeStop(stop, 'delivered')} type="button">✓ Entrega confirmada</button>
                          <div className="failed-delivery">
                            <label>¿No se pudo entregar? Motivo
                              <input maxLength="300" onChange={(event) => setFailureReasons((current) => ({ ...current, [stop.id]: event.target.value }))} placeholder="Cliente ausente, dirección incorrecta…" value={failureReasons[stop.id] ?? ''} />
                            </label>
                            <button className="btn danger touch-button" disabled={busyStop === stop.id} onClick={() => completeStop(stop, 'failed')} type="button">Registrar entrega fallida</button>
                          </div>
                        </div>
                      )}
                      {terminal && (
                        <div className="delivery-summary">
                          <strong>{stop.status === 'delivered' ? '✓ Entrega completada' : `Incidencia: ${stop.failure_reason}`}</strong>
                          {stop.delivery_notes && <p>{stop.delivery_notes}</p>}
                          {storedEvidence?.signature_data && <img alt="Firma registrada" className="signature-thumb" src={storedEvidence.signature_data} />}
                          {storedEvidence?.photo_data && <img alt="Foto de la entrega" className="evidence-preview" src={storedEvidence.photo_data} />}
                          {!storedEvidence && stop.has_signature && <p className="muted">Firma y foto guardadas en el expediente.</p>}
                        </div>
                      )}
                    </div>
                  </li>
                )
              })}
            </ol>
          </article>
        )
      })}

      {gloveMode && nextActiveStop && (
        <div aria-label="Acción principal de la siguiente parada" className="thumb-bar" role="region">
          <div className="thumb-bar-info">
            <small>Parada {nextActiveStop.sequence} · ETA {hhmm(nextActiveStop.eta)}</small>
            <strong>{nextActiveStop.order.reference}</strong>
          </div>
          {nextActiveStop.status === 'pending' ? (
            <button className="btn primary" disabled={busyStop === nextActiveStop.id} onClick={() => registerArrival(nextActiveStop)} type="button">He llegado</button>
          ) : (
            <button className="btn primary" onClick={() => document.getElementById(`stop-${nextActiveStop.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })} type="button">Cerrar entrega ↓</button>
          )}
        </div>
      )}
    </div>
  )
}
