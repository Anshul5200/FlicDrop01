"""FlickDrop: flick files between your phone and your Windows laptop over Wi-Fi."""
import io, json, os, queue, re, secrets, shutil, socket, subprocess, sys, tempfile, threading, time, webbrowser
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse
import segno

FROZEN = getattr(sys, "frozen", False)   # True when running as FlickDrop.exe
HERE = Path(sys._MEIPASS) if FROZEN else Path(__file__).resolve().parent
sys.stdout = sys.stdout or open(os.devnull, "w")    # there is no console in the app
sys.stderr = sys.stderr or open(os.devnull, "w")
PORT = int(os.environ.get("FLICKDROP_PORT", "8765"))
KEY = secrets.token_urlsafe(12)          # new pairing key on every start
CHUNK = 1024 * 1024

def desktop():
    if os.name == "nt":                  # respects OneDrive-moved desktops
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                return Path(os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0]))
        except OSError:
            pass
    return Path.home() / "Desktop"

# Remembers the folder you picked. The .exe unpacks to a temporary folder, so it uses AppData.
SETTINGS = (Path(os.environ.get("APPDATA") or Path.home()) / "FlickDrop" / "settings.json"
            if FROZEN else HERE / "settings.json")

def usable(folder):
    """True if the folder exists (or can be made) and files can be written there."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe = folder / f".{secrets.token_hex(6)}.test"
        probe.open("xb").close()
        probe.unlink()
        return True
    except OSError:
        return False

def start_folder():
    default = Path(os.environ.get("FLICKDROP_DIR") or desktop() / "FlickDrop")
    try:
        chosen = Path(json.loads(SETTINGS.read_text("utf-8"))["folder"])
    except (OSError, ValueError, KeyError, TypeError):
        return default
    return chosen if chosen.is_dir() and usable(chosen) else default   # e.g. USB drive removed

SAVE = start_folder()

def pick_folder(start, result):
    """Show the folder window and write the answer to a file.
    Runs in its own process, because tkinter must own the main thread."""
    import tkinter
    from tkinter import filedialog
    root = tkinter.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    path = filedialog.askdirectory(parent=root, initialdir=start,
                                   title="Where should FlickDrop save files?")
    Path(result).write_text(path or "", "utf-8")

picking = threading.Lock()

def choose_folder():
    """Show the folder picker. Returns (status code, reply)."""
    global SAVE
    if not picking.acquire(blocking=False):
        return 409, {"error": "The folder window is already open. Check your taskbar."}
    try:
        program = [sys.executable] if FROZEN else [sys.executable, str(HERE / "flickdrop.py")]
        with tempfile.TemporaryDirectory() as tmp:
            result = Path(tmp) / "folder.txt"
            r = subprocess.run(program + ["--pick", str(SAVE), str(result)])
            if r.returncode or not result.is_file():
                return 500, {"error": "Could not open the folder window."}
            path = result.read_text("utf-8")
        if path:                              # empty means Cancel was pressed
            folder = Path(path)
            if not usable(folder):
                return 400, {"error": "FlickDrop cannot write to that folder. Pick another."}
            SAVE = folder
            try:
                SETTINGS.parent.mkdir(parents=True, exist_ok=True)
                SETTINGS.write_text(json.dumps({"folder": str(folder)}), "utf-8")
            except OSError:
                return 200, {"folder": str(folder), "warning": "Used until you close FlickDrop."}
        return 200, {"folder": str(SAVE)}
    finally:
        picking.release()
listeners = {"laptop": [], "phone": []}
files = {}                               # id -> path, everything downloadable
offers = []                              # files waiting for the phone
lock = threading.Lock()

def emit(role, msg):
    for q in list(listeners[role]):
        q.put(msg)

def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()

def addresses():
    """All IPv4 addresses a phone or tablet might reach, the most likely first."""
    ips = [lan_ip()]
    try:
        ips += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    ips = [i for i in dict.fromkeys(ips) if not i.startswith(("127.", "169.254."))]
    out = []
    for ip in ips or ["127.0.0.1"]:
        label = ("Laptop hotspot" if ip.startswith("192.168.137.") else
                 "iPhone hotspot or Bluetooth" if ip.startswith("172.20.10.") else
                 "Android Bluetooth" if ip.startswith("192.168.44.") else "Wi-Fi / hotspot")
        url = f"http://{ip}:{PORT}/phone?k={KEY}"
        svg = io.BytesIO()
        segno.make(url, error="m").save(svg, kind="svg", scale=5, border=2, light="#fff")
        out.append({"label": f"{label} ({ip})", "url": url,
                    "qr": "data:image/svg+xml," + quote(svg.getvalue())})
    return out

def safe_name(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")[-150:] or "file"
    if re.match(r"(?i)^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", name):
        name = "_" + name
    return name

def claim(folder, name):
    """Reserve a filename that does not overwrite anything."""
    stem, ext = os.path.splitext(name)
    n = 1
    while True:
        p = folder / (name if n == 1 else f"{stem} ({n}){ext}")
        try:
            p.open("xb").close()
            return p
        except FileExistsError:
            n += 1

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 120

    def log_message(self, *a):
        pass

    def reply(self, code, body=b"", ctype="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        if code >= 400:
            self.close_connection = True     # unread request body must not be reused
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return self.client_address[0] == "127.0.0.1" and host in ("127.0.0.1", "localhost")

    def route(self):
        u = urlparse(self.path)
        self.q = {k: v[0] for k, v in parse_qs(u.query).items()}
        return u.path

    def authed(self):
        return secrets.compare_digest(self.q.get("k", "").encode(), KEY.encode())

    def do_GET(self):
        path = self.route()
        if path == "/" and self.local():
            html = (HERE / "laptop.html").read_text("utf-8")
            html = html.replace("__KEY__", KEY)
            return self.reply(200, html.encode(), "text/html; charset=utf-8")
        if path == "/logo.png":
            return self.reply(200, (HERE / "logo.png").read_bytes(), "image/png")
        if path == "/jsQR.js":
            return self.reply(200, (HERE / "jsQR.js").read_bytes(), "text/javascript; charset=utf-8")
        if path == "/addresses" and (self.local() or self.authed()):
            return self.reply(200, addresses())
        if path == "/folder" and self.local() and self.authed():
            return self.reply(200, {"folder": str(SAVE)})
        if not self.authed():
            return self.reply(403, b"Scan the QR code on your laptop again.", "text/plain")
        if path == "/phone":
            return self.reply(200, (HERE / "phone.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/events":
            return self.events()
        if path.startswith("/file/"):
            return self.send_file(path[6:])
        self.reply(404)

    def events(self):
        role = "laptop" if self.local() and self.q.get("role") == "laptop" else "phone"
        q = queue.Queue()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        with lock:
            listeners[role].append(q)
            if role == "phone":
                for o in offers:
                    if not o.get("from") or o["from"] != self.q.get("id"):
                        q.put(o)
        if role == "phone":
            emit("laptop", {"t": "phone", "on": True})
        else:
            q.put({"t": "phone", "on": bool(listeners["phone"])})
        try:
            while True:
                try:
                    msg = q.get(timeout=3)
                    self.wfile.write(f"data: {json.dumps(msg)}\n\n".encode())
                except queue.Empty:
                    self.wfile.write(b": ping\n\n")
                self.wfile.flush()
        except OSError:
            pass
        finally:
            with lock:
                listeners[role].remove(q)
            if role == "phone" and not listeners["phone"]:
                emit("laptop", {"t": "phone", "on": False})

    def send_file(self, fid):
        p = files.get(fid)
        if not p or not p.is_file():
            return self.reply(404)
        size = p.stat().st_size
        start, end = 0, size - 1
        m = re.match(r"bytes=(\d+)-(\d*)$", self.headers.get("Range", ""))
        if m and int(m[1]) < size:
            start = int(m[1])
            end = min(int(m[2] or end), end)
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(p.name)}")
        self.end_headers()
        left = end - start + 1
        with p.open("rb") as f:
            f.seek(start)
            while left:
                b = f.read(min(CHUNK, left))
                if not b:
                    break
                self.wfile.write(b)
                left -= len(b)

    def do_POST(self):
        path = self.route()
        if not self.authed():
            return self.reply(403)
        if path == "/upload":
            return self.upload()
        if path == "/drag":
            n = int(self.headers.get("Content-Length", 0))
            if n > 300_000:
                return self.reply(413)
            msg = json.loads(self.rfile.read(n))
            msg["t"] = "drag"
            emit("phone" if msg.get("to") == "device" else "laptop", msg)
            return self.reply(200, {})
        if path == "/folder" and self.local():
            return self.reply(*choose_folder())
        if path == "/quit" and self.local():
            self.reply(200, {})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if path == "/open" and self.local():
            if os.name == "nt":
                os.startfile(SAVE)
            return self.reply(200, {})
        self.reply(404)

    def upload(self):
        to_phone = self.q.get("to") == "phone"
        if to_phone and not self.local():
            return self.reply(403)
        size = int(self.headers.get("Content-Length", -1))
        if size < 0:
            return self.reply(411)
        folder = SAVE                     # stays the same even if changed mid-transfer
        if not usable(folder):
            return self.reply(500, {"error": "Cannot write to the save folder"})
        if shutil.disk_usage(folder).free < size:
            return self.reply(507, {"error": "Not enough disk space"})
        name = safe_name(self.q.get("name", "file"))
        uid = secrets.token_hex(6)
        part = folder / f".{uid}.part"
        other = "phone" if to_phone else "laptop"
        sender = self.q.get("from", "")
        roles = [other] + (["phone"] if self.q.get("to") == "device" else [])
        done, last, t0 = 0, 0.0, time.time()
        try:
            with part.open("wb") as f:
                while done < size:
                    b = self.rfile.read(min(CHUNK, size - done))
                    if not b:
                        raise ConnectionError("upload cut off")
                    f.write(b)
                    done += len(b)
                    if time.time() - last > 0.1:
                        last = time.time()
                        for role in roles:
                            emit(role, {"t": "progress", "id": uid, "name": name, "from": sender,
                                        "p": done / size, "bps": done / max(last - t0, 0.001)})
            final = claim(folder, name)
            os.replace(part, final)
        except OSError:
            part.unlink(missing_ok=True)
            for role in roles:
                emit(role, {"t": "failed", "id": uid, "name": name, "from": sender})
            self.close_connection = True
            return
        files[uid] = final
        msg = {"t": "done", "id": uid, "name": final.name, "size": size, "folder": str(folder)}
        if to_phone:
            with lock:
                offers.append(msg)
                emit("phone", msg)
        else:
            emit("laptop", msg)
            with lock:                    # pass it on to the other phones and tablets
                shared = dict(msg, **{"from": self.q.get("from", "")})
                offers.append(shared)
                emit("phone", shared)
        self.reply(200, msg)

class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"    # on Windows this would allow two copies

def open_window(url):
    for base in ("PROGRAMFILES(X86)", "PROGRAMFILES"):
        edge = Path(os.environ.get(base, "")) / "Microsoft/Edge/Application/msedge.exe"
        if os.name == "nt" and edge.is_file():
            return subprocess.Popen([str(edge), f"--app={url}", "--window-size=1100,760"])
    webbrowser.open(url)

def already_running():
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
                f"http://127.0.0.1:{PORT}/logo.png", timeout=2) as r:
            return r.read() == (HERE / "logo.png").read_bytes()
    except OSError:
        return False

if __name__ == "__main__":
    if sys.argv[1:2] == ["--pick"]:
        sys.exit(pick_folder(*sys.argv[2:4]))
    url = f"http://127.0.0.1:{PORT}/"
    try:
        srv = Server(("0.0.0.0", PORT), Handler)
    except OSError:
        if already_running():             # second double-click: just show it again
            sys.exit(None if "--no-window" in sys.argv else open_window(url) and None)
        message = f"Port {PORT} is being used by another program."
        if FROZEN and os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, message, "FlickDrop could not start", 0x10)
        sys.exit(message)
    SAVE.mkdir(parents=True, exist_ok=True)
    print(f"FlickDrop is running.\nFiles land in: {SAVE}\nLaptop screen: {url}\nPress Quit on that screen to stop.")
    if "--no-window" not in sys.argv:
        threading.Timer(0.5, open_window, [url]).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
