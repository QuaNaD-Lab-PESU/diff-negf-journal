"""
Differentiable hafnia (HZO) multi-state synapse model, v3.

Stack (left to right):  n+ Si lead | SiO2 interlayer | HZO | metal electrode
  - deep-band metal electrode (band bottom W_MET below the Si conduction band edge,
    mass M_MET) held at the electrode offset Vbi (work-function difference plus any DC
    read bias), which enters as the right Dirichlet value of Poisson;
  - BenDaniel-Duke mass, variable-permittivity Poisson, polarisation sheet on the
    interlayer/HZO plane, screened by the electrode (huge-permittivity region);
  - equilibrium density on a contour in the complex energy plane; transmission on a
    grid uniform in sqrt(E), E > 0 (resolves band-edge resonances);
  - complex-step differentiation through the warm-started self-consistent map.

Layer thicknesses (v3b): the grid moves with the layers. Each oxide layer always holds a
fixed number of cells (N_IL, N_FE), so its cell size is thickness / cells and every
interface sits on a node for any thickness. The model is then analytic in the
thicknesses (no kinks as an edge crosses the grid, which the earlier fixed-grid
box-kernel version had every a/2) and the interfaces stay sharp. Discretisation:
finite volumes on the non-uniform grid, symmetrised with the node volumes:
    k_b = hbar^2/(2 m_b h_b),  v_i = (h_{i-1} + h_i)/2
    H_ii = (k_{i-1} + k_i)/v_i + U_i,   H_{i,i+1} = -k_i / sqrt(v_i v_{i+1})
    Poisson: (eps_b/h_b) differences = -(q/eps0) (rho_i v_i + sheet)
The Si and metal regions keep the uniform step a, so the lead self-energies are unchanged.

Design vector:  tFE [1.0, 3.0] nm, tIL [0.3, 1.2] nm, Pr [1, 10] uC/cm^2,
                EFd [0.05, 0.20] eV (Si doping), Vbi [-0.3, 0.4] V
"""
import numpy as np, json, time, sys

HB2M0 = 0.0380998; KT = 0.025852; Q_EPS = 18.095
ETA = 1e-6                           # real-axis broadening of the transmission
ETA_C = 0.040                        # density contour: Im z (< pi kT)
UC = 0.0624151                       # e/nm^2 per uC/cm^2
L_SI, L_MET, AREA = 10.0, 2.0, 25.0
N_IL, N_FE = 12, 30                  # cells per oxide layer (cell size <= 0.1 nm over the box)
M_SI, E_SI = 0.26, 11.7
U_IL, M_IL, E_IL = 3.1, 0.42, 3.9
U_FE, M_FE, E_FE = 1.5, 0.37, 28.0
W_MET, M_MET, E_MET = 3.0, 1.0, 1e6
EMIN_C = -W_MET - 0.8
CS = 1e-4

BOX = dict(tFE=(1.0, 3.0), tIL=(0.3, 1.2), Pr=(1.0 * UC, 10.0 * UC), EFd=(0.05, 0.20), Vbi=(-0.3, 0.4))
PKEYS = ('tFE', 'tIL', 'Pr', 'EFd', 'Vbi')


def contour_nodes(Emin, Emax, eta, panel=0.025, ng=4, nv=16):
    xg, wg = np.polynomial.legendre.leggauss(ng)
    npan = int(np.ceil((Emax - Emin) / panel)); edges = np.linspace(Emin, Emax, npan + 1)
    hw = 0.5 * np.diff(edges); mid = 0.5 * (edges[:-1] + edges[1:])
    zl = (mid[:, None] + hw[:, None] * xg[None, :]).ravel() + 1j * eta
    wl = (hw[:, None] * wg[None, :]).ravel().astype(complex)
    xv, wv = np.polynomial.legendre.leggauss(nv)
    zv = Emin + 1j * 0.5 * eta * (xv + 1); wvv = 1j * 0.5 * eta * wv
    return np.concatenate([zv, zl]), np.concatenate([wvv, wl])


