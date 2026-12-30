"""Coherent thickness map with the final (moving-grid, deep-electrode) model at on/off 30, 16 states.
usage: thick_v3b.py <outfile> <EFd> <Vbi>"""
import numpy as np, json, sys, time, os
import hafnia_design_v3 as D
UC = D.UC; sv = np.linspace(-1, 1, 16); G = D.build_grid()
fn, EFd, Vbi = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
out = json.load(open(fn)) if os.path.exists(fn) else {}
def stair(tFE, tIL, p):
    th = {k: complex(v) for k, v in dict(tFE=tFE, tIL=tIL, EFd=EFd, Vbi=Vbi, Pr=p * UC).items()}
    return np.real(D.staircase(G, th, sv)[0])
for tIL in (0.3, 0.5, 0.7, 0.9, 1.2):
    p_guess = None
    for tFE in (1.0, 1.4, 1.8, 2.2, 2.6, 3.0):
        key = f"{tIL}:{tFE}"
        if key in out: p_guess = out[key]['Pr_uC']; continue
        t0 = time.time(); p0 = p_guess * 0.8 if p_guess else 7.7 * (1.0 / tFE); p1 = p0 * 1.05
        g0, g1 = stair(tFE, tIL, p0), stair(tFE, tIL, p1); y0, y1 = np.log(g0[-1] / g0[0]), np.log(g1[-1] / g1[0]); n = 2
        while abs(y1 - np.log(30)) > 2e-4 and n < 10:
            p2 = min(max(p1 + (np.log(30) - y1) * (p1 - p0) / (y1 - y0), 0.3), 14.0)
            g2 = stair(tFE, tIL, p2); p0, y0, p1, y1, g1 = p1, y1, p2, np.log(g2[-1] / g2[0]), g2; n += 1
        m = D.metrics(g1); out[key] = dict(tIL=tIL, tFE=tFE, EFd=EFd, Vbi=Vbi, Pr_uC=p1, NL=m['NL'], onoff=m['onoff'], monotonic=bool(m['monotonic']), G1=m['G1'], GK=m['GK'], G=g1.tolist())
        p_guess = p1; json.dump(out, open(fn, 'w'), indent=1)
        print(f"tIL {tIL} tFE {tFE}: Pr {p1:.3f} NL {m['NL']:.4f} on/off {m['onoff']:.3f} mono {m['monotonic']} G1 {m['G1']:.2e} [{n} staircases, {time.time()-t0:.0f}s]", flush=True)
