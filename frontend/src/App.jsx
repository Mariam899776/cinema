import React, { useEffect, useRef, useState } from 'react'
import Booking from './components/Booking.jsx'
import Auth from './components/Auth.jsx'
import SnackOrder from './components/SnackOrder.jsx'
import Account from './components/Account.jsx'
import Admin from './components/Admin.jsx'

const egp = n => n.toLocaleString('en-EG') + ' EGP'

function useReveal() {
  useEffect(() => {
    const io = new IntersectionObserver(es => es.forEach(en => {
      if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target) }
    }), { threshold: .12 })
    document.querySelectorAll('.reveal').forEach(el => io.observe(el))
    return () => io.disconnect()
  })
}

function CursorGlow() {
  const ref = useRef(null)
  useEffect(() => {
    const h = e => {
      ref.current.style.setProperty('--mx', e.clientX + 'px')
      ref.current.style.setProperty('--my', e.clientY + 'px')
    }
    document.addEventListener('mousemove', h, { passive: true })
    return () => document.removeEventListener('mousemove', h)
  }, [])
  return <div className="cursor-glow" ref={ref} aria-hidden="true"></div>
}

function MovieCard({ m, onOpen, onBook }) {
  const ref = useRef(null)
  const move = e => {
    const el = ref.current, r = el.getBoundingClientRect()
    const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height
    el.style.transform = `perspective(900px) rotateY(${(x - .5) * 10}deg) rotateX(${(.5 - y) * 8}deg)`
    const g = el.querySelector('.glare')
    g.style.setProperty('--gx', x * 100 + '%'); g.style.setProperty('--gy', y * 100 + '%')
  }
  return (
    <article className="movie-card reveal" ref={ref} onMouseMove={move}
      onMouseLeave={() => { ref.current.style.transform = '' }} onClick={() => onOpen(m)}>
      <div className="poster-wrap"><img src={m.poster} alt={m.title + ' artwork'} loading="lazy" /><div className="glare"></div></div>
      <div className="movie-meta">
        <h3>{m.title}</h3>
        <div className="tag-row"><span className="tag">{m.genre}</span><span className="tag">{m.duration}</span><span className="tag">{m.rating}</span></div>
        <div className="movie-times">Rated ★ {m.score}</div>
        <button className="btn btn-solid card-book" type="button"
          onClick={e => { e.stopPropagation(); onBook(m.slug) }}>Book</button>
      </div>
    </article>
  )
}

