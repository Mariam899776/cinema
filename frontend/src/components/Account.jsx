import React, { useEffect, useState } from 'react'

const egp = n => n.toLocaleString('en-EG') + ' EGP'

export default function Account({ user }) {
  const [data, setData] = useState(null)
  const [err, setErr] = useState('')
  useEffect(() => {
    fetch('/api/my/activity').then(r => r.ok ? r.json() : Promise.reject()).then(setData).catch(() => setErr('Could not load your activity.'))
  }, [])
  return (
    <div className="booking auth-card account-card">
      <h2 className="auth-title">Hi, {user.name}</h2>
      <p className="auth-sub">{user.email}</p>
      <h3 className="account-h">Your tickets</h3>
      {!data && !err && <p className="auth-sub">Loading…</p>}
      {err && <p className="form-err">{err}</p>}
      {data && data.bookings.length === 0 && <p className="auth-sub">No tickets yet. <a href="#book">Book your first movie</a>.</p>}
      {data && data.bookings.map(b => (
        <div className="activity-row" key={b.ref}>
          <span className="ticket-ref">{b.ref}</span>
          <span>{b.title}</span>
          <span>{b.show_date} · {b.show_time}</span>
          <span>{b.seats.join(', ')}</span>
          <b>{egp(b.total)}</b>
        </div>
      ))}
      <h3 className="account-h">Your snack orders</h3>
      {data && data.orders.length === 0 && <p className="auth-sub">No snack orders yet.</p>}
      {data && data.orders.map(o => (
        <div className="activity-row" key={o.ref}>
          <span className="ticket-ref">{o.ref}</span>
          <span>{o.status}</span>
          <span>{(o.created_at || '').slice(0, 10)}</span>
          <b>{egp(o.total)}</b>
        </div>
      ))}
    </div>
  )
}
