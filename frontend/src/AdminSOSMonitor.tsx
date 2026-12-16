import { useCallback, useEffect, useRef, useState } from 'react'
import { AlertTriangle, BellRing, MapPin, ShieldCheck, Volume2, VolumeX } from 'lucide-react'
import { connectRealtime } from './realtime'
import { sosApi, type SOSAlert } from './api'

export default function AdminSOSMonitor() {
  const [alert, setAlert] = useState<SOSAlert | null>(null)
  const [soundEnabled, setSoundEnabled] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const audioRef = useRef<AudioContext | null>(null)
  const oscillatorRef = useRef<OscillatorNode | null>(null)
  const gainRef = useRef<GainNode | null>(null)
  const alarmTimerRef = useRef<number | null>(null)
  const alarmRequestRef = useRef(0)

  const stopAlarm = useCallback(() => {
    alarmRequestRef.current += 1
    if (alarmTimerRef.current !== null) window.clearInterval(alarmTimerRef.current)
    alarmTimerRef.current = null
    try { oscillatorRef.current?.stop() } catch { /* already stopped */ }
    oscillatorRef.current = null
    gainRef.current?.disconnect()
    gainRef.current = null
  }, [])

  const startAlarm = useCallback(async () => {
    const context = audioRef.current
    if (!context || oscillatorRef.current) return

    const requestId = alarmRequestRef.current

    try {
      if (context.state !== 'running') await context.resume()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not resume siren sound. Click Enable siren sound.')
      return
    }

    if (
      requestId !== alarmRequestRef.current ||
      context.state !== 'running' ||
      oscillatorRef.current
    ) return

    const oscillator = context.createOscillator()
    const gain = context.createGain()
    oscillator.type = 'sawtooth'
    oscillator.frequency.value = 880
    gain.gain.value = 0.0001
    oscillator.connect(gain)
    gain.connect(context.destination)
    oscillator.start()
    gain.gain.setTargetAtTime(0.12, context.currentTime, 0.04)
    oscillatorRef.current = oscillator
    gainRef.current = gain
    let high = false
    alarmTimerRef.current = window.setInterval(() => {
      high = !high
      oscillator.frequency.setTargetAtTime(high ? 980 : 660, context.currentTime, 0.08)
    }, 450)
  }, [])

  const enableSound = useCallback(async () => {
    try {
      const AudioContextClass = window.AudioContext || (window as typeof window & { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
      if (!AudioContextClass) throw new Error('Audio is not supported by this browser.')
      if (!audioRef.current) audioRef.current = new AudioContextClass()
      await audioRef.current.resume()
      setSoundEnabled(true)
      if (alert?.status === 'open') startAlarm()
    } catch (e) { setError(e instanceof Error ? e.message : 'Could not enable siren sound.') }
  }, [alert, startAlarm])

  const refreshAlerts = useCallback(async () => {
    try {
      const result = await sosApi.getAdminAlerts()
      const openAlert = result.alerts.find((item) => item.status === 'open')
      if (openAlert) { setAlert(openAlert); if (soundEnabled) startAlarm() }
    } catch { /* The SOS panel reports detailed loading errors. */ }
  }, [soundEnabled, startAlarm])

  useEffect(() => {
    void refreshAlerts()
    return connectRealtime((event, payload) => {
      if (event === 'sos:new') {
        setAlert(payload as SOSAlert)
        setError('')
      } else if (event === 'sos:updated') {
        const updated = payload as SOSAlert
        setAlert((current) => current?.id === updated.id && updated.status !== 'open' ? null : updated)
        if (updated.status !== 'open') stopAlarm()
      }
    })
  }, [refreshAlerts, stopAlarm])

  useEffect(() => {
    if (alert?.status === 'open' && soundEnabled) startAlarm()
    else stopAlarm()
  }, [alert, soundEnabled, startAlarm, stopAlarm])

  useEffect(() => () => {
    stopAlarm()
    void audioRef.current?.close()
  }, [stopAlarm])

  async function update(status: 'acknowledged' | 'resolved') {
    if (!alert) return
    setBusy(true); setError('')
    try {
      await sosApi.updateAdminAlert(alert.id, status)
      setAlert(null)
      stopAlarm()
    } catch (e) { setError(e instanceof Error ? e.message : 'Unable to update SOS alert.') }
    finally { setBusy(false) }
  }

  if (!alert || alert.status === 'resolved') return <div className="admin-sos-sound-setup">
    <button type="button" onClick={() => void enableSound()}><Volume2 size={15} /> {soundEnabled ? 'Siren sound enabled' : 'Enable SOS siren sound'}</button>
  </div>

  return <div className="admin-sos-live-backdrop" role="alertdialog" aria-modal="true" aria-labelledby="admin-sos-live-title">
    <section className="admin-sos-live-card">
      <div className="admin-sos-live-pulse"><AlertTriangle size={30} /></div>
      <div className="admin-sos-live-eyebrow"><BellRing size={15} /> EMERGENCY SOS — ACTION REQUIRED</div>
      <h2 id="admin-sos-live-title">Provider needs urgent help</h2>
      <div className="admin-sos-live-provider">{alert.provider_name} <span>{alert.provider_email}</span></div>
      <p className="admin-sos-live-reason">{alert.reason}</p>
      <small>{alert.created_at ? new Date(alert.created_at).toLocaleString('en-IN') : 'Time unavailable'}</small>
      {alert.latitude != null && alert.longitude != null && <a className="admin-sos-live-location" href={`https://www.google.com/maps?q=${alert.latitude},${alert.longitude}`} target="_blank" rel="noreferrer"><MapPin size={16} /> Open provider location</a>}
      {error && <p className="admin-sos-live-error">{error}</p>}
      <div className="admin-sos-live-actions">
        {!soundEnabled ? <button type="button" className="sound-enable" onClick={() => void enableSound()}><Volume2 size={16} /> Enable siren sound</button> : <span className="sound-active"><VolumeX size={15} /> Siren enabled</span>}
        <button type="button" className="sos-acknowledge" disabled={busy} onClick={() => void update('acknowledged')}><ShieldCheck size={16} /> {busy ? 'Updating…' : 'Acknowledge & Stop Siren'}</button>
        <button type="button" className="sos-resolve" disabled={busy} onClick={() => void update('resolved')}>Resolve</button>
      </div>
      <p className="admin-sos-browser-note">Keep this Admin dashboard open. Browser sound must be enabled once by clicking the sound button.</p>
    </section>
  </div>
}

