# Cinema

A full-stack cinema ticket-booking website. Dark green and black design with animations, real movies browsable by genre, seat booking with an interactive seat map, snack and combo ordering, and user accounts.

## Stack

- **Frontend:** React (Vite)
- **Backend:** Python, FastAPI (REST API, auto docs at `/docs`)
- **Database:** PostgreSQL in production, SQLite locally

## Features

- 22 movies across 7 genres (Horror, Comedy, Romance, Action, Sci-Fi, Drama, Family) with original poster artwork
- 4-step booking: movie, day and time, seat map (standard and recliner rows), details, with double-booking protection and server-side totals
- Snack and combo ordering, standalone or tied to a ticket reference
- Sign up / log in (PBKDF2-hashed passwords, HttpOnly session cookie) with an account page for tickets and orders
- Animations: 3D poster tilt, cursor glow, scrolling ticker, scroll reveals

## Run locally

```bash
pip install -r requirements.txt
cd frontend && npm install && npm run build && cd ..
uvicorn backend.main:app --reload
```

Open http://localhost:8000

## Deploy

Configured for Railway: `railpack.json` carries the start command; set `DATABASE_URL` to a PostgreSQL database.

## Deploy

Deployed on Vercel (serverless) with Neon Postgres.



