"""Persistent, synthetic local operations simulator for the v0.7 engine."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json, uuid
from core import connect, transaction, stamp, parse, register_case, get_case, CATEGORIES
from workforce import add_staff, add_shift, scheduled, available
from attendance import check_in, check_out
from dispatch import dispatch_case, acknowledge, ROUTING
from lifecycle import report_resolution, confirm_closure
from followup import scan, Thresholds
from sync import sync_once, FIELDS

IST=timezone(timedelta(hours=5,minutes=30))
START=datetime(2026,12,28,8,tzinfo=IST)
STAFF=[('TECH-01','Technician 1','technician'),('TECH-02','Technician 2','technician'),('TECH-03','Technician 3','technician'),
       ('SEC-01','Security 1','security'),('SEC-02','Security 2','security'),('SEC-03','Security 3','security'),
       ('HK-01','Housekeeping 1','housekeeping'),('HK-02','Housekeeping 2','housekeeping'),('HK-03','Housekeeping 3','housekeeping'),
       ('GARD-01','Gardener 1','gardening')]
SCENARIOS=[
 {'category':'water','location':'Block A • sump','description':'Kitchen water supply pressure is low','reporter':'Resident A-401'},
 {'category':'electricity','location':'Generator room','description':'Generator low diesel warning','reporter':'Security desk'},
 {'category':'housekeeping','location':'Ground floor lobby','description':'Water spill near the entrance','reporter':'Resident B-203'},
 {'category':'parking','location':'Basement parking','description':'Vehicle obstructing designated parking bay','reporter':'Resident A-102'},
 {'category':'gardening','location':'Central garden','description':'Irrigation line needs inspection','reporter':'Resident C-301'},
 {'category':'lift','location':'Block B lift lobby','description':'Lift malfunction reported; escalate manually if safety critical','reporter':'Resident B-602'},
]
class SimSheet:
    def __init__(self, db, mode='normal'): self.db=db; self.mode=mode
    def batch_write(self, rows, *, value_input_option):
        if value_input_option!='RAW': raise ValueError('RAW required')
        if self.mode=='offline': raise OSError('Simulated connection unavailable')
        with transaction(self.db):
            for row,values in rows:
                self.db.execute('INSERT INTO sim_sheet(row_number,data) VALUES(?,?) ON CONFLICT(row_number) DO UPDATE SET data=excluded.data',(row,json.dumps(values)))
        if self.mode=='lost_response': raise TimeoutError('Simulated lost response after remote write')
class Simulator:
    def __init__(self,path):
        self.db=connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS sim_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sim_sheet(row_number INTEGER PRIMARY KEY,data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sim_log(id INTEGER PRIMARY KEY,at TEXT NOT NULL,kind TEXT NOT NULL,detail TEXT NOT NULL);
        """)
        if not self.db.execute("SELECT 1 FROM sim_meta WHERE key='clock'").fetchone(): self.seed()
    def close(self): self.db.close()
    def now(self): return parse(self.db.execute("SELECT value FROM sim_meta WHERE key='clock'").fetchone()[0]).astimezone(IST)
    def log(self,kind,detail):
        self.db.execute("INSERT INTO sim_log(at,kind,detail) VALUES(?,?,?)",(stamp(self.now()),kind,detail))
    def seed(self):
        self.db.execute("INSERT INTO sim_meta VALUES('clock',?)",(stamp(START),))
        for sid,name,cat in STAFF: add_staff(self.db,sid,name,cat)
        self.ensure_roster(START)
        self.log('SYSTEM','Synthetic roster initialized. No staff checked in.')
    def ensure_roster(self,now):
        # Repeat a daily roster; keep next day ready for overnight/clock advances.
        day=now.replace(hour=8,minute=0,second=0,microsecond=0)
        if now.hour<8: day-=timedelta(days=1)
        for offset in (0,1):
            start=day+timedelta(days=offset)
            for sid,_,cat in STAFF:
                slot=0 if cat=='gardening' else int(sid[-1])-1
                s=start+timedelta(hours=slot*8); e=s+timedelta(hours=8)
                if not self.db.execute("SELECT 1 FROM shifts WHERE staff_id=? AND start_at=? AND end_at=?",(sid,stamp(s),stamp(e))).fetchone(): add_shift(self.db,sid,s,e)
    def auto_dispatch(self):
        for row in self.db.execute("SELECT id FROM cases WHERE status='OPEN' ORDER BY id").fetchall():
            cid=row['id']; sid=dispatch_case(self.db,cid,'Simulator manager',self.now())
            if sid: self.log('DISPATCH',f'Case #{cid} assigned to {sid}')
    def scan(self):
        new=scan(self.db,self.now())
        for cid,kind in new: self.log('REMINDER',f'Case #{cid}: {kind}')
        return new
    def action(self,op,p):
        now=self.now()
        if op=='register':
            cid=register_case(self.db,event_id=p.get('event_id') or str(uuid.uuid4()),reporter=p['reporter'],category=p['category'],location=p['location'],description=p['description'],now=now)
            self.log('INTAKE',f'Case #{cid} received'); self.auto_dispatch()
        elif op=='scenario':
            idx=p['index']
            if not isinstance(idx,int) or isinstance(idx,bool) or not 0<=idx<len(SCENARIOS): raise ValueError('Invalid scenario')
            return self.action('register',dict(SCENARIOS[idx],event_id=p.get('event_id')))
        elif op=='checkin':
            check_in(self.db,int(p['shift_id']),p['staff_id'],'Simulator manager',now)
            self.log('ATTENDANCE',f"{p['staff_id']} checked in"); self.auto_dispatch()
        elif op=='checkout':
            shift_id=int(p['shift_id'])
            a=self.db.execute("SELECT * FROM attendance WHERE shift_id=?",(shift_id,)).fetchone()
            if not a: raise ValueError('No attendance record')
            if self.db.execute("SELECT 1 FROM cases WHERE assigned_to=? AND status!='CLOSED'",(a['actual_staff_id'],)).fetchone(): raise ValueError('Close the active assignment before checkout; reassignment is not implemented.')
            check_out(self.db,shift_id,'Simulator manager',now); self.log('ATTENDANCE',f"{a['actual_staff_id']} checked out")
        elif op=='dispatch':
            self.auto_dispatch()
        elif op=='ack':
            cid=int(p['case_id']); acknowledge(self.db,cid,p['staff_id'],now); self.log('ACK',f'Case #{cid} acknowledged')
        elif op=='resolve':
            cid=int(p['case_id']); report_resolution(self.db,cid,p['staff_id'],p['description'],now); self.log('RESOLUTION',f'Case #{cid} awaiting manager')
        elif op=='close':
            cid=int(p['case_id']); confirm_closure(self.db,cid,'Simulator manager',now); self.log('CLOSURE',f'Case #{cid} closed'); self.auto_dispatch()
        elif op=='advance':
            minutes=p['minutes']
            if not isinstance(minutes,int) or isinstance(minutes,bool) or not 1<=minutes<=1440: raise ValueError('Advance 1–1440 minutes')
            new=now+timedelta(minutes=minutes)
            self.ensure_roster(new)
            self.db.execute("UPDATE sim_meta SET value=? WHERE key='clock'",(stamp(new),))
            self.log('CLOCK',f'Advanced {minutes} minutes'); self.scan(); self.auto_dispatch()
        elif op=='scan': self.scan()
        elif op=='sync':
            mode=p.get('mode','normal')
            if mode not in ('normal','offline','lost_response'): raise ValueError('Invalid sync mode')
            n=sync_once(self.db,SimSheet(self.db,mode),now)
            self.log('SYNC',f'{mode}: {n} case snapshots confirmed')
        elif op=='reset':
            raise ValueError('Reset requires a new simulator database; see README.')
        else: raise ValueError('Unknown action')
        return self.state()
    def state(self):
        now=self.now()
        def allrows(sql,args=()): return [dict(r) for r in self.db.execute(sql,args)]
        cases=allrows("SELECT * FROM cases ORDER BY id DESC")
        duties=scheduled(self.db,now); on=available(self.db,now)
        attendance=allrows("""SELECT a.*,s.start_at,s.end_at,w.name,w.category FROM attendance a JOIN shifts s ON s.id=a.shift_id JOIN staff w ON w.id=a.actual_staff_id ORDER BY s.start_at DESC""")
        queue=allrows("SELECT * FROM sync_queue ORDER BY sheet_row")
        reminders=allrows("SELECT * FROM reminders ORDER BY id DESC")
        for r in reminders:
            c=next(c for c in cases if c['id']==r['case_id'])
            r['active']=r['kind'] in {'ASSIGNED':['ACK_OVERDUE','RESOLUTION_OVERDUE'],'ACKNOWLEDGED':['RESOLUTION_OVERDUE'],'MANAGER_PENDING':['MANAGER_CONFIRMATION_OVERDUE']}.get(c['status'],[])
        return dict(clock=now.isoformat(),cases=cases,duties=duties,available=on,attendance=attendance,
          staff=allrows("SELECT * FROM staff ORDER BY category,id"),queue=queue,reminders=reminders,
          audit=allrows("SELECT * FROM audit ORDER BY id DESC LIMIT 100"),logs=allrows("SELECT * FROM sim_log ORDER BY id DESC LIMIT 100"),
          sheet=[dict(row_number=r['row_number'],values=json.loads(r['data'])) for r in self.db.execute("SELECT * FROM sim_sheet ORDER BY row_number")],
          fields=FIELDS,scenarios=SCENARIOS,categories=sorted(CATEGORIES))
