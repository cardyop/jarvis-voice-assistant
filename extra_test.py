import actions as a, jarvis as j, job, numpy as np, subprocess, time
got = []; a.subprocess = type("S", (), {**{k: getattr(subprocess, k) for k in ("DEVNULL", "Popen")}, "run": staticmethod(lambda c, **k: got.append(c[-1]) or type("R", (), {"returncode": 0, "stdout": "inactive", "stderr": ""}))})
for name in ("Documents", "documents", "Downloads", "", "../../etc", "/etc", "nothing like this"): got.clear(); a.claude_code(name); print("folder", repr(name), "->", got[-1] if got[-1] != "jarvis-job" else "refused")
a.subprocess = subprocess
job.save(job.JOB, {"folder": "/tmp", "finished": 1, "answer": "old news"}); said = []
class V: chime = lambda s, *n: None; say = lambda s, t: said.append(t)
class E(j.Ears):
    def __init__(self): j.SetLogLevel(-1); self.vosk = j.Model(j.HOME + "/models/vosk"); self.level, self.tail = 3000.0, np.zeros(160)
def quiet():
    for i in range(60):
        if i == 20: job.save(job.JOB, {"folder": "/tmp", "finished": 2, "answer": "fresh news"})
        time.sleep(0.01); yield bytes(j.CHUNK * 2)
j.notify = lambda *x, **k: None; j.Jarvis(quiet(), E(), V(), None).run(); print("read out once, and only new results:", said == ["fresh news"], said)
subprocess.run(["systemd-run", "--user", "--collect", "--quiet", "--unit=jarvis-job", "sleep", "60"]); print("status:", a.claude_code_status()[:30], "| busy:", a.claude_code("Work")[:28], "| stop:", a.claude_code_stop(), "| stopped:", not a.working())
