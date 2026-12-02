import React, { useEffect, useState } from 'react'

const egp = n => n.toLocaleString('en-EG') + ' EGP'

export default function SnackOrder({ combos, user }) {
  const [qty, setQty] = useState({})
  const [name, setName] = useState('')
  const [phone, setPhone] = useState('')
  const [bookingRef, setBookingRef] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(null)

  useEffect(() => {
    if (user) { setName(n => n || user.name); setPhone(p => p || (user.phone || '')) }
  }, [user])

  const total = combos.reduce((t, c) => t + (qty[c.id] || 0) * c.price, 0)
  const count = Object.values(qty).reduce((a, b) => a + b, 0)
  const ok = count > 0 && name.trim().length >= 2 && phone.replace(/\D/g, '').length >= 8

  async function place() {
    setErr(''); setBusy(true)
    try {
      const r = await fetch('/api/orders', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          items: Object.fromEntries(Object.entries(qty).filter(([, v]) => v > 0)),
          name: name.trim(), phone: phone.trim(), booking_ref: bookingRef.trim()
        })
      })
      const data = await r.json()
      if (!r.ok) setErr(typeof data.detail === 'string' ? data.detail : 'Order failed, please try again.')
      else setDone(data)
    } catch { setErr('Network problem, please try again.') }
    setBusy(false)
  }

  if (done) return (
    <div className="snack-done">
      <div className="ticket-top">
        <span className="ticket-brand">SNACKS</span>
        <span className="ticket-ref">{done.ref}</span>
      </div>
      <h3>Order in!</h3>
      <p className="snack-done-line">{done.items.map(i => {
        const c = combos.find(x => x.id === i.combo_id)
        return `${i.qty}× ${c ? c.name : 'item'}`
      }).join(' · ')}</p>
      <p className="snack-done-line"><b>{egp(done.total)}</b></p>
      <p className="ticket-note">Show this code at the counter{bookingRef ? ', or give it with your ticket code' : ''}. Your order is saved in the cinema's system.</p>
      <button className="btn btn-ghost" type="button" onClick={() => { setDone(null); setQty({}) }}>Order more</button>
    </div>
  )

  return (
    <div className="snack-order">
      <div className="snack-list">
        {combos.map(c => (
          <div className="extra-row" key={c.id}>
            <span>{c.name} — {c.description} ({egp(c.price)})</span>
            <span className="qty">
              <button type="button" aria-label="less" onClick={() => setQty({ ...qty, [c.id]: Math.max(0, (qty[c.id] || 0) - 1) })}>−</button>
              <b>{qty[c.id] || 0}</b>
              <button type="button" aria-label="more" onClick={() => setQty({ ...qty, [c.id]: Math.min(10, (qty[c.id] || 0) + 1) })}>+</button>
            </span>
          </div>
        ))}
      </div>
      <div className="form-grid auth-grid">
        <label>Your name<input type="text" value={name} maxLength="60" onChange={e => setName(e.target.value)} /></label>
        <label>Phone<input type="tel" value={phone} maxLength="20" onChange={e => setPhone(e.target.value)} /></label>
      </div>
      <label className="snack-ref">Have a ticket? Add its code so we bring the order to your seat (optional)
        <input type="text" value={bookingRef} placeholder="CIN-123456" maxLength="10" onChange={e => setBookingRef(e.target.value)} /></label>
      {err && <p className="form-err">{err}</p>}
      <div className="book-foot snack-foot">
        <div className="summary">{count > 0 ? <>Total <b>{egp(total)}</b></> : 'Pick your snacks.'}</div>
        <button className="btn btn-solid" type="button" disabled={!ok || busy} onClick={place}>
          {busy ? 'Ordering…' : 'Place order'}
        </button>
      </div>
    </div>
  )
}
