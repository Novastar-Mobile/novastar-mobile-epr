"""NOVASTAR MOBILE ERP v5.3 - Desktop host (local server + SQLite + professional backups)."""
import os, sys, json, sqlite3, socket, threading, subprocess, datetime, re, time, logging, secrets, hmac
from urllib.parse import urlparse, parse_qs
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

PORT = 8080
KEEP_DAILY = 30      # daily backups kept
KEEP_SNAPSHOTS = 48  # intra-day snapshots kept
_lock = threading.RLock()

def resource_dir():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, 'www')
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), 'www')

def _writable(path):
    try:
        os.makedirs(path, exist_ok=True)
        t = os.path.join(path, '.w'); open(t, 'w').close(); os.remove(t)
        return True
    except Exception:
        return False

def storage_root():
    if os.path.exists('D:\\') and _writable(r'D:\NovastarMobileERP'):
        return r'D:\NovastarMobileERP'
    base = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__))
    if _writable(os.path.join(base, 'NovastarData')):
        return os.path.join(base, 'NovastarData')
    return os.path.join(os.path.expanduser('~'), 'NovastarMobileERP')

ROOT = storage_root()
DATA_DIR, BACKUP_DIR, LOG_DIR = (os.path.join(ROOT, n) for n in ('Data', 'Backups', 'Logs'))
for d in (DATA_DIR, BACKUP_DIR, LOG_DIR): os.makedirs(d, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, 'erp_data.db')
WWW = resource_dir()
logging.basicConfig(filename=os.path.join(LOG_DIR, 'server.log'), level=logging.INFO,
                    format='%(asctime)s %(levelname)s %(message)s')

def load_token():
    f = os.path.join(DATA_DIR, 'config.json')
    try:
        t = json.load(open(f)).get('token')
        if t: return t
    except Exception: pass
    t = secrets.token_urlsafe(9)
    json.dump({'token': t}, open(f, 'w'))
    return t
TOKEN = load_token()

def connect():
    c = sqlite3.connect(DB_PATH, timeout=15)
    c.execute('PRAGMA journal_mode=WAL'); c.execute('PRAGMA synchronous=NORMAL')
    return c

def init_db():
    with _lock, connect() as c:
        c.execute('CREATE TABLE IF NOT EXISTS store (k TEXT PRIMARY KEY, v TEXT, updated_at TEXT)')

def now_iso(): return datetime.datetime.now().isoformat(timespec='seconds')

def make_backup(kind='snapshot'):
    """Consistent online backup (SQLite backup API) + integrity check + retention."""
    if not os.path.exists(DB_PATH): return None
    stamp = datetime.datetime.now()
    name = (f"erp_daily_{stamp:%Y-%m-%d}.db" if kind == 'daily'
            else f"erp_{kind}_{stamp:%Y-%m-%d_%H%M%S}.db")
    dst = os.path.join(BACKUP_DIR, name)
    try:
        with _lock:
            src = connect(); out = sqlite3.connect(dst)
            src.backup(out); ok = out.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
            out.close(); src.close()
        if not ok:
            os.remove(dst); logging.error('Backup failed integrity check'); return None
        prune()
        return name
    except Exception as e:
        logging.exception('backup failed: %s', e); return None

def prune():
    files = sorted(f for f in os.listdir(BACKUP_DIR) if f.endswith('.db'))
    for prefix, keep in (('erp_daily_', KEEP_DAILY), ('erp_snapshot_', KEEP_SNAPSHOTS)):
        grp = [f for f in files if f.startswith(prefix)]
        for old in grp[:-keep]:
            try: os.remove(os.path.join(BACKUP_DIR, old))
            except OSError: pass

def list_backups():
    out = []
    for f in sorted(os.listdir(BACKUP_DIR), reverse=True):
        if f.endswith('.db'):
            p = os.path.join(BACKUP_DIR, f)
            out.append({'name': f, 'size': os.path.getsize(p),
                        'time': datetime.datetime.fromtimestamp(os.path.getmtime(p)).isoformat(timespec='seconds')})
    return out

def restore_backup(name):
    if not re.fullmatch(r'erp_[A-Za-z0-9_\-]+\.db', name or ''): return False
    src = os.path.join(BACKUP_DIR, name)
    if not os.path.isfile(src): return False
    make_backup('prerestore')   # safety copy of current data first
    with _lock:
        s = sqlite3.connect(src); d = connect()
        s.backup(d); s.close(); d.close()
    logging.info('Restored %s', name)
    return True

def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]; s.close(); return ip
    except Exception:
        return '127.0.0.1'

