"""The only things Jarvis can do on this laptop, offered to Claude as an MCP server (JSON lines on stdin and stdout)."""
import configparser, datetime, difflib, glob, json, os, re, shutil, subprocess, sys, time, urllib.parse
from job import CLAUDE  # importing job also loads settings.env

def run(*cmd, timeout=20):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return (r.stdout or r.stderr).strip()
def start(*cmd, key=False):
    env = {k: v for k, v in os.environ.items() if key or k != "ANTHROPIC_API_KEY"}  # opened apps never see the API key
    # Its own scope: otherwise apps and games share Jarvis's 3 GB memory limit and close when Jarvis restarts.
    subprocess.Popen(("systemd-run", "--user", "--scope", "--quiet", "--collect", *cmd), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env=env)
def browser(url): start(*(("omarchy-launch-browser", "--new-window") if shutil.which("omarchy-launch-browser") else ("xdg-open",)), url)
def apps():
    found = {}
    for folder in ("/usr/share/applications", os.path.expanduser("~/.local/share/applications"), "/var/lib/flatpak/exports/share/applications"):
        for f in glob.glob(folder + "/*.desktop"):
            c = configparser.ConfigParser(interpolation=None, strict=False)
            try: c.read(f, encoding="utf-8"); e = c["Desktop Entry"]
            except Exception: continue
            if e.get("NoDisplay", "").lower() != "true" and e.get("Name"): found[e["Name"]] = os.path.basename(f)[:-8]
    return found
def open_app(name):
    all_apps = apps(); low = {n.lower(): n for n in all_apps}; want = name.lower().strip()
    hit = low.get(want) or next((low[n] for n in low if want in n or n in want), None) or next((low[n] for n in difflib.get_close_matches(want, low, 1, 0.6)), None)
    if not hit: return "No app like that. Installed apps: " + ", ".join(sorted(all_apps))
    start("gtk-launch", all_apps[hit]); return "Opened " + hit
def open_website(url):
    if not re.match(r"https?://", url): url = "https://" + url
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https") or "." not in p.netloc: return "That is not a web address."
    browser(url); return "Opened " + p.netloc
def play_youtube(search):
    out = run("yt-dlp", "--no-update", "--flat-playlist", "--print", "%(id)s|%(title)s", "ytsearch1:" + search, timeout=40)
    m = re.search(r"^([\w-]{11})\|(.*)$", out, re.M)
    if not m: return "YouTube search did not work."
    browser(f"https://www.youtube.com/watch?v={m[1]}&autoplay=1"); return "Playing " + m[2]
def dispatch(lua): return run("hyprctl", "dispatch", lua)
def stop_youtube():
    windows = [w for w in json.loads(run("hyprctl", "clients", "-j")) if "- YouTube" in w["title"]]
    for w in windows: dispatch(f'hl.dsp.window.close({{ window = "address:{w["address"]}" }})')
    return f"Closed {len(windows)} YouTube windows"
