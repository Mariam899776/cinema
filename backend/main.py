"""Cinema - FastAPI backend: REST API + serves the built React frontend."""
import os, re, random, datetime
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Dict, List, Optional

from . import db

app = FastAPI(title="Cinema API", version="2.0.0")

ROWS = ["A", "B", "C", "D", "E", "F"]
COLS = 10
PREMIUM_ROWS = {"E", "F"}
PRICE_STD, PRICE_PRE = 150, 280
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"[\d+\-\s]{8,20}")

@app.on_event("startup")
def startup():
    db.init_and_seed()

# ---------- helpers ----------
def current_user(request: Request):
    con = db.connect(); cur = con.cursor()
    u = db.user_for_token(cur, request.cookies.get("cinema_session"))
    con.close()
    return u

def combo_prices(cur, ids):
    if not ids: return {}
    marks = ",".join(["%s"] * len(ids)) if db.USE_PG else ",".join(["?"] * len(ids))
    cur.execute(f"SELECT id, price FROM combos WHERE id IN ({marks})", ids)
    return {r[0]: r[1] for r in cur.fetchall()}

def make_ref(cur, prefix):
    for _ in range(20):
        cand = prefix + "-" + "".join(random.choices("0123456789", k=6))
        cur.execute(db.q("SELECT 1 FROM {} WHERE ref = %s".format("bookings" if prefix=="CIN" else "orders")), (cand,))
        if not cur.fetchone(): return cand
    raise HTTPException(500, "could not allocate reference")

# ---------- catalog ----------
@app.get("/api/health")
def health():
    return {"status": "ok", "db": "postgresql" if db.USE_PG else "sqlite"}

@app.get("/api/movies")
def movies(category: Optional[str] = None):
    con = db.connect(); cur = con.cursor()
    if category:
        cur.execute(db.q("SELECT slug, title, category, genre, duration, rating, score, description, poster FROM movies WHERE category = %s ORDER BY title"), (category,))
    else:
        cur.execute("SELECT slug, title, category, genre, duration, rating, score, description, poster FROM movies ORDER BY category, title")
    out = db.rows(cur); con.close()
    return out

@app.get("/api/genres")
def genres():
    con = db.connect(); cur = con.cursor()
    cur.execute("SELECT category, COUNT(*) FROM movies GROUP BY category ORDER BY category")
    out = [{"category": r[0], "count": r[1]} for r in cur.fetchall()]
    con.close()
    return out

@app.get("/api/combos")
def combos():
    con = db.connect(); cur = con.cursor()
    cur.execute("SELECT id, name, description, price FROM combos ORDER BY id")
    out = db.rows(cur); con.close()
    return out

@app.get("/api/showtimes")
def showtimes(movie: str, date: str):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise HTTPException(400, "bad date")
    con = db.connect(); cur = con.cursor()
    cur.execute(db.q("""SELECT s.id, s.show_time FROM showtimes s JOIN movies m ON m.id = s.movie_id
                        WHERE m.slug = %s AND s.show_date = %s ORDER BY s.show_time"""), (movie, date))
    sts = db.rows(cur); con.close()
    now = datetime.datetime.now(db.CAIRO)
    today, now_min = now.date().isoformat(), now.hour * 60 + now.minute
    for s in sts:
        h, m = map(int, s["show_time"].split(":"))
        s["available"] = not (date == today and h * 60 + m <= now_min)
    return sts

@app.get("/api/seats")
def seats(showtime_id: int):
    con = db.connect(); cur = con.cursor()
    cur.execute(db.q("SELECT id FROM showtimes WHERE id = %s"), (showtime_id,))
    if not cur.fetchone():
        con.close(); raise HTTPException(404, "showtime not found")
    cur.execute(db.q("""SELECT bs.seat FROM booking_seats bs
                        JOIN bookings b ON b.id = bs.booking_id WHERE b.showtime_id = %s"""), (showtime_id,))
    taken = [r["seat"] for r in db.rows(cur)]
    con.close()
    return {"rows": ROWS, "cols": COLS, "premium_rows": sorted(PREMIUM_ROWS),
            "prices": {"standard": PRICE_STD, "recliner": PRICE_PRE}, "taken": taken}