def build_grid(a=0.1, NE=600, EFmax=0.20, n_il=N_IL, n_fe=N_FE):
    """a: step in the Si and metal regions; n_il, n_fe: cells in the two oxide layers."""
    nS = int(round(L_SI / a)); nM = int(round(L_MET / a))
    N = nS + n_il + n_fe + nM + 1
    q = np.linspace(0.0, np.sqrt(EFmax + 12 * KT), NE); dq = q[1] - q[0]
    wq = np.full(NE, dq); wq[0] = wq[-1] = dq / 2
    zc, wc = contour_nodes(EMIN_C, EFmax + 12 * KT, ETA_C)
    seg = np.concatenate([np.zeros(nS, int), np.ones(n_il, int), np.full(n_fe, 2), np.full(nM, 3)])   # bond material
    return dict(a=a, N=N, nS=nS, nIL=n_il, nFE=n_fe, nM=nM, seg=seg, ife=nS + n_il,
                tL=HB2M0 / (M_SI * a * a), tR=HB2M0 / (M_MET * a * a),
                Egrid=(q * q)[1:], wE=(2 * q * wq)[1:], zc=zc, wc=wc)


def profiles(G, th):
    a, seg = G['a'], G['seg']
    hval = np.array([a, th['tIL'] / G['nIL'], th['tFE'] / G['nFE'], a], complex)
    h = hval[seg]                                              # bond lengths
    m = np.array([M_SI, M_IL, M_FE, M_MET])[seg]; e = np.array([E_SI, E_IL, E_FE, E_MET])[seg]
    Ub = np.array([0.0, U_IL, U_FE, -W_MET])[seg]
    v = np.empty(G['N'], complex); v[1:-1] = 0.5 * (h[:-1] + h[1:]); v[0] = v[-1] = a
    U = np.empty(G['N'], complex); U[1:-1] = (Ub[:-1] * h[:-1] + Ub[1:] * h[1:]) / (h[:-1] + h[1:]); U[0] = Ub[0]; U[-1] = Ub[-1]
    k = HB2M0 / (m * h)
    kin = np.empty(G['N'], complex); kin[1:-1] = (k[:-1] + k[1:]) / v[1:-1]
    kin[0] = G['tL'] + k[0] / a; kin[-1] = k[-1] / a + G['tR']
    tau = k / np.sqrt(v[:-1] * v[1:])
    c = e / h; n = G['N'] - 2
    A = np.zeros((n, n), complex); i = np.arange(n)
    A[i, i] = -(c[:-1] + c[1:]); A[i[1:], i[1:] - 1] = c[1:-1]; A[i[:-1], i[:-1] + 1] = c[1:-1]
    x = np.concatenate([[0.0], np.cumsum(np.real(h))])
    return dict(U=U, tau=tau, kin=kin, v=v, Pinv=np.linalg.inv(A), c_last=c[-1], x=x)


def lead_sigma(E, t, Enom):
    """surface self-energy of a semi-infinite chain. The root is chosen at the
    unperturbed energy Enom (decaying / outgoing), and the perturbed root nearest to
    it is returned, so a complex-step seed in E can never flip the branch."""
    def roots(e):
        w = 1 - e / (2 * t); s = np.sqrt(w * w - 1 + 0j); return w - s, w + s
    n1, n2 = roots(Enom); r0 = np.where(np.abs(n1) <= np.abs(n2), n1, n2)
    z1, z2 = roots(E)
    return -t * np.where(np.abs(z1 - r0) <= np.abs(z2 - r0), z1, z2)


def _branch(G, P, Ueff, z):
    """diagonal of (z - H - Sigma) for complex energies z; returns d, Sigma_L, Sigma_R."""
    off = Ueff[-1]
    SL = lead_sigma(z, G['tL'], z); SR = lead_sigma(z - off, G['tR'], z - np.real(off))
    d = (z[None, :] - Ueff[:, None] - P['kin'][:, None]).astype(complex)
    d[0] -= SL; d[-1] -= SR
    return d, SL, SR


def _diag(d, tau):
    N = d.shape[0]; t2 = (tau * tau)[:, None]
    l = np.empty_like(d); l[0] = d[0]
    for i in range(1, N): l[i] = d[i] - t2[i - 1] / l[i - 1]
    r = np.empty_like(d); r[-1] = d[-1]
    for i in range(N - 2, -1, -1): r[i] = d[i] - t2[i] / r[i + 1]
    Gd = np.empty_like(d)
    Gd[0] = 1 / (d[0] - t2[0] / r[1]); Gd[-1] = 1 / (d[-1] - t2[-1] / l[-2])
    for i in range(1, N - 1): Gd[i] = 1 / (d[i] - t2[i - 1] / l[i - 1] - t2[i] / r[i + 1])
    return Gd


def _g0N(d, tau):
    N = d.shape[0]
    m = d[0].copy(); p = np.ones(d.shape[1], complex)
    for i in range(1, N):
        p = p * (-tau[i - 1] / m); m = d[i] - tau[i - 1] * tau[i - 1] / m
    return p / m


