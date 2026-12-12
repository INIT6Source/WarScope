from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import urllib.parse
import base64, json, urllib.request, urllib.error, threading, secrets, hashlib

try:
    import keyring
except ImportError:
    keyring = None

SERVICE = 'WarScope.WiGLE'
ACCOUNT = 'credentials' 
LOCK = threading.RLock()
ORIGINS = ('http://127.0.0.1:8765', 'http://localhost:8765')
ENDPOINT = 'https://api.wigle.net/api/v2/file/transactions'

class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message); self.status = status

def keyring_call(method, *args):
    if keyring is None:
        raise ApiError('Install keyring using python -m pip install -r requirements.txt. One-time credentials remain available.', 503)
    try:
        return getattr(keyring, method)(SERVICE, ACCOUNT, *args)
    except Exception:
        raise ApiError('System keyring unavailable or locked. Configure or unlock it, or use one-time credentials.', 503) from None

def saved_record():
    raw = keyring_call('get_password')
    if raw is None:
        return None
    try:
        d = json.loads(raw)
        if not all(isinstance(d[k], str) and d[k] for k in ('name', 'token')):
            raise ValueError()
        return d['name'], d['token']
    except (ValueError, TypeError, KeyError):
        raise ApiError('Saved credentials are invalid. Save your credentials again.', 500) from None

def save_credentials(name, token):
    with LOCK:
        keyring_call('set_password', json.dumps({'name': name, 'token': token}))
        if saved_record() != (name, token):
            raise ApiError('System keyring did not retain credentials. Use one-time credentials.', 503)

def load_credentials():
    with LOCK:
        record = saved_record()
        if record is None:
            raise ApiError('No saved credentials. Enter your WiGLE API Name and API Token.')
        return record

def forget_credentials():
    with LOCK:
        if keyring_call('get_password') is not None:
            keyring_call('delete_password')
        if keyring_call('get_password') is not None:
            raise ApiError('System keyring did not remove credentials.', 503)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs): return None

def retrieve(name, token, offset=0, count=100):
    auth = base64.b64encode(f'{name}:{token}'.encode('utf-8')).decode('ascii')
    req = urllib.request.Request(ENDPOINT + "?" + urllib.parse.urlencode({"pagestart": offset, "pageend": count}), headers={'Authorization':'Basic '+auth,'Accept':'application/json'}, method='GET')
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect()).open(req, timeout=30) as response:
            result = json.load(response)
        if isinstance(result, dict) and result.get('success') is False:
            raise ApiError('WiGLE reported an unsuccessful request. Check credentials and account access.', 502)
        return result
    except urllib.error.HTTPError as e:
        msg = {401:'WiGLE rejected the API Name or API Token (HTTP 401).',403:'WiGLE denied access (HTTP 403). Check account permissions.',429:'WiGLE rate limit reached (HTTP 429). Try again later.'}.get(e.code, f'WiGLE returned HTTP {e.code}.')
        raise ApiError(msg, 502) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ApiError('Could not reach WiGLE. Check Internet access, DNS, TLS or proxy settings.', 502) from None
    except (ValueError, UnicodeError):
        raise ApiError('WiGLE returned an invalid JSON response.', 502) from None


def retrieve_history(name, token, offset=0, limit=500):
    if type(offset) is not int or offset < 0 or type(limit) is not int or not 0 <= limit <= 100000:
        raise ApiError('Invalid upload range (count 0–100000; 0 means all).')
    records, seen = [], set()
    pages = 0
    while True:
        count = min(100, limit - len(records)) if limit else 100
        if not count: break
        data = retrieve(name, token, offset, count)
        pages += 1
        page = data if isinstance(data, list) else next((data[k] for k in ('results','transactions','translogs','transLogs','data') if isinstance(data, dict) and isinstance(data.get(k), list)), None)
        if page is None: raise ApiError('Unrecognized WiGLE transaction list.', 502)
        if not page: break
        added = 0
        for row in page:
            if not isinstance(row, dict): raise ApiError('Invalid WiGLE transaction.', 502)
            ident = next((str(row[k]) for k in ('transid','transactionId','id') if row.get(k) is not None), None)
            if ident is None: raise ApiError('Missing WiGLE transaction ID.', 502)
            if ident not in seen:
                seen.add(ident); records.append(row); added += 1
        if not added: raise ApiError('WiGLE repeated a page; pagination stopped. Previous dashboard retained.', 502)
        offset += len(page)
        if limit and len(records) >= limit: break
        if len(page) < count: break
    return {'results': records[:limit] if limit else records, 'pages': pages, 'nextOffset': offset}

