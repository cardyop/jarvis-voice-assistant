#!/usr/bin/env python3
"""Jarvis setup and settings, shown as a page in the web browser. Uses only what comes with Python.
It answers this computer only, and only the browser window it opened itself."""
import array, hmac, json, os, re, secrets, shutil, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
APP, SETTINGS = HOME + "/.local/share/jarvis", HOME + "/.config/jarvis/settings.env"
VOICE = APP + "/voice.json"
os.environ["PATH"] = HOME + "/.local/bin:" + os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin")
os.environ.pop("ANTHROPIC_API_KEY", None)  # the key Jarvis uses is the one in its own settings
FULL_SIZE = 1.13e9  # bytes on disk once the speech models and Python packages are in place
IDLE = 600  # seconds without a visit before this program closes itself

def run(*cmd, timeout=15):
    try: r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as e: return 1, str(e)
    return r.returncode, (r.stdout or r.stderr).strip()
def read(path):
    try:
        with open(path, encoding="utf-8") as f: return f.read()
    except OSError: return ""

# --- What this computer has ---
PACKAGES = {  # command: (what it is for, apt, dnf, pacman, zypper)
    "curl": ("downloads", "curl", "curl", "curl", "curl"), "jq": ("settings", "jq", "jq", "jq", "jq"), "unzip": ("downloads", "unzip", "unzip", "unzip", "unzip"),
    "parec": ("hearing you", "pulseaudio-utils", "pulseaudio-utils", "libpulse", "pulseaudio-utils"), "paplay": ("speaking", "pulseaudio-utils", "pulseaudio-utils", "libpulse", "pulseaudio-utils"),
    "notify-send": ("pop-ups", "libnotify-bin", "libnotify", "libnotify", "libnotify-tools"),
}
EXTRAS = {"yt-dlp": ("playing YouTube by voice", "yt-dlp", "yt-dlp", "yt-dlp", "yt-dlp"), "gtk-launch": ("opening apps by voice", "libgtk-3-bin", "gtk3", "gtk3", "gtk3-tools"), "wpctl": ("changing the volume by voice", "wireplumber", "wireplumber", "wireplumber", "wireplumber")}
MANAGERS = [("apt", "sudo apt install "), ("dnf", "sudo dnf install "), ("pacman", "sudo pacman -S --needed "), ("zypper", "sudo zypper install ")]
def install_command(names):
    for i, (tool, start) in enumerate(MANAGERS):
        if shutil.which(tool): return start + " ".join(sorted({names[n][i + 1] for n in names}))
    return ""
def find_claude():
    """The same places Jarvis itself looks once it runs in the background."""
    places = ["/usr/local/bin/claude", "/usr/bin/claude"] + [HOME + p for p in ("/.local/bin/claude", "/.claude/local/claude", "/.local/share/mise/installs/claude/latest/claude")]
    return next((p for p in places if os.access(p, os.X_OK)), None)
def signed_in(claude):
    try: return bool(json.loads(run(claude, "auth", "status", timeout=30)[1]).get("loggedIn"))
    except (ValueError, AttributeError): return False
def checks():
    need = {c: v for c, v in PACKAGES.items() if not shutil.which(c)}
    if run(sys.executable, "-c", "import venv, ensurepip")[0]: need["python venv"] = ("installing", "python3-venv", "python3", "python", "python3")
    extra, problems = {c: v for c, v in EXTRAS.items() if not shutil.which(c)}, []
    if sys.version_info < (3, 11): problems.append(f"Jarvis needs Python 3.11 or newer, and this computer has {sys.version_info[0]}.{sys.version_info[1]}. A newer version of your Linux system includes it.")
    if not shutil.which("systemctl") or run("systemctl", "--user", "show-environment")[0]: problems.append("Jarvis runs in the background with systemd, which is not available for your user on this computer.")
    if os.uname().machine not in ("x86_64", "aarch64"): problems.append(f"The speech software is not made for this processor ({os.uname().machine}).")
    free = shutil.disk_usage(HOME).free
    if free < 2.5e9 and not installed(): problems.append(f"Jarvis needs 2.5 GB of free disk space, and there is {free / 1e9:.1f} GB. Free some space, then check again.")
    claude = find_claude()
    return {"problems": problems, "missing": [{"name": c, "why": v[0]} for c, v in need.items()], "missingCommand": install_command(need) if need else "",
            "extras": [{"name": c, "why": v[0]} for c, v in extra.items()], "extrasCommand": install_command(extra) if extra else "",
            "claude": bool(claude), "signedIn": bool(claude) and signed_in(claude)}

