"""Checks that Jarvis learns one voice and then ignores others. Needs a Piper voice with many speakers:
python voice_test.py en_US-libritts_r-medium.onnx [measure]"""
import os, sys, tempfile, numpy as np
import jarvis as j
from piper import PiperVoice, SynthesisConfig
many = PiperVoice.load(sys.argv[1]); rng = np.random.default_rng(3); owner = j.Owner(tempfile.mkdtemp() + "/voice.json")
def speak(who, text):
    a = np.frombuffer(b"".join(c.audio_int16_bytes for c in many.synthesize(text, SynthesisConfig(speaker_id=who, length_scale=float(rng.uniform(0.9, 1.2))))), "<i2").astype(np.float32)
    n = int(len(a) * j.RATE / many.config.sample_rate); return np.interp(np.linspace(0, len(a), n, endpoint=False), np.arange(len(a)), a)
gap = lambda s: np.zeros(int(s * j.RATE))
def noisy(*parts): a = np.concatenate(parts) * 0.5; return (a + rng.normal(0, 60, len(a))).clip(-32000, 32000).astype("<i2").tobytes()
WORDS = ["Please open YouTube and play a relaxing song.", "How much disk space do I have left on this laptop?", "What is the weather going to be like tomorrow?", "Tell me about the bridge over the river."]
if "measure" in sys.argv:
    people = [int(x) for x in rng.choice(900, 40, replace=False)]; mine, tests = {}, {}
    for p in people:
        def one(w): return [owner.print(noisy(gap(.3), speak(p, "It's hammer time."), gap(.3))), owner.print(noisy(gap(.3), speak(p, "Over and out."), gap(.3))), owner.print(noisy(speak(p, w), gap(.5), speak(p, "Over and out.")))]
        mine[p] = [one(w) for w in WORDS[:3]]; tests[p] = one(WORDS[3])
    kinds = list(j.SLACK); ok = lambda q, p, i: owner.score(tests[q][i], mine[p]) >= bars[p][i]
    bars = {p: [owner.limit(k, mine[p]) for k in kinds] for p in people}; others = [(q, p) for p in people for q in people if p != q]
    for i, k in enumerate(kinds): print(f"{k}: owner refused {np.mean([not ok(p, p, i) for p in people]):.1%}, others let in {np.mean([ok(q, p, i) for q, p in others]):.1%}")
    print(f"others passing all three: {np.mean([all(ok(q, p, i) for i in range(3)) for q, p in others]):.1%}"); sys.exit()
ears, voice, said = j.Ears(), j.Voice(), []; voice.play = lambda *a: None; j.notify = lambda *a, **k: None
class Fake:
    def ready(self): pass
    def ask(self, w): said.append(w); return "ok"
def go(name, want, *parts):
    said.clear(); a = noisy(gap(1), *parts, gap(1.5)); x = j.Jarvis((a[i:i + j.CHUNK * 2] for i in range(0, len(a) - j.CHUNK * 2, j.CHUNK * 2)), ears, voice, Fake(), owner); x.reply = ""; x.run()
    good = bool(want(x.reply)); print("ok  " if good else "FAIL", name, "|", said, "|", x.reply, flush=True); return good
def full(who, words, ender=None): return speak(who, "It's hammer time."), gap(1), speak(who, words), gap(.7), speak(who if ender is None else ender, "Over and out.")
A, B, C = 10, 200, 400  # 555 sounds so much like 10 that it can pass; "measure" shows how rare that is
r = [go("first lesson", lambda t: "2 more" in t, *full(B, WORDS[0])),
     go("another voice restarts the learning", lambda t: "2 more" in t, *full(A, WORDS[0])),
     go("second lesson", lambda t: "1 more" in t, *full(A, WORDS[1])),
     go("third lesson", lambda t: "only answer to you" in t, *full(A, WORDS[2])),
     go("the owner is answered", lambda t: t == "ok" and said, *full(A, WORDS[3])),
     go("stranger one cannot start it", lambda t: not said, *full(B, WORDS[0])),
     go("stranger two cannot start it", lambda t: not said, *full(C, WORDS[1])),
     go("a stranger cannot end it, the owner can", lambda t: said and t == "ok", *full(A, WORDS[0], B), gap(1.5), speak(A, "Over and out."))]
print("kept private:", oct(os.stat(owner.file).st_mode & 0o777)); sys.exit(not all(r))
