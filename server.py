"""Local-only demo server. No files uploaded to external services."""
from __future__ import annotations
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import base64, json, os, html, time
from core.analyzer import analyze
from core.readers import read_document, MAX_BYTES
from core.llm import enrich_report

ROOT=Path(__file__).resolve().parent
MIMES={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.svg':'image/svg+xml','.png':'image/png'}

class Handler(BaseHTTPRequestHandler):
    def _send(self,body:bytes,status=200,content_type='application/json; charset=utf-8'):
        self.send_response(status)
        self.send_header('Content-Type',content_type)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers();self.wfile.write(body)
    def _json(self,obj,status=200):self._send(json.dumps(obj,ensure_ascii=False).encode('utf-8'),status)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/api/health':return self._json({'ok':True,'project':'OrgLens AI','mode':'local','version':'1.0'})
        if path=='/api/samples':
            return self._json({'before':{'name':'BEFORE_restructure.txt','text':(ROOT/'samples/BEFORE_restructure.txt').read_text(encoding='utf8')},
              'after':{'name':'AFTER_restructure.txt','text':(ROOT/'samples/AFTER_restructure.txt').read_text(encoding='utf8')}})
        if path=='/':path='/index.html'
        if not path.startswith('/static/') and path!='/index.html':return self._json({'error':'Not found'},404)
        file=(ROOT / path.lstrip('/')).resolve()
        if not file.is_file() or not file.is_relative_to(ROOT):return self._json({'error':'Not found'},404)
        self._send(file.read_bytes(),200,MIMES.get(file.suffix,'application/octet-stream'))
    def do_POST(self):
        if urlparse(self.path).path!='/api/analyze':return self._json({'error':'Not found'},404)
        try:
            length=int(self.headers.get('Content-Length','0'))
            if length<2 or length>2*MAX_BYTES*1.4+50000:raise ValueError('Request too large or empty')
            payload=json.loads(self.rfile.read(length))
            results=[]
            for side in ('before','after'):
                item=payload.get(side)
                if not isinstance(item,dict):raise ValueError(f'{side} file is required')
                name=str(item.get('name',''))[:150]
                b64=item.get('base64','')
                if not isinstance(b64,str):raise ValueError('Invalid upload')
                try:blob=base64.b64decode(b64,validate=True)
                except Exception:raise ValueError('Invalid base64 file')
                text=read_document(name,blob)
                if len(text)>500000:raise ValueError('Extracted text exceeds 500,000 characters')
                results.append((name,text))
            start=time.perf_counter()
            report=analyze(results[0][0],results[0][1],results[1][0],results[1][1])
            if payload.get('use_llm') is True:
                report=enrich_report(report)
            else:
                report['llm_status']='Local LLM disabled; heuristic analysis used.'
            report['latency_ms']=round((time.perf_counter()-start)*1000,1)
            return self._json(report)
        except (ValueError,KeyError,UnicodeError,json.JSONDecodeError) as exc:
            return self._json({'error':str(exc)},400)
        except Exception as exc:
            print('Unexpected analysis error:',repr(exc))
            return self._json({'error':'Internal analysis error'},500)

def main():
    port=int(os.environ.get('PORT','8000'))
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    print('\n  ORGLENS AI  |  Kazakhtelecom Organizational Analysis MVP')
    print(f'  Open: http://127.0.0.1:{port}')
    print('  Sample comparison: click "Load demo documents" in the website')
    print('  CTRL+C to stop. No files are sent to third-party services.\n')
    try:server.serve_forever()
    except KeyboardInterrupt:print('\nServer stopped.')
    finally:server.server_close()
if __name__=='__main__':main()
