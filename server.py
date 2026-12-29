import csv
import ctypes
import io
import json
import re
import subprocess
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from ctypes import wintypes


HOST = "127.0.0.1"
PORT = 8765
PROCESS_NAME = "RobloxPlayerBeta.exe"
ROOT = Path(__file__).resolve().parent

user32 = ctypes.WinDLL("user32", use_last_error=True)
enum_windows_proc = ctypes.WINFUNCTYPE(
    wintypes.BOOL, wintypes.HWND, wintypes.LPARAM
)
user32.EnumWindows.argtypes = [enum_windows_proc, wintypes.LPARAM]
user32.EnumWindows.restype = wintypes.BOOL
user32.GetWindowThreadProcessId.argtypes = [
    wintypes.HWND,
    ctypes.POINTER(wintypes.DWORD),
]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int
user32.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
user32.ShowWindowAsync.restype = wintypes.BOOL


def roblox_pids():
    result = subprocess.run(
        ["tasklist", "/FO", "CSV", "/NH", "/FI", f"IMAGENAME eq {PROCESS_NAME}"],
        check=False,
        capture_output=True,
        text=True,
        encoding="mbcs",
        errors="replace",
    )
    if result.returncode:
        raise RuntimeError(f"Could not list processes: {result.stderr.strip()}")

    pids = []
    for row in csv.reader(io.StringIO(result.stdout)):
        if len(row) >= 2 and row[0].casefold() == PROCESS_NAME.casefold():
            if row[1].isdigit():
                pids.append(int(row[1]))
    return pids


def windows_for_pid(pid):
    handles = []

    @enum_windows_proc
    def collect(hwnd, _):
        window_pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(window_pid))
        if window_pid.value == pid:
            handles.append(hwnd)
        return True

    if not user32.EnumWindows(collect, 0):
        raise ctypes.WinError(ctypes.get_last_error())
    return handles


def window_title(hwnd):
    title = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, title, len(title))
    return title.value.strip()


def player_records():
    players = []
    for pid in roblox_pids():
        handles = windows_for_pid(pid)
        visible = any(user32.IsWindowVisible(hwnd) for hwnd in handles)
        title = ""
        for hwnd in handles:
            title = window_title(hwnd)
            if title:
                break
        players.append(
            {
                "pid": pid,
                "title": title or "Roblox Player",
                "windowCount": len(handles),
                "visible": visible if handles else None,
            }
        )
    return players


def set_player_visibility(pid, visible):
    if pid not in roblox_pids():
        raise ValueError("That Roblox Player process is no longer running.")

    handles = windows_for_pid(pid)
    if not handles:
        raise ValueError("No Roblox Player window is available for this process yet.")

    command = 9 if visible else 0
    for hwnd in handles:
        user32.ShowWindowAsync(hwnd, command)


class DashboardHandler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "connect-src 'self'; object-src 'none'; base-uri 'none'; "
            "frame-ancestors 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status, value):
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _trusted_local_request(self, require_origin=False):
        if self.headers.get("Host") != f"{HOST}:{PORT}":
            self._send_json(403, {"error": "Requests must use the local dashboard address."})
            return False
        if require_origin and self.headers.get("Origin") != f"http://{HOST}:{PORT}":
            self._send_json(403, {"error": "Cross-origin requests are not allowed."})
            return False
        return True

    def do_GET(self):
        if not self._trusted_local_request():
            return

        route = urlsplit(self.path).path
        if route == "/api/players":
            try:
                self._send_json(200, {"players": player_records()})
            except (OSError, RuntimeError) as error:
                self._send_json(500, {"error": str(error)})
            return

        assets = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/styles.css": ("styles.css", "text/css; charset=utf-8"),
        }
        asset = assets.get(route)
        if asset is None:
            self._send_json(404, {"error": "Not found."})
            return
        try:
            body = (ROOT / asset[0]).read_bytes()
        except OSError as error:
            self._send_json(500, {"error": f"Could not read dashboard asset: {error}"})
            return
        self._send(200, body, asset[1])

    def do_POST(self):
        if not self._trusted_local_request(require_origin=True):
            return

        route = urlsplit(self.path).path
        match = re.fullmatch(r"/api/players/(\d+)/visibility", route)
        if not match:
            self._send_json(404, {"error": "Not found."})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length <= 0 or content_length > 1024:
                raise ValueError("Invalid request body.")
            payload = json.loads(self.rfile.read(content_length))
            visible = payload.get("visible")
            if not isinstance(visible, bool):
                raise ValueError("The visible field must be true or false.")
            set_player_visibility(int(match.group(1)), visible)
            self._send_json(200, {"ok": True})
        except (json.JSONDecodeError, TypeError, ValueError) as error:
            self._send_json(400, {"error": str(error)})
        except (OSError, RuntimeError) as error:
            self._send_json(500, {"error": str(error)})

    def log_message(self, format_string, *args):
        print(f"[dashboard] {format_string % args}")


if __name__ == "__main__":
    address = f"http://{HOST}:{PORT}/"
    server = ThreadingHTTPServer((HOST, PORT), DashboardHandler)
    print(f"Roblox Player Dashboard: {address}")
    print("Press Ctrl+C in this window to stop the dashboard.")
    threading.Timer(0.7, webbrowser.open, args=(address,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping dashboard...")
    finally:
        server.server_close()
