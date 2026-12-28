"""Local-only SGWorks demo web server. Python standard library."""
import argparse,json,sqlite3
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit
from simulator import Simulator

ROOT=Path(__file__).resolve().parent
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def respond(self,code,data,mime='application/json; charset=utf-8'):
        if isinstance(data,dict): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff'); self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'")
        self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=='/api/state':
            self.respond(200,self.server.sim.state()); return
        assets={'/':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8')}
        if path not in assets: self.respond(404,{'error':'Not found'}); return
        name,mime=assets[path]; self.respond(200,(ROOT/'static'/name).read_bytes(),mime)
    def do_POST(self):
        if self.path!='/api/action': self.respond(404,{'error':'Not found'}); return
        host=self.headers.get('Host','')
        if host not in (f'localhost:{self.server.server_port}',f'127.0.0.1:{self.server.server_port}'):
            self.respond(403,{'error':'Local host required'}); return
        if self.headers.get('Origin') not in (None,f'http://{host}'):
            self.respond(403,{'error':'Cross-origin request rejected'}); return
        if self.headers.get_content_type()!='application/json':
            self.respond(415,{'error':'JSON required'}); return
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 1<=n<=32768: raise ValueError('Invalid request size')
            body=json.loads(self.rfile.read(n))
            self.respond(200,self.server.sim.action(body['op'],body.get('payload',{})))
        except (ValueError,KeyError,TypeError,AttributeError,PermissionError,sqlite3.IntegrityError) as e:
            self.respond(400,{'error':str(e)})
def make_server(path,port=8000):
    server=HTTPServer(('127.0.0.1',port),Handler)
    server.sim=Simulator(path)
    return server
def main():
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,default=8000); p.add_argument('--db',default=str(ROOT/'sgworks_sim.db')); args=p.parse_args()
    server=make_server(args.db,args.port)
    print(f'SGWorks v0.8 | http://localhost:{server.server_port} | Ctrl+C to stop',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.sim.close(); server.server_close()
if __name__=='__main__': main()
