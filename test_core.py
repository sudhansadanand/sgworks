from test_support import *
class CoreTests(Base):
    def test_register(self):
        c=self.case(); self.assertEqual(get_case(self.db,c)["status"],"OPEN")
    def test_replay_is_idempotent(self):
        self.assertEqual(self.case(),self.case()); self.assertEqual(self.db.execute("SELECT count(*) FROM cases").fetchone()[0],1)
    def test_conflicting_event(self):
        self.case()
        with self.assertRaises(ValueError): self.case(description="Different")
    def test_permissions(self):
        with self.assertRaises(PermissionError): self.case(role="guest")
    def test_required_field(self):
        with self.assertRaises(ValueError): self.case(location=" ")
    def test_category(self):
        with self.assertRaises(ValueError): self.case(category="unknown")
    def test_audit(self):
        c=self.case(); self.assertEqual(tuple(self.db.execute("SELECT case_id,actor,action FROM audit").fetchone()),(c,"resident1","REGISTER"))
    def test_persistence_and_outbox(self):
        c=self.case(); self.restart(); self.assertEqual(get_case(self.db,c)["description"],"Leak"); self.assertEqual(self.db.execute("SELECT sheet_row FROM sync_queue").fetchone()[0],2)
