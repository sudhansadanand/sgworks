from test_support import *
from workforce import available
class DispatchTests(Base):
    def test_assign(self):
        c=self.assigned(); self.assertEqual(get_case(self.db,c)["assigned_to"],"T1")
    def test_no_confirmed_staff(self):
        c=self.case(); self.staff(checked=False); self.assertIsNone(dispatch_case(self.db,c,"manager",T)); self.assertEqual(get_case(self.db,c)["status"],"OPEN")
    def test_wrong_category(self):
        c=self.case(); self.staff("S1","security"); self.assertIsNone(dispatch_case(self.db,c,"manager",T))
    def test_deterministic_order(self):
        c=self.case(); self.staff("T2"); self.staff("T1"); self.assertEqual(dispatch_case(self.db,c,"manager",T),"T1")
    def test_active_case_reservation(self):
        self.assigned(); c=self.case("msg2"); self.assertIsNone(dispatch_case(self.db,c,"manager",T))
    def test_persistent_dispatch(self):
        c=self.assigned(); self.restart(); self.assertEqual(get_case(self.db,c)["status"],"ASSIGNED"); self.assertEqual(available(self.db,T),[])
    def test_acknowledge(self):
        c=self.acked(); self.assertEqual(get_case(self.db,c)["status"],"ACKNOWLEDGED")
    def test_wrong_assignee(self):
        c=self.assigned()
        with self.assertRaises(PermissionError): acknowledge(self.db,c,"T2",later(1))
    def test_manager_only_dispatch(self):
        c=self.case()
        with self.assertRaises(PermissionError): dispatch_case(self.db,c,"resident",T,role="resident")
