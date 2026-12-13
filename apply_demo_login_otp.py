from pathlib import Path
import re

root = Path(r"C:\AshnaUsmani\CapstoneProject\Fixora\frontend\src")
auth_path = root / "AuthScreen.tsx"
api_path = root / "api.ts"

auth = auth_path.read_text(encoding="utf-8")
api = api_path.read_text(encoding="utf-8")

# API: allow credential validation without saving the session token.
old_login = """  async login(email: string, password: string): Promise<AuthResponse> {
    const result = await apiRequest<AuthResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })

    sessionStorage.setItem(TOKEN_KEY, result.access_token)
    return result
  },"""
new_login = """  async login(email: string, password: string, persistSession = true): Promise<AuthResponse> {
    const result = await apiRequest<AuthResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })

    if (persistSession) sessionStorage.setItem(TOKEN_KEY, result.access_token)
    return result
  },

  completeLogin(accessToken: string): void {
    sessionStorage.setItem(TOKEN_KEY, accessToken)
  },"""

if old_login not in api:
    raise SystemExit("Could not safely locate authApi.login. No changes applied to this file.")
api = api.replace(old_login, new_login, 1)

# Add a separate login verification step and pending authenticated response.
state_anchor = "  const [success, setSuccess] = useState('')"
if state_anchor not in auth:
    raise SystemExit("Could not locate AuthScreen state anchor.")

auth = auth.replace(
    state_anchor,
    state_anchor + """
  const [authStep, setAuthStep] = useState<'credentials' | 'otp'>('credentials')
  const [pendingLogin, setPendingLogin] = useState<{ user: User; access_token: string } | null>(null)
""",
    1
)

# Replace the old phone OTP requirement with a credentials-first login flow.
old_guard = """    if (!isRegister && !otpVerified) {
      setError('Verify the demo phone OTP before signing in.')
      return
    }
"""
auth = auth.replace(old_guard, "", 1)

old_login_call = """        const result = await authApi.login(email, password)
        onAuthenticated(result.user)"""
new_login_call = """        const result = await authApi.login(email, password, false)
        setPendingLogin(result)
        setDemoOtp('')
        setEnteredOtp('')
        setOtpVerified(false)
        setOtpAttempts(0)
        setOtpLockSeconds(0)
        setOtpResendSeconds(0)
        setAuthStep('otp')
        setSuccess('Your credentials are verified. Complete the demo OTP check to continue.')
        setError('')"""
if old_login_call not in auth:
    raise SystemExit("Could not safely locate login success handler.")
auth = auth.replace(old_login_call, new_login_call, 1)

# Reset OTP screen when switching auth mode.
anchor = """    setShowPassword(false)
  }"""
auth = auth.replace(
    anchor,
    """    setShowPassword(false)
    setAuthStep('credentials')
    setPendingLogin(null)
    setDemoOtp('')
    setEnteredOtp('')
    setOtpVerified(false)
  }""",
    1
)

# Add login OTP generation without requiring a phone number.
start = auth.find("  const generateDemoOtp = () => {")
end = auth.find("\n  const verifyDemoOtp = () => {", start)
if start < 0 or end < 0:
    raise SystemExit("Could not safely locate demo OTP generator.")

generator = """  const generateDemoOtp = () => {
    if (otpLockSeconds > 0 || otpResendSeconds > 0) return
    const random = new Uint32Array(1)
    window.crypto.getRandomValues(random)
    const code = String(random[0] % 1000000).padStart(6, '0')
    setDemoOtp(code)
    setEnteredOtp('')
    setOtpVerified(false)
    setOtpAttempts(0)
    setOtpResendSeconds(30)
    setError('')
    setSuccess('Your Fixora demo verification code is ready.')
  }
"""
auth = auth[:start] + generator + auth[end:]

# On successful OTP, complete the session and open the user's role dashboard.
old_verify = """    if (enteredOtp === demoOtp) {
      setOtpVerified(true)
      setError('')
      setSuccess('Demo phone verification successful. Continue with your existing email and password.')
      return
    }"""
new_verify = """    if (enteredOtp === demoOtp) {
      if (!pendingLogin) {
        setError('Your login session expired. Please sign in again.')
        setAuthStep('credentials')
        return
      }
      authApi.completeLogin(pendingLogin.access_token)
      setOtpVerified(true)
      setError('')
      setSuccess('Verification successful. Welcome to Fixora!')
      onAuthenticated(pendingLogin.user)
      return
    }"""
