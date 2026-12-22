from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import urllib.parse
import base64, json, urllib.request, urllib.error, threading, secrets, hashlib, os, sys

if sys.version_info < (3, 9):
    raise SystemExit('WarScope needs Python 3.9 or newer (this is Python %d.%d).' % sys.version_info[:2])

# Keyring and its pure-Python dependencies are bundled in vendor/ (see vendor/README.md),
# so nothing has to be installed. vendor/ goes first so the bundled copy is used even if
# this Python has another keyring installed. If it still can't load, WarScope runs with
# one-time credentials only.
sys.path.insert(0, str(Path(__file__).resolve().with_name('vendor')))
if sys.platform == 'win32':
    # The bundled pywin32-ctypes switches to its cffi backend whenever this Python has cffi
    # installed. If that cffi is unusable (e.g. free-threaded Python sharing site-packages),
    # keyring falls back to the system's pywin32, which can crash the whole process. Hide
    # cffi while the bundled copy loads, so it always uses its own ctypes backend.
    sys.modules['cffi'] = None
    try:
        import win32ctypes.pywin32.win32cred
    except Exception:
        pass
    finally:
        sys.modules.pop('cffi', None)
try:
    import keyring
except Exception:
    keyring = None

SERVICE = 'WarScope.WiGLE'
ACCOUNT = 'credentials' 
LOCK = threading.RLock()
# Port: WARSCOPE_PORT if set, else 8765. Windows often reserves 8765 for WinNAT
# (Hyper-V/WSL/Docker: see `netsh interface ipv4 show excludedportrange protocol=tcp`),
# so __main__ falls back to a fixed 18765. Fixed rather than random, because device
# mappings live in localStorage, which is per origin (host + port).
try:
    PORT = int(os.environ.get('WARSCOPE_PORT', '8765'))
    if not 1 <= PORT <= 65535: raise ValueError()
except ValueError:
    raise SystemExit(f"WARSCOPE_PORT must be a port number from 1 to 65535, not {os.environ.get('WARSCOPE_PORT')!r}.") from None
FALLBACK_PORT = 18765
HOSTS = ORIGINS = ()

def use_port(port):
    global PORT, HOSTS, ORIGINS
    PORT = port
    HOSTS = (f'127.0.0.1:{port}', f'localhost:{port}')
    ORIGINS = tuple('http://' + h for h in HOSTS)

use_port(PORT)
ENDPOINT = 'https://api.wigle.net/api/v2/file/transactions'

class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message); self.status = status

def keyring_call(method, *args):
    if keyring is None:
        raise ApiError('The bundled keyring in the vendor folder could not be loaded; keep the WarScope files together. One-time credentials remain available.', 503)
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

def tls_context():
    # Python from python.org on macOS has no root certificates until its "Install
    # Certificates" step is run, so every HTTPS request to WiGLE fails verification. Only when
    # the default context holds no certificates at all, add the bundled certifi list
    # (vendor/). Windows (which loads its own certificate store) is unaffected.
    import ssl
    ctx = ssl.create_default_context()
    if not ctx.get_ca_certs():
        try:
            import certifi
            ctx.load_verify_locations(certifi.where())
        except Exception:
            pass
    return ctx

TLS = tls_context()

def retrieve(name, token, offset=0, count=100):
    auth = base64.b64encode(f'{name}:{token}'.encode('utf-8')).decode('ascii')
    req = urllib.request.Request(ENDPOINT + "?" + urllib.parse.urlencode({"pagestart": offset, "pageend": count}), headers={'Authorization':'Basic '+auth,'Accept':'application/json'}, method='GET')
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(), urllib.request.HTTPSHandler(context=TLS)).open(req, timeout=30) as response:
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

DASHBOARD_HTML = Path(__file__).with_name("index.html").read_bytes()
DEVICE_SCRIPT = Path(__file__).with_name("devices.js").read_bytes()
BUILD = hashlib.sha256(DASHBOARD_HTML + DEVICE_SCRIPT).hexdigest()[:16]
LAUNCH = secrets.token_hex(8)
DASHBOARD = f"/dashboard-0.7.10-{BUILD}-{LAUNCH}.html"

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(Path(__file__).parent),**kwargs)
    def end_headers(self):
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()
    def do_GET(self):
        if self.headers.get('Host') not in HOSTS: self.send_error(403); return
        if self.path == '/api/credentials':
            try:
                with LOCK: saved = saved_record() is not None
                self.reply(200, {'saved': saved})
            except ApiError as e: self.reply(e.status, {'error': str(e)})
            return
        if self.path == '/api/version': self.reply(200, {'version':'0.7.10','build':BUILD}); return
        if self.path in ('/','/index.html'):
            self.send_response(302); self.send_header('Location', DASHBOARD); self.send_header('Content-Length','0'); self.end_headers(); return
        if self.path == DASHBOARD:
            body, content_type = DASHBOARD_HTML, 'text/html'
            if PORT != 8765: body = body.replace(b':8765', f':{PORT}'.encode())
        elif self.path == '/devices.js':
            body, content_type = DEVICE_SCRIPT, 'text/javascript'
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', content_type + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_POST(self):
        if self.path not in ('/api/uploads','/api/test','/api/credentials','/api/credentials/forget'): self.send_error(404); return
        try:
            if self.headers.get('Origin') not in ORIGINS or self.headers.get('Host') not in HOSTS: raise ApiError(f'Open the dashboard at http://127.0.0.1:{PORT}.',403)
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

class Server(ThreadingHTTPServer):
    # On Windows, SO_REUSEADDR lets a second process bind a port that is already in use, so
    # a second WarScope would share the first one's port instead of falling back. Elsewhere
    # it only allows a quick restart, and a busy port is still refused.
    allow_reuse_address = sys.platform != 'win32'

if __name__ == '__main__':
    server = None
    for port in dict.fromkeys([PORT] + ([] if 'WARSCOPE_PORT' in os.environ else [FALLBACK_PORT])):
        try:
            server = Server(('127.0.0.1', port), Handler)
            use_port(port)
            break
        except OSError as exc:
            print(f'Port {port} unavailable ({exc}).', flush=True)
    if server is None:
        raise SystemExit('Cannot start WarScope v0.7.10: no usable port. Close the old WarScope server, or set WARSCOPE_PORT to a free port, and retry.')
    print(f'WarScope v0.7.10: http://127.0.0.1:{PORT}{DASHBOARD} | {Path(__file__).resolve().parent}',flush=True)
    import webbrowser
    threading.Timer(0.5, lambda: webbrowser.open(f'http://127.0.0.1:{PORT}'+DASHBOARD)).start()
    server.serve_forever()
