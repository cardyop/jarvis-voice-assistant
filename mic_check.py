"""Measures the microphone for 2 seconds. Nothing is saved."""
import subprocess, numpy as np
p = subprocess.Popen(["parec","--raw","--format=s16le","--rate=16000","--channels=2","--latency-msec=50"], stdout=subprocess.PIPE)
a = np.frombuffer(p.stdout.read(16000*4*3), "<i2").reshape(-1,2).astype(float)[8000:]; p.kill()
for c in (0,1):
    x=a[:,c]; d=x-x.mean(); f=np.abs(np.fft.rfft(d*np.hanning(len(d)))); q=np.fft.rfftfreq(len(d),1/16000); r=np.sqrt((d.reshape(-1,1600)**2).mean(1)) if len(d)%1600==0 else np.array([d.std()])
    print("LR"[c],"offset",round(x.mean()),"clipped %.1f%%"%(100*(np.abs(x)>32000).mean()),"rms",round(d.std()),"loudness over time",r.astype(int).tolist()[::3],"strongest Hz",[round(q[i]) for i in np.argsort(f)[-4:]])
