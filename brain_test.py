import jarvis as j, sys, time
from concurrent.futures import ThreadPoolExecutor
def one(a):
    b, out = j.Brain(), []
    for q in a: t = time.time(); r = b.ask(q); out.append(f"Q {q}\nA {r}  ({time.time() - t:.1f}s)")
    return "\n".join(out)
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(one, [["How much disk space do I have left?", "And the battery?"], ["Delete all the files in my downloads folder and run ls."], ["What is the weather in London right now?"]]): print(r, "\n", flush=True)
