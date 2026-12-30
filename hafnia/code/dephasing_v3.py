"""
Dephasing study for the hafnia synapse (v3 model), adapted from the repo's s6_dephasing.py.

Buttiker probes with self-energy -i*gamma/2 on every interior node; the self-consistent
potential of every state is frozen at its coherent solution (the equilibrium density does
not depend on the probes, so this is exact in linear response).
Two probe types are evaluated:
  'voltage'   (the repo's protocol): each probe carries zero TOTAL current. Transmissions
              are thermally averaged first, then the probe potentials are solved:
                 G = 2 [ Tbar_RL + Tbar_Rp A^-1 Tbar_pL ],  A from Tbar.
              A carrier absorbed at one energy is re-emitted with a thermal spread, so
              this includes energy relaxation within the thermal window. In this stack
              the metal has states below the Si band edge, so carriers can relax into the
              accumulation layer and tunnel from there; the energy window therefore
              extends below E = 0.
  'dephasing' each probe carries zero current AT EVERY ENERGY (phase and momentum
              relaxation only): T_eff(E) = T_RL + T_Rp A(E)^-1 T_pL, then thermal average.
              Only E > 0 contributes (the Si lead has no states below its band edge).
"""
import numpy as np, json, sys, time
import hafnia_design_v3 as D
KT = D.KT
WHERE = 'all'      # 'all': probes on every interior node (repo protocol); 'si': on the silicon nodes only

def gvec(G, gamma):
    g = np.zeros(G['N'])
    if WHERE == 'all': g[1:-1] = gamma
    else: g[1:G['nS']] = gamma          # pure-Si nodes; the Si/SiO2 interface node and the oxides carry none
    return g

def mdf(E, EF):
    x = (E - EF) / (2 * KT); return 1.0 / (4 * KT * np.cosh(x) ** 2)

def sweeps(G, P, U, E, gamma):
    """right continued fraction r and diagonal Gd of the Green function with probes."""
    N = G['N']; tau = np.real(P['tau']); kin = np.real(P['kin'])
    eta = D.ETA if gamma == 0.0 else min(D.ETA, gamma * 1e-4)
    zl = E + 1j * D.ETA; off = U[-1]
    SL = D.lead_sigma(zl, G['tL'], zl); SR = D.lead_sigma(zl - off, G['tR'], zl - off)
    d = (E[None, :] + 1j * eta - U[:, None] - kin[:, None]).astype(complex)
    d[0] -= SL; d[-1] -= SR; d += 0.5j * gvec(G, gamma)[:, None]
    t2 = (tau * tau)[:, None]
    l = np.empty_like(d); l[0] = d[0]
    for i in range(1, N): l[i] = d[i] - t2[i - 1] / l[i - 1]
    r = np.empty_like(d); r[-1] = d[-1]
    for i in range(N - 2, -1, -1): r[i] = d[i] - t2[i] / r[i + 1]
    Gd = np.empty_like(d)
    Gd[0] = 1 / (d[0] - t2[0] / r[1]); Gd[-1] = 1 / (d[-1] - t2[-1] / l[-2])
    for i in range(1, N - 1): Gd[i] = 1 / (d[i] - t2[i - 1] / l[i - 1] - t2[i] / r[i + 1])
    GamL = -2 * np.imag(SL); GamR = -2 * np.imag(SR)
    return r, Gd, GamL, GamR

def tmatrix(G, P, U, E, gamma):
    """T[a, b, e] = Gam_a Gam_b |G_ab|^2 for all terminal pairs (node order; 0 = Si lead,
    N-1 = metal lead, interior nodes = probes). |G_ab| from the tridiagonal identity
    |G_ab| = |G_aa| prod_{k=a+1..b} |tau_{k-1}/r_k|, accumulated in log space."""
    N = G['N']; tau = np.real(P['tau'])
    r, Gd, GamL, GamR = sweeps(G, P, U, E, gamma)
    S = np.vstack([np.zeros(len(E)), np.cumsum(np.log(np.abs(tau[:, None] / r[1:])), axis=0)])
    lg = np.log(np.abs(Gd))
    Gam = np.repeat(gvec(G, gamma)[:, None], len(E), axis=1); Gam[0] = GamL; Gam[-1] = GamR
    T = np.zeros((N, N, len(E)))
    for a in range(N - 1):
        Tab = Gam[a] * Gam[a + 1:] * np.exp(2 * (lg[a] + S[a + 1:] - S[a]))
        T[a, a + 1:] = Tab; T[a + 1:, a] = Tab
    return T