BUILD = hashlib.sha256(Path(__file__).with_name("index.html").read_bytes()).hexdigest()[:16]
LAUNCH = secrets.token_hex(8)
DASHBOARD = f"/dashboard-0.7.8-{BUILD}-{LAUNCH}.html"

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(Path(__file__).parent),**kwargs)
    def end_headers(self):
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()
    def do_GET(self):
        if self.headers.get('Host') not in ('127.0.0.1:8765','localhost:8765'): self.send_error(403); return
        if self.path == '/api/credentials':
            try:
                with LOCK: saved = saved_record() is not None
                self.reply(200, {'saved': saved})
            except ApiError as e: self.reply(e.status, {'error': str(e)})
            return
        if self.path == '/api/version': self.reply(200, {'version':'0.7.8','build':BUILD}); return
        if self.path in ('/','/index.html'):
            self.send_response(302); self.send_header('Location', DASHBOARD); self.send_header('Content-Length','0'); self.end_headers(); return
        if self.path != DASHBOARD: self.send_error(404); return
        body = Path(__file__).with_name('index.html').read_bytes()
        self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        if self.path not in ('/api/uploads','/api/test','/api/credentials','/api/credentials/forget'): self.send_error(404); return
        try:
            if self.headers.get('Origin') not in ORIGINS or self.headers.get('Host') not in ('127.0.0.1:8765','localhost:8765'): raise ApiError('Open the dashboard at http://127.0.0.1:8765.',403)
            length=int(self.headers.get('Content-Length','0'))
            if not 0 < length <= 8192: raise ApiError('Invalid request size')
            data=json.loads(self.rfile.read(length))
            if not isinstance(data,dict): raise ApiError('Invalid request body')
            if self.path == '/api/credentials/forget':
                forget_credentials()
                self.reply(200,{'saved':False}); return
            name,token=data.get('name',''),data.get('token','')
            if not isinstance(name,str) or not isinstance(token,str): raise ApiError('Invalid credential format')
            name,token=name.strip(),token.strip()
            if self.path != '/api/credentials' and not name and not token: name,token=load_credentials()
            if not name or not token: raise ApiError('Both WiGLE API Name and API Token are required.')
            if ':' in name: raise ApiError('Enter the API Name, not the combined encoded credentials.')
            if self.path == '/api/credentials':
                save_credentials(name,token); self.reply(200,{'saved':True}); return
            result=retrieve(name,token,0,1) if self.path == "/api/test" else retrieve_history(name,token,data.get("offset",0),data.get("limit",500))
            self.reply(200,{'success':True} if self.path == '/api/test' else result)
        except ApiError as e: self.reply(e.status,{'error':str(e)})
        except (ValueError, TypeError): self.reply(400,{'error':'Invalid request data.'})
        except OSError: self.reply(500,{'error':'Local file operation failed. Check permissions.'})
        except Exception: self.reply(500,{'error':'Unexpected local server error.'})
    def reply(self,status,data):
        body=json.dumps(data).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)

if __name__ == '__main__':
    try:
        server = ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    except OSError as exc:
        raise SystemExit(f'Cannot start WarScope v0.7.8: {exc}. Close the old WarScope server and retry.')
    print(f'WarScope v0.7.8: http://127.0.0.1:8765{DASHBOARD} | {Path(__file__).resolve().parent}',flush=True)
    import webbrowser
    threading.Timer(0.5, lambda: webbrowser.open('http://127.0.0.1:8765'+DASHBOARD)).start()
    server.serve_forever()