def read_data():
    with _lock, connect() as c:
        row = c.execute("SELECT v, updated_at FROM store WHERE k='erp'").fetchone()
    try: return (json.loads(row[0]) if row and row[0] else {}), (row[1] if row else None)
    except Exception: return {}, None

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw): super().__init__(*a, directory=WWW, **kw)
    def log_message(self, *a): pass

    def _cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, X-Novastar-Token')

    def _json(self, code, payload):
        body = json.dumps(payload).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store'); self._cors(); self.end_headers()
        self.wfile.write(body)

    def _local(self): return self.client_address[0] in ('127.0.0.1', '::1')
    def _authed(self):
        if self._local(): return True
        q = parse_qs(urlparse(self.path).query).get('token', [''])[0]
        t = self.headers.get('X-Novastar-Token') or q
        return hmac.compare_digest(str(t), TOKEN)

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.send_header('Content-Length', '0'); self.end_headers()

    def do_GET(self):
        p = self.path.split('?')[0]
        if p.startswith('/api/') and p != '/api/health' and not self._authed():
            return self._json(401, {'ok': False, 'error': 'Token required'})
        if p == '/api/data':
            data, _ = read_data(); return self._json(200, data)
        if p == '/api/health':
            _, upd = read_data()
            return self._json(200, {'ok': True, 'version': '5.3.0', 'updatedAt': upd, 'time': now_iso()})
        if p == '/api/info':
            return self._json(200, {'ip': lan_ip(), 'port': PORT, 'dbPath': DB_PATH, 'backupDir': BACKUP_DIR,
                                   'token': TOKEN if self._local() else None})
        if p == '/api/backups':
            return self._json(200, {'backups': list_backups(), 'dir': BACKUP_DIR})
        if p.startswith('/api/backup/'):
            name = os.path.basename(p[len('/api/backup/'):])
            f = os.path.join(BACKUP_DIR, name)
            if re.fullmatch(r'erp_[A-Za-z0-9_\-]+\.db', name) and os.path.isfile(f):
                size = os.path.getsize(f)
                self.send_response(200)
                self.send_header('Content-Type', 'application/octet-stream')
                self.send_header('Content-Disposition', f'attachment; filename="{name}"')
                self.send_header('Content-Length', str(size)); self.end_headers()
                with open(f, 'rb') as fh: self.wfile.write(fh.read())
                return
            return self._json(404, {'ok': False})
        if p in ('/', ''): self.path = '/index.html'
        return super().do_GET()

    def do_POST(self):
        p = self.path.split('?')[0]
        if p.startswith('/api/') and not self._authed():
            return self._json(401, {'ok': False, 'error': 'Token required'})
        n = int(self.headers.get('Content-Length', 0) or 0)
        raw = self.rfile.read(n).decode('utf-8') if n else '{}'
        if p == '/api/data':
            try: json.loads(raw)
            except Exception: return self._json(400, {'ok': False, 'error': 'Invalid JSON'})
            ts = now_iso()
            with _lock, connect() as c:
                c.execute('INSERT OR REPLACE INTO store (k,v,updated_at) VALUES (?,?,?)', ('erp', raw, ts))
            _maybe_backup()
            return self._json(200, {'ok': True, 'savedAt': ts})
        if p == '/api/backup':
            name = make_backup('manual')
            return self._json(200 if name else 500, {'ok': bool(name), 'name': name})
        if p == '/api/restore':
            try: name = json.loads(raw).get('name')
            except Exception: name = None
            ok = restore_backup(name)
            return self._json(200 if ok else 400, {'ok': ok})
        self._json(404, {'ok': False})

_last_snap = [0.0]
def _maybe_backup():
    """Daily backup on first save of the day + one snapshot per 30 minutes of activity."""
    if not os.path.exists(os.path.join(BACKUP_DIR, f"erp_daily_{datetime.date.today():%Y-%m-%d}.db")):
        make_backup('daily')
    if time.time() - _last_snap[0] > 1800:
        _last_snap[0] = time.time(); make_backup('snapshot')

def start_server():
    try:
        ThreadingHTTPServer(('0.0.0.0', PORT), Handler).serve_forever()
    except OSError:
        logging.info('Port %s busy - another instance is serving.', PORT)

def open_edge_app(url):
    for p in (r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
              r'C:\Program Files\Microsoft\Edge\Application\msedge.exe'):
        if os.path.exists(p):
            subprocess.Popen([p, f'--app={url}', '--window-size=1320,820']); return True
    return False

def main():
    init_db(); make_backup('daily')
    t = threading.Thread(target=start_server, daemon=True); t.start()
    time.sleep(0.4)
    url = f'http://127.0.0.1:{PORT}/'
    try:
        import webview
        webview.create_window('NOVASTAR MOBILE ERP v5.3', url, width=1360, height=840, min_size=(960, 620))
        webview.start(); make_backup('exit'); return
    except Exception as e:
        logging.info('pywebview unavailable: %s', e)
    if not open_edge_app(url):
        import webbrowser; webbrowser.open(url)
    try:
        while t.is_alive(): t.join(1)
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()
