import { useCallback, useEffect, useRef, useState } from 'react'
import {
  BriefcaseBusiness,
  CalendarDays,
  Clock3,
  MapPin,
  RefreshCw,
  CheckCircle2,
  XCircle,
  LogOut,
  UserRound,
  ClipboardList,
  Navigation,
  CalendarClock,
  Save,
  ShieldCheck,
  Plus,
  Trash2,
  Wrench,
} from 'lucide-react'

import {
  bookingApi,
  trackingApi,
  availabilityApi,
  providerProfileApi,
  providerSkillsApi,
  type ProviderBooking,
  type ProviderAvailability,
  type ProviderProfile,
  type ProviderServiceCatalogItem,
  type ProviderSkill,
  type User,
  type BookingLifecycleStatus,
  type LifecycleUpdate,
} from './api'
import LocalBookingChat from './LocalBookingChat'
import { connectRealtime } from './realtime'
import ProviderSOSButton from './ProviderSOSButton'
import AudioCall from './AudioCall'

interface ProviderDashboardProps {
  user: User
  onLogout: () => void
}

interface AvailabilityDay {
  weekday: number
  label: string
  enabled: boolean
  start_time: string
  end_time: string
}

const WEEKDAYS = [
  { weekday: 1, label: 'Monday' },
  { weekday: 2, label: 'Tuesday' },
  { weekday: 3, label: 'Wednesday' },
  { weekday: 4, label: 'Thursday' },
  { weekday: 5, label: 'Friday' },
  { weekday: 6, label: 'Saturday' },
  { weekday: 7, label: 'Sunday' },
]

function createDefaultAvailability(): AvailabilityDay[] {
  return WEEKDAYS.map((day) => ({
    ...day,
    enabled: false,
    start_time: '09:00',
    end_time: '17:00',
  }))
}

function mapAvailability(
  records: ProviderAvailability[],
): AvailabilityDay[] {
  return WEEKDAYS.map((day) => {
    const saved = records.find(
      (record) => record.weekday === day.weekday,
    )

    return {
      ...day,
      enabled: Boolean(saved),
      start_time: saved?.start_time.slice(0, 5) || '09:00',
      end_time: saved?.end_time.slice(0, 5) || '17:00',
    }
  })
}

