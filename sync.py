"""Fixed-row outbox; adapter must atomically overwrite the supplied row ranges."""
from datetime import timedelta, datetime, timezone
from core import stamp, transaction, get_case

FIELDS=("id","event_id","reporter","category","location","description","created_at","status",
        "assigned_to","assigned_at","acknowledged_at","resolution","resolved_at","closed_at")
def sync_once(db, adapter, now=None, limit=50):
    if limit<1: raise ValueError("positive limit required")
    now=now or datetime.now(timezone.utc)
    at=stamp(now)
    rows=db.execute("""SELECT * FROM sync_queue WHERE revision>synced_revision
                      AND (next_attempt IS NULL OR next_attempt<=?) ORDER BY sheet_row LIMIT ?""",(at,limit)).fetchall()
    if not rows: return 0
    payload=[(r["sheet_row"],[get_case(db,r["case_id"])[f] or "" for f in FIELDS]) for r in rows]
    try:
        adapter.batch_write(payload, value_input_option="RAW")
    except Exception as exc:
        with transaction(db):
            for r in rows:
                delay=min(300,2**min(r["attempts"],9))
                db.execute("""UPDATE sync_queue SET attempts=attempts+1,next_attempt=?,last_error=?
                              WHERE case_id=? AND revision=? AND synced_revision<?""",
                           (stamp(now+timedelta(seconds=delay)),str(exc)[:300],r["case_id"],r["revision"],r["revision"]))
        return 0
    with transaction(db):
        for r in rows:
            db.execute("""UPDATE sync_queue SET synced_revision=max(synced_revision,?),attempts=0,
                          next_attempt=NULL,last_error=NULL WHERE case_id=? AND revision=?""",
                       (r["revision"],r["case_id"],r["revision"]))
    return len(rows)

class MemorySheet:
    """Offline test adapter; fail_after simulates a lost response after remote commit."""
    def __init__(self):
        self.rows={}; self.fail_before=False; self.fail_after=False; self.calls=[]
    def batch_write(self, rows, *, value_input_option):
        if value_input_option!="RAW": raise ValueError("RAW required")
        self.calls.append((rows,value_input_option))
        if self.fail_before: raise OSError("offline")
        self.rows.update({row:list(values) for row,values in rows})
        if self.fail_after: raise TimeoutError("response lost")
