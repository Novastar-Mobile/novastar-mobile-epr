import os
import sys
import json
import sqlite3
import socket
import shutil
import threading
import subprocess
import datetime
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

PORT = 8080

def get_resource_dir():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, 'www')
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, 'www')

def get_storage_root():
    if os.path.exists('D:\\'):
        return r'D:\NovastarMobileERP'
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

ROOT_DATA = get_storage_root()
DATA_DIR = os.path.join(ROOT_DATA, 'Data')
BACKUP_DIR = os.path.join(ROOT_DATA, 'Backups')
DB_PATH = os.path.join(DATA_DIR, 'erp_data.db')
WWW_DIR = get_resource_dir()

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(BACKUP_DIR, exist_ok=True)

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute('CREATE TABLE IF NOT EXISTS store (k TEXT PRIMARY KEY, v TEXT, updated_at TEXT)')
    conn.commit()
    conn.close()

def backup_db():
    if not os.path.exists(DB_PATH):
        return
    today = datetime.date.today().isoformat()
    dst = os.path.join(BACKUP_DIR, f'erp_data_{today}.db')
    try:
        shutil.copy2(DB_PATH, dst)
    except Exception:
        pass

def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '127.0.0.1'

class ErpHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WWW_DIR, **kwargs)

    def log_message(self, fmt, *args):
        pass

    def _send_json(self, code, payload):
        body = json.dumps(payload).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith('/api/data'):
            conn = sqlite3.connect(DB_PATH)
            row = conn.execute('SELECT v FROM store WHERE k = ?', ('erp',)).fetchone()
            conn.close()
            if row and row[0]:
                try:
                    self._send_json(200, json.loads(row[0]))
                except Exception:
                    self._send_json(200, {})
            else:
                self._send_json(200, {})
            return
        if self.path.startswith('/api/info'):
            self._send_json(200, {
                'ip': get_lan_ip(),
                'port': PORT,
                'dbPath': DB_PATH,
                'backupDir': BACKUP_DIR
            })
            return
        if self.path in ('/', ''):
            self.path = '/index.html'
        return super().do_GET()

    def do_POST(self):
        if self.path.startswith('/api/data'):
            length = int(self.headers.get('Content-Length', 0))
            raw = self.rfile.read(length).decode('utf-8') if length > 0 else '{}'
            try:
                json.loads(raw)
            except Exception:
                self._send_json(400, {'ok': False, 'error': 'Invalid JSON'})
                return
            conn = sqlite3.connect(DB_PATH)
            now = datetime.datetime.now().isoformat(timespec='seconds')
            conn.execute('INSERT OR REPLACE INTO store (k, v, updated_at) VALUES (?, ?, ?)', ('erp', raw, now))
            conn.commit()
            conn.close()
            backup_db()
            self._send_json(200, {'ok': True, 'savedAt': now})
            return
        self._send_json(404, {'ok': False})

def start_server():
    try:
        srv = ThreadingHTTPServer(('0.0.0.0', PORT), ErpHandler)
        srv.serve_forever()
    except OSError:
        # Already running in another instance
        pass

def open_edge_app(url):
    edge_paths = [
        r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
        r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
    ]
    for p in edge_paths:
        if os.path.exists(p):
            subprocess.Popen([p, f'--app={url}', '--window-size=1320,820'])
            return True
    return False

def main():
    init_db()
    backup_db()
    t = threading.Thread(target=start_server, daemon=True)
    t.start()
    url = f'http://127.0.0.1:{PORT}/'

    # Prefer native desktop window (pywebview / WebView2) — no browser URL bar
    try:
        import webview
        webview.create_window(
            'NOVASTAR MOBILE ERP v5.1',
            url,
            width=1360,
            height=840,
            min_size=(960, 620),
            confirm_close=False
        )
        webview.start()
        return
    except Exception:
        pass

    # Fallback: chromeless Edge App window (still no URL bar)
    if open_edge_app(url):
        try:
            t.join()
        except KeyboardInterrupt:
            pass
    else:
        import webbrowser
        webbrowser.open(url)
        try:
            t.join()
        except KeyboardInterrupt:
            pass

if __name__ == '__main__':
    main()
