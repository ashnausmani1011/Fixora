
import { useEffect, useRef, useState, type FormEvent } from 'react'
import {
  ArrowRight,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
  Wrench,
  CalendarDays,
  Users,
  UserRound,
} from 'lucide-react'
import { authApi, type AuthResponse, type User } from './api'
import './AuthScreen.css'

interface AuthScreenProps {
  onAuthenticated: (user: User) => void
  onBack?: () => void
  bookingPrompt?: string
}

function AuthScreen({
  onAuthenticated,
  onBack,
  bookingPrompt,
}: AuthScreenProps) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [adminSetupCode, setAdminSetupCode] = useState('')
  const [role, setRole] = useState<'customer' | 'provider' | 'admin'>('customer')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [authStep, setAuthStep] = useState<'credentials' | 'otp'>('credentials')
  const [pendingLogin, setPendingLogin] = useState<AuthResponse | null>(null)

  
  const [demoPhone] = useState('')
  const [demoOtp, setDemoOtp] = useState('')
  const [enteredOtp, setEnteredOtp] = useState('')
  const [otpResendSeconds, setOtpResendSeconds] = useState(0)
  const [otpLockSeconds, setOtpLockSeconds] = useState(0)
  const [otpAttempts, setOtpAttempts] = useState(0)

  
  const [isDemoCallIncoming, setIsDemoCallIncoming] = useState(false)
  const ringtoneContext = useRef<AudioContext | null>(null)
  const ringtoneTimer = useRef<number | null>(null)

  const stopDemoRingtone = () => {
    if (ringtoneTimer.current !== null) {
      window.clearInterval(ringtoneTimer.current)
      ringtoneTimer.current = null
    }
    if (ringtoneContext.current) {
      void ringtoneContext.current.close().catch(() => undefined)
      ringtoneContext.current = null
    }
  }


  const acceptDemoCall = () => {
    stopDemoRingtone()
    setIsDemoCallIncoming(false)
    if (!demoOtp || !('speechSynthesis' in window)) {
      setError('Voice playback is not supported in this browser. You can still read the demo OTP shown on screen.')
      return
    }
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(
      `Hello. This is Fixora verification. Your one time password is ${demoOtp.split('').join(' ')}. I repeat. ${demoOtp.split('').join(' ')}.`
    )
    const voices = window.speechSynthesis.getVoices()
    const preferredVoice = voices.find((voice) => /en-IN/i.test(voice.lang)) || voices.find((voice) => /^en/i.test(voice.lang))
    if (preferredVoice) utterance.voice = preferredVoice
    utterance.lang = preferredVoice?.lang || 'en-IN'
    utterance.rate = 0.82
    utterance.pitch = 1
    window.speechSynthesis.speak(utterance)
  }

  const declineDemoCall = () => {
    stopDemoRingtone()
    setIsDemoCallIncoming(false)
  }
useEffect(() => {
    const timer = window.setInterval(() => {
      setOtpResendSeconds((value) => Math.max(0, value - 1))
      setOtpLockSeconds((value) => Math.max(0, value - 1))
    }, 1000)
    return () => window.clearInterval(timer)
  }, [])

  const generateDemoOtp = () => {
    if (otpLockSeconds > 0 || otpResendSeconds > 0) return
    const random = new Uint32Array(1)
    window.crypto.getRandomValues(random)
    const code = String(random[0] % 1000000).padStart(6, '0')
    setDemoOtp(code)
    setEnteredOtp('')
    setOtpAttempts(0)
    setOtpResendSeconds(30)
    setError('')
    setSuccess('Your Fixora demo verification code is ready.')
  }

  const verifyDemoOtp = () => {
    if (otpLockSeconds > 0 || !demoOtp) return
    if (enteredOtp === demoOtp) {
      if (!pendingLogin) {
        setError('Your login verification expired. Please sign in again.')
        setAuthStep('credentials')
        return
      }
      authApi.completeLogin(pendingLogin.access_token)
      setError('')
      setSuccess('Verification successful. Welcome to Fixora!')
      onAuthenticated(pendingLogin.user)
      return
    }
    const attempts = otpAttempts + 1
    setOtpAttempts(attempts)
    setEnteredOtp('')
    if (attempts >= 3) {
      setOtpLockSeconds(300)
      setError('3 incorrect attempts. Verification locked for 5 minutes.')
    } else {
      setError(`Incorrect OTP. ${3 - attempts} attempt(s) remaining.`)
    }
  }

  
