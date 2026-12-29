"""Plays made-up speech through the real pipeline, without the microphone or speakers."""
import json, sys, time, numpy as np
import jarvis as j
quiet = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
ears, voice = j.Ears(), j.Voice(); log = []
voice.play = lambda raw, rate=None: log.append(len(raw)); j.notify = lambda *a, **k: None
def speak(text):
    a = np.frombuffer(voice.sound(text), "<i2").astype(np.float32); n = int(len(a) * j.RATE / voice.rate)
    return np.interp(np.linspace(0, len(a), n, endpoint=False), np.arange(len(a)), a)
gap = lambda s: np.zeros(int(s * j.RATE))
def play(*parts):
    a = np.concatenate([speak(p) if isinstance(p, str) else gap(p) for p in parts]) * quiet
    a = (a + np.random.default_rng(1).normal(0, 60 * quiet, len(a)) - 400 + 500 * np.sin(np.arange(len(a)) / j.RATE * 6)).clip(-32000, 32000).astype("<i2").tobytes()
    for i in range(0, len(a) - j.CHUNK * 2, j.CHUNK * 2): yield a[i:i + j.CHUNK * 2]
class Fake:
    def ready(self): pass
    def ask(self, w): return "ok " + w
class Anyone:
    def knows(self, *a): return True
    def learn(self, *a): return ""
def go(name, want, *parts):
    t, x = time.time(), j.Jarvis(play(*parts), ears, voice, Fake(), Anyone()); x.words = None; x.run(); ok = want(x.words)
    print("ok  " if ok else "FAIL", name, "|", x.words, f"| {time.time() - t:.1f}s", flush=True); return ok
r = [go("full request", lambda w: w and "youtube" in w.lower() and "over" not in w.lower() and "hammer" not in w.lower(), 1, "It's hammer time.", 1, "Please open YouTube and play a relaxing song.", 0.6, "Over and out.", 1.5),
     go("no pauses", lambda w: w and "disk" in w.lower(), 1, "It's hammer time. How much disk space do I have left? Over and out.", 1.5),
     go("the word over inside", lambda w: w and "bridge" in w.lower() and "river" in w.lower(), 1, "It's hammer time.", 0.8, "Tell me about the bridge over the river, and find out how old it is.", 0.8, "Over and out.", 1.5),
     go("normal talk is ignored", lambda w: w is None, 1, "The time is half past ten. I need a hammer for this nail.", 1, "We went out over and over again, it was summer time.", 1, "What time is dinner? Over and out.", 1.5),
     go("nothing sent without over and out", lambda w: w is None, 1, "It's hammer time.", 1, "Delete everything.", 27)]
sys.exit(not all(r))
