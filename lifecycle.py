from core import stamp, transaction, get_case, audit, touch, required
def report_resolution(db,case_id,staff_id,description,now):
    at=stamp(now); description=required(description)
    with transaction(db):
        c=get_case(db,case_id)
        if c["assigned_to"]!=staff_id: raise PermissionError("assignee required")
        if c["status"]!="ACKNOWLEDGED" or at<c["acknowledged_at"]: raise ValueError("invalid resolution")
        db.execute("UPDATE cases SET status='MANAGER_PENDING',resolution=?,resolved_at=? WHERE id=?",(description,at,case_id))
        audit(db,case_id,staff_id,"RESOLUTION_REPORT",at,description); touch(db,case_id)
def confirm_closure(db,case_id,manager,now,role="manager"):
    if role!="manager": raise PermissionError("manager required")
    at=stamp(now); manager=required(manager)
    with transaction(db):
        c=get_case(db,case_id)
        if c["status"]!="MANAGER_PENDING" or at<c["resolved_at"]: raise ValueError("invalid closure")
        db.execute("UPDATE cases SET status='CLOSED',closed_at=? WHERE id=?",(at,case_id))
        audit(db,case_id,manager,"MANAGER_CONFIRM_CLOSE",at); touch(db,case_id)