if old_verify not in auth:
    raise SystemExit("Could not safely locate OTP verification success handler.")
auth = auth.replace(old_verify, new_verify, 1)

# Replace the old phone/call panel with a separate OTP verification page.
old_panel_start = auth.find("            {!isRegister && (", auth.find('<form className="auth-form"'))
old_panel_end = auth.find("\n<label htmlFor=\"auth-email\">", old_panel_start)
if old_panel_start < 0 or old_panel_end < 0:
    raise SystemExit("Could not safely locate existing login OTP panel.")

new_panel = """            {isRegister ? null : authStep === 'otp' ? (
              <section className="demo-otp-panel login-otp-page" aria-label="Fixora login verification">
                <div className="demo-otp-heading">
                  <strong>Verify it's you</strong>
                  <span>FIXORA DEMO VERIFICATION</span>
                </div>
                <p className="login-otp-description">
                  Your email and password are verified. Enter the one-time code below to securely continue.
                </p>
                {demoOtp ? (
                  <div className="demo-otp-code" role="status">
                    <span>YOUR DEMO OTP: <strong>{demoOtp}</strong></span>
                    <small>Classroom demonstration only · No real message is sent</small>
                  </div>
                ) : (
                  <button type="button" className="auth-submit" onClick={generateDemoOtp}>
                    Generate demo OTP <ArrowRight size={17} />
                  </button>
                )}
                {demoOtp && (
                  <>
                    <label htmlFor="demo-otp-entry">Enter 6-digit verification code</label>
                    <div className="demo-otp-controls">
                      <input id="demo-otp-entry" type="text" inputMode="numeric" maxLength={6}
                        autoComplete="one-time-code" placeholder="••••••" value={enteredOtp}
                        onChange={(event) => setEnteredOtp(event.target.value.replace(/\\D/g, '').slice(0, 6))} />
                      <button type="button" onClick={verifyDemoOtp} disabled={otpLockSeconds > 0 || otpVerified || enteredOtp.length !== 6}>
                        Verify OTP
                      </button>
                    </div>
                    <div className="demo-otp-actions">
                      <button type="button" onClick={generateDemoOtp} disabled={otpResendSeconds > 0 || otpLockSeconds > 0}>
                        {otpResendSeconds > 0 ? `Resend in ${otpResendSeconds}s` : 'Resend code'}
                      </button>
                      {otpLockSeconds > 0 && <span>Try again in {Math.floor(otpLockSeconds / 60)}:{String(otpLockSeconds % 60).padStart(2, '0')}</span>}
                      {otpAttempts > 0 && otpLockSeconds === 0 && <span>{otpAttempts}/3 attempts used</span>}
                    </div>
                  </>
                )}
                <button type="button" className="login-otp-back" onClick={() => {
                  setAuthStep('credentials')
                  setPendingLogin(null)
                  setDemoOtp('')
                  setEnteredOtp('')
                  setError('')
                  setSuccess('')
                }}>← Back to sign in</button>
                <small className="login-otp-demo-note">DEMO MODE · No real email, SMS or phone call is sent.</small>
              </section>
            ) : null}
            {authStep === 'credentials' && (
"""
auth = auth[:old_panel_start] + new_panel + auth[old_panel_end:]

# Close credentials-only wrapper immediately before form closes.
submit_end = """            </button>
          </form>"""
if submit_end not in auth:
    raise SystemExit("Could not locate form closing point.")
auth = auth.replace(submit_end, """            </button>
            )}
          </form>""", 1)

# Keep the OTP page free of the normal credential submit button.
auth = auth.replace(
    """            <button
              className="auth-submit"
              type="submit"
              disabled={loading}
            >""",
    """            <button
              className="auth-submit"
              type="submit"
              disabled={loading || authStep !== 'credentials'}
            >""",
    1
)

# Hide old simulated call UI from the login flow; no actual call option is offered.
auth = auth.replace("{isDemoCallIncoming && (", "{false && isDemoCallIncoming && (", 1)

auth_path.write_text(auth, encoding="utf-8")
api_path.write_text(api, encoding="utf-8")
print("Demo login OTP flow updated.")
