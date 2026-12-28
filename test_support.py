import tempfile, unittest
from pathlib import Path
from datetime import datetime,timedelta,timezone
from core import connect,register_case,get_case
from workforce import add_staff,add_shift
from attendance import check_in
from dispatch import dispatch_case,acknowledge
from lifecycle import report_resolution,confirm_closure
T=datetime(2026,12,24,8,0,tzinfo=timezone(timedelta(hours=5,minutes=30)))
def later(n): return T+timedelta(minutes=n)
class Base(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.path=Path(self.temp.name)/"poc.db"; self.db=connect(self.path)
    def tearDown(self):
        self.db.close(); self.temp.cleanup()
    def restart(self):
        self.db.close(); self.db=connect(self.path)
    def case(self,event="msg1",**kw):
        args=dict(event_id=event,reporter="resident1",category="water",location="Block A",description="Leak",now=T)
        args.update(kw); return register_case(self.db,**args)
    def staff(self, staff_id="T1", category="technician", checked=True, start=T,end=later(480)):
        add_staff(self.db,staff_id,"Synthetic "+staff_id,category)
        s=add_shift(self.db,staff_id,start,end)
        if checked: check_in(self.db,s,staff_id,"manager",T)
        return s
    def assigned(self):
        c=self.case(); self.staff(); dispatch_case(self.db,c,"manager",T); return c
    def acked(self):
        c=self.assigned(); acknowledge(self.db,c,"T1",later(1)); return c
    def resolved(self):
        c=self.acked(); report_resolution(self.db,c,"T1","Fixed leak",later(2)); return c
    def closed(self):
        c=self.resolved(); confirm_closure(self.db,c,"manager",later(3)); return c
