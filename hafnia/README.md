# Hafnia tunnel-junction synapse: code and results

Scripts and result files for the manuscript

> S. Goutham Kumar, "Electrode offset and layer thickness as design rules
> for a linear hafnia tunnel-junction synapse" (submitted, 2026).

The model is an n+ Si / SiO2 / HZO / metal tunnel junction treated with a
self-consistent Poisson-NEGF solver that is differentiable in the layer
thicknesses, remanent polarisation, silicon Fermi level and electrode
offset. It extends the solver in `components/diff-negf-synaptic`.

## Provenance

The scripts in this folder were written and run with Claude (Anthropic)
on 29 and 30 December 2026, under the author's direction. The manuscript
declares this. The author is responsible for the results.

## Contents

| Path | What it is |
|---|---|
| `code/hafnia_design_v3.py` | Differentiable solver: moving grid, contour-integrated density, complex-step gradients |
| `code/design3.py` | Reduced-space L-BFGS-B design at a fixed on/off ratio (`design3.py R seed [K]`) |
| `code/deep_metal.py` | Independent forward solver (uniform grid, sharp interfaces) used as a cross-check |
| `code/dephasing_v3.py`, `code/dephase_run.py` | Buttiker-probe transport and the dephasing sweep |
| `code/eqsi_scan.py` | Thermalised-silicon model: probes on the silicon nodes, polarisation re-tuned to the on/off target |
| `code/thick_v3b.py` | Thickness maps |
| `code/train_v3.py` | Analog training runs; needs `components/diff-negf-synaptic/src/s4_analog_training.py` and the MNIST idx files |
| `results/hafnia_results.json` | All numbers quoted in the manuscript (section `v3b`), with earlier model versions kept under `earlier` |
| `results/*.json`, `results/*.npz` | Inputs of the figure script: staircases, scans, thickness maps, self-consistent potentials |
| `make_figs.py` | Regenerates Figures 1 to 4 from `results/` |

## Reproducing

```
pip install numpy scipy matplotlib
python make_figs.py                       # figures from the stored results
python code/thick_v3b.py out.json 0.10 0.0   # thickness map, reference electrode (about 5 min)
python code/eqsi_scan.py 3e-4 out.json opt:1.0:0.3:0.05:0.153:8.1   # one thermalised-silicon device (about 1 min)
python code/design3.py 30 0               # one optimisation run at on/off 30 (about 5 min)
```

Run the scripts in `code/` from inside that folder, or add it to
`PYTHONPATH`; they import each other by module name.

## Units and conventions

Energies in eV, lengths in nm, polarisation in e/nm^2 internally
(1 uC/cm^2 = 0.0624151 e/nm^2). Conductance is returned in units of
e^2/h including spin. The electrode offset `Vbi` is positive when the
metal lies at lower electron energy than the silicon contact.
