"""gamma sweep for the optimised and the reference device (both on the thinnest stack, on/off 30).
usage: dephase_run.py prep | gates | voltage | dephasing"""
import numpy as np, json, sys, time, os
import hafnia_design_v3 as D
import dephasing_v3 as Z
UC = D.UC; sv = np.linspace(-1, 1, 16); KT = D.KT
GAMMAS = [0.0, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2, KT, 5e-2]
DEV = dict(optimised=dict(tFE=1.0, tIL=0.3, EFd=0.05, Vbi=0.153, Pr=8.27),
           reference=dict(tFE=1.0, tIL=0.3, EFd=0.10, Vbi=0.0, Pr=7.7))
G = D.build_grid()

def stair(d, p):
    th = {k: complex(v) for k, v in dict(tFE=d['tFE'], tIL=d['tIL'], EFd=d['EFd'], Vbi=d['Vbi'], Pr=p * UC).items()}
    Gk, phis, _ = D.staircase(G, th, sv); return np.real(Gk), np.array([np.real(p_) for p_ in phis]), th

def prep():
    out = {}
    for name, d in DEV.items():
        p0, p1 = d['Pr'], d['Pr'] * 1.03; g0, _, _ = stair(d, p0); g1, ph, th = stair(d, p1)
        y0, y1 = np.log(g0[-1] / g0[0]), np.log(g1[-1] / g1[0])
        for it in range(10):
            if abs(y1 - np.log(30)) < 1e-6: break
            p2 = p1 + (np.log(30) - y1) * (p1 - p0) / (y1 - y0); g1, ph, th = stair(d, p2); p0, y0, p1, y1 = p1, y1, p2, np.log(g1[-1] / g1[0])
        m = D.metrics(g1); print(f"{name}: Pr {p1:.3f} uC/cm2 on/off {m['onoff']:.4f} NL {m['NL']:.4f} G1 {m['G1']:.3e}")
        np.savez(f"dph_{name}.npz", phis=ph, Gk=g1, Pr=p1)
        out[name] = dict(Pr_uC=p1, Gk=g1.tolist(), **m, **{k: d[k] for k in ('tFE', 'tIL', 'EFd', 'Vbi')})
    json.dump(out, open("dph_devices.json", "w"), indent=1)

def load(name):
    d = DEV[name]; z = np.load(f"dph_{name}.npz")
    th = {k: complex(v) for k, v in dict(tFE=d['tFE'], tIL=d['tIL'], EFd=d['EFd'], Vbi=d['Vbi'], Pr=float(z['Pr']) * UC).items()}
    return D.profiles(G, th), z['phis'], z['Gk'], d['EFd']

def gates():
    Z.unit_test()
    for name in DEV:
        P, phis, Gk, EF = load(name)
        g0 = np.array([Z.conductance(G, P, p, EF, 0.0, 'voltage')[0] for p in phis])
        print(f"gate 2 {name}: gamma=0 path vs the design solver's coherent staircase, worst rel dev {np.max(np.abs(g0 / Gk - 1)):.1e}")
        for j in (0, 15):
            row = [Z.conductance(G, P, phis[j], EF, gm, 'dephasing') for gm in (1e-7, 1e-6, 1e-5)]
            print(f"gate 3 {name} state {j}: G(gamma)/G(0) - 1 for gamma = 1e-7, 1e-6, 1e-5 eV (energy-conserving probes): "
                  + ", ".join(f"{r[0] / g0[j] - 1:+.1e}" for r in row) + f"; worst probe residual {max(r[1] for r in row):.0e}")
    # gate 4: Ohmic scaling on a uniform Si chain (no barrier, same lead on both sides), single energies
    keep = (D.U_IL, D.U_FE, D.M_IL, D.M_FE, D.M_MET, D.W_MET)
    D.U_IL = D.U_FE = 0.0; D.M_IL = D.M_FE = D.M_MET = D.M_SI; D.W_MET = 0.0
    Gu = D.build_grid(); Pu = D.profiles(Gu, {k: complex(v) for k, v in dict(tFE=3.0, tIL=1.2, EFd=0.1, Vbi=0.0, Pr=0.0).items()})
    U = np.zeros(Gu['N']); E = np.array([0.05, 0.10, 0.20])
    R = []
    for gm in (5e-4, 1e-3, 2e-3):
        Te, res = Z._solve(np.moveaxis(Z.tmatrix(Gu, Pu, U, E, gm), 2, 0)); R.append(1 / Te - 1)
        assert np.all(Te <= 1 + 1e-9)
    R = np.array(R)
    print("gate 4 uniform chain: extra resistance (1/T - 1) at gamma = 0.5, 1, 2 meV:", np.array2string(R, precision=4),
          "\n        ratios R(1)/R(0.5), R(2)/R(1) per energy (2 = Ohmic):", np.array2string(R[1] / R[0], precision=3), np.array2string(R[2] / R[1], precision=3))
    T0, _ = Z._solve(np.moveaxis(Z.tmatrix(Gu, Pu, U, E, 1e-9), 2, 0)); print("        T at gamma -> 0 on the uniform chain:", np.array2string(T0, precision=6))
    D.U_IL, D.U_FE, D.M_IL, D.M_FE, D.M_MET, D.W_MET = keep

def sweep(kind):
    fn = f"dph_{kind}_{Z.WHERE}.json"; out = json.load(open(fn)) if os.path.exists(fn) else {n: {} for n in DEV}
    for gm in GAMMAS:
        for name in DEV:
            key = f"{gm:.6g}"
            if key in out[name]: continue
            P, phis, Gk, EF = load(name); t0 = time.time()
            r = [Z.conductance(G, P, p, EF, gm, kind) for p in phis]; g = np.array([x[0] for x in r]); m = D.metrics(g)
            out[name][key] = dict(G=g.tolist(), residual=max(x[1] for x in r), **m)
            json.dump(out, open(fn, "w"), indent=1)
            print(f"[{kind}/{Z.WHERE}] gamma={gm:.4g} {name}: NL {m['NL']:.4f} on/off {m['onoff']:.2f} mono {m['monotonic']} G1 {m['G1']:.3e} GK {m['GK']:.3e} resid {out[name][key]['residual']:.0e} [{time.time()-t0:.0f}s]", flush=True)

if __name__ == "__main__":
    w = sys.argv[1]
    if len(sys.argv) > 2: Z.WHERE = sys.argv[2]
    prep() if w == "prep" else gates() if w == "gates" else sweep(w)