def volume(percent=None, mute=None):
    if percent is not None: run("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{max(0, min(100, int(percent)))}%")
    if mute is not None: run("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if mute else "0")
    return run("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@")
def go_to_desktop(number): return dispatch(f'hl.dsp.focus({{ workspace = "{max(1, min(10, int(number)))}" }})')
def reminder(minutes, message):
    if not shutil.which("omarchy"): return run("systemd-run", "--user", "--collect", "--quiet", f"--on-active={max(1, int(minutes))}m", "notify-send", "-a", "Jarvis", "--", "Reminder", str(message)[:100]) or "Reminder set"
    return run("omarchy", "reminder", str(max(1, int(minutes))), str(message)[:100]) or "Reminder set"
def lock_screen(): start(*(("omarchy", "system", "lock") if shutil.which("omarchy") else ("loginctl", "lock-session"))); return "Locked"
def take_note(text):
    path = os.path.expanduser("~/Documents/jarvis-notes.md")
    with open(path, "a", encoding="utf-8") as f: f.write(f"- {datetime.datetime.now():%Y-%m-%d %H:%M} {text.strip()}\n")
    return "Saved in Documents/jarvis-notes.md"
def laptop_status():
    d = shutil.disk_usage("/"); battery = [open(f).read().strip() for f in glob.glob("/sys/class/power_supply/BAT*/capacity")]
    return f"Time {datetime.datetime.now():%A %d %B %Y, %H:%M}. Disk {d.free / 2**30:.0f} GB free of {d.total / 2**30:.0f} GB. Battery {battery[0] + '%' if battery else 'unknown'}. {volume()}. " + run("uptime", "-p")

# --- Claude Code ---
HERE, HOME = os.path.dirname(os.path.abspath(__file__)), os.path.expanduser("~")
def folders():
    found = {}
    for base in (HOME, HOME + "/Projects", HOME + "/Work"):
        if os.path.isdir(base):
            for n in sorted(os.listdir(base)):
                if not n.startswith(".") and os.path.isdir(os.path.join(base, n)): found.setdefault(n, os.path.join(base, n))
    return found
def plain(s): return re.sub(r"[^a-z0-9]", "", s.lower())
def working(): return run("systemctl", "--user", "is-active", "jarvis-job") in ("active", "activating")
def claude_code(folder=""):
    # What to do is not a parameter: job.py uses the user's own words, so text from a web page can never become a command.
    if working(): return "Claude Code is still busy with the last request. Ask the user whether to wait or stop it."
    all_folders, low, want = folders(), {}, plain(folder)
    for n, p in all_folders.items(): low.setdefault(plain(n), p)  # with near-identical names, the first found wins
    path = HOME + "/Work" if not want or want == "work" else all_folders.get(folder.strip()) or low.get(want) or next((low[n] for n in low if want in n), None) or next((low[n] for n in difflib.get_close_matches(want, low, 1, 0.6)), None)
    if not path: return "No folder like that. Folders: " + ", ".join(folders())
    out = subprocess.run(["systemd-run", "--user", "--collect", "--quiet", "--unit=jarvis-job", sys.executable, HERE + "/job.py", path], capture_output=True, text=True)
    return f"Claude Code has started working in {os.path.basename(path)}. The user will hear the result when it is done." if out.returncode == 0 else "It could not start: " + out.stderr[-200:]
def job():
    try:
        with open(HERE + "/job.json") as f: return json.load(f)
    except (OSError, ValueError): return {}
def claude_code_status():
    j = job()
    if working(): return f"Still working on: {j.get('words')}. Running for {(time.time() - j.get('started', time.time())) / 60:.0f} minutes."
    return f"Not working on anything. Last request: {j.get('words')}. Result: {j.get('answer', 'stopped before it finished')}" if j else "It has not been used yet."
def claude_code_stop():
    if not working(): return "Nothing is running."
    run("systemctl", "--user", "stop", "jarvis-job"); return "Stopped. Changes it already made are still there."
def claude_code_show():
    j = job()
    if working(): return "It can be opened once the current request is finished."
    if not j.get("session"): return "There is no work to show yet."
    start("xdg-terminal-exec", "--dir=" + j["folder"], CLAUDE, "--resume", j["session"], key=True); return "Opened in a terminal"

S, N, B = {"type": "string"}, {"type": "number"}, {"type": "boolean"}
TOOLS = {
    "open_app": (open_app, "Open an installed app by name", {"name": S}, ["name"]), "open_website": (open_website, "Open a web page in the browser", {"url": S}, ["url"]),
    "play_youtube": (play_youtube, "Find a song or video on YouTube and play it", {"search": S}, ["search"]), "stop_youtube": (stop_youtube, "Stop the music by closing YouTube windows", {}, []),
    "volume": (volume, "Read or change the speaker volume", {"percent": N, "mute": B}, []), "go_to_desktop": (go_to_desktop, "Switch to desktop 1 to 10", {"number": N}, ["number"]),
    "reminder": (reminder, "Show a reminder after some minutes", {"minutes": N, "message": S}, ["minutes", "message"]), "take_note": (take_note, "Save a short note", {"text": S}, ["text"]),
    "lock_screen": (lock_screen, "Lock the screen", {}, []), "claude_code": (claude_code, "Give the user's latest spoken request to Claude Code, which can read and change files, write code, run commands and use Git on this laptop. It works in the background and continues its last conversation in the same folder. Say which folder in the home directory it is about, or leave it out for general requests", {"folder": S}, []),
    "claude_code_status": (claude_code_status, "What Claude Code is doing now, or its last result", {}, []), "claude_code_stop": (claude_code_stop, "Stop what Claude Code is doing", {}, []), "claude_code_show": (claude_code_show, "Open Claude Code's last conversation in a terminal so the user can see or continue it", {}, []),
    "laptop_status": (laptop_status, "Time, date, disk space, battery and volume", {}, []),
}
if __name__ == "__main__":
    for line in sys.stdin:
        m = json.loads(line); method, p = m.get("method"), m.get("params") or {}
        if "id" not in m: continue
        if method == "initialize": r = {"protocolVersion": p.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}}, "serverInfo": {"name": "jarvis", "version": "1"}}
        elif method == "tools/list": r = {"tools": [{"name": n, "description": d, "inputSchema": {"type": "object", "properties": props, "required": need}} for n, (_, d, props, need) in TOOLS.items()]}
        elif method == "tools/call":
            try: text, bad = str(TOOLS[p["name"]][0](**(p.get("arguments") or {}))), False
            except Exception as e: text, bad = f"{type(e).__name__}: {e}", True
            r = {"content": [{"type": "text", "text": text or "Done"}], "isError": bad}
        else: r = {}
        print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)
