"""Database layer for Cinema. PostgreSQL in production (DATABASE_URL), SQLite locally."""
import os, sqlite3, datetime, hashlib, secrets
from zoneinfo import ZoneInfo

DATABASE_URL = os.environ.get("DATABASE_URL")
USE_PG = bool(DATABASE_URL)
CAIRO = ZoneInfo("Africa/Cairo")

def connect():
    if USE_PG:
        import psycopg2
        url = DATABASE_URL
        if "neon" in url and "sslmode" not in url:
            url += ("&" if "?" in url else "?") + "sslmode=require"
        return psycopg2.connect(url)
    path = os.environ.get("CINEMA_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cinema.db"))
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys=ON")
    return con

def q(sql):
    return sql if USE_PG else sql.replace("%s", "?")

PK = "SERIAL PRIMARY KEY" if USE_PG else "INTEGER PRIMARY KEY AUTOINCREMENT"

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS movies (
  id {PK}, slug TEXT UNIQUE NOT NULL, title TEXT NOT NULL, category TEXT NOT NULL,
  genre TEXT NOT NULL, duration TEXT NOT NULL, rating TEXT NOT NULL, score TEXT NOT NULL,
  description TEXT NOT NULL, poster TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS combos (
  id {PK}, name TEXT NOT NULL, description TEXT NOT NULL, price INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS showtimes (
  id {PK}, movie_id INTEGER NOT NULL REFERENCES movies(id),
  show_date TEXT NOT NULL, show_time TEXT NOT NULL,
  UNIQUE(movie_id, show_date, show_time));
CREATE TABLE IF NOT EXISTS users (
  id {PK}, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, phone TEXT DEFAULT '',
  password_hash TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
  created_at TEXT NOT NULL, expires_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bookings (
  id {PK}, ref TEXT UNIQUE NOT NULL, showtime_id INTEGER NOT NULL REFERENCES showtimes(id),
  user_id INTEGER, name TEXT NOT NULL, phone TEXT NOT NULL, total INTEGER NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS booking_seats (
  booking_id INTEGER NOT NULL REFERENCES bookings(id), seat TEXT NOT NULL,
  UNIQUE(booking_id, seat));
CREATE TABLE IF NOT EXISTS booking_combos (
  booking_id INTEGER NOT NULL REFERENCES bookings(id), combo_id INTEGER NOT NULL, qty INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
  id {PK}, ref TEXT UNIQUE NOT NULL, user_id INTEGER, name TEXT NOT NULL, phone TEXT NOT NULL,
  booking_ref TEXT DEFAULT '', total INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'received',
  created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS order_items (
  order_id INTEGER NOT NULL REFERENCES orders(id), combo_id INTEGER NOT NULL, qty INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""

# slug, title, category, genre label, duration, rating, score, description, poster, times
T = ["12:30","15:45","19:00","21:45"]; T2 = ["13:00","16:30","20:00","23:15"]
T3 = ["12:00","14:15","16:45","19:15"]; T4 = ["13:30","16:00","18:30","21:00"]
MOVIES = [
 ("the-conjuring","The Conjuring","Horror","Horror · Supernatural","1h 52m","R","7.5",
  "Paranormal investigators Ed and Lorraine Warren help a family terrorized by a dark presence in their farmhouse.","/img/m-conjuring.jpg",T),
 ("a-quiet-place","A Quiet Place","Horror","Horror · Thriller","1h 30m","PG-13","7.5",
  "A family must live in silence while hiding from creatures that hunt by sound.","/img/m-quietplace.jpg",T2),
 ("get-out","Get Out","Horror","Horror · Mystery","1h 44m","R","7.8",
  "A young Black man visits his girlfriend's family estate and uncovers a disturbing secret.","/img/m-getout.jpg",T4),
 ("it","It","Horror","Horror","2h 15m","R","7.3",
  "Seven children in Derry face an ancient evil that takes the shape of a clown called Pennywise.","/img/m-it.jpg",T2),
 ("the-hangover","The Hangover","Comedy","Comedy","1h 40m","R","7.7",
  "Three friends wake up in Las Vegas with no memory of the bachelor party and no groom.","/img/m-hangover.jpg",T3),
 ("superbad","Superbad","Comedy","Comedy · Teen","1h 53m","R","7.6",
  "Two high-school friends try to buy alcohol for a party before graduation splits them up.","/img/m-superbad.jpg",T4),
 ("the-mask","The Mask","Comedy","Comedy · Fantasy","1h 41m","PG-13","6.9",
  "A shy bank clerk finds a mysterious mask that turns him into a wild, cartoonish trickster.","/img/m-mask.jpg",T3),
 ("the-notebook","The Notebook","Romance","Romance · Drama","2h 03m","PG-13","7.8",
  "An elderly man reads a love story from his notebook to a woman in a nursing home.","/img/m-notebook.jpg",T),
 ("la-la-land","La La Land","Romance","Romance · Musical","2h 08m","PG-13","8.0",
  "An actress and a jazz musician chase their dreams in Los Angeles and fall in love.","/img/m-lalaland.jpg",T4),
 ("titanic","Titanic","Romance","Romance · Epic","3h 14m","PG-13","7.9",
  "A poor artist and an aristocrat fall in love aboard the ill-fated RMS Titanic.","/img/m-titanic.jpg",T2),
 ("mad-max-fury-road","Mad Max: Fury Road","Action","Action · Sci-Fi","2h 00m","R","8.1",
  "Max joins Furiosa in a high-speed escape across the desert from a warlord.","/img/m-madmax.jpg",T2),
 ("john-wick","John Wick","Action","Action · Thriller","1h 41m","R","7.4",
  "A retired hitman is pulled back into the underworld after gangsters take everything from him.","/img/m-johnwick.jpg",T4),
 ("the-dark-knight","The Dark Knight","Action","Action · Crime","2h 32m","PG-13","9.0",
  "Batman faces the Joker, a criminal whose chaos pushes Gotham to the edge.","/img/m-darkknight.jpg",T),
 ("interstellar","Interstellar","Sci-Fi","Sci-Fi · Adventure","2h 49m","PG-13","8.7",
  "A team travels through a wormhole in search of a new home for humanity.","/img/m-interstellar.jpg",T2),
 ("inception","Inception","Sci-Fi","Sci-Fi · Thriller","2h 28m","PG-13","8.8",
  "A thief who steals secrets from dreams is hired to plant an idea instead.","/img/m-inception.jpg",T),
 ("dune","Dune","Sci-Fi","Sci-Fi · Epic","2h 35m","PG-13","8.0",
  "Paul Atreides is drawn into a war for the desert planet Arrakis and its spice.","/img/m-dune.jpg",T4),
 ("the-shawshank-redemption","The Shawshank Redemption","Drama","Drama","2h 22m","R","9.3",
  "A banker sentenced to life in Shawshank prison holds on to hope across decades.","/img/m-shawshank.jpg",T),
 ("forrest-gump","Forrest Gump","Drama","Drama · Romance","2h 22m","PG-13","8.8",
  "A simple man from Alabama unwittingly walks through decades of American history.","/img/m-forrestgump.jpg",T3),
 ("the-green-mile","The Green Mile","Drama","Drama · Fantasy","3h 09m","R","8.6",
  "A death-row guard discovers one of his prisoners has a miraculous gift.","/img/m-greenmile.jpg",T2),
 ("toy-story","Toy Story","Family","Family · Animation","1h 21m","G","8.3",
  "Woody the cowboy feels replaced when Andy gets a flashy new space ranger toy.","/img/m-toystory.jpg",T3),
 ("finding-nemo","Finding Nemo","Family","Family · Animation","1h 40m","G","8.2",
  "A timid clownfish crosses the ocean to find his missing son, Nemo.","/img/m-nemo.jpg",T3),
 ("the-lion-king","The Lion King","Family","Family · Animation","1h 28m","G","8.5",
  "Young lion prince Simba must reclaim his kingdom after his father's death.","/img/m-lionking.jpg",T),
]
COMBOS = [("Solo","Medium popcorn + soft drink",120),
          ("Duo","Large popcorn + 2 soft drinks",210),
          ("Family","2 large popcorn + 4 drinks + candy",380),
          ("Nachos","Cheesy nachos + salsa dip",95),
          ("Hot Dog","Classic hot dog + soft drink",85)]

OLD_SLUGS = ("last-reel","neon-oasis","cedar-falls","midnight-projection","paper-rockets","golden-hour")

def _exec(cur, stmt, params=()):
    cur.execute(q(stmt), params)

def _has_column(cur, table, col):
    if USE_PG:
        cur.execute("SELECT COUNT(*) FROM information_schema.columns WHERE table_name=%s AND column_name=%s", (table, col))
        return cur.fetchone()[0] > 0
    cur.execute(f"PRAGMA table_info({table})")
    return any(r[1] == col for r in cur.fetchall())

def migrate(con):
    cur = con.cursor()
    cur.execute("SELECT to_regclass('movies')" if USE_PG else "SELECT name FROM sqlite_master WHERE type='table' AND name='movies'")
    row = cur.fetchone()
    exists = row is not None and row[0] is not None
    if exists and not _has_column(cur, "movies", "category"):
        # v1 fictional catalog with old schema: drop and recreate everything
        for tbl in ("booking_combos","booking_seats","bookings","order_items","orders","showtimes","movies","combos","sessions","users"):
            cur.execute(f"DROP TABLE IF EXISTS {tbl}" + (" CASCADE" if USE_PG else ""))
        con.commit()
        cur = con.cursor()
    for stmt in SCHEMA.strip().split(";"):
        s = stmt.strip()
        if s: cur.execute(s)
    # add user_id to old bookings tables (pre-auth deploys)
    if _has_column(cur, "bookings", "id") and not _has_column(cur, "bookings", "user_id"):
        cur.execute("ALTER TABLE bookings ADD COLUMN user_id INTEGER")
    if _has_column(cur, "bookings", "id") and not _has_column(cur, "bookings", "status"):
        cur.execute("ALTER TABLE bookings ADD COLUMN status TEXT NOT NULL DEFAULT 'received'")
    # one-time catalog swap: drop the fictional demo catalog
    cur.execute("SELECT COUNT(*) FROM movies WHERE slug = 'neon-oasis'")
    if cur.fetchone()[0]:
        for tbl in ("booking_combos","booking_seats","bookings","order_items","orders","showtimes","movies"):
            cur.execute(f"DELETE FROM {tbl}")
    # widen combos if the old 3-item set is present
    cur.execute("SELECT COUNT(*) FROM combos")
    if cur.fetchone()[0] == 3:
        cur.execute("DELETE FROM combos")
    con.commit()

def init_and_seed():
    con = connect()
    migrate(con)
    cur = con.cursor()
    cur.execute("SELECT COUNT(*) FROM movies")
    if cur.fetchone()[0] == 0:
        for slug,title,cat,genre,dur,rat,score,desc,poster,_t in MOVIES:
            _exec(cur, "INSERT INTO movies (slug,title,category,genre,duration,rating,score,description,poster) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                  (slug,title,cat,genre,dur,rat,score,desc,poster))
    cur.execute("SELECT COUNT(*) FROM combos")
    if cur.fetchone()[0] == 0:
        for name,desc,price in COMBOS:
            _exec(cur, "INSERT INTO combos (name,description,price) VALUES (%s,%s,%s)", (name,desc,price))
    today = datetime.datetime.now(CAIRO).date()
    cur.execute("SELECT id, slug FROM movies")
    ids = {slug: mid for mid, slug in cur.fetchall()}
    for i in range(7):
        d = (today + datetime.timedelta(days=i)).isoformat()
        for m in MOVIES:
            for t in m[9]:
                try:
                    _exec(cur, "INSERT INTO showtimes (movie_id, show_date, show_time) VALUES (%s,%s,%s)", (ids[m[0]], d, t))
                except Exception:
                    if USE_PG: con.rollback(); cur = con.cursor()
    con.commit(); con.close()

def rows(cur):
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]

# ---- auth helpers ----
def hash_password(password, salt=None, iterations=120000):
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), iterations)
    return f"{iterations}${salt}${h.hex()}"

def verify_password(password, stored):
    try:
        it, salt, hexh = stored.split("$")
        h = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(it))
        return secrets.compare_digest(h.hex(), hexh)
    except Exception:
        return False

def new_session(cur, user_id):
    token = secrets.token_urlsafe(32)
    now = datetime.datetime.now(CAIRO)
    _exec(cur, "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (%s,%s,%s,%s)",
          (token, user_id, now.isoformat(timespec="seconds"), (now + datetime.timedelta(days=30)).isoformat(timespec="seconds")))
    return token

def user_for_token(cur, token):
    if not token: return None
    _exec(cur, """SELECT u.id, u.name, u.email, u.phone FROM sessions s JOIN users u ON u.id = s.user_id
                  WHERE s.token = %s AND s.expires_at > %s""",
          (token, datetime.datetime.now(CAIRO).isoformat(timespec="seconds")))
    r = cur.fetchone()
    return dict(zip(["id","name","email","phone"], r)) if r else None
