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
│   ├── check_claims.py     # runs each component's verifier, reports coverage
│   └── make_figures.py     # collects manuscript figures from the components
├── Makefile
├── setup_repo.ps1          # one-shot git init + submodules + GitHub push (Windows)
├── SETUP.md
├── LICENSE
└── CITATION.cff
```

## Reproducing

```bash
make verify        # assert every headline number in the paper
make verify-fast   # assertions only: no re-optimisation, no figure regen
make figures       # regenerate all manuscript figures from component outputs
make paper         # build paper/main.pdf (needs pdflatex + texlive-publishers)
make rerun-layer1  # full re-run of the coherent-layer experiments
make rerun-layer2  # full re-run of the multi-state campaigns (long)
```

`make verify` is the claim-level gate. It does not re-implement the component
checks: it runs each component's own verifier and gates on its exit code, then
reports which manuscript claims were asserted and which were not. A claim that
no step covers is a failure, not a silent omission.

```bash
python verify/check_claims.py --list        # steps and their manuscript coverage
python verify/check_claims.py               # run everything
python verify/check_claims.py --only synaptic
python verify/check_claims.py --no-figures  # assertions only, skip figure regen
python verify/check_claims.py --fast         # skip the slow re-optimisation
```

| Step | Entry point | Manuscript sections |
|---|---|---|
| `benchmarks` | `diff-negf/verification/benchmarks_bw_tmm.py` | IV-A |
| `kwant` | `diff-negf/verification/kwant_crosscheck.py` | IV-A |
| `gradients` | `diff-negf/verification/gradient_families.py` | IV-B |
| `gradients-resonance` | `diff-negf/verification/gradient_resonance.py` | IV-B |
| `surrogate` | `diff-negf/surrogate/evaluate_worstcase.py` | IV-C |
| `inverse-design` | `diff-negf/inverse_design/single_target_demo.py` (slow) | IV-D |
| `multiseed-stats` | `diff-negf/inverse_design/sweep_statistics.py` | IV-D |
| `synaptic` | `diff-negf-synaptic/src/verify.py` | VI-A to VI-E |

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
