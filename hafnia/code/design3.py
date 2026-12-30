"""Inverse design on the v3 model at an exactly matched on/off (scratch).
  free variables u = (tFE, tIL, EFd, Vbi) in their box;
  the polarisation Pr is not free: for every u it is solved so that G_K/G_1 = R;
  objective S = mean_k (g_k - k/(K-1))^2 with g_k the normalised staircase
  (+ a quadratic penalty if the required Pr leaves [1, 10] uC/cm^2);
  reduced gradient dS/du_i = S_i - (S_p + pen') c_i / c_p, with c = ln(G_K/G_1) - ln R,
  all partials by complex step through the self-consistent solver; L-BFGS-B with bounds.
usage: design3.py R seed [K]"""
import numpy as np, json, sys, time
from scipy.optimize import minimize
import hafnia_design_v3 as D
UC = D.UC; FREE = ('tFE', 'tIL', 'EFd', 'Vbi')
LO = np.array([D.BOX[k][0] for k in FREE]); HI = np.array([D.BOX[k][1] for k in FREE])
KAPPA = 0.02; PMIN, PMAX = 1.0, 10.0

def SC(Gk, R):
    K = len(Gk); g = (Gk - Gk[0]) / (Gk[-1] - Gk[0])
    return np.mean((g - np.arange(K) / (K - 1)) ** 2), np.log(Gk[-1] / Gk[0]) - np.log(R)

class Prob:
    def __init__(s, R, K=16, p0=5.0):
        s.R, s.sv, s.G, s.p, s.phis, s.nst, s.hist = R, np.linspace(-1, 1, K), D.build_grid(), p0, None, 0, []
    def th(s, u, p):
        d = {k: LO[i] + (HI[i] - LO[i]) * u[i] for i, k in enumerate(FREE)}; d['Pr'] = p * UC
        return {k: complex(v) for k, v in d.items()}
    def solve(s, u, p, phis=None):
        s.nst += 1
        return D.staircase(s.G, s.th(u, p), s.sv, s.phis if phis is None else phis)
    def tune(s, u):
        """secant on Pr so that on/off = R (to 1e-7 in ln)."""
        p0 = s.p; Gk, ph, _ = s.solve(u, p0); c0 = float(np.real(SC(Gk, s.R)[1])); s.phis = ph
        if abs(c0) < 1e-7: return p0, np.real(Gk)
        p1 = p0 * (1 - 0.3 * np.tanh(c0)); Gk, ph, _ = s.solve(u, p1); c1 = float(np.real(SC(Gk, s.R)[1])); s.phis = ph
        for it in range(12):
            if abs(c1) < 1e-7: break
            p2 = float(np.clip(p1 - c1 * (p1 - p0) / (c1 - c0), 0.3, 30.0))
            Gk, ph, _ = s.solve(u, p2); s.phis = ph
            p0, c0, p1, c1 = p1, c1, p2, float(np.real(SC(Gk, s.R)[1]))
        return p1, np.real(Gk)
    def fg(s, u):
        u = np.asarray(u, float); p, Gk = s.tune(u); s.p = p
        S = float(SC(Gk, s.R)[0]); n = len(u); Si = np.zeros(n); ci = np.zeros(n)
        for i in range(n):
            uc = u.astype(complex); uc[i] += 1j * D.CS
            Gc, _, _ = s.solve(uc, p); a, b = SC(Gc, s.R); Si[i], ci[i] = np.imag(a) / D.CS, np.imag(b) / D.CS
        Gc, _, _ = s.solve(u.astype(complex), p + 1j * D.CS); a, b = SC(Gc, s.R); Sp, cp = np.imag(a) / D.CS, np.imag(b) / D.CS
        over, under = max(0.0, p - PMAX), max(0.0, PMIN - p)
        pen, dpen = 0.5 * KAPPA * (over ** 2 + under ** 2), KAPPA * (over - under)
        f = S + pen; g = Si - (Sp + dpen) * ci / cp
        m = D.metrics(Gk); th = {k: float(np.real(v)) for k, v in s.th(u, p).items()}
        s.hist.append(dict(f=f, S=S, nst=s.nst, Pr_uC=p, **m, **th))
        print(f"  eval {len(s.hist):3d} [{s.nst:4d} staircases] S={S:.5e} NL={m['NL']:.4f} on/off={m['onoff']:.3f} tFE={th['tFE']:.3f} tIL={th['tIL']:.3f} "
              f"Pr={p:.2f} EFd={th['EFd']:.3f} Vbi={th['Vbi']*1e3:+.0f}mV", flush=True)
        return f, g

if __name__ == "__main__":
    R = float(sys.argv[1]); seed = int(sys.argv[2]); K = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    P = Prob(R, K); u0 = np.random.default_rng(seed).uniform(0.2, 0.8, 4); t0 = time.time()
    res = minimize(P.fg, u0, jac=True, method="L-BFGS-B", bounds=[(0, 1)] * 4, options=dict(maxiter=40, ftol=1e-9, gtol=1e-6, maxls=10))
    b = min(P.hist, key=lambda h: h['f']); tag = f"d3_R{int(R)}_K{K}_s{seed}"
    json.dump(dict(R=R, seed=seed, K=K, u0=u0.tolist(), u=res.x.tolist(), nit=int(res.nit), nst=P.nst, secs=time.time() - t0, msg=str(res.message), best=b, hist=P.hist), open(tag + ".json", "w"), indent=1)
    print(f"[{tag}] {res.message} nit={res.nit} staircases={P.nst} {time.time()-t0:.0f}s best: NL={b['NL']:.4f} on/off={b['onoff']:.3f} tFE={b['tFE']:.3f} tIL={b['tIL']:.3f} Pr={b['Pr_uC']:.2f} EFd={b['EFd']:.3f} Vbi={b['Vbi']*1e3:+.0f}mV")
