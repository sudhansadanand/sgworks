"""Manager-verified attendance; replacement staff recorded separately."""
from core import stamp, transaction, required
def check_in(db, shift_id, staff_id, verifier, now, role="manager"):
    if role!="manager": raise PermissionError("verification required")
    at=stamp(now); verifier=required(verifier)
    with transaction(db):
        s=db.execute("SELECT * FROM shifts WHERE id=?",(shift_id,)).fetchone()
        if not s: raise KeyError(shift_id)
        if not s["start_at"]<=at<s["end_at"]: raise ValueError("outside shift; explicit manager review required")
        w=db.execute("SELECT * FROM staff WHERE id=? AND active=1",(staff_id,)).fetchone()
        if not w: raise ValueError("inactive or unknown staff")
        planned=db.execute("SELECT category FROM staff WHERE id=?",(s["staff_id"],)).fetchone()
        if w["category"]!=planned["category"]: raise ValueError("category mismatch")
        if db.execute("SELECT 1 FROM attendance WHERE actual_staff_id=? AND check_out IS NULL",(staff_id,)).fetchone():
            raise ValueError("staff already checked in")
        db.execute("INSERT INTO attendance(shift_id,actual_staff_id,check_in,verified_by) VALUES(?,?,?,?)",(shift_id,staff_id,at,verifier))
def check_out(db, shift_id, verifier, now, role="manager"):
    if role!="manager": raise PermissionError("verification required")
    at=stamp(now); required(verifier)
    with transaction(db):
        a=db.execute("SELECT * FROM attendance WHERE shift_id=?",(shift_id,)).fetchone()
        if not a or a["check_out"] or at<a["check_in"]: raise ValueError("invalid checkout")
        db.execute("UPDATE attendance SET check_out=? WHERE shift_id=?",(at,shift_id))
