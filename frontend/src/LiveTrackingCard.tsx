import { useEffect, useState } from 'react'
import { CircleMarker, MapContainer, Popup, TileLayer, useMap } from 'react-leaflet'
import { Clock3, MapPin, Navigation, Radio, ShieldCheck, Star, KeyRound } from 'lucide-react'
import { trackingApi, type BookingLocation, type CustomerBooking } from './api'
import 'leaflet/dist/leaflet.css'
import LocalBookingChat from './LocalBookingChat'

interface LiveTrackingCardProps {
  booking: CustomerBooking
}

function FollowMarker({ position }: { position: [number, number] }) {
  const map = useMap()
  useEffect(() => {
    map.setView(position, map.getZoom(), { animate: true })
  }, [map, position[0], position[1]])
  return null
}

function statusLabel(status: string) {
  if (status === 'accepted') return 'Provider confirmed · waiting to depart'
  if (status === 'on_the_way') return 'Provider is on the way'
  if (status === 'arrived') return 'Provider has arrived · share OTP to start work'
  if (status === 'in_progress') return 'Work in progress'
  if (status === 'completed') return 'Work completed'
  if (status === 'proposed') return 'Waiting for provider to accept'
  if (status === 'waiting_customer_choice') return 'Waiting for your provider choice'
  return status.replaceAll('_', ' ')
}

function straightLineKm(from: [number, number], to: [number, number]) {
  const radians = (degrees: number) => degrees * Math.PI / 180
  const [lat1, lng1] = from.map(radians)
  const [lat2, lng2] = to.map(radians)
  const dLat = lat2 - lat1
  const dLng = lng2 - lng1
  const a = Math.sin(dLat / 2) ** 2
    + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLng / 2) ** 2
  return 6371 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a))
}

