"""Figures 1-4 of the hafnia synapse manuscript, drawn from the files in results/.
usage: python make_figs.py   (writes figures/Figure_1.pdf ... Figure_4.pdf)"""
import json, sys, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'code'))
import hafnia_design_v3 as D
R = os.path.join(HERE, 'results', ''); OUT = os.path.join(HERE, 'figures', '')
INK, INK2, RULE = '#191919', '#666666', '#d9d9d9'
S1, S2, S3 = '#257de0', '#f47230', '#00b894'
plt.rcParams.update({'pdf.fonttype': 42, 'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.edgecolor': INK2, 'axes.linewidth': 0.6,
    'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2, 'xtick.labelcolor': INK, 'ytick.labelcolor': INK, 'text.color': INK,
    'axes.spines.top': False, 'axes.spines.right': False, 'xtick.major.width': 0.6, 'ytick.major.width': 0.6, 'legend.frameon': False,
    'axes.grid': True, 'grid.color': RULE, 'grid.linewidth': 0.5, 'lines.linewidth': 1.4, 'lines.markersize': 4, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.02})
ck = json.load(open(R + 'hafnia_results.json')); v3b = ck['v3b']
def panel(ax, s): ax.text(-0.02, 1.06, s, transform=ax.transAxes, fontsize=9, fontweight='bold', va='bottom', ha='right')
def nl(g):
    g = np.asarray(g); x = np.linspace(0, 1, len(g)); return np.max(np.abs((g - g[0]) / (g[-1] - g[0]) - x))

# ---------------- Fig. 1: band profiles and staircases ----------------
G = D.build_grid(); z = np.load(R + 'dph_optimised.npz')
th = {k: complex(v) for k, v in dict(tFE=1.0, tIL=0.3, EFd=0.05, Vbi=0.153, Pr=float(z['Pr']) * D.UC).items()}
P = D.profiles(G, th); x = np.real(P['x']); x = x - x[G['nS']]          # zero at the Si/SiO2 interface
fig, ax = plt.subplots(1, 2, figsize=(7.0, 2.7), gridspec_kw={'wspace': 0.32})
cm = plt.get_cmap('Blues')
for k in range(16):
    U = np.real(P['U']) - z['phis'][k]; ax[0].plot(x, U, color=cm(0.3 + 0.65 * k / 15), lw=0.9)
ax[0].axhline(0.05, color=INK2, lw=0.9, ls=(0, (4, 3)))
ax[0].text(-2.42, 0.17, r'$E_\mathrm{F}$', color=INK, fontsize=8)
ax[0].set_xlim(-2.5, 2.0); ax[0].set_ylim(-1.2, 4.1); ax[0].set_xlabel('position (nm)'); ax[0].set_ylabel('conduction-band edge (eV)')
for xx, s_ in ((-1.4, 'n$^+$ Si'), (0.13, 'SiO$_2$'), (0.8, 'HZO'), (1.65, 'metal')):
    ax[0].text(xx, 3.72, s_, ha='center', fontsize=7.5, color=INK)
