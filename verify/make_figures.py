#!/usr/bin/env python3
"""Collect manuscript figures from the pinned component repositories.

Usage:  python3 verify/make_figures.py --out paper/figs

Each manuscript figure is produced by a script in one of the two component
submodules. This driver runs those scripts (when --regen is passed) and copies
the resulting files into paper/figs under the names main.tex expects.

Figures whose source is not present (submodule not checked out, or the
component has not been run yet) are reported and skipped, so a partial
checkout still gives a useful report instead of a traceback.
"""
import argparse
import os
import shutil
import subprocess
import sys

L1 = "components/diff-negf"
L2 = "components/diff-negf-synaptic"

# manuscript figure name -> (component root, regeneration script, produced file)
FIGURES = {
    "fig01_solver_validation":    (L1, "scripts/fig_solver_validation.py",   "figures/solver_validation.png"),
    "fig02_grid_convergence":     (L1, "scripts/fig_convergence.py",         "figures/grid_convergence.png"),
    "fig03_bw_transfermatrix":    (L1, "scripts/fig_additional_checks.py",   "figures/bw_transfermatrix.png"),
    "fig04_gradient_verification":(L1, "scripts/fig_gradient_audit.py",      "figures/gradient_verification.png"),
    "fig05_fno_surrogate":        (L1, "scripts/fig_surrogate.py",           "figures/fno_surrogate.png"),
    "fig06_inverse_design_rtd":   (L1, "scripts/fig_inverse_design.py",      "figures/inverse_design_rtd.png"),
    "fig07_multiseed":            (L1, "scripts/fig_multiseed.py",           "figures/multiseed.png"),
    "fig08_multistate_forward":   (L2, "scripts/fig_forward_model.py",       "figures/multistate_forward.png"),
    "fig09_campaign_trajectories":(L2, "scripts/fig_campaigns.py",           "figures/campaign_trajectories.png"),
    "fig10_designed_staircases":  (L2, "scripts/fig_staircases.py",          "figures/designed_staircases.png"),
    "fig11_mnist":                (L2, "scripts/fig_mnist.py",               "figures/mnist_training.png"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="paper/figs")
    ap.add_argument("--root", default=".")
    ap.add_argument("--regen", action="store_true",
                    help="run each component's figure script before copying")
    ap.add_argument("--only", nargs="*", help="restrict to these figure names")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    names = args.only or sorted(FIGURES)
    n_ok = n_skip = n_fail = 0

    for name in names:
        comp, script, produced = FIGURES[name]
        comp_dir = os.path.join(args.root, comp)
        src = os.path.join(comp_dir, produced)
        dst = os.path.join(args.out, name + ".png")

        if not os.path.isdir(comp_dir) or not os.listdir(comp_dir):
            print(f"  {name:<28s} SKIP  {comp} not checked out "
                  f"(git submodule update --init --recursive)")
            n_skip += 1
            continue

        if args.regen:
            script_path = os.path.join(comp_dir, script)
            if not os.path.exists(script_path):
                print(f"  {name:<28s} SKIP  no {script} in {comp}")
                n_skip += 1
                continue
            rc = subprocess.call([sys.executable, script], cwd=comp_dir)
            if rc != 0:
                print(f"  {name:<28s} FAIL  {script} exited {rc}")
                n_fail += 1
                continue

        if not os.path.exists(src):
            print(f"  {name:<28s} SKIP  {produced} not produced yet "
                  f"(re-run with --regen)")
            n_skip += 1
            continue

        shutil.copyfile(src, dst)
        print(f"  {name:<28s} OK    <- {comp}/{produced}")
        n_ok += 1

    print(f"\n{n_ok} copied, {n_skip} skipped, {n_fail} failed")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
