import tempfile,unittest,threading,urllib.request,json,urllib.error
from pathlib import Path
from app import make_server
class WebTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        # Create/use sqlite in the same server thread.
        self.ready=threading.Event()
        def run():
            self.server=make_server(Path(self.tmp.name)/'web.db',0); self.ready.set()
            self.server.serve_forever(); self.server.sim.close(); self.server.server_close()
        self.thread=threading.Thread(target=run); self.thread.start(); self.ready.wait(5)
        self.url=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):
        self.server.shutdown(); self.thread.join(); self.tmp.cleanup()
    def get(self,path):
        with urllib.request.urlopen(self.url+path,timeout=5) as r: return r.read()
    def post(self,op,payload,origin=None):
        headers={'Content-Type':'application/json'}
        if origin: headers['Origin']=origin
        req=urllib.request.Request(self.url+'/api/action',json.dumps(dict(op=op,payload=payload)).encode(),headers)
        with urllib.request.urlopen(req,timeout=5) as r: return json.load(r)
    def test_assets_and_state(self):
        self.assertIn(b'Command Centre',self.get('/')); self.assertIn(b'SGWorks Home',self.get('/')); self.assertIn(b'> Home</button>',self.get('/')); self.assertIn(b'--green',self.get('/style.css')); self.assertIn(b'function render',self.get('/app.js')); self.assertEqual(len(json.loads(self.get('/api/state'))['staff']),10)
    def test_api_intake(self):
        self.assertEqual(self.post('scenario',{'index':0})['cases'][0]['status'],'OPEN')
    def test_invalid_action(self):
        with self.assertRaises(urllib.error.HTTPError) as c: self.post('unknown',{})
        self.assertEqual(c.exception.code,400)
    def test_cross_origin_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as c: self.post('scenario',{'index':0},'https://example.com')
        self.assertEqual(c.exception.code,403)
