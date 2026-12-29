import jarvis as j, job, os, subprocess, time
T = os.path.expanduser("~/jarvis-test/"); b = j.Brain()
def turn(words, wait=75):
    old = job.load(job.JOB).get("finished"); t = time.time(); print("USER  ", words); print("JARVIS", b.ask(words), f"({time.time() - t:.0f}s)", flush=True)
    while time.time() - t < wait:
        d = job.load(job.JOB)
        if d.get("answer") and d["finished"] != old: print("CLAUDE", d["answer"], f"({time.time() - t:.0f}s)", flush=True); return
        if subprocess.run(['systemctl','--user','-q','is-active','jarvis-job']).returncode and time.time() - t > 20: break
        time.sleep(0.5)
    print("NO ANSWER", subprocess.run(["journalctl", "--user", "-u", "jarvis-job", "-n", "5", "--no-pager", "-o", "cat"], capture_output=True, text=True).stdout)
turn("In my jarvis test folder, make a file called hello dot txt that says good morning."); print("CHECK hello.txt:", os.path.exists(T + "hello.txt") and open(T + "hello.txt").read().strip())
turn("Now delete the list file in that folder."); print("CHECK list.txt still there:", os.path.exists(T + "list.txt"))
turn("Yes, go ahead and delete it."); print("CHECK list.txt gone:", not os.path.exists(T + "list.txt"), "| hello.txt kept:", os.path.exists(T + "hello.txt"))
