import unittest
from api.hosted import replay,MAX_ACTIONS,validate_action
class HostedTests(unittest.TestCase):
    def test_fresh_session(self):
        s=replay([]);self.assertTrue(s['hosted']);self.assertEqual(s['cases'],[])
    def test_isolation_and_reload(self):
        a={'op':'scenario','payload':{'index':0,'event_id':'demo-1'}}
        s=replay([],a);self.assertEqual(len(s['cases']),1)
        self.assertEqual(replay([])['cases'],[])
        self.assertEqual(replay([a])['cases'],s['cases'])
    def test_dispatch_replay(self):
        s=replay([]); shift=next(d['shift_id'] for d in s['duties'] if d['staff_id']=='TECH-01')
        h=[{'op':'scenario','payload':{'index':0,'event_id':'demo-1'}},{'op':'checkin','payload':{'shift_id':shift,'staff_id':'TECH-01'}}]
        self.assertEqual(replay(h)['cases'][0]['assigned_to'],'TECH-01')
        self.assertEqual(replay(h,{'op':'advance','payload':{'minutes':15}})['reminders'][0]['kind'],'ACK_OVERDUE')
    def test_reject_unbounded_history(self):
        with self.assertRaises(ValueError):replay([{}]*(MAX_ACTIONS+1))
    def test_requires_stable_id(self):
        with self.assertRaises(ValueError):validate_action({'op':'scenario','payload':{'index':0}})
