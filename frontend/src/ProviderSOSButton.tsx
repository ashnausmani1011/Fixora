import { useState } from 'react'
import { AlertTriangle, MapPin, X } from 'lucide-react'
import { sosApi } from './api'

type Props = { compact?: boolean }
type Geo = { latitude: number; longitude: number }

export default function ProviderSOSButton({ compact = false }: Props) {
  const [open, setOpen] = useState(false)
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  async function sendSOS() {
    if (reason.trim().length < 3) { setMessage('Please enter a short emergency reason.'); return }
    setBusy(true); setMessage('')
    const submit = async (geo?: Geo) => {
      await sosApi.createAlert({ reason: reason.trim(), ...(geo || {}) })
      setMessage('SOS alert sent to Admin successfully.')
      setReason('')
    }
    try {
      if ('geolocation' in navigator) {
        navigator.geolocation.getCurrentPosition(
          (position) => { void submit({ latitude: position.coords.latitude, longitude: position.coords.longitude }).catch((error) => setMessage(error.message)).finally(() => setBusy(false)) },
          () => { void submit().catch((error) => setMessage(error.message)).finally(() => setBusy(false)) },
          { enableHighAccuracy: true, timeout: 8000, maximumAge: 30000 },
        )
      } else { await submit(); setBusy(false) }
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Could not send SOS alert.'); setBusy(false) }
  }

  return <div className="provider-sos-wrap">
    <button type="button" className="provider-sos-trigger" onClick={() => { setOpen(true); setMessage('') }}><AlertTriangle size={16} /> {compact ? 'SOS' : 'Emergency SOS'}</button>
    {open && <div className="provider-sos-backdrop" role="presentation">
      <section className="provider-sos-dialog" role="dialog" aria-modal="true" aria-labelledby="provider-sos-title">
        <button type="button" className="provider-sos-close" aria-label="Close" onClick={() => setOpen(false)}><X size={18} /></button>
        <div className="provider-sos-icon"><AlertTriangle size={24} /></div>
        <h2 id="provider-sos-title">Emergency SOS</h2>
        <p>This sends an urgent alert to Fixora Admin. Location is shared only if you allow browser location access.</p>
        <label htmlFor="provider-sos-reason">What happened?</label>
        <textarea id="provider-sos-reason" value={reason} onChange={(event) => setReason(event.target.value)} maxLength={500} placeholder="Describe the emergency briefly..." />
        <div className="provider-sos-location-note"><MapPin size={14} /> GPS location is optional</div>
        {message && <p className="provider-sos-message" role="status">{message}</p>}
        <div className="provider-sos-actions">
          <button type="button" className="provider-sos-cancel" onClick={() => setOpen(false)}>Cancel</button>
          <button type="button" className="provider-sos-send" disabled={busy || reason.trim().length < 3} onClick={() => void sendSOS()}>{busy ? 'Sending...' : 'Send SOS Alert'}</button>
        </div>
      </section>
    </div>}
  </div>
}
