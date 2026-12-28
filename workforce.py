"""Duty roster and confirmed availability. Times are stored in UTC."""
from core import stamp, transaction, required
def add_staff(db, staff_id, name, category, active=True):
    with transaction(db):
        db.execute("INSERT INTO staff(id,name,category,active) VALUES(?,?,?,?)",
                   (required(staff_id),required(name),required(category).lower(),bool(active)))
def add_shift(db, staff_id, start, end):
    start,end=stamp(start),stamp(end)
    if end<=start: raise ValueError("end must follow start")
    with transaction(db):
        if db.execute("SELECT 1 FROM shifts WHERE staff_id=? AND start_at<? AND end_at>?",(staff_id,end,start)).fetchone():
            raise ValueError("overlapping roster")
        return db.execute("INSERT INTO shifts(staff_id,start_at,end_at) VALUES(?,?,?)",(staff_id,start,end)).lastrowid
def scheduled(db, now, category=None):
    at=stamp(now)
    return [dict(r) for r in db.execute("""SELECT s.id AS shift_id,w.id AS staff_id,w.name,w.category
       FROM shifts s JOIN staff w ON w.id=s.staff_id WHERE w.active=1
       AND s.start_at<=? AND s.end_at>? AND (? IS NULL OR w.category=?) ORDER BY w.id""",(at,at,category,category))]
def available(db, now, category=None):
    at=stamp(now)
    return [dict(r) for r in db.execute("""SELECT DISTINCT w.id AS staff_id,w.name,w.category
        FROM attendance a JOIN shifts s ON s.id=a.shift_id JOIN staff w ON w.id=a.actual_staff_id
        WHERE w.active=1 AND s.start_at<=? AND s.end_at>? AND a.check_in<=?
        AND a.check_out IS NULL AND (? IS NULL OR w.category=?)
        AND NOT EXISTS(SELECT 1 FROM cases c WHERE c.assigned_to=w.id AND c.status!='CLOSED')
        ORDER BY w.id""",(at,at,at,category,category))]