ax[0].annotate('state 1', xy=(-0.2, 0.47), xytext=(-1.75, 1.3), fontsize=7.5, arrowprops=dict(arrowstyle='-', color=INK2, lw=0.6))
ax[0].annotate('state 16', xy=(-0.2, -0.29), xytext=(-1.75, -0.9), fontsize=7.5, arrowprops=dict(arrowstyle='-', color=INK2, lw=0.6))
panel(ax[0], 'a')
ts = json.load(open(R + 'train_staircases.json')); k = np.arange(1, 17)
norm = lambda g: (np.asarray(g) - g[0]) / (g[-1] - g[0])
ax[1].plot(k, np.linspace(0, 1, 16), color=INK2, lw=0.9, ls=(0, (4, 3)), label='ideal (linear)')
ax[1].plot(k, norm(ts['optimised']), color=S1, marker='o', mec='white', mew=0.5, label=f"optimised, NL = {nl(ts['optimised']):.3f}")
ax[1].plot(k, norm(ts['reference']), color=S2, marker='o', mec='white', mew=0.5, label=f"reference, NL = {nl(ts['reference']):.3f}")
ax[1].plot(k, norm(ts['exponential']), color=S3, marker='o', mec='white', mew=0.5, label=f"exponential, NL = {nl(ts['exponential']):.3f}")
ax[1].legend(loc='upper left', fontsize=7.5, handlelength=1.8, borderaxespad=0.2)
ax[1].set_xlabel('polarisation state $k$'); ax[1].set_ylabel('normalised conductance'); ax[1].set_xticks([1, 4, 8, 12, 16]); ax[1].set_xlim(0.5, 16.5)
panel(ax[1], 'b')
fig.savefig(OUT + 'Figure_1.pdf'); plt.close(fig)
print('fig1 NL:', {n: round(float(nl(ts[n])), 4) for n in ts}, 'on/off', {n: round(ts[n][-1] / ts[n][0], 2) for n in ts})

# ---------------- Fig. 2: the two design rules ----------------
tm = json.load(open(R + 'thick_v3b_ref.json')); eq = {**json.load(open(R + 'eqsi_A.json')), **json.load(open(R + 'eqsi_B.json'))}
fig, ax = plt.subplots(1, 2, figsize=(7.0, 2.7), gridspec_kw={'wspace': 0.3})
cm = plt.get_cmap('Blues'); tILs = sorted({v['tIL'] for v in tm.values()})
for i, t in enumerate(tILs):
    rows = sorted([v for v in tm.values() if v['tIL'] == t], key=lambda r: r['tFE'])
    ax[0].plot([r['tFE'] for r in rows], [r['NL'] for r in rows], color=cm(0.35 + 0.6 * i / (len(tILs) - 1)), marker='o', mec='white', mew=0.5)
    ax[0].text(3.06, rows[-1]['NL'], f"{t:.1f} nm", fontsize=7.5, va='center')
ax[0].text(3.06, max(v['NL'] for v in tm.values()) + 0.017, 'SiO$_2$', fontsize=7.5, va='center')
ax[0].set_xlabel('HZO thickness (nm)'); ax[0].set_ylabel('non-linearity NL'); ax[0].set_xlim(0.9, 3.45); ax[0].set_xticks([1.0, 1.4, 1.8, 2.2, 2.6, 3.0])
panel(ax[0], 'a')
sc = v3b['objective_scan_along_Vbi_R30']
ax[1].plot([r['Vbi'] for r in sc], [r['NL'] for r in sc], color=INK)
sl = ck['earlier']['v3']['electrode_offset_slice_R30']
e5 = sorted((v['Vbi'], v['NL']) for k_, v in eq.items() if k_.startswith('e05_'))
ax[1].plot([a for a, b in e5], [b for a, b in e5], color=INK2, ls=(0, (4, 2)), marker='s', mec='white', mew=0.5)
ax[1].annotate('coherent', xy=(0.06, 0.152), xytext=(-0.005, 0.118), fontsize=7.5, arrowprops=dict(arrowstyle='-', color=INK2, lw=0.6))
ax[1].annotate('thermalised silicon', xy=(0.25, 0.148), xytext=(0.15, 0.178), fontsize=7.5, arrowprops=dict(arrowstyle='-', color=INK2, lw=0.6))
ax[1].set_xlabel('electrode offset $V_\\mathrm{bi}$ (V)'); ax[1].set_ylabel('non-linearity NL'); ax[1].set_xlim(-0.02, 0.32)
panel(ax[1], 'b')
fig.savefig(OUT + 'Figure_2.pdf'); plt.close(fig)

