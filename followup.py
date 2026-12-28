from dataclasses import dataclass
from datetime import timedelta
from core import stamp, parse, transaction
@dataclass(frozen=True)
class Thresholds:
    acknowledgement: int=15
    resolution: int=120
    closure: int=60
    def __post_init__(self):
        for value,low,high in [(self.acknowledgement,5,60),(self.resolution,30,480),(self.closure,15,240)]:
            if not isinstance(value,int) or isinstance(value,bool) or not low<=value<=high:
                raise ValueError("threshold outside provisional range")
def scan(db,now,thresholds=Thresholds()):
    at=stamp(now); new=[]
    with transaction(db):
        for c in db.execute("SELECT * FROM cases WHERE status IN ('ASSIGNED','ACKNOWLEDGED','MANAGER_PENDING') ORDER BY id"):
            rules={"ASSIGNED":[("ACK_OVERDUE","assigned_at",thresholds.acknowledgement),
                               ("RESOLUTION_OVERDUE","assigned_at",thresholds.resolution)],
                   "ACKNOWLEDGED":[("RESOLUTION_OVERDUE","assigned_at",thresholds.resolution)],
                   "MANAGER_PENDING":[("MANAGER_CONFIRMATION_OVERDUE","resolved_at",thresholds.closure)]}
            for kind,field,minutes in rules[c["status"]]:
                if now>=parse(c[field])+timedelta(minutes=minutes):
                    inserted=db.execute("INSERT OR IGNORE INTO reminders(case_id,kind,created_at) VALUES(?,?,?)",(c["id"],kind,at))
                    if inserted.rowcount: new.append((c["id"],kind))
    return new
