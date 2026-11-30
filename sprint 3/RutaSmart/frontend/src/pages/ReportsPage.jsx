import { useCallback, useEffect, useState } from 'react'
import { api, getToken } from '../api.js'
import { todayISO } from '../utils.js'

function shiftDate(value, days) {
  const date = new Date(`${value}T12:00:00`)
  date.setDate(date.getDate() + days)
  return date.toISOString().slice(0, 10)
}

export default function ReportsPage() {
  const today = todayISO()
  const [startDate, setStartDate] = useState(shiftDate(today, -6))
  const [endDate, setEndDate] = useState(today)
  const [driverId, setDriverId] = useState('')
  const [drivers, setDrivers] = useState([])
  const [report, setReport] = useState(null)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    const params = new URLSearchParams({ start_date: startDate, end_date: endDate })
    if (driverId) params.set('driver_id', driverId)
    try {
      setReport(await api(`/reports/kpis?${params}`))
      setError('')
    } catch (err) {
      setReport(null)
      setError(err.message)
    }
  }, [driverId, endDate, startDate])

  useEffect(() => {
    api('/drivers').then(setDrivers).catch((err) => setError(err.message))
  }, [])
  useEffect(() => { load() }, [load])

  async function downloadCsv() {
    const params = new URLSearchParams({ start_date: startDate, end_date: endDate })
    if (driverId) params.set('driver_id', driverId)
    const response = await fetch(`/api/reports/kpis/export.csv?${params}`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    })
    if (!response.ok) {
      setError(`No se pudo exportar el informe (HTTP ${response.status})`)
      return
    }
    const url = URL.createObjectURL(await response.blob())
    const link = document.createElement('a')
    link.href = url
    link.download = 'rutasmart-kpis.csv'
    link.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="page">
      <div className="page-header">
        <div><p className="eyebrow">RF9 · RENDIMIENTO DE OPERACIONES</p><h1>Indicadores de entrega</h1><p className="muted">Métricas calculadas a partir de paradas cerradas y marcas de tiempo registradas.</p></div>
        <button className="btn primary" disabled={!report} onClick={downloadCsv} type="button">Exportar CSV</button>
      </div>
      <div className="card report-filters">
        <label>Desde<input type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} /></label>
        <label>Hasta<input type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} /></label>
        <label>Conductor<select value={driverId} onChange={(event) => setDriverId(event.target.value)}><option value="">Todos los conductores</option>{drivers.map((driver) => <option key={driver.id} value={driver.id}>{driver.full_name}</option>)}</select></label>
        <button className="btn ghost" onClick={load} type="button">Actualizar</button>
      </div>
      {error && <div className="alert error" role="alert">{error}</div>}
      {report && <>
        <section className="kpis">
          <div className="kpi accent"><span>Entregas confirmadas</span><strong>{report.delivered}</strong></div>
          <div className="kpi"><span>Entregas fallidas</span><strong>{report.failed}</strong></div>
          <div className="kpi"><span>Tiempo medio de servicio</span><strong>{report.avg_minutes == null ? '—' : `${report.avg_minutes} min`}</strong></div>
          <div className="kpi"><span>Tasa de éxito</span><strong>{report.success_rate_pct == null ? '—' : `${report.success_rate_pct} %`}</strong></div>
        </section>
        <section className="card table-card report-table">
          <table><thead><tr><th>Fecha de ruta</th><th>Entregadas</th><th>Fallidas</th><th>Total cerrado</th><th>Promedio servicio</th><th>Tasa de éxito</th></tr></thead>
            <tbody>{report.days.map((day) => <tr key={day.date}><td>{day.date}</td><td>{day.delivered}</td><td>{day.failed}</td><td>{day.total}</td><td>{day.avg_minutes == null ? '—' : `${day.avg_minutes} min`}</td><td>{day.success_rate_pct == null ? '—' : `${day.success_rate_pct} %`}</td></tr>)}</tbody>
          </table>
          <p className="report-definition">Tiempo medio = minutos entre el check-in y el cierre de las paradas con ambas marcas de tiempo. Tasa de éxito = entregadas ÷ (entregadas + fallidas). Las paradas abiertas no entran al denominador.</p>
        </section>
      </>}
    </div>
  )
}
