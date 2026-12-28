from test_support import *
from sync import *
class SyncTests(Base):
    def test_raw_batch(self):
        self.case(description="=SUM(1,2)"); s=MemorySheet(); self.assertEqual(sync_once(self.db,s,T),1); self.assertEqual(s.calls[0][1],"RAW"); self.assertIn("=SUM(1,2)",s.rows[2])
    def test_unique_rows(self):
        self.case(); self.case("msg2"); s=MemorySheet(); self.assertEqual(sync_once(self.db,s,T),2); self.assertEqual(set(s.rows),{2,3})
    def test_failure_backoff(self):
        self.case(); s=MemorySheet(); s.fail_before=True; self.assertEqual(sync_once(self.db,s,T),0); s.fail_before=False; self.assertEqual(sync_once(self.db,s,T),0); self.assertEqual(sync_once(self.db,s,later(1)),1)
    def test_lost_response_retry_same_row(self):
        self.case(); s=MemorySheet(); s.fail_after=True; sync_once(self.db,s,T); self.restart(); s.fail_after=False; sync_once(self.db,s,later(1)); self.assertEqual(set(s.rows),{2}); self.assertEqual(len(s.calls),2)
    def test_no_duplicate_after_success(self):
        self.case(); s=MemorySheet(); sync_once(self.db,s,T); self.assertEqual(sync_once(self.db,s,T),0); self.assertEqual(len(s.calls),1)
    def test_update_uses_same_row(self):
        c=self.assigned(); s=MemorySheet(); sync_once(self.db,s,T); acknowledge(self.db,c,"T1",later(1)); sync_once(self.db,s,later(1)); self.assertEqual(set(s.rows),{2}); self.assertIn("ACKNOWLEDGED",s.rows[2])
