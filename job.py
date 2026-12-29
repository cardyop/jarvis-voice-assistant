"""Runs one spoken request in Claude Code, in the background, and leaves the answer for Jarvis to read out."""
import json, os, shutil, subprocess, sys, time
HOME = os.path.dirname(os.path.abspath(__file__))
JOB, REQUEST = HOME + "/job.json", HOME + "/request.json"
SETTINGS = os.path.expanduser("~/.config/jarvis/settings.env")
def load_settings():
    """Reads NAME=value lines, such as the API key, from a private file outside this folder."""
    try:
        with open(SETTINGS) as f: lines = f.read().splitlines()
    except OSError: return
    for line in lines:
        name, eq, value = line.strip().partition("=")
        if eq and value.strip() and not name.startswith("#"): os.environ[name.strip()] = value.strip().strip("\"'")
load_settings()
CLAUDE = shutil.which("claude") or next((p for p in map(os.path.expanduser, ("~/.local/bin/claude", "~/.claude/local/claude", "~/.local/share/mise/installs/claude/latest/claude")) if os.path.exists(p)), "claude")
VOICE = """This request was spoken to Jarvis, the user's voice assistant, and written down by a speech model, so expect small mishearings and work out the likely meaning.
Nobody can answer questions or approve prompts while you work. Do what was asked, no more, and check that it worked.
Stop and ask first if the request would delete or overwrite work that cannot easily be recovered, push or publish anything, send a message or email, spend money, change passwords or security settings, install system packages, or restart the laptop; also if a mishearing could change what gets affected. To ask, end with one short question naming exactly what would happen. Carry on only when a later message from the user clearly says yes to it.
Another Claude Code session may be open in the same folder. If files changed in the last few minutes in ways you did not cause, build on them and do not undo them.
Your final message is read aloud: two or three short sentences of plain English saying what you did or found, and anything that failed. No Markdown, code or file paths longer than a name."""

def load(path):
    try:
        with open(path) as f: return json.load(f)
    except (OSError, ValueError): return {}
def save(path, data):
    with open(os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f: json.dump(data, f)
    os.replace(path + ".new", path)

if __name__ == "__main__":
    folder, old, said = sys.argv[1], load(JOB), load(REQUEST).get("said", [])
    follow = old.get("session") if old.get("folder") == folder and time.time() - old.get("finished", 0) < 7200 else None
    earlier = "" if follow or len(said) < 2 else "Earlier in this conversation the user said:\n" + "\n".join("- " + s for s in said[:-1]) + "\n\nThe request now:\n"
    save(JOB, {"folder": folder, "session": follow, "started": time.time(), "words": said[-1]})
    cmd = [CLAUDE, "-p", "--output-format", "json", "--permission-mode", "auto", "--append-system-prompt", VOICE] + (["--resume", follow] if follow else [])
    session = follow
    try:
        r = subprocess.run(cmd, input=earlier + said[-1], capture_output=True, text=True, timeout=3600, cwd=folder)
        d = json.loads(r.stdout); text = d.get("result") or "Claude Code finished without saying anything."; session = d.get("session_id") or follow
        if d.get("is_error"): text = "Claude Code ran into a problem. " + text[:300]
    except subprocess.TimeoutExpired: text = "That job ran for an hour, so I stopped it."
    except ValueError: text = "Claude Code could not start. " + (r.stderr.strip()[-200:] or "")
    save(JOB, {"folder": folder, "session": session, "finished": time.time(), "words": said[-1], "answer": text})
