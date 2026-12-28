from test_support import *
from workforce import available
class LifecycleTests(Base):
    def test_resolution(self):
        c=self.resolved(); self.assertEqual(get_case(self.db,c)["status"],"MANAGER_PENDING")
    def test_retains_reservation(self):
        self.resolved(); self.assertEqual(available(self.db,later(3)),[])
    def test_manager_closure(self):
        c=self.closed(); self.assertEqual(get_case(self.db,c)["status"],"CLOSED")
    def test_releases_staff(self):
        self.closed(); self.assertEqual(available(self.db,later(3))[0]["staff_id"],"T1")
    def test_unacknowledged_cannot_resolve(self):
        c=self.assigned()
        with self.assertRaises(ValueError): report_resolution(self.db,c,"T1","Done",later(2))
    def test_wrong_person_cannot_resolve(self):
        c=self.acked()
        with self.assertRaises(PermissionError): report_resolution(self.db,c,"T2","Done",later(2))
    def test_nonmanager_cannot_close(self):
        c=self.resolved()
        with self.assertRaises(PermissionError): confirm_closure(self.db,c,"resident",later(3),role="resident")
    def test_persistence_and_audit(self):
        c=self.closed(); self.restart(); self.assertEqual(get_case(self.db,c)["resolution"],"Fixed leak"); self.assertEqual([r[0] for r in self.db.execute("SELECT action FROM audit ORDER BY id")],["REGISTER","DISPATCH","ACKNOWLEDGE","RESOLUTION_REPORT","MANAGER_CONFIRM_CLOSE"])