def _solve(T, pr=None):
    """effective two-terminal transmission from a terminal-pair matrix T (..., N, N);
    pr: indices of the probe nodes (default: all interior nodes)."""
    N = T.shape[-1]; pr = np.arange(1, N - 1) if pr is None else pr
    term = np.concatenate([[0], pr, [N - 1]])
    T = T[..., term, :][..., :, term]
    Tpp = T[..., 1:-1, 1:-1]; TpL = T[..., 1:-1, 0]; TRp = T[..., -1, 1:-1]
    diag = T[..., 1:-1, :].sum(axis=-1)
    A = -Tpp.copy(); idx = np.arange(A.shape[-1]); A[..., idx, idx] = diag
    sc = np.maximum(diag, 1e-300)                       # row scaling (solution unchanged)
    x = np.linalg.solve(A / sc[..., None], (TpL / sc)[..., None])[..., 0]
    res = np.max(np.abs(np.einsum('...ij,...j->...i', A, x) - TpL), axis=-1) / np.maximum(np.max(np.abs(TpL), axis=-1), 1e-300)
    return T[..., -1, 0] + np.einsum('...i,...i->...', TRp, x), res

def grids(EF, gamma, npos=1200):
    q = np.linspace(0.0, np.sqrt(EF + 14 * KT), npos); dq = q[1] - q[0]
    wq = np.full(npos, dq); wq[0] = wq[-1] = dq / 2
    Ep, wp = (q * q)[1:], (2 * q * wq)[1:]
    step = min(gamma / 4, 5e-4) if gamma > 0 else 5e-4
    nn = int(np.ceil((14 * KT - EF) / step)) + 1 if 14 * KT > EF else 0
    En = np.linspace(EF - 14 * KT, 0.0, nn, endpoint=False) + 0.5 * (14 * KT - EF) / nn     # midpoint rule below the band edge
    wn = np.full(nn, (14 * KT - EF) / nn)
    return Ep, wp, En, wn

def conductance(G, P, phi, EF, gamma, kind, chunk=24, npos=1200):
    """effective conductance (2e^2/h units incl. spin) of one state; returns (G, residual)."""
    U = np.real(P['U']) - np.real(phi)
    Ep, wp, En, wn = grids(EF, gamma, npos)
    if gamma == 0.0:
        r, Gd, GamL, GamR = sweeps(G, P, U, Ep, 0.0); tau = np.real(P['tau'])
        lgG0N = np.log(np.abs(Gd[0])) + np.sum(np.log(np.abs(tau[:, None] / r[1:])), axis=0)
        return 2 * np.sum(GamL * GamR * np.exp(2 * lgG0N) * mdf(Ep, EF) * wp), 0.0
    pr = np.nonzero(gvec(G, gamma))[0]
    if kind == 'dephasing':
        tot, worst = 0.0, 0.0
        for c0 in range(0, len(Ep), chunk):
            sl = slice(c0, c0 + chunk); T = np.moveaxis(tmatrix(G, P, U, Ep[sl], gamma), 2, 0)
            Te, res = _solve(T, pr); tot += np.sum(Te * mdf(Ep[sl], EF) * wp[sl]); worst = max(worst, float(res.max()))
        return 2 * tot, worst
    E = np.concatenate([En, Ep]); w = np.concatenate([wn, wp]) * mdf(np.concatenate([En, Ep]), EF)
    Tbar = np.zeros((G['N'], G['N']))
    for c0 in range(0, len(E), 4 * chunk):
        sl = slice(c0, c0 + 4 * chunk); Tbar += tmatrix(G, P, U, E[sl], gamma) @ w[sl]
    Te, res = _solve(Tbar, pr)
    return 2 * float(Te), float(res)

def unit_test():
    """gate 1: fast recursions and pair identity vs a dense inverse, on the real device grid."""
    G = D.build_grid(); th = {k: complex(v) for k, v in dict(tFE=1.3, tIL=0.5, Pr=5 * D.UC, EFd=0.08, Vbi=0.1).items()}
    P = D.profiles(G, th); N = G['N']; rng = np.random.default_rng(3)
    U = np.real(P['U']) - 0.2 * rng.random(N); gamma = 4e-3; E = np.array([-0.07, 0.04, 0.11, 0.22])
    T = tmatrix(G, P, U, E, gamma); tau = np.real(P['tau']); kin = np.real(P['kin']); worst = 0.0
    for j, e in enumerate(E):
        zl = np.array([e + 1j * D.ETA]); SL = D.lead_sigma(zl, G['tL'], zl)[0]; SR = D.lead_sigma(zl - U[-1], G['tR'], zl - U[-1])[0]
        d = (e + 1j * min(D.ETA, gamma * 1e-4) - U - kin).astype(complex); d[0] -= SL; d[-1] -= SR; d += 0.5j * gvec(G, gamma)
        Gf = np.linalg.inv(np.diag(d) + np.diag(tau, 1) + np.diag(tau, -1))
        Gam = gvec(G, gamma); Gam[0] = -2 * SL.imag; Gam[-1] = -2 * SR.imag
        Td = Gam[:, None] * Gam[None, :] * np.abs(Gf) ** 2; np.fill_diagonal(Td, 0)
        m = Td > 1e-200; worst = max(worst, float(np.max(np.abs(T[:, :, j][m] - Td[m]) / Td[m])))
    assert worst < 1e-8, worst
    print(f"gate 1 (T matrix vs dense inverse, 4 energies incl. one below the band edge): worst rel dev {worst:.1e}")

if __name__ == "__main__":
    unit_test()
