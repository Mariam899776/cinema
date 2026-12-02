import React, { useState } from 'react'

export default function Auth({ mode, onDone }) {
  const isSignup = mode === 'signup'
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [password, setPassword] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit() {
    setErr(''); setBusy(true)
    try {
      const body = isSignup ? { name, email, phone, password } : { email, password }
      const r = await fetch(`/api/auth/${isSignup ? 'signup' : 'login'}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
      })
      const data = await r.json()
      if (!r.ok) setErr(typeof data.detail === 'string' ? data.detail : 'Something went wrong.')
      else onDone(data.user)
    } catch { setErr('Network problem, please try again.') }
    setBusy(false)
  }

  const ok = isSignup
    ? name.trim().length >= 2 && email.includes('@') && password.length >= 6
    : email.includes('@') && password.length >= 1

  return (
    <div className="booking auth-card">
      <h2 className="auth-title">{isSignup ? 'Create your account' : 'Welcome back'}</h2>
      <p className="auth-sub">{isSignup ? 'Sign up to keep your tickets and snack orders in one place.' : 'Log in to see your tickets and orders.'}</p>
      <div className="form-grid auth-grid">
        {isSignup && <label>Full name<input type="text" value={name} autoComplete="name" maxLength="60" onChange={e => setName(e.target.value)} /></label>}
        <label>Email<input type="email" value={email} autoComplete="email" maxLength="120" onChange={e => setEmail(e.target.value)} /></label>
        {isSignup && <label>Phone (optional)<input type="tel" value={phone} autoComplete="tel" maxLength="20" onChange={e => setPhone(e.target.value)} /></label>}
        <label>Password<input type="password" value={password} autoComplete={isSignup ? 'new-password' : 'current-password'} maxLength="100"
          onChange={e => setPassword(e.target.value)} onKeyDown={e => e.key === 'Enter' && ok && submit()} /></label>
      </div>
      {isSignup && <p className="auth-hint">At least 6 characters.</p>}
      {err && <p className="form-err">{err}</p>}
      <div className="book-btns auth-btns">
        <button className="btn btn-solid" type="button" disabled={!ok || busy} onClick={submit}>
          {busy ? 'One moment…' : isSignup ? 'Sign up' : 'Log in'}
        </button>
      </div>
      <p className="auth-switch">
        {isSignup ? <>Already have an account? <a href="#/login">Log in</a></> : <>New to Cinema? <a href="#/signup">Create an account</a></>}
      </p>
    </div>
  )
}