const isRegister = mode === 'register'

  const changeMode = (nextMode: 'login' | 'register') => {
    setMode(nextMode)
    setError('')
    setSuccess('')
    setShowPassword(false)
    setAuthStep('credentials')
    setPendingLogin(null)
    setDemoOtp('')
    setEnteredOtp('')
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    setSuccess('')
    setLoading(true)

    try {
      if (isRegister) {
        await authApi.register({
          name,
          email,
          password,
          role,
          preferred_language: "en",
          admin_setup_code: role === 'admin' ? adminSetupCode : undefined,
        })

        setMode('login')
        setPassword('')
        setAdminSetupCode('')
        setShowPassword(false)
        setSuccess('Account created successfully. Please sign in.')
      } else {
        const result = await authApi.login(email, password, false)
        setPendingLogin(result)
        setDemoOtp('')
        setEnteredOtp('')
            setOtpAttempts(0)
        setOtpLockSeconds(0)
        setOtpResendSeconds(0)
        setAuthStep('otp')
        generateDemoOtp()
        setSuccess('Your credentials are verified. Complete the demo OTP check to continue.')
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Something went wrong. Please try again.',
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="auth-page">
      {false && isDemoCallIncoming && (
        <div className="fixora-call-overlay" role="dialog" aria-modal="true" aria-label="Incoming Fixora verification call">
          <section className="fixora-call-modal" id="FIXORA_CALL_MODAL">
            <div className="fixora-call-pulse"><span>F</span></div>
            <p className="fixora-call-kicker">INCOMING DEMO CALL</p>
            <h2>Fixora Verification</h2>
            <p className="fixora-call-number">+91 ••••••{demoPhone.slice(-4)}</p>
            <p className="fixora-call-status">Calling to read your verification code…</p>
            <div className="fixora-call-actions">
              <button type="button" className="fixora-call-decline" onClick={declineDemoCall}>
                <span aria-hidden="true">✕</span> Decline
              </button>
              <button type="button" className="fixora-call-accept" onClick={acceptDemoCall}>
                <span aria-hidden="true">✓</span> Accept &amp; hear OTP
              </button>
            </div>
            <small>DEMO SIMULATION · No real phone call is placed</small>
          </section>
        </div>
      )}
      {onBack && <button type="button" className="auth-back-home" onClick={onBack}>Back to Fixora</button>}
      <section className="auth-visual">
        <div className="auth-brand">
          <div className="auth-brand-mark">F</div>
          <span>Fixora</span>
        </div>

        <div className="auth-visual-content">
          <div className="auth-service-preview" aria-label="Fixora service features">
            <span><Wrench size={15} /> Home services</span>
            <span><CalendarDays size={15} /> Flexible scheduling</span>
            <span><Users size={15} /> Local provider matching</span>
          </div>

          <span className="auth-eyebrow">
            BOOKING · MATCHING · WORK TRACKING
          </span>

          <h1>Anything, Done For You.</h1>

          <p>
            Home fixes, document delivery, queues, car care and everyday errands in one place.
          </p>
        </div>

        <div className="auth-visual-footer">
          Find help. Track the work. Get on with your day.
        </div>
      </section>

      <section className="auth-form-section">
        <div className="auth-form-wrap">
          <div className="auth-mobile-brand">
            <div className="auth-brand-mark">F</div>
            <span>Fixora</span>
          </div>

          <div className="auth-heading">
            <span className="auth-eyebrow">
              {authStep === 'otp' ? 'ACCOUNT SECURITY' : isRegister ? 'GET STARTED' : 'WELCOME BACK'}
            </span>

            <h2>
              {authStep === 'otp' ? "Verify it is you." : isRegister ? 'Create your account' : 'Welcome back.'}
            </h2>

            <p>
              {authStep === 'otp'
                ? 'One more step to securely access your Fixora workspace.'
                : isRegister
                  ? 'Join Fixora and make everyday tasks easier.'
                  : 'Sign in to continue to your personal workspace.'}
            </p>
          </div>

          {bookingPrompt && (
            <div className="auth-booking-prompt" role="status">
              <strong>Sign in to continue your booking</strong>
              <span>{bookingPrompt}</span>
            </div>
          )}

          {authStep === 'credentials' && <div className="auth-role-selection">
            <p>Choose your Fixora workspace</p>
            <div className="auth-role-options">
              {([
                ['customer', 'Customer', 'Book help'],
                ['provider', 'Provider', 'Offer services'],
                ['admin', 'Admin', 'Manage Fixora'],
              ] as const).map(([value, label, description]) => (
                <button
                  key={value}
                  type="button"
                  className={role === value ? 'selected' : ''}
                  aria-pressed={role === value}
                  onClick={() => {
                    setRole(value)
                    setError('')
                  }}
                >
                  <strong>{label}</strong>
                  <small>{description}</small>
                </button>
              ))}
            </div>
          </div>}

          {authStep === 'credentials' && <div className="auth-mode-switch">
            <button
              type="button"
              className={!isRegister ? 'selected' : ''}
              onClick={() => changeMode('login')}
            >
              Sign in
            </button>

            <button
              type="button"
              className={isRegister ? 'selected' : ''}
              onClick={() => changeMode('register')}
            >
              Create account
            </button>
          </div>}

          <form className="auth-form" onSubmit={handleSubmit}>
            {authStep === 'otp' && !isRegister ? (
              <section className="demo-otp-panel login-otp-page" aria-label="Fixora login verification">
                <div className="demo-otp-heading">
                  <strong>Verify it's you</strong>
                  <span>FIXORA DEMO VERIFICATION</span>
                </div>
                <p>We've verified your email and password. Enter the one-time code to continue.</p>
                {!demoOtp ? (
                  <button type="button" className="auth-submit" onClick={generateDemoOtp}>Generate demo OTP <ArrowRight size={17} /></button>
                ) : (
                  <>
                    <div className="demo-otp-code" role="status"><span>DEMO OTP: <strong>{demoOtp}</strong></span><small>Classroom demo only - No real email, SMS or call is sent</small></div>
                    <label htmlFor="demo-otp-entry">Enter 6-digit verification code</label>
                    <div className="demo-otp-controls">
                      <input id="demo-otp-entry" type="text" inputMode="numeric" maxLength={6} autoComplete="one-time-code" placeholder="Enter OTP" value={enteredOtp} onChange={(event) => setEnteredOtp(event.target.value.replace(/\D/g, '').slice(0, 6))} />
                      <button type="button" onClick={verifyDemoOtp} disabled={otpLockSeconds > 0 || enteredOtp.length !== 6}>Verify OTP</button>
                    </div>
                    <div className="demo-otp-actions">
                      <button type="button" onClick={generateDemoOtp} disabled={otpResendSeconds > 0 || otpLockSeconds > 0}>{otpResendSeconds > 0 ? `Resend in ${otpResendSeconds}s` : 'Resend code'}</button>
                      {otpLockSeconds > 0 && <span>Try again in {Math.floor(otpLockSeconds / 60)}:{String(otpLockSeconds % 60).padStart(2, '0')}</span>}
                      {otpAttempts > 0 && otpLockSeconds === 0 && <span>{otpAttempts}/3 attempts used</span>}
                    </div>
                  </>
                )}
                {error && <div className="auth-message error" role="alert">{error}</div>}
                {success && <div className="auth-message success" role="status">{success}</div>}
                <button type="button" className="login-otp-back" onClick={() => { setAuthStep('credentials'); setPendingLogin(null); setDemoOtp(''); setEnteredOtp(''); setError(''); setSuccess('') }}>Back to sign in</button>
                <small>DEMO MODE - Verification code is displayed on this screen.</small>
              </section>
            ) : (
              <>
            {isRegister && (
              <>
                <label htmlFor="auth-name">Full name</label>

                <div className="auth-input-wrap">
                  <UserRound size={17} />

                  <input
                    id="auth-name"
                    type="text"
                    value={name}
                    onChange={(event) => setName(event.target.value)}
                    placeholder="Your full name"
                    maxLength={150}
                    autoComplete="name"
                    required
                  />
                </div>
              </>
            )}

            <label htmlFor="auth-email">Email address</label>

            <div className="auth-input-wrap">
              <Mail size={17} />

              <input
                id="auth-email"
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@example.com"
                maxLength={255}
                autoComplete="email"
                required
              />
            </div>

            <label htmlFor="auth-password">Password</label>

            <div className="auth-input-wrap">
              <LockKeyhole size={17} />

              <input
                id="auth-password"
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder={
                  isRegister
                    ? 'At least 8 characters'
                    : 'Enter your password'
                }
                minLength={isRegister ? 8 : 1}
                maxLength={128}
                autoComplete={
                  isRegister ? 'new-password' : 'current-password'
                }
                required
              />

              <button
                type="button"
                className="auth-password-toggle"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                onClick={() => setShowPassword(!showPassword)}
              >
                {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
              </button>
            </div>

            {isRegister && (
              <>
                <label htmlFor="auth-role">I want to join as</label>

                <select
                  id="auth-role"
                  className="auth-select"
                  value={role}
                  onChange={(event) =>
                    setRole(event.target.value as 'customer' | 'provider' | 'admin')
                  }
                >
                  <option value="customer">
                    Customer — Request assistance
                  </option>
                  <option value="admin">
                    Admin - Manage Fixora (setup code required)
                  </option>
                  <option value="provider">
                    Provider — Offer services
                  </option>
                </select>

                {role === 'admin' && (
                  <>
                    <label htmlFor="auth-admin-setup-code">Admin setup code</label>
                    <div className="auth-input-wrap">
                      <LockKeyhole size={17} />
                      <input
                        id="auth-admin-setup-code"
                        type="password"
                        value={adminSetupCode}
                        onChange={(event) => setAdminSetupCode(event.target.value)}
                        placeholder="Enter the code configured by the project owner"
                        autoComplete="off"
                        required
                      />
                    </div>
                    <p className="auth-admin-setup-note">First admin only. Copy the setup code from the private backend .env file; never commit or share it.</p>
                  </>
                )}

                
              </>
            )}

            {error && (
              <div className="auth-message error" role="alert">
                {error}
              </div>
            )}

            {success && (
              <div className="auth-message success" role="status">
                {success}
              </div>
            )}

            <button
              className="auth-submit"
              type="submit"
              disabled={loading}
            >
              {loading
                ? 'Please wait...'
                : isRegister
                  ? 'Create account'
                  : 'Sign in'}

              {!loading && <ArrowRight size={17} />}
            </button>
              </>
            )}
          </form>

          <p className="auth-security-note">
            <LockKeyhole size={13} />
            Secure access to your Fixora workspace
          </p>
        </div>
      </section>
    </main>
  )
}

export default AuthScreen




