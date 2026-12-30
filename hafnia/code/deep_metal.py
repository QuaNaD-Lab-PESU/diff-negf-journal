"""Robustness check (scratch): same stack, but the top electrode is a deep-band metal
(band bottom W below the Si conduction band edge, mass m_met) held at potential Vbi,
instead of the shallow Si-like electrode of the design model. Non-holomorphic, forward only.
Reuses constants and the Si/oxide parameters of hafnia_forward_trial."""
import numpy as np, sys, json
import hafnia_forward_trial as F
HB2M0, KT, Q_EPS = F.HB2M0, F.KT, F.Q_EPS
ETA_T, ETA_C = 1e-6, 0.040

class Dev:
    def __init__(s, tIL, tFE, EF, Vbi=0.0, W=5.0, m_met=1.0, a=0.1, NE=600, area=25.0):
        s.a, s.EF, s.area, s.Vbi, s.W = a, EF, area, Vbi, W
        x0 = 10.0; x1 = x0 + tIL; x2 = x1 + tFE; Ltot = x2 + 2.0
        s.N = int(round(Ltot / a)) + 1; s.x = np.linspace(0, Ltot, s.N); xh = 0.5 * (s.x[:-1] + s.x[1:])
        m_h = np.full(s.N - 1, 0.26); e_h = np.full(s.N - 1, 11.7); U = np.zeros(s.N)
        Uil, mil, eil = F.INTERLAYER["SiO2"]
        for (xa, xb, Ul, ml, el) in [(x0, x1, Uil, mil, eil), (x1, x2, F.HZO["U"], F.HZO["m"], F.HZO["eps"]), (x2, Ltot + a, -W, m_met, 1.0)]:
            ins = (xh > xa) & (xh < xb); m_h[ins] = ml; e_h[ins] = el
            U += Ul * np.clip(np.minimum(s.x + a / 2, xb) - np.maximum(s.x - a / 2, xa), 0, None) / a
        s.im = int(round(x2 / a))                         # node on the HZO/metal face keeps the cell-averaged U
        s.Ustr, s.tau, s.e_h = U, HB2M0 / (m_h * a * a), e_h
        s.tLl, s.tLr = HB2M0 / (0.26 * a * a), HB2M0 / (m_met * a * a)
        s.isheet = int(round(x1 / a))
        n = s.im - 1; A = np.zeros((n, n))
        for i in range(n):
            A[i, i] = -(e_h[i] + e_h[i + 1])
            if i > 0: A[i, i - 1] = e_h[i]
            if i < n - 1: A[i, i + 1] = e_h[i + 1]
        s.Ainv = np.linalg.inv(A)
        # transmission: E > Si band edge, Simpson in q = sqrt(E) (resolves threshold resonances)
        nq = NE + (NE % 2 == 0); q = np.linspace(0.0, np.sqrt(0.26 + 12 * KT), nq); hq = q[1] - q[0]
        wq = np.ones(nq); wq[1:-1:2] = 4; wq[2:-1:2] = 2; wq = wq * hq / 3
        s.E = (q * q)[1:]; s.wE = (2 * q * wq)[1:]
        Emin = -W - abs(Vbi) - 0.6
        nl = 2 * int(np.ceil((s.E[-1] - Emin) / 0.004 / 2)) + 1; El = np.linspace(Emin, s.E[-1], nl); h = El[1] - El[0]
        w = np.ones(nl); w[1:-1:2] = 4; w[2:-1:2] = 2; w = w * h / 3
        nv = 41; y = np.linspace(0, ETA_C, nv); wy = np.ones(nv); wy[1:-1:2] = 4; wy[2:-1:2] = 2; wy = wy * (y[1] - y[0]) / 3
        s.zc = np.concatenate([Emin + 1j * y, El + 1j * ETA_C]); s.wc = np.concatenate([1j * wy, w.astype(complex)])

def _d(s, U, z):
    SL = F.lead_sigma(z, s.tLl); SR = F.lead_sigma(z - U[-1], s.tLr)
    hs = np.empty(s.N); hs[0] = s.tLl + s.tau[0]; hs[-1] = s.tau[-1] + s.tLr; hs[1:-1] = s.tau[:-1] + s.tau[1:]
    d = (z[None, :] - U[:, None] - hs[:, None]).astype(complex); d[0] -= SL; d[-1] -= SR
    return d, SL, SR

def density(s, U, EF=None):
    EF = s.EF if EF is None else EF
    d, _, _ = _d(s, U, s.zc); t2 = s.tau ** 2; N = s.N
    l = np.empty_like(d); l[0] = d[0]
    for i in range(1, N): l[i] = d[i] - t2[i - 1] / l[i - 1]
    r = np.empty_like(d); r[-1] = d[-1]
    for i in range(N - 2, -1, -1): r[i] = d[i] - t2[i] / r[i + 1]
    Gd = np.empty_like(d); Gd[0] = 1 / (d[0] - t2[0] / r[1]); Gd[-1] = 1 / (d[-1] - t2[-1] / l[-2])
    for i in range(1, N - 1): Gd[i] = 1 / (d[i] - t2[i - 1] / l[i - 1] - t2[i] / r[i + 1])
    f = 1 / (1 + np.exp((s.zc - EF) / KT))
    return -(2 / np.pi) * np.imag((Gd * (f * s.wc)[None, :]).sum(axis=1))

