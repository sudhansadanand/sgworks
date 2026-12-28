"""Offline end-to-end scenario with synthetic people and complaint."""
from datetime import datetime,timedelta,timezone
from tempfile import TemporaryDirectory
from pathlib import Path
from core import connect,register_case,get_case
from workforce import add_staff,add_shift,available
from attendance import check_in
from dispatch import dispatch_case,acknowledge
from lifecycle import report_resolution,confirm_closure
from followup import scan
from sync import MemorySheet,sync_once

def main():
    t=datetime(2026,12,24,8,tzinfo=timezone(timedelta(hours=5,minutes=30)))
    with TemporaryDirectory() as tmp:
        db=connect(Path(tmp)/"demo.db")
        add_staff(db,"TECH-01","Demo technician","technician")
        shift=add_shift(db,"TECH-01",t,t+timedelta(hours=8))
        c=register_case(db,event_id="demo-wa-01",reporter="Demo resident",category="water",location="Demo block A",description="Water leak near common area",now=t)
        print("Registered:",c,"; roster alone dispatches:",dispatch_case(db,c,"Demo manager",t))
        check_in(db,shift,"TECH-01","Demo manager",t)
        print("Confirmed dispatch:",dispatch_case(db,c,"Demo manager",t))
        print("Reminders at +15 min:",scan(db,t+timedelta(minutes=15)))
        acknowledge(db,c,"TECH-01",t+timedelta(minutes=16))
        report_resolution(db,c,"TECH-01","Leak isolated; repair completed",t+timedelta(minutes=25))
        print("Manager pending:",get_case(db,c)["status"],"; available:",available(db,t+timedelta(minutes=25)))
        print("Manager reminder:",scan(db,t+timedelta(minutes=85)))
        confirm_closure(db,c,"Demo manager",t+timedelta(minutes=86))
        print("Final state:",get_case(db,c)["status"],"; available:",available(db,t+timedelta(minutes=86)))
        sheet=MemorySheet(); sheet.fail_after=True
        sync_once(db,sheet,t+timedelta(minutes=86)); sheet.fail_after=False
        print("Retry writes:",sync_once(db,sheet,t+timedelta(minutes=87)),"; rows:",list(sheet.rows))
        db.close()
if __name__=="__main__": main()
