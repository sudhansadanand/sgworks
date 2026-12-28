from core import stamp, transaction, get_case, audit, touch, required
from workforce import available
ROUTING={"water":"technician","electricity":"technician","lift":"technician","cmrl":"technician",
         "parking":"security","package delivery":"security","resident":"security","misc":"technician"}
def dispatch_case(db,case_id,manager,now,role="manager"):
    if role!="manager": raise PermissionError("manager required")
    at=stamp(now); manager=required(manager)
    with transaction(db):
        c=get_case(db,case_id)
        if c["status"]!="OPEN": raise ValueError("case not open")
        if at<c["created_at"]: raise ValueError("before registration")
        candidates=available(db,now,ROUTING.get(c["category"],c["category"]))
        if not candidates: return None
        staff=candidates[0]["staff_id"]
        db.execute("UPDATE cases SET status='ASSIGNED',assigned_to=?,assigned_at=? WHERE id=?",(staff,at,case_id))
        audit(db,case_id,manager,"DISPATCH",at,staff); touch(db,case_id)
        return staff
def acknowledge(db,case_id,staff_id,now):
    at=stamp(now)
    with transaction(db):
        c=get_case(db,case_id)
        if c["assigned_to"]!=staff_id: raise PermissionError("assignee required")
        if c["status"]!="ASSIGNED" or at<c["assigned_at"]: raise ValueError("invalid acknowledgement")
        db.execute("UPDATE cases SET status='ACKNOWLEDGED',acknowledged_at=? WHERE id=?",(at,case_id))
        audit(db,case_id,staff_id,"ACKNOWLEDGE",at); touch(db,case_id)
