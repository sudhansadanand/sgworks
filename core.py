"""SQLite-first SGWorks reconstruction; trusted local identities, not authentication."""
import sqlite3, json
from contextlib import contextmanager
from datetime import datetime, timezone

def stamp(value=None):
    value = value or datetime.now(timezone.utc)
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timezone-aware timestamp required")
    return value.astimezone(timezone.utc).isoformat()

def parse(value):
    return datetime.fromisoformat(value)

def connect(path):
    db = sqlite3.connect(path, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=5000")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS cases(
      id INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT UNIQUE NOT NULL,
      reporter TEXT NOT NULL, category TEXT NOT NULL, location TEXT NOT NULL,
      description TEXT NOT NULL, created_at TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'OPEN', assigned_to TEXT,
      assigned_at TEXT, acknowledged_at TEXT, resolution TEXT,
      resolved_at TEXT, closed_at TEXT);
    CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, case_id INTEGER REFERENCES cases(id),
      actor TEXT NOT NULL, action TEXT NOT NULL, at TEXT NOT NULL, detail TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS sync_queue(case_id INTEGER PRIMARY KEY REFERENCES cases(id),
      sheet_row INTEGER UNIQUE NOT NULL, revision INTEGER NOT NULL DEFAULT 1,
      synced_revision INTEGER NOT NULL DEFAULT 0, attempts INTEGER NOT NULL DEFAULT 0,
      next_attempt TEXT, last_error TEXT);
    CREATE TABLE IF NOT EXISTS staff(id TEXT PRIMARY KEY, name TEXT NOT NULL,
      category TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);
    CREATE TABLE IF NOT EXISTS shifts(id INTEGER PRIMARY KEY, staff_id TEXT REFERENCES staff(id),
      start_at TEXT NOT NULL, end_at TEXT NOT NULL, UNIQUE(staff_id,start_at,end_at));
    CREATE TABLE IF NOT EXISTS attendance(shift_id INTEGER PRIMARY KEY REFERENCES shifts(id),
      actual_staff_id TEXT NOT NULL REFERENCES staff(id), check_in TEXT NOT NULL,
      check_out TEXT, verified_by TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY, case_id INTEGER REFERENCES cases(id),
      kind TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(case_id,kind));
    CREATE UNIQUE INDEX IF NOT EXISTS one_active_case ON cases(assigned_to)
      WHERE assigned_to IS NOT NULL AND status != 'CLOSED';
    """)
    return db

@contextmanager
def transaction(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise

def audit(db, case_id, actor, action, at, detail=""):
    db.execute("INSERT INTO audit(case_id,actor,action,at,detail) VALUES(?,?,?,?,?)",
               (case_id,actor,action,at,detail))

def touch(db, case_id):
    db.execute("UPDATE sync_queue SET revision=revision+1,attempts=0,next_attempt=NULL,last_error=NULL WHERE case_id=?", (case_id,))

CATEGORIES = {"security","housekeeping","technician","gardening","package delivery","parking","water","electricity","misc","cmrl","lift","resident"}
def required(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError("non-empty text required")
    return value.strip()

def register_case(db, *, event_id, reporter, category, location, description, role="resident", now=None):
    if role not in {"resident","staff","manager"}:
        raise PermissionError("cannot register")
    event_id, reporter, category, location, description = map(required,(event_id,reporter,category,location,description))
    category=category.lower()
    if category not in CATEGORIES:
        raise ValueError("unknown category")
    at=stamp(now)
    with transaction(db):
        existing=db.execute("SELECT * FROM cases WHERE event_id=?",(event_id,)).fetchone()
        if existing:
            if tuple(existing[k] for k in ("reporter","category","location","description")) != (reporter,category,location,description):
                raise ValueError("event ID reused with different payload")
            return existing["id"]
        case_id=db.execute("INSERT INTO cases(event_id,reporter,category,location,description,created_at) VALUES(?,?,?,?,?,?)",
                (event_id,reporter,category,location,description,at)).lastrowid
        db.execute("INSERT INTO sync_queue(case_id,sheet_row) VALUES(?,?)",(case_id,case_id+1))
        audit(db,case_id,reporter,"REGISTER",at)
        return case_id

def get_case(db, case_id):
    row=db.execute("SELECT * FROM cases WHERE id=?",(case_id,)).fetchone()
    if row is None: raise KeyError(case_id)
    return dict(row)
