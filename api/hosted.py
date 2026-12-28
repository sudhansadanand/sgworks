"""Serverless demo adapter. Replay validated actions into an isolated SQLite DB.
No server-side user state; browser stores only its synthetic action journal.
"""
import json, sqlite3, sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler
# Vercel bundles the root modules alongside this API entrypoint.
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from simulator import Simulator

MAX_ACTIONS=200
MAX_BODY=128_000
OPS={'register','scenario','checkin','checkout','dispatch','ack','resolve','close','advance','scan','sync'}
def validate_action(action):
    if not isinstance(action,dict) or action.get('op') not in OPS:
        raise ValueError('Unrecognized demo action')
    payload=action.get('payload',{})
    if not isinstance(payload,dict) or len(json.dumps(payload))>8000:
        raise ValueError('Invalid action payload')
    if action['op'] in ('register','scenario'):
        event_id=payload.get('event_id')
        if not isinstance(event_id,str) or not 1<=len(event_id)<=128:
            raise ValueError('A stable event ID is required')
    return action['op'],payload

def replay(history, action=None):
    if not isinstance(history,list) or len(history)+(action is not None)>MAX_ACTIONS:
        raise ValueError('Demo history limit reached. Start a fresh demo.')
    sim=Simulator(':memory:')
    try:
        for event in history:
            op,payload=validate_action(event)
            sim.action(op,payload)
        if action is not None:
            op,payload=validate_action(action)
            sim.action(op,payload)
        return dict(sim.state(),hosted=True,history_count=len(history)+(action is not None),history_limit=MAX_ACTIONS)
    finally:
        sim.close()

class handler(BaseHTTPRequestHandler):
    def respond(self,status,body):
        raw=json.dumps(body,ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(raw)
    def do_GET(self):
        self.respond(200,replay([]))
    def do_POST(self):
        if self.headers.get_content_type()!='application/json':
            self.respond(415,{'error':'JSON required'});return
        origin=self.headers.get('Origin')
        host=self.headers.get('Host')
        if origin and origin not in (f'https://{host}',f'http://{host}'):
            self.respond(403,{'error':'Cross-origin request rejected'});return
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 1<=size<=MAX_BODY: raise ValueError('Request exceeds demo size limit')
            body=json.loads(self.rfile.read(size))
            if not isinstance(body,dict): raise ValueError('Expected an object')
            self.respond(200,replay(body.get('history',[]),body.get('action')))
        except (ValueError,KeyError,TypeError,AttributeError,PermissionError,sqlite3.IntegrityError,OverflowError) as e:
            self.respond(400,{'error':str(e)})
