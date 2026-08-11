# diff-negf-journal

Reproducibility repository for the journal manuscript

> **Verified Differentiable NEGF for Device Inverse Design: From Transmission
> Targets to Synaptic Weight-Update Characteristics**
> S. Goutham Kumar, Quantum and Nano Devices (QuaNaD) Lab, Department of
> Electronics and Communication Engineering, PES University – Electronic City
> Campus, Bengaluru, India.

This repository is the single entry point for the journal-length work that
merges and extends two earlier conference-length manuscripts. It does not
duplicate their code: it **pins them as submodules** and adds the
journal-level verification driver, the cross-layer figures, and the LaTeX
source.

## Component repositories

| Submodule | Content | Archive |
|---|---|---|
| `components/diff-negf` | Coherent layer: classical + differentiable effective-mass NEGF solver, benchmark ladder, potential–transmission dataset with OOD splits, FNO/MLP surrogates, inverse-design protocol | Zenodo DOI [10.5281/zenodo.21510020](https://doi.org/10.5281/zenodo.21510020) |
| `components/diff-negf-synaptic` | Self-consistent layer: multi-state Poisson–NEGF forward model, IFT adjoint + gradient audit, weight-update loss, campaigns A–D, analog-training evaluation | DOI pending (v1.0.0) |

```bash
git clone --recurse-submodules https://github.com/QuaNaD-Lab-PESU/diff-negf-journal
cd diff-negf-journal
```

If you have already cloned without submodules:

```bash
git submodule update --init --recursive
```

First-time setup of this repository (initialising git, adding the submodules,
creating and pushing the GitHub remote) is described in
[`SETUP.md`](SETUP.md); on Windows, `setup_repo.ps1` does it in one command.

## Layout

```
diff-negf-journal/
├── paper/                  # LaTeX source (IEEEtran, journal option)
│   ├── main.tex
│   └── figs/               # figures, one PNG per figure in the manuscript
├── components/             # pinned submodules (see table above)
├── verify/                 # journal-level verification driver
│   ├── claims.yaml         # every headline number in the paper -> source artefact
│   ├── check_claims.py     # asserts claims.yaml against archived component data
│   └── make_figures.py     # collects manuscript figures from the components
├── Makefile
├── setup_repo.ps1          # one-shot git init + submodules + GitHub push (Windows)
├── SETUP.md
├── LICENSE
└── CITATION.cff
```

## Reproducing

```bash
make verify        # assert every headline number in the paper (fast, archived data)
make figures       # regenerate all manuscript figures from component outputs
make paper         # build paper/main.pdf (needs pdflatex + texlive-publishers)
make rerun-layer1  # full re-run of the coherent-layer experiments
make rerun-layer2  # full re-run of the multi-state campaigns (long)
```

`make verify` is the claim-level gate: it walks `verify/claims.yaml`, which maps
each number reported in the paper to the artefact that produced it, and fails
loudly on any mismatch. The table below lists the anchors it checks.

| Claim | Value | Section |
|---|---|---|
| Rectangular-barrier error at `a = 0.0125 nm` | 7.96e-6 | IV-A |
| Breit–Wigner deviation | 3.3e-16 | IV-A |
| Transfer-matrix cross-check (double barrier) | 1.2e-10 | IV-A |
| Kwant cross-check | 1.17e-12 | IV-A |
| Differentiable vs. NumPy solver | 3.4e-14 | IV-B |
| Autodiff vs. central FD (worst family) | 1.8e-7 | IV-B |
| FNO in-family / OOD-tall relative L2 | 3.7% / 14.6% | IV-C |
| Designed resonance peak | E = 0.160 eV, T = 1.000 | IV-D |
| Multi-state on/off ratio, baseline NL | 31.2, NL = 0.28 | VI-A |
| IFT adjoint vs. branch-consistent FD (worst) | 9.7e-6 | VI-B |
| Champion staircase | NL = 0.155, on/off 7.00 | VI-D |
| Finer-grid re-simulation | NL = 0.1551, ≤1.6% deviation | VI-D |
| MNIST champion vs. un-designed | 90.25% vs. 88.31% | VI-E |

## Notes

- The AIHWKit companion notebook (`components/diff-negf-synaptic/notebooks/`)
  is provided for exact-toolkit reproduction. Toolkit-native execution is
  currently blocked by a binary-compatibility defect in the AIHWKit 1.1.0 PyPI
  wheel; the notebook runs unchanged once a corrected wheel ships.
- All results here are simulation-only. Design outputs are stated as
  fabrication-ready stack specifications; experimental collaboration is
  welcome.

## Licence

Code: MIT. Manuscript text and figures: CC BY 4.0.

## Citing

See `CITATION.cff`. Please cite the journal manuscript and, where the
underlying solver is used directly, the base Zenodo record
[10.5281/zenodo.21510020](https://doi.org/10.5281/zenodo.21510020).
