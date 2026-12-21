#!/usr/bin/env python3
"""
NOVASTAR MOBILE ERP v3.0 — Windows .EXE & LAN Server
Handles PyInstaller bundled assets cleanly (sys._MEIPASS) while keeping
erp_data.db and daily backups permanently beside the .exe file!
"""
import datetime
import http.server
import json
import os
import shutil
import socket
import sqlite3
import sys
import webbrowser
from threading import Timer

PORT = 8080
APP_VERSION = "3.0.0"

# Static UI assets live inside PyInstaller temp dir when frozen
if getattr(sys, "frozen", False):
    STATIC_DIR = os.path.join(sys._MEIPASS, "www")
    DATA_DIR = os.path.dirname(sys.executable)
else:
    BASE = os.path.dirname(os.path.abspath(__file__))
    STATIC_DIR = os.path.join(BASE, "www")
    DATA_DIR = BASE

DB_PATH = os.path.join(DATA_DIR, "erp_data.db")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")


def init_db_and_backup():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS kv_store (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    today = datetime.date.today().isoformat()
    bkp = os.path.join(BACKUP_DIR, f"erp_data_{today}.db")
    if os.path.exists(DB_PATH) and not os.path.exists(bkp):
        shutil.copy2(DB_PATH, bkp)


def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class ERPHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def do_GET(self):
        if self.path == "/api/data":
            conn = sqlite3.connect(DB_PATH)
            row = conn.execute("SELECT value FROM kv_store WHERE key='erp_state'").fetchone()
            conn.close()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write((row[0] if row else "{}").encode("utf-8"))
            return
        if self.path == "/api/version":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"version": APP_VERSION, "schemaVersion": 2}).encode("utf-8"))
            return
        if self.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        if self.path == "/api/data":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode("utf-8")
            try:
                json.loads(body)
            except Exception:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"error":"invalid json"}')
                return
            conn = sqlite3.connect(DB_PATH)
            conn.execute(
                "INSERT INTO kv_store(key, value, updated_at) VALUES('erp_state', ?, CURRENT_TIMESTAMP) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=CURRENT_TIMESTAMP",
                (body,),
            )
            conn.commit()
            conn.close()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok":true}')
            return
        self.send_response(404)
        self.end_headers()


if __name__ == "__main__":
    init_db_and_backup()
    ip = get_lan_ip()
    print("=" * 60)
    print(f"  NOVASTAR MOBILE ERP v{APP_VERSION} — LAN Server & EXE")
    print(f"  This PC:        http://localhost:{PORT}")
    print(f"  Phones / Other: http://{ip}:{PORT}")
    print(f"  Database:       {DB_PATH}")
    print(f"  Daily Backups:  {BACKUP_DIR}")
    print("=" * 60)
    Timer(1.2, lambda: webbrowser.open(f"http://localhost:{PORT}")).start()
    http.server.ThreadingHTTPServer(("0.0.0.0", PORT), ERPHandler).serve_forever()