export default function App() {
  const [movies, setMovies] = useState([])
  const [genres, setGenres] = useState([])
  const [combos, setCombos] = useState([])
  const [genre, setGenre] = useState('All')
  const [lightbox, setLightbox] = useState(null)
  const [preselect, setPreselect] = useState(null)
  const [user, setUser] = useState(null)
  const [view, setView] = useState(window.location.hash || '')
  const bookRef = useRef(null)

  useEffect(() => {
    fetch('/api/movies').then(r => r.json()).then(setMovies).catch(() => {})
    fetch('/api/genres').then(r => r.json()).then(setGenres).catch(() => {})
    fetch('/api/combos').then(r => r.json()).then(setCombos).catch(() => {})
    fetch('/api/auth/me').then(r => r.ok ? r.json() : null).then(d => d && setUser(d.user)).catch(() => {})
    const h = () => setView(window.location.hash || '')
    window.addEventListener('hashchange', h)
    return () => window.removeEventListener('hashchange', h)
  }, [])
  useReveal()

  useEffect(() => {
    const h = e => { if (e.key === 'Escape') setLightbox(null) }
    document.addEventListener('keydown', h)
    return () => document.removeEventListener('keydown', h)
  }, [])
  useEffect(() => { document.body.style.overflow = lightbox ? 'hidden' : '' }, [lightbox])

  const bookMovie = slug => {
    window.location.hash = ''
    setPreselect({ slug, n: Date.now() })
    setTimeout(() => bookRef.current?.scrollIntoView({ behavior: 'smooth' }), 30)
  }
  const logout = async () => {
    await fetch('/api/auth/logout', { method: 'POST' }).catch(() => {})
    setUser(null); window.location.hash = ''
  }

  const shown = genre === 'All' ? movies : movies.filter(m => m.category === genre)
  const ticker = movies.slice(0, 12).map(m => <span key={m.slug}>{m.title} <b>· {m.score}</b></span>)

  const authView = view === '#/login' ? 'login' : view === '#/signup' ? 'signup' : null

  return (<>
    <CursorGlow />
    <header className="nav">
      <a className="logo" href="#top" onClick={() => { window.location.hash = '' }}>CINE<span>MA</span></a>
      <nav className="nav-links">
        <a href="#movies" onClick={() => { window.location.hash = '' }}>Now Showing</a>
        <a href="#combos" onClick={() => { window.location.hash = '' }}>Snacks</a>
        <a href="#visit" onClick={() => { window.location.hash = '' }}>Visit</a>
      </nav>
      {user ? (
        <div className="account-chip">
          <a href="#/account" className="account-name">Hi, {user.name.split(' ')[0]}</a>
          <button className="btn btn-ghost nav-cta" type="button" onClick={logout}>Log out</button>
        </div>
      ) : (
        <div className="account-chip">
          <a href="#/login" className="account-name">Log in</a>
          <a href="#/signup" className="btn btn-solid nav-cta">Sign up</a>
        </div>
      )}
    </header>

    {authView ? (
      <main className="auth-page">
        <Auth mode={authView} onDone={u => { setUser(u); window.location.hash = '' }} />
      </main>
    ) : view === '#/account' && user ? (
      <main className="auth-page"><Account user={user} /></main>
    ) : view === '#/admin' ? (
      <main className="auth-page admin-page"><Admin /></main>
    ) : (<>
      <section className="hero" id="top">
        <div className="hero-bg" style={{ backgroundImage: 'url(/img/hero.jpg)' }}></div>
        <div className="hero-shade"></div>
        <div className="hero-inner">
          <p className="kicker reveal">Dark rooms. Big screens. Green lights.</p>
          <h1 className="reveal">Your night at <em>Cinema</em><br />starts here.</h1>
          <p className="hero-sub reveal">Real films on show, recliner seats, real butter popcorn. Pick a movie, tap your seats, done.</p>
          <div className="hero-cta reveal">
            <a href="#book" className="btn btn-solid">Book a seat</a>
            <a href="#movies" className="btn btn-ghost">What's on</a>
          </div>
        </div>
        <div className="ticker" aria-hidden="true"><div className="ticker-track">
          {ticker}<span>✦</span>{ticker}<span>✦</span>
        </div></div>
      </section>

      <main>
        <section className="section" id="movies">
          <div className="section-head reveal">
            <h2>Now showing</h2>
            <p>Browse by genre, tap a poster for the story, or hit Book to grab seats.</p>
          </div>
          <div className="chip-row genre-row reveal">
            {['All', ...genres.map(g => g.category)].map(g => (
              <button key={g} type="button" className={'chip' + (genre === g ? ' sel' : '')} onClick={() => setGenre(g)}>{g}</button>
            ))}
          </div>
          <div className="movie-grid">
            {shown.map(m => <MovieCard key={m.slug} m={m} onOpen={setLightbox} onBook={bookMovie} />)}
          </div>
        </section>

        <section className="section" id="combos">
          <div className="section-head reveal">
            <h2>Snacks &amp; combos</h2>
            <p>Order ahead and we bring them to your seat, or pick them up at the counter.</p>
          </div>
          <div className="combos-wrap">
            <div className="combos-img reveal" style={{ backgroundImage: 'url(/img/combos.jpg)' }}></div>
            <SnackOrder combos={combos} user={user} />
          </div>
        </section>

        <section className="section book-section" id="book" ref={bookRef}>
          <div className="section-head reveal">
            <h2>Book your seats</h2>
            <p>Four quick steps. Your ticket appears right here.</p>
          </div>
          <Booking movies={movies} combos={combos} preselect={preselect} user={user} />
        </section>

        <section className="section visit" id="visit">
          <div className="visit-card reveal">
            <h2>Visit us</h2>
            <p className="visit-line">Find us in Cairo. Open daily, first show 12:00 PM, last show 11:30 PM.</p>
            <p className="visit-line muted">Exact address and contact details are placeholders for now.</p>
            <a href="#book" className="btn btn-solid">Plan my night</a>
          </div>
        </section>
      </main>

      <footer className="footer">
        <span className="logo">CINE<span>MA</span></span>
        <p>Address: Cairo, Egypt · Open daily 12:00 PM – 11:30 PM</p>
        <a className="footer-admin" href="#/admin">Admin</a>
      </footer>
    </>)}

    {lightbox && (
      <div className="lightbox" onClick={e => { if (e.target.className === 'lightbox') setLightbox(null) }}>
        <button className="lb-close" aria-label="Close" onClick={() => setLightbox(null)}>&times;</button>
        <div className="lb-body">
          <img src={lightbox.poster} alt={lightbox.title + ' artwork'} />
          <div className="lb-info">
            <h3>{lightbox.title}</h3>
            <div className="tag-row">
              <span className="tag">{lightbox.genre}</span><span className="tag">{lightbox.duration}</span>
              <span className="tag">{lightbox.rating}</span><span className="tag">★ {lightbox.score}</span>
            </div>
            <p>{lightbox.description}</p>
            <button className="btn btn-solid" type="button" onClick={() => { setLightbox(null); bookMovie(lightbox.slug) }}>
              Book this movie
            </button>
          </div>
        </div>
      </div>
    )}
  </>)
}