# ---------- auth ----------
class SignupIn(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    email: str = Field(max_length=120)
    phone: str = ""
    password: str = Field(min_length=6, max_length=100)

class LoginIn(BaseModel):
    email: str
    password: str

def set_session_cookie(response: Response, token: str):
    response.set_cookie("cinema_session", token, max_age=30*24*3600,
                        httponly=True, samesite="lax", secure=True)

@app.post("/api/auth/signup", status_code=201)
def signup(inp: SignupIn, response: Response):
    email = inp.email.strip().lower()
    if not EMAIL_RE.fullmatch(email): raise HTTPException(400, "Please enter a valid email address.")
    con = db.connect(); cur = con.cursor()
    cur.execute(db.q("SELECT 1 FROM users WHERE email = %s"), (email,))
    if cur.fetchone():
        con.close(); raise HTTPException(409, "This email already has an account. Try logging in.")
    now = datetime.datetime.now(db.CAIRO).isoformat(timespec="seconds")
    cur.execute(db.q("INSERT INTO users (name, email, phone, password_hash, created_at) VALUES (%s,%s,%s,%s,%s)"),
                (inp.name.strip(), email, inp.phone.strip(), db.hash_password(inp.password), now))
    cur.execute(db.q("SELECT id FROM users WHERE email = %s"), (email,))
    uid = cur.fetchone()[0]
    token = db.new_session(cur, uid)
    con.commit(); con.close()
    set_session_cookie(response, token)
    return {"user": {"id": uid, "name": inp.name.strip(), "email": email, "phone": inp.phone.strip()}}

@app.post("/api/auth/login")
def login(inp: LoginIn, response: Response):
    con = db.connect(); cur = con.cursor()
    cur.execute(db.q("SELECT id, name, email, phone, password_hash FROM users WHERE email = %s"), (inp.email.strip().lower(),))
    r = cur.fetchone()
    if not r or not db.verify_password(inp.password, r[4]):
        con.close(); raise HTTPException(401, "Wrong email or password.")
    token = db.new_session(cur, r[0])
    con.commit(); con.close()
    set_session_cookie(response, token)
    return {"user": {"id": r[0], "name": r[1], "email": r[2], "phone": r[3]}}

@app.post("/api/auth/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get("cinema_session")
    if token:
        con = db.connect(); cur = con.cursor()
        cur.execute(db.q("DELETE FROM sessions WHERE token = %s"), (token,))
        con.commit(); con.close()
    response.delete_cookie("cinema_session")
    return {"ok": True}

@app.get("/api/auth/me")
def me(request: Request):
    u = current_user(request)
    if not u: raise HTTPException(401, "not signed in")
    return {"user": u}

# ---------- bookings ----------
class BookingIn(BaseModel):
    showtime_id: int
    seats: List[str] = Field(min_length=1, max_length=20)
    name: str = Field(min_length=2, max_length=60)
    phone: str = Field(min_length=8, max_length=20)
    combos: Dict[int, int] = {}

@app.post("/api/bookings", status_code=201)
def book(inp: BookingIn, request: Request):
    seats = sorted({s.strip().upper() for s in inp.seats})
    for s in seats:
        if not re.fullmatch(r"[A-F]([1-9]|10)", s):
            raise HTTPException(400, f"bad seat {s}")
    if not PHONE_RE.fullmatch(inp.phone):
        raise HTTPException(400, "bad phone")
    user = current_user(request)
    con = db.connect(); cur = con.cursor()
    try:
        cur.execute(db.q("""SELECT s.id, s.show_date, s.show_time, m.title FROM showtimes s
                            JOIN movies m ON m.id = s.movie_id WHERE s.id = %s"""), (inp.showtime_id,))
        st = cur.fetchone()
        if not st: raise HTTPException(404, "showtime not found")
        st = dict(zip(["id", "show_date", "show_time", "title"], st))
        cur.execute(db.q("""SELECT bs.seat FROM booking_seats bs JOIN bookings b ON b.id = bs.booking_id
                            WHERE b.showtime_id = %s"""), (inp.showtime_id,))
        taken = {r[0] for r in cur.fetchall()}
        clash = taken & set(seats)
        if clash: raise HTTPException(409, "seats already booked: " + ", ".join(sorted(clash)))
        total = sum(PRICE_PRE if s[0] in PREMIUM_ROWS else PRICE_STD for s in seats)
        clean_combos = {int(k): int(v) for k, v in inp.combos.items() if int(v) > 0}
        prices = combo_prices(cur, list(clean_combos))
        for cid in clean_combos:
            if cid not in prices: raise HTTPException(400, "bad combo")
            total += prices[cid] * clean_combos[cid]
        ref = make_ref(cur, "CIN")
        now = datetime.datetime.now(db.CAIRO).isoformat(timespec="seconds")
        cur.execute(db.q("INSERT INTO bookings (ref, showtime_id, user_id, name, phone, total, created_at) VALUES (%s,%s,%s,%s,%s,%s,%s)"),
                    (ref, inp.showtime_id, user["id"] if user else None, inp.name.strip(), inp.phone.strip(), total, now))
        cur.execute(db.q("SELECT id FROM bookings WHERE ref = %s"), (ref,))
        bid = cur.fetchone()[0]
        for s in seats:
            cur.execute(db.q("INSERT INTO booking_seats (booking_id, seat) VALUES (%s,%s)"), (bid, s))
        for cid, qty in clean_combos.items():
            cur.execute(db.q("INSERT INTO booking_combos (booking_id, combo_id, qty) VALUES (%s,%s,%s)"), (bid, cid, qty))
        con.commit()
        return {"ref": ref, "movie": st["title"], "date": st["show_date"], "time": st["show_time"],
                "seats": seats, "name": inp.name.strip(), "total": total}
    except HTTPException:
        con.rollback(); raise
    except Exception:
        con.rollback(); raise HTTPException(500, "booking failed")
    finally:
        con.close()

@app.get("/api/bookings/{ref}")
def get_booking(ref: str):
    if not re.fullmatch(r"CIN-\d{6}", ref): raise HTTPException(400, "bad reference")
    con = db.connect(); cur = con.cursor()
    cur.execute(db.q("""SELECT b.ref, b.name, b.total, s.show_date, s.show_time, m.title
                        FROM bookings b JOIN showtimes s ON s.id = b.showtime_id
                        JOIN movies m ON m.id = s.movie_id WHERE b.ref = %s"""), (ref,))
    r = cur.fetchone()
    if not r: con.close(); raise HTTPException(404, "not found")
    out = dict(zip(["ref", "name", "total", "date", "time", "movie"], r))
    cur.execute(db.q("""SELECT bs.seat FROM booking_seats bs JOIN bookings b ON b.id = bs.booking_id
                        WHERE b.ref = %s ORDER BY bs.seat"""), (ref,))
    out["seats"] = [x[0] for x in cur.fetchall()]
    con.close()
    return out

# ---------- snack orders ----------
class OrderIn(BaseModel):
    items: Dict[int, int]
    name: str = Field(min_length=2, max_length=60)
    phone: str = Field(min_length=8, max_length=20)
    booking_ref: str = ""

@app.post("/api/orders", status_code=201)
def order(inp: OrderIn, request: Request):
    items = {int(k): int(v) for k, v in inp.items.items() if int(v) > 0}
    if not items: raise HTTPException(400, "Pick at least one item.")
    if not PHONE_RE.fullmatch(inp.phone): raise HTTPException(400, "bad phone")
    if inp.booking_ref and not re.fullmatch(r"CIN-\d{6}", inp.booking_ref.strip().upper()):
        raise HTTPException(400, "Booking code looks wrong (it looks like CIN-123456). Leave it empty if you have none.")
    user = current_user(request)
    con = db.connect(); cur = con.cursor()
    try:
        prices = combo_prices(cur, list(items))
        for cid in items:
            if cid not in prices: raise HTTPException(400, "bad item")
        total = sum(prices[cid] * qty for cid, qty in items.items())
        ref = make_ref(cur, "SNK")
        now = datetime.datetime.now(db.CAIRO).isoformat(timespec="seconds")
        cur.execute(db.q("INSERT INTO orders (ref, user_id, name, phone, booking_ref, total, status, created_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)"),
                    (ref, user["id"] if user else None, inp.name.strip(), inp.phone.strip(),
                     inp.booking_ref.strip().upper(), total, "received", now))
        cur.execute(db.q("SELECT id FROM orders WHERE ref = %s"), (ref,))
        oid = cur.fetchone()[0]
        for cid, qty in items.items():
            cur.execute(db.q("INSERT INTO order_items (order_id, combo_id, qty) VALUES (%s,%s,%s)"), (oid, cid, qty))
        con.commit()
        return {"ref": ref, "total": total, "name": inp.name.strip(),
                "items": [{"combo_id": cid, "qty": qty} for cid, qty in items.items()]}
    except HTTPException:
        con.rollback(); raise
    except Exception:
        con.rollback(); raise HTTPException(500, "order failed")
    finally:
        con.close()

# ---------- account ----------
@app.get("/api/my/activity")
def my_activity(request: Request):
    user = current_user(request)
    if not user: raise HTTPException(401, "not signed in")
    con = db.connect(); cur = con.cursor()
    cur.execute(db.q("""SELECT b.ref, b.total, b.created_at, s.show_date, s.show_time, m.title
                        FROM bookings b JOIN showtimes s ON s.id = b.showtime_id
                        JOIN movies m ON m.id = s.movie_id
                        WHERE b.user_id = %s ORDER BY b.id DESC"""), (user["id"],))
    bookings = db.rows(cur)
    for b in bookings:
        cur.execute(db.q("""SELECT bs.seat FROM booking_seats bs JOIN bookings b ON b.id = bs.booking_id
                            WHERE b.ref = %s ORDER BY bs.seat"""), (b["ref"],))
        b["seats"] = [x[0] for x in cur.fetchall()]
    cur.execute(db.q("SELECT ref, total, status, created_at FROM orders WHERE user_id = %s ORDER BY id DESC"), (user["id"],))
    orders = db.rows(cur)
    con.close()
    return {"bookings": bookings, "orders": orders}

DIST = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "dist"))
if os.path.isdir(DIST):
    app.mount("/", StaticFiles(directory=DIST, html=True), name="static")