# --- Settings ---
def settings():
    found = {}
    for line in read(SETTINGS).splitlines():
        name, eq, value = line.strip().partition("=")
        if eq and not name.startswith("#"): found[name.strip()] = value.strip().strip("\"'")
    return found
def save_settings(new):
    lines = (read(SETTINGS) or read(HERE + "/settings.env.example")).splitlines()
    for name, value in new.items():
        line = f"{name}={value}"
        at = next((i for i, l in enumerate(lines) if l.partition("=")[0].strip() == name), None)
        if at is None: lines.append(line)
        else: lines[at] = line
    os.makedirs(os.path.dirname(SETTINGS), mode=0o700, exist_ok=True)
    with open(os.open(SETTINGS + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f: f.write("\n".join(lines) + "\n")
    os.replace(SETTINGS + ".new", SETTINGS)
def clean(value, limit):
    value = str(value).strip()
    if len(value) > limit or re.search(r"[\x00-\x1f\x7f]", value): raise Problem("That text is too long or has characters that cannot be saved.")
    return value
def check_key(key):
    if not re.fullmatch(r"sk-ant-[\w-]{20,300}", key): raise Problem("That is not an Anthropic API key. It should start with sk-ant-.")
    ask = urllib.request.Request("https://api.anthropic.com/v1/models?limit=1", headers={"x-api-key": key, "anthropic-version": "2023-06-01"})
    try: urllib.request.urlopen(ask, timeout=15).close()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403): raise Problem("Anthropic did not accept that key. Copy it again from the Anthropic Console.")
        raise Problem(f"Anthropic could not check the key just now (error {e.code}). Try again in a minute.")
    except OSError: raise Problem("The key could not be checked. Check your internet connection and try again.")
def microphones():
    out = [{"id": "", "name": "The one your system uses"}]
    code, text = run("pactl", "--format=json", "list", "sources")
    try: sources = json.loads(text) if not code else []
    except ValueError: sources = []
    return out + [{"id": s["name"], "name": s.get("description") or s["name"]} for s in sources if not s["name"].endswith(".monitor")]

class Meter:
    """Measures how loud the microphone is while the page asks. The sound itself is dropped at once."""
    def __init__(self): self.lock, self.proc, self.mic, self.level, self.asked = threading.Lock(), None, None, 0.0, 0.0
    def read(self, mic):
        with self.lock:
            self.asked = time.time()
            if self.proc is None or self.proc.poll() is not None or mic != self.mic:
                self.stop(); self.mic, self.level = mic, 0.0
                try: self.proc = subprocess.Popen(["parec", "--raw", "--format=s16le", "--rate=16000", "--channels=1", "--latency-msec=50", "--client-name=Jarvis setup", *([f"--device={mic}"] if mic else [])], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                except OSError: raise Problem("The microphone could not be opened, because parec is missing.")
                threading.Thread(target=self.listen, args=(self.proc,), daemon=True).start()
            return self.level
    def stop(self):
        if self.proc: self.proc.kill(); self.proc.wait(); self.proc = None
    def listen(self, proc):
        while time.time() - self.asked < 3 and (raw := proc.stdout.read(1600)):
            a = array.array("h", raw[:len(raw) // 2 * 2]); mean = sum(a) / max(1, len(a)); peak = max((abs(x - mean) for x in a), default=0)
            self.level = max(peak / 32768, self.level * 0.8)
        proc.kill(); proc.wait()
METER = Meter()

# --- Long jobs: installing Jarvis or Claude Code ---
class Task:
    def __init__(self): self.lock, self.kind, self.running, self.failed, self.step, self.lines = threading.Lock(), None, False, False, "", []
    def start(self, kind, cmd, env=None):
        with self.lock:
            if self.running: raise Problem("Something is already being installed. Wait for it to finish.")
            self.kind, self.running, self.failed, self.step, self.lines = kind, True, False, "Starting", []
        threading.Thread(target=self.work, args=(cmd, env), daemon=False).start()
    def work(self, cmd, env):
        code = 1
        try:
            p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", env={**os.environ, **(env or {})})
            for line in p.stdout:
                line = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", line).strip()
                if not line: continue
                if line.startswith("==> "): self.step = line[4:]
                self.lines = [*self.lines, line][-200:]
            code = p.wait()
        except OSError as e: self.lines = [*self.lines, str(e)]
        self.failed = code != 0; self.running = False
    def state(self):
        s = {"kind": self.kind, "running": self.running, "failed": self.failed, "step": self.step, "log": self.lines[-60:]}
        if self.kind == "jarvis" and self.running: s["percent"] = min(99, round(100 * size(APP) / FULL_SIZE))
        return s
TASK = Task()
def size(folder):
    total = 0
    for base, _, files in os.walk(folder):
        for f in files:
            try: total += os.lstat(os.path.join(base, f)).st_size
            except OSError: pass
    return total

# --- Jarvis itself ---
def installed(): return os.path.exists(APP + "/venv/bin/python") and os.path.exists(APP + "/VERSION")
def version(folder): return read(folder + "/VERSION").strip()
def heard_ready():
    """True once the running Jarvis has loaded its speech models and is listening."""
    started = run("systemctl", "--user", "show", "jarvis", "-p", "InvocationID", "--value")[1]
    return bool(started) and "ready" in run("journalctl", "--user", f"_SYSTEMD_INVOCATION_ID={started}", "-n", "400", "--no-pager", "-o", "cat")[1].splitlines()
def state():
    now, power = settings(), run("systemctl", "--user", "is-active", "jarvis")[1]
    try: voice = json.loads(read(VOICE) or "{}")
    except ValueError: voice = {}
    return {"version": version(HERE), "installed": installed(), "installedVersion": version(APP), "canInstall": os.path.exists(HERE + "/install.sh"), "task": TASK.state(),
            "keySaved": bool(now.get("ANTHROPIC_API_KEY")), "mic": now.get("JARVIS_MIC", ""), "projects": now.get("JARVIS_PROJECTS", ""),
            "power": "off" if power in ("inactive", "unknown") else "failed" if power in ("failed", "activating") else "ready" if power == "active" and heard_ready() else "starting", "lessons": len(voice.get("lessons", [])), "anyone": bool(voice.get("anyone"))}
def restart():
    if run("systemctl", "--user", "is-active", "jarvis")[1] == "active": run("systemctl", "--user", "restart", "jarvis", timeout=30)

class Problem(Exception): pass
def do_settings(b):
    new = {}
    if "key" in b:
        key = clean(b["key"], 400)
        if key: check_key(key)
        new["ANTHROPIC_API_KEY"] = key
    if "mic" in b: new["JARVIS_MIC"] = clean(b["mic"], 300)
    if "projects" in b: new["JARVIS_PROJECTS"] = clean(b["projects"], 1000)
    save_settings(new); restart()
def do_install(b):
    if not os.path.exists(HERE + "/install.sh"): raise Problem("Download Jarvis again to install or update it.")
    c = checks()
    if c["problems"]: raise Problem(c["problems"][0])
    if c["missing"]: raise Problem("Some programs Jarvis needs are still missing. Go back to the first step.")
    if not c["claude"] or not (c["signedIn"] or settings().get("ANTHROPIC_API_KEY")): raise Problem("Connect Claude before installing.")
    TASK.start("jarvis", ["bash", HERE + "/install.sh"], {"JARVIS_GUI": "1"})
def do_claude(b): TASK.start("claude", ["bash", "-c", "set -o pipefail; curl -fsSL https://claude.ai/install.sh | bash"])
def do_sign_in(b):
    claude = find_claude()
    if not claude: raise Problem("Install Claude Code first.")
    for t, *args in (("xdg-terminal-exec",), ("ptyxis", "--"), ("gnome-terminal", "--"), ("konsole", "-e"), ("xfce4-terminal", "-x"), ("x-terminal-emulator", "-e"), ("kitty",), ("foot",), ("xterm", "-e")):
        if shutil.which(t): subprocess.Popen([t, *args, claude, "auth", "login"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); return
    raise Problem("No terminal was found. Open one yourself and run: claude auth login")
def do_power(b):
    code, text = run("systemctl", "--user", *(("enable", "--now") if b.get("on") else ("disable", "--now")), "jarvis", timeout=30)
    if code: raise Problem("Jarvis could not be switched " + ("on: " if b.get("on") else "off: ") + text[-200:])
def do_voice(b):
    if b.get("mode") == "learn":
        if os.path.exists(VOICE): os.remove(VOICE)
    elif b.get("mode") == "anyone":
        with open(os.open(VOICE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f: json.dump({"anyone": True}, f)
    else: raise Problem("Unknown choice.")
POST = {"/api/settings": do_settings, "/api/install": do_install, "/api/claude": do_claude, "/api/sign-in": do_sign_in, "/api/power": do_power, "/api/voice": do_voice}
GET = {"/api/state": lambda q: state(), "/api/checks": lambda q: checks(), "/api/mics": lambda q: microphones(), "/api/level": lambda q: {"level": METER.read(clean(q.get("mic", ""), 300))},
       "/api/log": lambda q: {"log": run("journalctl", "--user", "-u", "jarvis", "-n", "60", "--no-pager", "-o", "cat")[1]}}

class Page(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, code, body, kind="application/json", cookie=None):
        raw = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", kind + "; charset=utf-8"); self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        if cookie: self.send_header("Set-Cookie", f"{self.server.cookie}={cookie}; HttpOnly; SameSite=Strict; Path=/")
        self.end_headers(); self.wfile.write(raw)
    def known(self):
        """Only the browser window opened by this program holds the cookie. The Host check stops other websites from reaching in."""
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}": return False
        sent = dict(p.strip().partition("=")[::2] for p in (self.headers.get("Cookie") or "").split(";"))
        return hmac.compare_digest(sent.get(self.server.cookie, "").encode(), self.server.secret.encode())
    def answer(self, action):
        try: self.reply(200, action())
        except Problem as e: self.reply(400, {"error": str(e)})
        except Exception as e: print("error:", repr(e), file=sys.stderr); self.reply(500, {"error": f"Something went wrong: {type(e).__name__}"})
    def do_GET(self):
        url = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(url.query)); cookie = None
        if url.path == "/" and self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}":
            with self.server.once:  # the start code works a single time
                if self.server.code and hmac.compare_digest(q.get("start", "").encode(), self.server.code.encode()): self.server.code, cookie = None, self.server.secret
        if not cookie and not self.known(): return self.reply(403, "Open Jarvis from your app menu to see this page.", "text/plain")
        self.server.seen = time.time()
        if url.path == "/": return self.reply(200, read(HERE + "/gui.html"), "text/html", cookie)
        if url.path in GET: return self.answer(lambda: GET[url.path](q))
        self.reply(404, {"error": "Not found"})
    def do_POST(self):
        # The extra header cannot be sent by another website, or by another program's page on this computer.
        if not self.known() or self.headers.get("X-Jarvis") != "1": return self.reply(403, {"error": "Not allowed"})
        self.server.seen = time.time()
        try: length = int(self.headers.get("Content-Length") or 0); body = json.loads(self.rfile.read(length)) if 0 < length < 20000 else {}
        except ValueError: body = None
        if not isinstance(body, dict): return self.reply(400, {"error": "Not understood"})
        if self.path not in POST: return self.reply(404, {"error": "Not found"})
        self.answer(lambda: POST[self.path](body) or {"ok": True})

def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Page); server.daemon_threads = True
    server.code, server.secret, server.once, server.seen = secrets.token_urlsafe(24), secrets.token_urlsafe(32), threading.Lock(), time.time()
    server.cookie = f"jarvis{server.server_port}"; address = f"http://127.0.0.1:{server.server_port}/?start={server.code}"
    if "--no-open" in sys.argv or not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")) or not shutil.which("xdg-open"): print("Open this address in your web browser:\n" + address, flush=True)
    else:
        print("Jarvis is opening in your web browser.", flush=True)
        subprocess.Popen(["xdg-open", address], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    def watch():
        while time.time() - server.seen < IDLE or TASK.running: time.sleep(5)
        server.shutdown()
    threading.Thread(target=watch, daemon=True).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
if __name__ == "__main__": main()
