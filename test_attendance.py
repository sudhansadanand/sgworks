from test_support import *
from attendance import *
from workforce import available
class AttendanceTests(Base):
    def test_persistent_checkin(self):
        self.staff(); self.restart(); self.assertEqual(len(available(self.db,T)),1)
    def test_persistent_checkout(self):
        s=self.staff(); check_out(self.db,s,"mgr",later(1)); self.restart(); self.assertEqual(available(self.db,later(2)),[])
    def test_double_checkin(self):
        s=self.staff()
        with self.assertRaises(ValueError): check_in(self.db,s,"T1","mgr",T)
    def test_early_checkin(self):
        s=self.staff(checked=False,start=later(10))
        with self.assertRaises(ValueError): check_in(self.db,s,"T1","mgr",T)
    def test_late_checkin(self):
        s=self.staff(checked=False)
        with self.assertRaises(ValueError): check_in(self.db,s,"T1","mgr",later(480))
    def test_unverified_checkin(self):
        s=self.staff(checked=False)
        with self.assertRaises(PermissionError): check_in(self.db,s,"T1","resident",T,role="resident")
    def test_replacement(self):
        s=self.staff(checked=False); add_staff(self.db,"T2","Replacement","technician"); check_in(self.db,s,"T2","mgr",T); self.assertEqual(available(self.db,T)[0]["staff_id"],"T2")
    def test_replacement_category_mismatch(self):
        s=self.staff(checked=False); add_staff(self.db,"S1","Replacement","security")
        with self.assertRaises(ValueError): check_in(self.db,s,"S1","mgr",T)
    def test_invalid_checkout(self):
        s=self.staff()
        with self.assertRaises(ValueError): check_out(self.db,s,"mgr",later(-1))
