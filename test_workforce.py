from test_support import *
from workforce import *
from attendance import check_out
class WorkforceTests(Base):
    def test_scheduled(self):
        self.staff(checked=False); self.assertEqual(scheduled(self.db,T)[0]["staff_id"],"T1")
    def test_roster_not_attendance(self):
        self.staff(checked=False); self.assertEqual(available(self.db,T),[])
    def test_confirmed_attendance(self):
        self.staff(); self.assertEqual(available(self.db,T)[0]["staff_id"],"T1")
    def test_before_shift(self):
        self.staff(checked=False,start=later(1)); self.assertEqual(scheduled(self.db,T),[])
    def test_shift_end_exclusive(self):
        self.staff(); self.assertEqual(scheduled(self.db,later(480)),[])
    def test_overnight(self):
        start=T.replace(hour=22); end=start+timedelta(hours=8)
        self.staff(checked=False,start=start,end=end)
        self.assertEqual(len(scheduled(self.db,start+timedelta(hours=5))),1)
    def test_invalid_interval(self):
        add_staff(self.db,"T1","A","technician")
        with self.assertRaises(ValueError): add_shift(self.db,"T1",T,T)
    def test_naive_time(self):
        add_staff(self.db,"T1","A","technician")
        with self.assertRaises(ValueError): add_shift(self.db,"T1",T.replace(tzinfo=None),later(1))
    def test_category_filter(self):
        self.staff("S1","security"); self.assertEqual(available(self.db,T,"technician"),[])
    def test_inactive_staff(self):
        self.staff(); self.db.execute("UPDATE staff SET active=0"); self.assertEqual(available(self.db,T),[])
    def test_checkout_removes_availability(self):
        s=self.staff(); check_out(self.db,s,"manager",later(1)); self.assertEqual(available(self.db,later(1)),[])
    def test_overlapping_shifts(self):
        self.staff(checked=False)
        with self.assertRaises(ValueError): add_shift(self.db,"T1",later(5),later(10))
