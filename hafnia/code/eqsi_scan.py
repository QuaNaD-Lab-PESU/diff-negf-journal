"""Thermalised-silicon check of the design rules (on/off 30, 16 states).
The silicon side is kept in equilibrium by voltage probes on the Si nodes only (weak coupling gamma);
potentials are the equilibrium SCF potentials of the design solver. For each device the remanent
polarisation is re-tuned so that the on/off ratio of THIS transport model is 30.
usage: eqsi_scan.py <gamma_eV> <outfile> <name:tFE:tIL:EFd:Vbi:Pr0> ..."""
import numpy as np, json, sys, time, os
import hafnia_design_v3 as D
import dephasing_v3 as Z
Z.WHERE = 'si'
UC = D.UC; sv = np.linspace(-1, 1, 16); G = D.build_grid()
gamma = float(sys.argv[1]); fn = sys.argv[2]
out = json.load(open(fn)) if os.path.exists(fn) else {}

def stair(d, p):
    th = {k: complex(v) for k, v in dict(tFE=d['tFE'], tIL=d['tIL'], EFd=d['EFd'], Vbi=d['Vbi'], Pr=p * UC).items()}
    Gk, phis, _ = D.staircase(G, th, sv); P = D.profiles(G, th)
    g = np.array([Z.conductance(G, P, np.real(ph), d['EFd'], gamma, 'voltage')[0] for ph in phis])
    return np.real(Gk), g

for spec in sys.argv[3:]:
    name, tFE, tIL, EFd, Vbi, Pr0 = spec.split(':')
    if name in out: continue
    d = dict(tFE=float(tFE), tIL=float(tIL), EFd=float(EFd), Vbi=float(Vbi)); t0 = time.time()
    p0, p1 = float(Pr0), float(Pr0) * 1.04
    c0, g0 = stair(d, p0); c1, g1 = stair(d, p1); y0, y1 = np.log(g0[-1] / g0[0]), np.log(g1[-1] / g1[0]); n = 2
    while abs(y1 - np.log(30)) > 2e-4 and n < 9:
        p2 = p1 + (np.log(30) - y1) * (p1 - p0) / (y1 - y0); p2 = min(max(p2, 0.5), 14.0)
        c2, g2 = stair(d, p2); p0, y0, p1, y1, c1, g1 = p1, y1, p2, np.log(g2[-1] / g2[0]), c2, g2; n += 1
    m = D.metrics(g1); mc = D.metrics(c1)
    out[name] = dict(**d, gamma=gamma, Pr_uC=p1, NL=m['NL'], onoff=m['onoff'], monotonic=bool(m['monotonic']), G=g1.tolist(),
                     coherent_same_Pr=dict(NL=mc['NL'], onoff=mc['onoff'], G=c1.tolist()), staircases=n, seconds=round(time.time() - t0))
    json.dump(out, open(fn, 'w'), indent=1)
    print(f"{name}: Pr {p1:.3f} NL {m['NL']:.4f} on/off {m['onoff']:.3f} mono {m['monotonic']} | coherent at same Pr: NL {mc['NL']:.4f} on/off {mc['onoff']:.2f} | {n} staircases {time.time()-t0:.0f}s", flush=True)