function formatDate(value: string) {
  return new Date(value).toLocaleString('en-IN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

export default function ProviderDashboard({
  user,
  onLogout,
}: ProviderDashboardProps) {
  const [bookings, setBookings] = useState<ProviderBooking[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [actionId, setActionId] = useState<string | null>(null)
  const [handoffCodes, setHandoffCodes] = useState<Record<string, string>>({})
  const [startCodes, setStartCodes] = useState<Record<string, string>>({})
  const [finalCosts, setFinalCosts] = useState<Record<string, string>>({})
  const [sharingBookingIds, setSharingBookingIds] = useState<string[]>([])
  const [locationError, setLocationError] = useState('')
  const locationWatchers = useRef<Record<string, number>>({})

  const [activeSection, setActiveSection] = useState<
    'bookings' | 'availability' | 'services'
  >('bookings')

  const [availability, setAvailability] = useState<AvailabilityDay[]>(
    createDefaultAvailability,
  )
  const [availabilityLoading, setAvailabilityLoading] = useState(true)
  const [savingDay, setSavingDay] = useState<number | null>(null)
  const [availabilityError, setAvailabilityError] = useState('')
  const [availabilityMessage, setAvailabilityMessage] = useState('')
  const [savedAvailabilityCount, setSavedAvailabilityCount] = useState(0)
  const [providerProfile, setProviderProfile] = useState<ProviderProfile | null>(null)
  const [serviceCatalog, setServiceCatalog] = useState<ProviderServiceCatalogItem[]>([])
  const [providerSkills, setProviderSkills] = useState<ProviderSkill[]>([])
  const [setupLoading, setSetupLoading] = useState(true)
  const [setupError, setSetupError] = useState('')
  const [selectedCategoryId, setSelectedCategoryId] = useState('')
  const [experienceLevel, setExperienceLevel] = useState(1)
  const [skillSaving, setSkillSaving] = useState(false)

  const loadBookings = useCallback(async (showLoading: boolean = true) => {
    if (showLoading) {
      setLoading(true)
      setError('')
    }

    try {
      const result = await bookingApi.getMyBookings()
      setBookings(result)
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unable to load bookings.',
      )
    } finally {
      setLoading(false)
    }
  }, [])

  const loadAvailability = useCallback(async (showLoading: boolean = true) => {
    if (showLoading) {
      setAvailabilityLoading(true)
      setAvailabilityError('')
    }

    try {
      const result = await availabilityApi.getMyAvailability()
      setAvailability(mapAvailability(result))
      setSavedAvailabilityCount(result.length)
    } catch (err) {
      setAvailabilityError(
        err instanceof Error
          ? err.message
          : 'Unable to load availability.',
      )
    } finally {
      setAvailabilityLoading(false)
    }
  }, [])

  const loadProviderSetup = useCallback(async () => {
    setSetupLoading(true)
    setSetupError('')
    try {
      const [profile, catalog, skills] = await Promise.all([
        providerProfileApi.getMine(),
        providerSkillsApi.getCatalog(),
        providerSkillsApi.getMine(),
      ])
      setProviderProfile(profile)
      setServiceCatalog(catalog)
      setProviderSkills(skills)
      setSelectedCategoryId((current) => current || catalog[0]?.category_id || '')
    } catch (err) {
      setSetupError(err instanceof Error ? err.message : 'Unable to load provider setup.')
    } finally {
      setSetupLoading(false)
    }
  }, [])

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      void loadBookings(false)
      void loadAvailability(false)
      void loadProviderSetup()
    }, 0)

    return () => window.clearTimeout(timeoutId)
  }, [loadBookings, loadAvailability, loadProviderSetup])

  useEffect(() => {
    const intervalId = window.setInterval(() => void loadBookings(false), 8_000)
    return () => window.clearInterval(intervalId)
  }, [loadBookings])

  useEffect(() => {
    return connectRealtime(() => {
      void loadBookings(false)
    })
  }, [loadBookings])

  useEffect(() => () => {
    Object.values(locationWatchers.current).forEach((watchId) => navigator.geolocation?.clearWatch(watchId))
    locationWatchers.current = {}
  }, [])

  const stopLocationSharing = (bookingId: string) => {
    const watchId = locationWatchers.current[bookingId]
    if (watchId !== undefined) navigator.geolocation?.clearWatch(watchId)
    delete locationWatchers.current[bookingId]
    setSharingBookingIds((current) => current.filter((id) => id !== bookingId))
  }

  const startLocationSharing = (bookingId: string) => {
    if (!navigator.geolocation) {
      setLocationError('This browser cannot share GPS location. Enable location services or update the browser.')
      return
    }
    if (locationWatchers.current[bookingId] !== undefined) return
    setLocationError('')
    const watchId = navigator.geolocation.watchPosition(
      ({ coords }) => {
        void trackingApi.updateLocation(bookingId, coords.latitude, coords.longitude).catch((reason) => {
          setLocationError(reason instanceof Error ? reason.message : 'Unable to send your live location.')
        })
      },
      (reason) => setLocationError(reason.message || 'Allow location access to share your live position.'),
      { enableHighAccuracy: true, maximumAge: 5_000, timeout: 20_000 },
    )
    locationWatchers.current[bookingId] = watchId
    setSharingBookingIds((current) => current.includes(bookingId) ? current : [...current, bookingId])
  }

  const respond = async (
    bookingId: string,
    decision: 'accepted' | 'declined',
  ) => {
    setActionId(bookingId)
    setError('')

    try {
      await bookingApi.respond(bookingId, decision)

      if (decision === 'declined') {
        stopLocationSharing(bookingId)
      }

      await loadBookings(false)
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unable to update booking.',
      )
    } finally {
      setActionId(null)
    }
  }

  const updateLifecycle = async (
    bookingId: string,
    status: BookingLifecycleStatus,
    update: LifecycleUpdate = {},
  ) => {
    setActionId(bookingId)
    setError('')

    try {
      await bookingApi.updateLifecycle(bookingId, status, update)

      if (status === 'on_the_way') {
        startLocationSharing(bookingId)
      }

      if (status === 'completed') {
        stopLocationSharing(bookingId)
      }

      await loadBookings(false)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to update booking status.',
      )
    } finally {
      setActionId(null)
    }
  }

  const updateAvailabilityDay = (
    weekday: number,
    changes: Partial<AvailabilityDay>,
  ) => {
    setAvailability((current) =>
      current.map((day) =>
        day.weekday === weekday ? { ...day, ...changes } : day,
      ),
    )
    setAvailabilityMessage('')
    setAvailabilityError('')
  }

  const saveAvailabilityDay = async (day: AvailabilityDay) => {
    setSavingDay(day.weekday)
    setAvailabilityError('')
    setAvailabilityMessage('')

    try {
      if (day.enabled) {
        if (day.end_time <= day.start_time) {
          throw new Error('End time must be later than start time.')
        }

        await availabilityApi.updateMyAvailability({
          weekday: day.weekday,
          start_time: day.start_time,
          end_time: day.end_time,
        })
      } else {
        await availabilityApi.deleteMyAvailability(day.weekday)
      }

      await loadAvailability()
      setAvailabilityMessage(
        `${day.label} availability saved successfully.`,
      )
    } catch (err) {
      setAvailabilityError(
        err instanceof Error
          ? err.message
          : 'Unable to save availability.',
      )
    } finally {
      setSavingDay(null)
    }
  }

  const addServiceSkill = async () => {
    if (!selectedCategoryId) return
    setSkillSaving(true)
    setSetupError('')
    try {
      await providerSkillsApi.add(selectedCategoryId, experienceLevel)
      const freshSkills = await providerSkillsApi.getMine()
      setProviderSkills(freshSkills)
      const remaining = serviceCatalog.find(
        (service) => !freshSkills.some((skill) => skill.category_id === service.category_id),
      )
      setSelectedCategoryId(remaining?.category_id ?? '')
    } catch (err) {
      setSetupError(err instanceof Error ? err.message : 'Unable to add this service.')
    } finally {
      setSkillSaving(false)
    }
  }

  const removeServiceSkill = async (categoryId: string) => {
    setSkillSaving(true)
    setSetupError('')
    try {
      await providerSkillsApi.remove(categoryId)
      setProviderSkills((current) => current.filter((skill) => skill.category_id !== categoryId))
    } catch (err) {
      setSetupError(err instanceof Error ? err.message : 'Unable to remove this service.')
    } finally {
      setSkillSaving(false)
    }
  }

  const firstName = user.name.trim().split(/\s+/)[0]

  const initials = user.name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0])
    .join('')
    .toUpperCase()

  const proposedCount = bookings.filter(
    (booking) => ['proposed', 'waiting_customer_choice'].includes(booking.status),
  ).length

  const acceptedCount = bookings.filter(
    (booking) => booking.status === 'accepted',
  ).length

  const completedCount = bookings.filter(
    (booking) => booking.status === 'completed',
  ).length

  const enabledDays = savedAvailabilityCount
  const selectedSkillIds = new Set(providerSkills.map((skill) => skill.category_id))
  const availableServices = serviceCatalog.filter((service) => !selectedSkillIds.has(service.category_id))

  return (
    <div className="app-shell provider-app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">F</div>
          <div className="brand-name">
            Fixora
          </div>
        </div>

        <p className="nav-label">WORKSPACE</p>

        <div className="nav-list">
          <button
            type="button"
            className={`nav-item ${activeSection === 'bookings' ? 'active' : ''}`}
            onClick={() => setActiveSection('bookings')}
          >
            <BriefcaseBusiness size={18} />
            My Bookings
          </button>

          <button
            type="button"
            className={`nav-item ${activeSection === 'availability' ? 'active' : ''}`}
            onClick={() => setActiveSection('availability')}
          >
            <CalendarClock size={18} />
            Availability
          </button>

          <button
            type="button"
            className={`nav-item ${activeSection === 'services' ? 'active' : ''}`}
            onClick={() => setActiveSection('services')}
          >
            <Wrench size={18} />
            My Services
          </button>
        </div>

        <div className="sidebar-bottom">
          <div className="help-card">
            <div className="provider-help-icon">
              <BriefcaseBusiness size={17} />
            </div>
            <strong>Your work, in one place</strong>
            <p>
              Manage your assigned tasks and weekly service availability.
            </p>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace /{' '}
            <strong>
              {activeSection === 'bookings'
                ? 'Provider Dashboard'
                : activeSection === 'availability' ? 'Availability' : 'My Services'}
            </strong>
          </div>

          <div className="topbar-right">
            <ProviderSOSButton compact />
            <div className="profile">
              <div className="avatar">{initials}</div>
              <div className="profile-info">
                <strong>{user.name}</strong>
                <span>Service Provider</span>
              </div>
            </div>

            <button
              type="button"
              className="icon-button"
              onClick={onLogout}
              title="Sign out"
              aria-label="Sign out"
            >
              <LogOut size={17} />
            </button>
          </div>
        </header>

        <section className="dashboard provider-dashboard">
          <div className="welcome-row">
            <div>
              <div className="eyebrow">PROVIDER WORKSPACE</div>
              <h1>Welcome back, {firstName}</h1>
              <p>
                {activeSection === 'bookings'
                  ? 'Track and manage your assigned service bookings.'
                  : activeSection === 'availability'
                    ? 'Set your weekly working hours to receive suitable tasks.'
                    : 'Choose the services you are qualified and ready to provide.'}
              </p>
            </div>

            {activeSection === 'bookings' ? (
              <button
                type="button"
                className="primary-button"
                onClick={() => void loadBookings()}
                disabled={loading || actionId !== null}
              >
                <RefreshCw
                  size={14}
                  className={loading ? 'provider-spinning' : ''}
                />
                Refresh bookings
              </button>
            ) : activeSection === 'availability' ? (
              <button
                type="button"
                className="primary-button"
                onClick={() => void loadAvailability()}
                disabled={availabilityLoading || savingDay !== null}
              >
                <RefreshCw
                  size={14}
                  className={
                    availabilityLoading ? 'provider-spinning' : ''
                  }
                />
                Refresh schedule
              </button>
            ) : (
              <button
                type="button"
                className="primary-button"
                onClick={() => void loadProviderSetup()}
                disabled={setupLoading || skillSaving}
              >
                <RefreshCw size={14} className={setupLoading ? 'provider-spinning' : ''} />
                Refresh services
              </button>
            )}
          </div>

          {activeSection === 'bookings' && (
            <>
              <div className="provider-stats">
                <div className="provider-stat">
                  <div className="provider-stat-icon">
                    <ClipboardList size={20} />
                  </div>
                  <span>Total bookings</span>
                  <strong>{bookings.length}</strong>
                </div>

                <div className="provider-stat">
                  <div className="provider-stat-icon pending">
                    <Clock3 size={20} />
                  </div>
                  <span>Awaiting response</span>
                  <strong>{proposedCount}</strong>
                </div>

                <div className="provider-stat">
                  <div className="provider-stat-icon accepted">
                    <CheckCircle2 size={20} />
                  </div>
                  <span>Accepted</span>
                  <strong>{acceptedCount}</strong>
                </div>

                <div className="provider-stat">
                  <div className="provider-stat-icon completed">
                    <BriefcaseBusiness size={20} />
                  </div>
                  <span>Completed</span>
                  <strong>{completedCount}</strong>
                </div>
              </div>

              {providerProfile && providerProfile.verification_status !== 'approved' && (
                <div className="provider-verification-notice" role="status">
                  <ShieldCheck size={18} />
                  <div>
                    <strong>
                      {providerProfile.verification_status === 'pending'
                        ? 'Admin verification is pending'
                        : 'Your provider profile needs an update'}
                    </strong>
                    <p>
                      Customer requests appear after an admin approves your provider profile and the request matches a service you selected.
                      {' '}Add your services in <button type="button" className="text-link" onClick={() => setActiveSection('services')}>My Services</button>.
                    </p>
                  </div>
                </div>
              )}

              <div className="provider-section-heading">
                <div>
                  <h2>My bookings</h2>
                  <p>Bookings assigned to your provider account.</p>
                </div>
              </div>

              {error && (
                <div className="provider-error" role="alert">
                  <XCircle size={17} />
                  {error}
                </div>
              )}

              {loading ? (
                <div className="provider-empty">
                  <RefreshCw
                    size={25}
                    className="provider-spinning"
                  />
                  <h3>Loading your bookings</h3>
                  <p>Please wait while we retrieve your assigned tasks.</p>
                </div>
              ) : bookings.length === 0 ? (
                <div className="provider-empty">
                  <div className="provider-empty-icon">
                    <BriefcaseBusiness size={30} />
                  </div>
                  <h3>No bookings assigned yet</h3>
                  <p>
                    When a customer picks you for a service you offer, their request will appear here automatically. Your profile must be admin-approved first.
                  </p>
                  <button type="button" className="text-link" onClick={() => setActiveSection('services')}>
                    Set up services <Wrench size={14} />
                  </button>
                  <button
                    type="button"
                    className="primary-button"
                    onClick={() => void loadBookings()}
                    disabled={actionId !== null}
                  >
                    <RefreshCw size={15} />
                    Refresh
                  </button>
                </div>
              ) : (
                <div className="provider-booking-list">
                  {bookings.map((booking) => (
                    <article
                      className="provider-booking-card"
                      key={booking.booking_id}
                    >
                      <div className="provider-booking-top">
                        <div className="provider-booking-title">
                          <span className="provider-category">
                            {booking.category_name}
                          </span>
                          <h3>{booking.task_description}</h3>
                        </div>

                        <span
                          className={`provider-status status-${booking.status}`}
                        >
                          {booking.status.replaceAll('_', ' ')}
                        </span>
                      </div>

                      <div className="provider-booking-details">
                        <span>
                          <UserRound size={15} />
                          {booking.customer_name}
                        </span>

                        <span>
                          <MapPin size={15} />
                          {booking.pickup_locality}
                          {booking.dropoff_locality
                            ? ` → ${booking.dropoff_locality}`
                            : ''}
                        </span>

                        <span>
                          <CalendarDays size={15} />
                          {formatDate(booking.scheduled_start)}
                        </span>

                        <span>
                          <Clock3 size={15} />
                          {booking.duration_min} minutes
                        </span>
                        {booking.cost_tracking?.estimated_min != null && (
                          <span>
                            Indicative estimate: ₹{booking.cost_tracking.estimated_min}–₹{booking.cost_tracking.estimated_max}
                          </span>
                        )}
                      </div>

                      {booking.status === 'waiting_customer_choice' && (
                        <div className="provider-choice-pending" role="status">
                          You are one of the recommended providers. You can accept now — customer will be notified instantly.
                        </div>
                      )}

                      <div className="provider-booking-footer">
                        <span className="provider-match-score">
                          Match score:{' '}
                          <strong>
                            {Number(booking.match_score).toFixed(1)}
                          </strong>
                        </span>

                        <div className="provider-actions">
                          {['accepted', 'on_the_way', 'arrived', 'in_progress'].includes(booking.status) && (
                            <AudioCall
                              bookingId={booking.booking_id}
                              remoteUserId={booking.customer_id}
                              remoteName={booking.customer_name}
                            />
                          )}
                          {(booking.status === 'proposed' || booking.status === 'waiting_customer_choice') && (
                            <>
                              <button
                                type="button"
                                className="provider-decline"
                                disabled={actionId !== null}
                                onClick={() =>
                                  void respond(
                                    booking.booking_id,
                                    'declined',
                                  )
                                }
                              >
                                {actionId === booking.booking_id ? (
                                  <RefreshCw
                                    size={15}
                                    className="provider-spinning"
                                  />
                                ) : (
                                  <XCircle size={15} />
                                )}
                                Decline
                              </button>

                              <button
                                type="button"
                                className="primary-button"
                                disabled={actionId !== null}
                                onClick={() =>
                                  void respond(
                                    booking.booking_id,
                                    'accepted',
                                  )
                                }
                              >
                                {actionId === booking.booking_id ? (
                                  <RefreshCw
                                    size={15}
                                    className="provider-spinning"
                                  />
                                ) : (
                                  <CheckCircle2 size={15} />
                                )}
                                Accept booking
                              </button>
                            </>
                          )}

                          {booking.status === 'accepted' && (
                            <button
                              type="button"
                              className="primary-button"
                              disabled={actionId !== null}
                              onClick={() =>
                                void updateLifecycle(
                                  booking.booking_id,
                                  'on_the_way',
                                )
                              }
                            >
                              {actionId === booking.booking_id ? (
                                <RefreshCw
                                  size={15}
                                  className="provider-spinning"
                                />
                              ) : (
                                <Navigation size={15} />
                              )}
                              Start travel & share location
                            </button>
                          )}

                          {booking.status === 'on_the_way' && (
                            <>
                              <div className="provider-location-share">
                                <Navigation size={15} />
                                <span>{sharingBookingIds.includes(booking.booking_id) ? 'Live location is being shared with this customer.' : 'Share your live location while travelling.'}</span>
                                {sharingBookingIds.includes(booking.booking_id)
                                  ? <button type="button" onClick={() => stopLocationSharing(booking.booking_id)}>Stop sharing</button>
                                  : <button type="button" onClick={() => startLocationSharing(booking.booking_id)}>Share location</button>}
                              </div>
                              {locationError && <small className="provider-location-error" role="status">{locationError}</small>}
                              <button type="button" className="primary-button" disabled={actionId !== null} onClick={() => void updateLifecycle(booking.booking_id, 'arrived')}>
                                <CheckCircle2 size={15} />
                                Mark Arrived
                              </button>
                            </>
                          )}

                          {booking.status === 'arrived' && (
                            <>
                              <label className="provider-handoff-field">
                                <span>Customer 4-digit start OTP</span>
                                <input inputMode="numeric" autoComplete="one-time-code" maxLength={4} value={startCodes[booking.booking_id] ?? ''} onChange={(event) => setStartCodes((current) => ({ ...current, [booking.booking_id]: event.target.value.replace(/\D/g, '').slice(0, 4) }))} placeholder="4-digit code" />
                                <small>Ask the customer for the OTP after arriving. Work starts only after verification.</small>
                              </label>
                              <button type="button" className="primary-button" disabled={actionId !== null || (startCodes[booking.booking_id] ?? '').length !== 4} onClick={() => void updateLifecycle(booking.booking_id, 'in_progress', { startCode: startCodes[booking.booking_id] })}>
                                <CheckCircle2 size={15} />
                                Verify OTP & start work
                              </button>
                            </>
                          )}

                          {booking.status === 'in_progress' && (
                            <>
                              <label className="provider-handoff-field">
                                <span>Final amount agreed with customer (₹)</span>
                                <input inputMode="decimal" value={finalCosts[booking.booking_id] ?? ''} onChange={(event) => setFinalCosts((current) => ({ ...current, [booking.booking_id]: event.target.value.replace(/[^\d.]/g, '').slice(0, 9) }))} placeholder="Enter agreed amount" />
                              </label>
                              {booking.category_name.toLowerCase() === 'document delivery' && (
                                <label className="provider-handoff-field">
                                  <span>Recipient handoff code</span>
                                  <input inputMode="numeric" autoComplete="one-time-code" maxLength={8} value={handoffCodes[booking.booking_id] ?? ''} onChange={(event) => setHandoffCodes((current) => ({ ...current, [booking.booking_id]: event.target.value.replace(/\D/g, '').slice(0, 8) }))} placeholder="8-digit code" />
                                  <small>Enter only after the sealed document reaches its recipient.</small>
                                </label>
                              )}
                              <button
                                type="button"
                                className="primary-button"
                                disabled={actionId !== null || !finalCosts[booking.booking_id] || (booking.category_name.toLowerCase() === 'document delivery' && (handoffCodes[booking.booking_id] ?? '').length !== 8)}
                                onClick={() => void updateLifecycle(booking.booking_id, 'completed', {
                                  actualCost: Number(finalCosts[booking.booking_id]),
                                  handoffCode: booking.category_name.toLowerCase() === 'document delivery' ? handoffCodes[booking.booking_id] : undefined,
                                })}
                              >
                                <CheckCircle2 size={15} />
                                {booking.category_name.toLowerCase() === 'document delivery' ? 'Verify recipient & finish' : 'Record cost & complete'}
                              </button>
                            </>
                          )}

                          {booking.status === 'completed' && (
                            <span className="provider-completed-label">
                              <CheckCircle2 size={15} />
                              Task completed
                            </span>
                          )}
                        </div>
                      </div>
                      {['accepted', 'on_the_way', 'in_progress', 'completed'].includes(booking.status) && <LocalBookingChat bookingId={booking.booking_id} role="provider" />}
                    </article>
                  ))}
                </div>
              )}
            </>
          )}

          {activeSection === 'services' && (
            <>
              <div className="provider-section-heading">
                <div>
                  <h2>Services you offer</h2>
                  <p>Customer requests are matched only to the skills on your profile.</p>
                </div>
              </div>

              {setupError && (
                <div className="provider-error" role="alert">
                  <XCircle size={17} />
                  {setupError}
                </div>
              )}

              {providerProfile && (
                <div className={`provider-verification-notice ${providerProfile.verification_status === 'approved' ? 'is-approved' : ''}`} role="status">
                  <ShieldCheck size={18} />
                  <div>
                    <strong>Provider profile: {providerProfile.verification_status}</strong>
                    <p>
                      {providerProfile.verification_status === 'approved'
                        ? 'You can receive requests for your selected services when a customer chooses your profile.'
                        : 'The admin reviews provider accounts before they can receive customer work.'}
                    </p>
                  </div>
                </div>
              )}

              {setupLoading ? (
                <div className="provider-empty">
                  <RefreshCw size={25} className="provider-spinning" />
                  <h3>Loading your provider profile</h3>
                </div>
              ) : (
                <>
                  <div className="provider-skill-add">
                    <label className="provider-time-field">
                      <span>Choose a service</span>
                      <select value={selectedCategoryId} onChange={(event) => setSelectedCategoryId(event.target.value)} disabled={!availableServices.length || skillSaving}>
                        {availableServices.length ? availableServices.map((service) => (
                          <option key={service.category_id} value={service.category_id}>{service.name}</option>
                        )) : <option value="">All available services added</option>}
                      </select>
                    </label>
                    <label className="provider-time-field">
                      <span>Experience</span>
                      <select value={experienceLevel} onChange={(event) => setExperienceLevel(Number(event.target.value))} disabled={skillSaving}>
                        <option value={1}>Learning / 0–1 year</option>
                        <option value={2}>Experienced / 1–3 years</option>
                        <option value={3}>Expert / 3+ years</option>
                      </select>
                    </label>
                    <button type="button" className="primary-button" onClick={() => void addServiceSkill()} disabled={!selectedCategoryId || skillSaving}>
                      {skillSaving ? <RefreshCw size={15} className="provider-spinning" /> : <Plus size={15} />}
                      Add service
                    </button>
                  </div>

                  <div className="provider-skills-list">
                    {providerSkills.length ? providerSkills.map((skill) => {
                      const service = serviceCatalog.find((item) => item.category_id === skill.category_id)
                      return (
                        <article className="provider-skill-card" key={skill.category_id}>
                          <span className="provider-skill-icon"><Wrench size={17} /></span>
                          <div>
                            <strong>{service?.name ?? 'Fixora service'}</strong>
                            <small>{['', 'Learning / 0–1 year', 'Experienced / 1–3 years', 'Expert / 3+ years'][skill.experience_level]}</small>
                          </div>
                          <button type="button" className="provider-skill-remove" aria-label={`Remove ${service?.name ?? 'service'}`} title="Remove service" disabled={skillSaving} onClick={() => void removeServiceSkill(skill.category_id)}>
                            <Trash2 size={16} />
                          </button>
                        </article>
                      )
                    }) : (
                      <div className="provider-empty">
                        <div className="provider-empty-icon"><Wrench size={28} /></div>
                        <h3>No services selected yet</h3>
                        <p>Add the services you can confidently perform. Matching uses these selections.</p>
                      </div>
                    )}
                  </div>
                </>
              )}
            </>
          )}

          {activeSection === 'availability' && (
            <>
              <div className="provider-section-heading">
                <div>
                  <h2>Weekly availability</h2>
                  <p>
                    Choose the days and time slots when you can accept tasks.
                  </p>
                </div>
              </div>

              <div className="provider-stats provider-availability-stats">
                <div className="provider-stat">
                  <div className="provider-stat-icon accepted">
                    <CalendarDays size={20} />
                  </div>
                  <span>Available days</span>
                  <strong>{enabledDays} / 7</strong>
                </div>

                <div className="provider-stat">
                  <div className="provider-stat-icon">
                    <Clock3 size={20} />
                  </div>
                  <span>Schedule</span>
                  <strong>Weekly</strong>
                </div>
              </div>

              {availabilityError && (
                <div className="provider-error" role="alert">
                  <XCircle size={17} />
                  {availabilityError}
                </div>
              )}

              {availabilityMessage && (
                <div className="provider-success" role="status">
                  <CheckCircle2 size={17} />
                  {availabilityMessage}
                </div>
              )}

              {availabilityLoading ? (
                <div className="provider-empty">
                  <RefreshCw
                    size={25}
                    className="provider-spinning"
                  />
                  <h3>Loading your schedule</h3>
                  <p>Retrieving your saved weekly availability.</p>
                </div>
              ) : (
                <div className="provider-availability-list">
                  {availability.map((day) => (
                    <article
                      key={day.weekday}
                      className={`provider-availability-card ${
                        day.enabled ? 'is-enabled' : ''
                      }`}
                    >
                      <div className="provider-availability-day">
                        <label className="provider-day-toggle">
                          <input
                            type="checkbox"
                            checked={day.enabled}
                            disabled={savingDay !== null}
                            onChange={(event) =>
                              updateAvailabilityDay(day.weekday, {
                                enabled: event.target.checked,
                              })
                            }
                            aria-label={`Enable ${day.label}`}
                          />
                          <span className="provider-toggle-track" />
                        </label>

                        <div className="provider-day-info">
                          <strong>{day.label}</strong>
                          <span
                            className={
                              day.enabled
                                ? 'provider-day-active'
                                : 'provider-day-inactive'
                            }
                          >
                            <span className="provider-day-indicator" />
                            {day.enabled ? 'Available' : 'Unavailable'}
                          </span>
                        </div>
                      </div>

                      <div className="provider-time-fields">
                        <label className="provider-time-field">
                          <span>Start time</span>
                          <input
                            type="time"
                            value={day.start_time}
                            disabled={!day.enabled || savingDay !== null}
                            onChange={(event) =>
                              updateAvailabilityDay(day.weekday, {
                                start_time: event.target.value,
                              })
                            }
                          />
                        </label>

                        <label className="provider-time-field">
                          <span>End time</span>
                          <input
                            type="time"
                            value={day.end_time}
                            disabled={!day.enabled || savingDay !== null}
                            onChange={(event) =>
                              updateAvailabilityDay(day.weekday, {
                                end_time: event.target.value,
                              })
                            }
                          />
                        </label>
                      </div>

                      <button
                        type="button"
                        className="primary-button provider-save-button"
                        disabled={savingDay !== null}
                        onClick={() => void saveAvailabilityDay(day)}
                      >
                        {savingDay === day.weekday ? (
                          <RefreshCw
                            size={15}
                            className="provider-spinning"
                          />
                        ) : (
                          <Save size={15} />
                        )}
                        {savingDay === day.weekday ? 'Saving...' : 'Save'}
                      </button>
                    </article>
                  ))}
                </div>
              )}

              <div className="provider-availability-note">
                <div className="provider-note-icon">
                  <CalendarClock size={17} />
                </div>
                <p>
                  Your saved availability helps Fixora identify suitable
                  time slots when matching tasks with your provider account.
                  Save each day after changing its schedule.
                </p>
              </div>
            </>
          )}
        </section>
      </main>
    </div>
  )
}