def conductance(s, U):
    z = s.E + 1j * ETA_T; d, SL, SR = _d(s, U, z)
    l = d[0].copy(); logp = np.zeros(len(z))
    for i in range(1, s.N):
        logp += np.log(np.abs(s.tau[i - 1] / l)); l = d[i] - s.tau[i - 1] ** 2 / l
    T = (-2 * np.imag(SL)) * (-2 * np.imag(SR)) * np.exp(2 * (logp - np.log(np.abs(l))))
    x = (s.E - s.EF) / (2 * KT)
    return 2 * np.sum(T / (4 * KT * np.cosh(x) ** 2) * s.wE)

def poisson(s, rho3, sigma):
    b = rho3.copy(); b[s.isheet] += sigma / s.a
    rhs = -Q_EPS * b[1:s.im] * s.a ** 2; rhs[-1] -= s.e_h[s.im - 1] * s.Vbi
    phi = np.full(s.N, s.Vbi); phi[0] = 0.0; phi[1:s.im] = s.Ainv @ rhs
    return phi

def scf(s, sigma, ND3, phi0=None, beta=0.25, tol=1e-9, itmax=2000, m=4):
    phi = poisson(s, np.zeros(s.N), 0.0) if phi0 is None else phi0.copy()
    HF, HX = [], []
    for it in range(itmax):
        n = density(s, s.Ustr - phi); Fr = poisson(s, ND3 - n / (s.a * s.area), sigma) - phi
        if np.max(np.abs(Fr)) < tol: return phi, it + 1, True
        if it % 60 == 59: HF.clear(); HX.clear()
        HF.append(Fr.copy()); HX.append(phi.copy())
        if len(HF) > m + 1: HF.pop(0); HX.pop(0)
        k = len(HF) - 1
        if k >= 1:
            dF = np.array([HF[i + 1] - HF[i] for i in range(k)]).T; dX = np.array([HX[i + 1] - HX[i] for i in range(k)]).T
            g, *_ = np.linalg.lstsq(dF, Fr, rcond=1e-12); phi = phi + beta * Fr - (dX + beta * dF) @ g
        else: phi = phi + beta * Fr
    return phi, itmax, False

def staircase(s, pr_e, K=16):
    # background: flat-band density (Si donors; cancels the metal's own charge and its tail at flat band)
    Uflat = s.Ustr.copy(); ND3 = density(s, Uflat) / (s.a * s.area)
    G, phi, its, ok = [], None, 0, True
    for sg in np.linspace(-1, 1, K):
        phi, it, o = scf(s, sg * pr_e, ND3, phi0=phi); G.append(conductance(s, s.Ustr - phi)); its = max(its, it); ok &= o
    return np.array(G), its, ok

def tuned(R, tIL, tFE, EF, Vbi, W=5.0, m_met=1.0, K=16):
    s = Dev(tIL, tFE, EF, Vbi, W, m_met); UC = 0.0624151
    f = lambda p: staircase(s, p * UC, K)
    p0, p1 = 3.0, 5.0; g0, *_ = f(p0); g1, i1, ok = f(p1); y0, y1 = np.log(g0[-1] / g0[0]), np.log(g1[-1] / g1[0])
    for it in range(8):
        if abs(np.exp(y1) / R - 1) < 0.003: break
        p2 = float(np.clip(p1 + (np.log(R) - y1) * (p1 - p0) / (y1 - y0), 0.2, 40)); g1, i1, ok = f(p2)
        p0, y0, p1, y1 = p1, y1, p2, np.log(g1[-1] / g1[0])
    G = g1; lin = G[0] + (G[-1] - G[0]) * np.arange(K) / (K - 1)
    return dict(tIL=tIL, tFE=tFE, EF=EF, Vbi=Vbi, W=W, Pr_uC=p1, NL=float(np.max(np.abs(G - lin)) / (G[-1] - G[0])), onoff=float(G[-1] / G[0]),
                G1=float(G[0]), mono=bool(np.all(np.diff(G) > 0)), its=i1, conv=bool(ok))

if __name__ == "__main__":
    out = []
    print("A. thickness trend, on/off 10, EF 0.10, Vbi 0, deep metal W=5 eV m=1")
    for (a, b) in [(0.3, 1.0), (0.3, 2.0), (0.8, 1.0), (0.8, 2.0), (1.2, 3.0)]:
        r = tuned(10, a, b, 0.10, 0.0); out.append(r)
        print(f"  SiO2 {a}/HZO {b}: NL {r['NL']:.4f} Pr {r['Pr_uC']:.2f} on/off {r['onoff']:.2f} G1 {r['G1']:.2e} mono {r['mono']} its {r['its']} conv {r['conv']}", flush=True)
    json.dump(out, open("deep_metal_A.json", "w"))