def density(G, P, phi, EF):
    """electrons per node: n_i = -(2/pi) Im int G_ii(z) f(z) dz on the contour,
    written as (i/pi)(I_upper - I_mirror) so it stays holomorphic."""
    U = P['U'] - phi
    if np.min(np.real(U)) < EMIN_C + 0.05: raise RuntimeError("potential below the contour lower end")
    def I(z, w):
        d, _, _ = _branch(G, P, U, z)
        f = 1.0 / (1.0 + np.exp((z - EF) / KT))
        return (_diag(d, P['tau']) * (f * w)[None, :]).sum(axis=1)
    return (1j / np.pi) * (I(G['zc'], G['wc']) - I(np.conj(G['zc']), np.conj(G['wc'])))


def conductance(G, P, phi, EF):
    U = P['U'] - phi; E = G['Egrid']
    dR, SLr, SRr = _branch(G, P, U, E + 1j * ETA); dA, SLa, SRa = _branch(G, P, U, E - 1j * ETA)
    T = (1j * (SLr - SLa)) * (1j * (SRr - SRa)) * _g0N(dR, P['tau']) * _g0N(dA, P['tau'])
    x = (E - EF) / (2 * KT)
    return 2.0 * np.sum(T / (4 * KT * np.cosh(x) ** 2) * G['wE'])


def poisson(G, P, rho3, sheet, Vbi):
    """rho3: charge density per node (e/nm^3); sheet: e/nm^2 on the interlayer/HZO node."""
    b = np.asarray(rho3, complex) * P['v']; b[G['ife']] += sheet
    rhs = -Q_EPS * b[1:-1]; rhs[-1] = rhs[-1] - P['c_last'] * Vbi
    phi = np.zeros(G['N'], complex); phi[1:-1] = P['Pinv'] @ rhs; phi[-1] = Vbi
    return phi


def scf_c(G, P, EF, sheet, ND3, Vbi, phi0=None, tol=1e-10, itmax=400, m=4, beta=0.25):
    vol = P['v'] * AREA
    def Fres(phi):
        return poisson(G, P, ND3 - density(G, P, phi, EF) / vol, sheet, Vbi) - phi
    def run(phi, mm, bb, itm):
        HF, HX = [], []
        for it in range(itm):
            F = Fres(phi)
            if np.max(np.abs(F)) < tol: return phi, it + 1
            if it % 60 == 59: HF.clear(); HX.clear()
            HF.append(F.copy()); HX.append(phi.copy())
            if len(HF) > mm + 1: HF.pop(0); HX.pop(0)
            k = len(HF) - 1
            if k >= 1:
                dF = np.array([HF[i + 1] - HF[i] for i in range(k)]).T
                dX = np.array([HX[i + 1] - HX[i] for i in range(k)]).T
                try:
                    g, *_ = np.linalg.lstsq(dF, F, rcond=1e-12); phi = phi + bb * F - (dX + bb * dF) @ g
                except np.linalg.LinAlgError:
                    phi = phi + bb * F
            else:
                phi = phi + bb * F
        return None, itm
    p0 = poisson(G, P, np.zeros(G['N'], complex), 0.0, Vbi) if phi0 is None else phi0.astype(complex).copy()
    phi, it = run(p0.copy(), m, beta, itmax)
    if phi is not None: return phi, it
    phi, it = run(p0.copy(), 2, 0.05, 4000)
    if phi is not None: return phi, it + itmax
    raise RuntimeError("scf_c fail")


def staircase(G, th, svals, phis=None, tol=1e-10):
    P = profiles(G, th)
    EF = th['EFd']
    ND3 = density(G, P, np.zeros(G['N'], complex), EF) / (P['v'] * AREA)   # flat-band background
    Gk, out, prev, its = [], [], None, 0
    for j, s in enumerate(svals):
        p0 = phis[j] if phis is not None else prev
        phi, it = scf_c(G, P, EF, s * th['Pr'], ND3, th['Vbi'], phi0=p0, tol=tol)
        Gk.append(conductance(G, P, phi, EF)); out.append(phi); prev = phi; its = max(its, it)
    return np.array(Gk), out, its


def metrics(Gk):
    Gk = np.real(np.asarray(Gk)); K = len(Gk); G1, GK = Gk[0], Gk[-1]
    lin = G1 + (GK - G1) * np.arange(K) / (K - 1)
    return dict(NL=float(np.max(np.abs(Gk - lin)) / abs(GK - G1)), onoff=float(GK / G1),
                G1=float(G1), GK=float(GK), monotonic=bool(np.all(np.diff(Gk) > 0)))
