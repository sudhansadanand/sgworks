from test_support import *
from followup import *
class FollowupTests(Base):
    def test_before_threshold(self):
        self.assigned(); self.assertEqual(scan(self.db,later(14)),[])
    def test_ack_overdue(self):
        c=self.assigned(); self.assertEqual(scan(self.db,later(15)),[(c,"ACK_OVERDUE")])
    def test_resolution_overdue(self):
        c=self.acked(); self.assertEqual(scan(self.db,later(120)),[(c,"RESOLUTION_OVERDUE")])
    def test_manager_pending(self):
        c=self.resolved(); self.assertEqual(scan(self.db,later(62)),[(c,"MANAGER_CONFIRMATION_OVERDUE")])
    def test_persistent_dedup(self):
        self.assigned(); self.assertEqual(len(scan(self.db,later(15))),1); self.restart(); self.assertEqual(scan(self.db,later(16)),[]); self.assertEqual(self.db.execute("SELECT count(*) FROM reminders").fetchone()[0],1)
    def test_closed_never_reminded(self):
        self.closed(); self.assertEqual(scan(self.db,later(500)),[])
