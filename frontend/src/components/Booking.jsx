import React, { useEffect, useMemo, useState } from 'react'

const egp = n => n.toLocaleString('en-EG') + ' EGP'
const dayFmt = new Intl.DateTimeFormat('en-GB', { weekday: 'short' })
const dateFmt = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short' })
const key = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0')

function nextDays(n) {
  const out = [], d = new Date()
  for (let i = 0; i < n; i++) out.push(new Date(d.getFullYear(), d.getMonth(), d.getDate() + i))
  return out
}

export default function Booking({ movies, combos, preselect, user }) {
  const [step, setStep] = useState(1)
  const [movie, setMovie] = useState(null)
  const days = useMemo(() => nextDays(7), [])
  const [date, setDate] = useState(() => key(nextDays(1)[0]))
  const [showtimes, setShowtimes] = useState([])
  const [showtime, setShowtime] = useState(null)
  const [seatInfo, setSeatInfo] = useState(null)
  const [seats, setSeats] = useState(new Set())
  const [extras, setExtras] = useState({})
  const [name, setName] = useState('')
  const [phone, setPhone] = useState('')
  const [err, setErr] = useState('')
  const [ticket, setTicket] = useState(null)
  const [busy, setBusy] = useState(false)

  /* preselect from a movie card */
  useEffect(() => {
    if (preselect?.slug) { reset(false); setMovie(preselect.slug); setStep(2) }
  }, [preselect])

  /* prefill details when logged in */
  useEffect(() => {
    if (user) { setName(n => n || user.name); setPhone(p => p || (user.phone || '')) }
  }, [user])

  function pickMovie(slug) { setMovie(slug); if (step === 1) setStep(2) }

  /* load showtimes when movie/date change */
  useEffect(() => {
    setShowtime(null); setShowtimes([])
    if (!movie) return
    fetch(`/api/showtimes?movie=${movie}&date=${date}`)
      .then(r => r.json()).then(setShowtimes).catch(() => {})
  }, [movie, date])

  /* load seats when showtime changes */
  useEffect(() => {
    setSeats(new Set()); setSeatInfo(null)
    if (!showtime) return
    fetch(`/api/seats?showtime_id=${showtime}`)
      .then(r => r.json()).then(setSeatInfo).catch(() => {})
  }, [showtime])

  function reset(clearMovie = true) {
    if (clearMovie) setMovie(null)
    setShowtime(null); setSeats(new Set()); setExtras({})
    setName(''); setPhone(''); setErr(''); setTicket(null); setStep(1)
  }

  const movieObj = movies.find(m => m.slug === movie)
  const dateObj = days.find(d => key(d) === date)
  const dateLabel = (key(days[0]) === date ? 'Today' : dayFmt.format(dateObj)) + ', ' + dateFmt.format(dateObj)

  const seatPrice = s => seatInfo && seatInfo.premium_rows.includes(s[0]) ? seatInfo.prices.recliner : seatInfo.prices.standard
  const extrasTotal = combos.reduce((t, c) => t + (extras[c.id] || 0) * c.price, 0)
  const seatsTotal = [...seats].reduce((t, s) => t + seatPrice(s), 0)
  const total = seatsTotal + extrasTotal

  const stepOk =
    step === 1 ? !!movie :
    step === 2 ? !!(date && showtime) :
    step === 3 ? seats.size > 0 :
    name.trim().length >= 2 && phone.replace(/\D/g, '').length >= 8

  async function confirm() {
    setBusy(true); setErr('')
    try {
      const r = await fetch('/api/bookings', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          showtime_id: showtime, seats: [...seats], name: name.trim(), phone: phone.trim(),
          combos: Object.fromEntries(Object.entries(extras).filter(([, v]) => v > 0))
        })
      })
      const data = await r.json()
      if (r.status === 409) {
        setErr('Someone just booked ' + (data.detail || 'those seats') + '. Pick other seats.')
        const s = await fetch(`/api/seats?showtime_id=${showtime}`).then(x => x.json())
        setSeatInfo(s); setSeats(new Set()); setStep(3)
      } else if (!r.ok) {
        setErr(typeof data.detail === 'string' ? data.detail : 'Booking failed, please try again.')
      } else {
        setTicket({ ...data, dateLabel })
      }
    } catch { setErr('Network problem, please try again.') }
    setBusy(false)
  }

  if (ticket) return (
    <div className="ticket" tabIndex="-1">
      <div className="ticket-inner">
        <div className="ticket-top">
          <span className="ticket-brand">CINEMA</span>
          <span className="ticket-ref">{ticket.ref}</span>
        </div>
        <h3>{ticket.movie}</h3>
        <div className="ticket-rows">
          <div><span>Date</span><b>{ticket.dateLabel}</b></div>
          <div><span>Time</span><b>{ticket.time}</b></div>
          <div><span>Seats</span><b>{ticket.seats.join(', ')}</b></div>
          <div><span>Name</span><b>{ticket.name}</b></div>
          <div><span>Total</span><b>{egp(ticket.total)}</b></div>
        </div>
        <div className="ticket-barcode" aria-hidden="true"></div>
        <p className="ticket-note">Show this code at the door. Your booking is saved in the cinema's system.</p>
        <button className="btn btn-ghost" type="button" onClick={() => reset()}>Book another</button>
      </div>
    </div>
  )

  return (
    <div className="booking">
      <ol className="steps">
        {[['1', 'Movie'], ['2', 'Time'], ['3', 'Seats'], ['4', 'Details']].map(([n, label]) => (
          <li key={n} className={'step' + (step === +n ? ' active' : '') + (step > +n ? ' done' : '')}><b>{n}</b> {label}</li>
        ))}
      </ol>

      {step === 1 && (
        <div className="panel">
          <h3>Pick a movie</h3>
          <div className="pick-movies">
            {movies.map(m => (
              <button key={m.slug} type="button" className={'pick-movie' + (movie === m.slug ? ' sel' : '')}
                onClick={() => pickMovie(m.slug)}>
                <img src={m.poster} alt="" /><span>{m.title}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {step === 2 && (
        <div className="panel">
          <h3>Pick a day and time</h3>
          <div className="chip-row">
            {days.map((d, i) => (
              <button key={key(d)} type="button" className={'chip' + (date === key(d) ? ' sel' : '')}
                onClick={() => setDate(key(d))}>
                {i === 0 ? 'Today' : dayFmt.format(d)}<small>{dateFmt.format(d)}</small>
              </button>
            ))}
          </div>
          <div className="chip-row">
            {showtimes.map(s => (
              <button key={s.id} type="button" disabled={!s.available}
                style={!s.available ? { opacity: .35, cursor: 'not-allowed' } : {}}
                className={'chip' + (showtime === s.id ? ' sel' : '')}
                onClick={() => setShowtime(s.id)}>{s.show_time}</button>
            ))}
            {movie && showtimes.length === 0 && <span style={{ color: 'var(--muted)', fontSize: '.9rem' }}>Loading times…</span>}
          </div>
        </div>
      )}

      {step === 3 && (
        <div className="panel">
          <h3>Pick your seats</h3>
          <div className="screen-arc"><span>SCREEN</span></div>
          {!seatInfo && <p style={{ color: 'var(--muted)', fontSize: '.9rem', textAlign: 'center' }}>Loading the hall…</p>}
          {seatInfo && (
            <div className="seatmap">
              {seatInfo.rows.map(r => (
                <div className="seat-row" key={r}>
                  <span className="row-label">{r}</span>
                  {Array.from({ length: seatInfo.cols }, (_, i) => r + (i + 1)).map(id => {
                    const taken = seatInfo.taken.includes(id)
                    const cls = 'seat'
                      + (seatInfo.premium_rows.includes(r) ? ' premium' : '')
                      + (seats.has(id) ? ' selected' : '')
                      + (taken ? ' taken' : '')
                    return <button key={id} type="button" className={cls} aria-label={'Seat ' + id}
                      onClick={() => {
                        if (taken) return
                        const next = new Set(seats)
                        next.has(id) ? next.delete(id) : next.add(id)
                        setSeats(next)
                      }} />
                  })}
                </div>
              ))}
            </div>
          )}
          <div className="legend">
            <span><i className="seat demo"></i> Available</span>
            <span><i className="seat demo premium"></i> Recliner</span>
            <span><i className="seat demo selected"></i> Yours</span>
            <span><i className="seat demo taken"></i> Taken</span>
          </div>
          <div className="extras">
            <h4>Add snacks (optional)</h4>
            {combos.map(c => (
              <div className="extra-row" key={c.id}>
                <span>{c.name} — {c.description} ({egp(c.price)})</span>
                <span className="qty">
                  <button type="button" aria-label="less" onClick={() => setExtras({ ...extras, [c.id]: Math.max(0, (extras[c.id] || 0) - 1) })}>−</button>
                  <b>{extras[c.id] || 0}</b>
                  <button type="button" aria-label="more" onClick={() => setExtras({ ...extras, [c.id]: Math.min(8, (extras[c.id] || 0) + 1) })}>+</button>
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {step === 4 && (
        <div className="panel">
          <h3>Your details</h3>
          <div className="form-grid">
            <label>Full name<input type="text" value={name} autoComplete="name" placeholder="e.g. Sara Ahmed" maxLength="60"
              onChange={e => setName(e.target.value)} /></label>
            <label>Phone<input type="tel" value={phone} autoComplete="tel" placeholder="01xxxxxxxxx" maxLength="20"
              onChange={e => setPhone(e.target.value)} /></label>
          </div>
        </div>
      )}

      {err && <p className="form-err">{err}</p>}

      <div className="book-foot">
        <div className="summary">
          {movieObj ? <b>{movieObj.title}</b> : 'Choose a movie to start.'}
          {showtime && <> &nbsp;·&nbsp; {dateLabel} · {showtimes.find(s => s.id === showtime)?.show_time}</>}
          {seats.size > 0 && <> &nbsp;·&nbsp; {[...seats].sort().join(', ')}</>}
          {total > 0 && <> &nbsp;·&nbsp; <b>{egp(total)}</b></>}
        </div>
        <div className="book-btns">
          {step > 1 && <button className="btn btn-ghost" type="button" onClick={() => setStep(step - 1)}>Back</button>}
          <button className="btn btn-solid" type="button" disabled={!stepOk || busy}
            onClick={() => step < 4 ? setStep(step + 1) : confirm()}>
            {busy ? 'Booking…' : step === 4 ? 'Confirm booking' : 'Next'}
          </button>
        </div>
      </div>
    </div>
  )
}
