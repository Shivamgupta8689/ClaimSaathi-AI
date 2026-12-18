import sqlite3
from datetime import datetime, timezone
from config import DB_PATH

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            insurer TEXT DEFAULT '',
            claim_number TEXT DEFAULT '',
            claim_amount TEXT DEFAULT '',
            status TEXT DEFAULT 'Rejection received',
            rejection_reason TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )""")
        conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            claim_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            note TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY(claim_id) REFERENCES claims(id)
        )""")

def create_claim(title, insurer="", claim_number="", claim_amount=""):
    now = datetime.now(timezone.utc).isoformat()
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO claims(title, insurer, claim_number, claim_amount, created_at) VALUES(?,?,?,?,?)",
            (title, insurer, claim_number, claim_amount, now))
        claim_id = cur.lastrowid
        conn.execute("INSERT INTO events(claim_id,status,note,created_at) VALUES(?,?,?,?)",
                     (claim_id, "Rejection received", "Claim workspace created", now))
    return claim_id

def list_claims():
    with connect() as conn:
        return conn.execute("SELECT * FROM claims ORDER BY id DESC").fetchall()

def get_claim(claim_id):
    with connect() as conn:
        return conn.execute("SELECT * FROM claims WHERE id=?", (claim_id,)).fetchone()

def update_claim(claim_id, status=None, rejection_reason=None):
    fields, values = [], []
    if status is not None:
        fields.append("status=?"); values.append(status)
    if rejection_reason is not None:
        fields.append("rejection_reason=?"); values.append(rejection_reason)
    if fields:
        values.append(claim_id)
        with connect() as conn:
            conn.execute(f"UPDATE claims SET {', '.join(fields)} WHERE id=?", values)
            if status:
                conn.execute("INSERT INTO events(claim_id,status,note,created_at) VALUES(?,?,?,?)",
                             (claim_id, status, "Manually updated by user", datetime.now(timezone.utc).isoformat()))

def get_events(claim_id):
    with connect() as conn:
        return conn.execute("SELECT * FROM events WHERE claim_id=? ORDER BY id", (claim_id,)).fetchall()