# ---------------- Fig. 3: dephasing ----------------
dp = v3b['dephasing']; fig, ax = plt.subplots(1, 2, figsize=(7.0, 2.6), gridspec_kw={'wspace': 0.3})
for dev, col, lab in (('reference', S2, 'reference'), ('optimised', S1, 'optimised')):
    r = dp['voltage_all'][dev]; g = sorted(float(q) for q in r if float(q) > 0)
    keyof = {float(q): q for q in r}
    NL = [r[keyof[q]]['NL'] for q in g]; OO = [r[keyof[q]]['onoff'] for q in g]
    ax[0].plot(np.array(g) * 1e3, NL, color=col, marker='o', mec='white', mew=0.5); ax[1].plot(np.array(g) * 1e3, OO, color=col, marker='o', mec='white', mew=0.5)
    ax[0].axhline(r[keyof[0.0]]['NL'], color=col, lw=0.8, ls=(0, (4, 3)))
    ax[0].text(0.115, NL[0] + (0.006 if dev == 'reference' else 0.006), lab, fontsize=7.5)
    ax[1].text(0.115, OO[0] + (-3.6 if dev == 'reference' else 1.3), lab, fontsize=7.5)
for a in ax:
    a.set_xscale('log'); a.set_xlabel('probe coupling $\\gamma$ (meV)'); a.axvline(D.KT * 1e3, color=INK2, lw=0.8, ls=':')
ax[0].text(D.KT * 1e3 * 1.08, 0.184, '$k_\\mathrm{B}T$', fontsize=7.5); ax[1].text(D.KT * 1e3 * 1.08, 33.0, '$k_\\mathrm{B}T$', fontsize=7.5)
ax[0].set_ylabel('non-linearity NL'); ax[1].set_ylabel('on/off ratio'); ax[1].set_ylim(0, 36)
panel(ax[0], 'a'); panel(ax[1], 'b')
fig.savefig(OUT + 'Figure_3.pdf'); plt.close(fig)

# ---------------- Fig. 4: analog training ----------------
tr = v3b['analog_training']['results']; fig, ax = plt.subplots(figsize=(3.4, 2.7))
names = [('optimised', 'optimised'), ('reference', 'reference'), ('offset_m0p1', '$-0.1$ V'), ('offset_m0p3', '$-0.3$ V'), ('offset_m0p6', '$-0.6$ V'), ('exponential', 'exponential')]
xs = [float(nl(ts[n])) for n, _ in names]; ys = [tr[n]['final_acc_mean'] for n, _ in names]; es = [tr[n]['sem'] for n, _ in names]
ax.errorbar(xs, ys, yerr=es, fmt='o', color=S1, mec='white', mew=0.5, ecolor=INK2, elinewidth=0.8, capsize=2, ms=5)
ax.axhline(tr['ideal']['final_acc_mean'], color=INK2, lw=0.9, ls=(0, (4, 3))); ax.text(0.405, tr['ideal']['final_acc_mean'] + 0.2, 'ideal 16-state', fontsize=7.5, ha='right')
off = {'optimised': (0.0, -0.95, 'center'), 'reference': (0.0, 0.5, 'center'), 'offset_m0p1': (0.0, -0.95, 'center'), 'offset_m0p3': (0.012, -0.1, 'left'), 'offset_m0p6': (-0.012, -0.1, 'right'), 'exponential': (0.0, -0.95, 'center')}
for (n, lab), xx, yy in zip(names, xs, ys):
    dx, dy, ha = off[n]; ax.text(xx + dx, yy + dy, lab, fontsize=7.5, ha=ha)
ax.set_xlabel('staircase non-linearity NL'); ax.set_ylabel('test accuracy (%)'); ax.set_xlim(0.08, 0.41); ax.set_ylim(83.6, 91.8)
fig.savefig(OUT + 'Figure_4.pdf'); plt.close(fig)
print('fig4:', [(n, round(a, 3), round(b, 2), round(c, 2)) for (n, _), a, b, c in zip(names, xs, ys, es)])
print('thermalised scan EF0.05:', [(a, round(b, 4)) for a, b in e5])
