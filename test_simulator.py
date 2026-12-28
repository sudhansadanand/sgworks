import tempfile,unittest
from pathlib import Path
from simulator import Simulator
class SimulatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'sim.db'; self.s=Simulator(self.path)
    def tearDown(self): self.s.close(); self.tmp.cleanup()
    def state(self): return self.s.state()
    def act(self,op,**p): return self.s.action(op,p)
    def checkin(self,staff='TECH-01'):
        d=next(x for x in self.state()['duties'] if x['staff_id']==staff)
        return self.act('checkin',shift_id=d['shift_id'],staff_id=staff)
    def scenario(self,i=0): return self.act('scenario',index=i)
    def test_synthetic_roster(self):
        self.assertEqual(len(self.state()['staff']),10); self.assertEqual(len(self.state()['duties']),4); self.assertEqual(self.state()['available'],[])
    def test_pending_then_auto_dispatch(self):
        self.assertEqual(self.scenario()['cases'][0]['status'],'OPEN')
        self.assertEqual(self.checkin()['cases'][0]['assigned_to'],'TECH-01')
    def test_intake_auto_dispatch(self):
        self.checkin(); self.assertEqual(self.scenario()['cases'][0]['status'],'ASSIGNED')
    def test_second_waits_and_released_on_close(self):
        self.checkin(); self.scenario(); self.scenario(1)
        self.assertEqual(self.state()['cases'][0]['status'],'OPEN')
        self.act('ack',case_id=1,staff_id='TECH-01'); self.act('resolve',case_id=1,staff_id='TECH-01',description='Fixed')
        self.assertEqual(self.state()['available'],[])
        self.assertEqual(self.act('close',case_id=1)['cases'][0]['status'],'ASSIGNED')
    def test_virtual_clock_ack_reminder(self):
        self.checkin(); self.scenario(); self.act('advance',minutes=15)
        self.assertEqual(self.state()['reminders'][0]['kind'],'ACK_OVERDUE')
        self.act('scan'); self.assertEqual(len(self.state()['reminders']),1)
    def test_virtual_resolution_and_manager_reminders(self):
        self.checkin(); self.scenario(); self.act('ack',case_id=1,staff_id='TECH-01')
        self.act('advance',minutes=120)
        self.assertEqual(self.state()['reminders'][0]['kind'],'RESOLUTION_OVERDUE')
        self.act('resolve',case_id=1,staff_id='TECH-01',description='Fixed'); self.act('advance',minutes=60)
        self.assertEqual(self.state()['reminders'][0]['kind'],'MANAGER_CONFIRMATION_OVERDUE')
        self.act('close',case_id=1); self.assertFalse(any(r['active'] for r in self.state()['reminders']))
    def test_persistent_clock_and_cases(self):
        self.checkin(); self.scenario(); self.act('advance',minutes=15); clock=self.state()['clock']; self.s.close(); self.s=Simulator(self.path)
        self.assertEqual(self.state()['clock'],clock); self.assertEqual(len(self.state()['cases']),1); self.assertEqual(len(self.state()['reminders']),1)
    def test_mock_lost_response_and_retry(self):
        self.scenario(); st=self.act('sync',mode='lost_response')
        self.assertEqual(len(st['sheet']),1); self.assertEqual(st['queue'][0]['synced_revision'],0)
        self.act('advance',minutes=1); st=self.act('sync',mode='normal')
        self.assertEqual(len(st['sheet']),1); self.assertEqual(st['queue'][0]['synced_revision'],st['queue'][0]['revision'])
    def test_mock_offline(self):
        self.scenario(); st=self.act('sync',mode='offline'); self.assertEqual(st['sheet'],[]); self.assertEqual(st['queue'][0]['attempts'],1)
    def test_shift_rotation(self):
        self.checkin(); self.act('advance',minutes=480); self.assertFalse(self.state()['available'])
        self.assertTrue(any(d['staff_id']=='TECH-02' for d in self.state()['duties']))
        self.checkin('TECH-02'); self.assertEqual(self.state()['available'][0]['staff_id'],'TECH-02')
    def test_next_day_roster(self):
        self.act('advance',minutes=1440); self.assertTrue(any(d['staff_id']=='TECH-01' for d in self.state()['duties']))
    def test_checkout_blocks_active_assignment(self):
        self.checkin(); self.scenario(); a=self.state()['attendance'][0]
        with self.assertRaises(ValueError): self.act('checkout',shift_id=a['shift_id'])
    def test_checkout_without_assignment(self):
        self.checkin(); self.act('checkout',shift_id=self.state()['attendance'][0]['shift_id']); self.assertEqual(self.state()['available'],[])
    def test_invalid_advance(self):
        with self.assertRaises(ValueError): self.act('advance',minutes=-15)
    def test_intake_replay(self):
        self.act('scenario',index=0,event_id='same'); self.act('scenario',index=0,event_id='same')
        self.assertEqual(len(self.state()['cases']),1)
