"""Analog MNIST training with the hafnia staircases, using the repo's s4 tile and training loop
unchanged (imported from the repo file given as argv[1]); MNIST directory is argv[2].
usage: python3 -I train_v3.py <path to s4_analog_training.py> <mnist dir> <config> <seeds> <out json>"""
import sys, json, os, time, importlib.util
import numpy as np
spec = importlib.util.spec_from_file_location("s4", sys.argv[1]); s4 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s4)
mn, cfg, seeds, out = sys.argv[2], sys.argv[3], [int(s) for s in sys.argv[4].split(",")], sys.argv[5]
st = json.load(open(os.path.join(os.path.dirname(os.path.abspath(out)), "train_staircases.json")))
Xtr, ytr, Xte, yte = s4.load_mnist(mn)
res = json.load(open(out)) if os.path.exists(out) else {}
for sd in seeds:
    if str(sd) in res: continue
    t0 = time.time(); hist = s4.run("fp32" if cfg == "fp32" else "analog", None if cfg == "fp32" else np.array(st[cfg]), sd, Xtr, ytr, Xte, yte)
    res[str(sd)] = hist; json.dump(res, open(out, "w"), indent=1)
    print(f"{cfg} seed {sd}: final acc {hist[-1]*100:.2f}%  per epoch {[round(h*100,2) for h in hist]} ({time.time()-t0:.0f}s)", flush=True)