export default function LiveTrackingCard({ booking }: LiveTrackingCardProps) {
  const [location, setLocation] = useState<BookingLocation | null>(null)
  const [error, setError] = useState('')
  const pickup: [number, number] = [booking.pickup_lat, booking.pickup_lng]
  const provider = location?.latitude != null && location.longitude != null
    ? [location.latitude, location.longitude] as [number, number]
    : null
  // FIX: arrived bhi active hai - warna pahunchte hi map ruk jaata tha
  const active = ['accepted', 'on_the_way', 'arrived', 'in_progress'].includes(booking.status)
  const gpsDistanceKm = provider ? straightLineKm(provider, pickup) : null
  const etaMinutes = gpsDistanceKm == null ? null : Math.max(1, Math.ceil((gpsDistanceKm / 18) * 60 + 4))

  // FIX: booking se OTP nikalo - alag-alag naam se aa sakta hai
  const startOtp =
    (booking as unknown as Record<string, unknown>).start_code ??
    (booking as unknown as Record<string, unknown>).startCode ??
    (booking as unknown as Record<string, unknown>).otp ??
    (booking as unknown as Record<string, unknown>).start_otp ??
    null

  useEffect(() => {
    let cancelled = false
    const refresh = async () => {
      try {
        const latest = await trackingApi.getLatestLocation(booking.booking_id)
        if (!cancelled) {
          setLocation(latest)
          setError('')
        }
      } catch (reason) {
        if (!cancelled) setError(reason instanceof Error ? reason.message : 'Live location is temporarily unavailable.')
      }
    }
    void refresh()
    const interval = active ? window.setInterval(() => void refresh(), 8_000) : undefined
    return () => {
      cancelled = true
      if (interval) window.clearInterval(interval)
    }
  }, [booking.booking_id, active])

  return (
    <article className="live-tracking-card">
      <div className="live-tracking-heading">
        <div className="live-tracking-status-icon"><Navigation size={17} /></div>
        <div>
          <strong>{booking.category_name}</strong>
          <span>{statusLabel(booking.status)}</span>
        </div>
        <span className={provider ? 'live-pill is-live' : 'live-pill'}>
          <Radio size={12} /> {provider ? 'LIVE' : 'WAITING'}
        </span>
      </div>

      <div className="tracking-provider-card">
        <div className="tracking-provider-avatar">{booking.provider_name.trim().slice(0, 1).toUpperCase()}</div>
        <div className="tracking-provider-details">
          <small><ShieldCheck size={12} /> FIXORA PROVIDER</small>
          <strong>{booking.provider_name}</strong>
          <span><Star size={13} fill="currentColor" /> {booking.provider_rating == null ? 'New provider' : `${booking.provider_rating.toFixed(1)} rating`}</span>
        </div>
        <div className="tracking-provider-eta">
          {booking.status === 'on_the_way' && etaMinutes != null ? (
            <><strong>~{etaMinutes} min</strong><small>GPS estimate</small></>
          ) : booking.status === 'accepted' ? (
            <><strong>Confirmed</strong><small>Waiting to depart</small></>
          ) : booking.status === 'arrived' ? (
            <><strong>Arrived</strong><small>Share OTP below</small></>
          ) : booking.status === 'in_progress' ? (
            <><strong>On site</strong><small>Work started</small></>
          ) : booking.status === 'completed' ? (
            <><strong>Completed</strong><small>Work finished</small></>
          ) : (
            <><strong>Assigned</strong><small>Provider selected</small></>
          )}
        </div>
      </div>

      {/* FIX: Customer ko OTP yahi dikhega - provider ko yehi batana hai */}
      {(booking.status === 'accepted' || booking.status === 'on_the_way' || booking.status === 'arrived') && (
        <div className="tracking-otp-box" role="status" style={{ display: 'flex', gap: 10, alignItems: 'center', padding: 12, border: '1px dashed #bd7b22', borderRadius: 10, background: '#fff8e6', marginBottom: 12 }}>
          <KeyRound size={20} />
          <div style={{ flex: 1 }}>
            <strong>Your Start OTP</strong>
            <div style={{ fontSize: 22, letterSpacing: 4, fontWeight: 800 }}>
              {typeof startOtp === 'string' && startOtp.length === 4 ? startOtp : '••••'}
            </div>
            <small>
              {typeof startOtp === 'string' && startOtp.length === 4
                ? 'Provider ke pahunchne par yehi 4-digit code batana. Tabhi kaam start hoga.'
                : 'OTP booking confirm hone ke baad yaha dikhega. Agar nahi dikh raha to page Refresh karo.'}
            </small>
          </div>
        </div>
      )}

      <div className="live-tracking-map" aria-label="Provider live location map">
        <MapContainer center={provider ?? pickup} zoom={14} scrollWheelZoom={false}>
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <FollowMarker position={provider ?? pickup} />
          <CircleMarker center={pickup} radius={8} pathOptions={{ color: '#987528', fillColor: '#e4c369', fillOpacity: 1 }}>
            <Popup>Service address · {booking.pickup_locality}</Popup>
          </CircleMarker>
          {provider && <CircleMarker center={provider} radius={9} pathOptions={{ color: '#bd7b22', fillColor: '#f0b64d', fillOpacity: 1 }}>
            <Popup>Provider’s shared location</Popup>
          </CircleMarker>}
        </MapContainer>
      </div>

      <div className="live-tracking-footnote">
        <span><MapPin size={13} /> {booking.pickup_locality}</span>
        <span>
          <Clock3 size={13} />
          {location?.recorded_at
            ? `Updated ${new Date(location.recorded_at).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' })}`
            : provider
              ? 'Location received'
              : booking.status === 'accepted'
                ? 'Provider has not started travel'
                : booking.status === 'arrived'
                  ? 'Provider is at your location'
                  : 'Waiting for the provider to share location'}
        </span>
      </div>
      {booking.status === 'on_the_way' && gpsDistanceKm != null && (
        <small className="tracking-eta-note">Approximate ETA uses GPS straight-line distance; actual road time may vary.</small>
      )}
      {error && <small className="live-tracking-error">{error}</small>}
      {booking.cost_tracking && (
        <div className="tracking-cost-row">
          <span>Cost tracking</span>
          <strong>
            {booking.cost_tracking.actual_total == null
              ? `${new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(booking.cost_tracking.estimated_min)}–${new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(booking.cost_tracking.estimated_max)} estimated`
              : `${new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(booking.cost_tracking.actual_total)} final amount recorded`}
          </strong>
        </div>
      )}
      <LocalBookingChat bookingId={booking.booking_id} role="customer" />
    </article>
  )
}