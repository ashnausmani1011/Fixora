import { useCallback, useEffect, useState } from 'react'
import { AlertTriangle, ExternalLink, RefreshCw, ShieldCheck } from 'lucide-react'
import { connectRealtime } from './realtime'
import { sosApi, type SOSAlert } from './api'

type Alert = SOSAlert

export default function AdminSOSPanel() {
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState('')
  const load = useCallback(async () => {
    setLoading(true); setError('')
    try {
      const data = await sosApi.getAdminAlerts()
      setAlerts(data.alerts || [])
    } catch (e) { setError(e instanceof Error ? e.message : 'Unable to load SOS alerts.') } finally { setLoading(false) }
  }, [])
  useEffect(() => { void load() }, [load])
  useEffect(() => connectRealtime((event) => { if (event.startsWith('sos:')) void load() }), [load])
  async function update(alert: Alert, status: 'acknowledged' | 'resolved') {
    setBusyId(alert.id); setError('')
    try {
      const data = await sosApi.updateAdminAlert(alert.id, status)
      setAlerts((items) => items.map((item) => item.id === alert.id ? data : item))
    } catch (e) { setError(e instanceof Error ? e.message : 'Unable to update alert.') } finally { setBusyId('') }
  }
  return <section className="admin-sos-panel">
    <div className="admin-sos-heading"><div><div className="eyebrow">SAFETY & RESPONSE</div><h2><AlertTriangle size={22} /> Provider SOS Alerts</h2><p>Emergency alerts sent by service providers.</p></div><button type="button" className="primary-button" onClick={() => void load()} disabled={loading}><RefreshCw size={15} /> Refresh</button></div>
    {error && <p className="admin-sos-error" role="alert">{error}</p>}
    {loading ? <p>Loading emergency alerts...</p> : alerts.length === 0 ? <div className="admin-sos-empty"><ShieldCheck size={28} /><strong>No SOS alerts</strong><span>New provider emergencies will appear here in real time.</span></div> : <div className="admin-sos-list">{alerts.map((alert) => <article className={`admin-sos-card status-${alert.status}`} key={alert.id}>
      <div className="admin-sos-card-top"><div><strong>{alert.provider_name}</strong><span>{alert.provider_email}</span></div><span className={`admin-sos-status ${alert.status}`}>{alert.status.toUpperCase()}</span></div>
      <p>{alert.reason}</p><small>{alert.created_at ? new Date(alert.created_at).toLocaleString('en-IN') : 'Time unavailable'}</small>
      {alert.latitude !== null && alert.longitude !== null && <a href={`https://www.google.com/maps?q=${alert.latitude},${alert.longitude}`} target="_blank" rel="noreferrer"> <MapPinText /> Open provider location <ExternalLink size={13} /></a>}
      <div className="admin-sos-actions">{alert.status === 'open' && <button type="button" onClick={() => void update(alert, 'acknowledged')} disabled={busyId === alert.id}>{busyId === alert.id ? 'Updating...' : 'Acknowledge'}</button>}{alert.status !== 'resolved' && <button type="button" className="resolve" onClick={() => void update(alert, 'resolved')} disabled={busyId === alert.id}>Resolve</button>}</div>
    </article>)}</div>}
  </section>
}
function MapPinText() { return <span aria-hidden="true">📍</span> }
