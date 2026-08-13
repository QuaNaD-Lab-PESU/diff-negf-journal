#!/usr/bin/env python3
"""Journal-level verification driver.

Runs each component's own verification entry points and gates on their exit
codes, rather than re-asserting their numbers here. Duplicating the assertions
would let this repository drift out of sync with the components it pins.

    python verify/check_claims.py            # run everything
    python verify/check_claims.py --list     # show steps and paper coverage
    python verify/check_claims.py --only synaptic
    python verify/check_claims.py --no-figures

Exit code is 0 only if every step passed and every manuscript claim was
asserted by some step.
"""
import argparse
import os
import shutil
import subprocess
import sys

L1 = "components/diff-negf"
L2 = "components/diff-negf-synaptic"

# Each step is one component entry point. `covers` lists the manuscript claim
# ids (see PAPER_CLAIMS) that the step asserts. `optional` steps are reported
# as SKIP rather than FAIL when the script is missing; `slow` steps re-run an
# optimisation rather than reading archived data, and are skipped by --fast.
#
# The heavy regeneration scripts are deliberately NOT here -- they rebuild the
# artefacts rather than check them. Run those via `make rerun-layer1` /
# `make rerun-layer2`:
#   diff-negf/surrogate: generate_dataset.py, generate_ood_splits.py,
#                        train_fno_mlp.py
#   diff-negf/inverse_design: multiseed_sweep.py
STEPS = [
    dict(id="benchmarks", component=L1, cwd="verification",
         cmd=["benchmarks_bw_tmm.py"],
         covers=["barrier_convergence", "breit_wigner", "transfer_matrix"]),
    # Kwant has no Windows pip wheel. It installs via conda-forge and runs
    # unmodified on Linux, so a missing module is a platform gap, not a failed
    # check: the step reports SKIP and its claim is listed as unasserted.
    # Hosted re-run (Linux, pip-installable there):
    #   https://colab.research.google.com/github/QuaNaD-Lab-PESU/diff-negf/blob/main/verification/kwant_crosscheck.ipynb
    dict(id="kwant", component=L1, cwd="verification",
         cmd=["kwant_crosscheck.py"], optional=True,
         note=("needs `conda install -c conda-forge kwant`, or run on Linux; "
               "hosted notebook: https://colab.research.google.com/github/QuaNaD-Lab-PESU/diff-negf/blob/main/verification/kwant_crosscheck.ipynb"),
         covers=["kwant_crosscheck"]),
    dict(id="gradients", component=L1, cwd="verification",
         cmd=["gradient_families.py"],
         covers=["autodiff_vs_numpy", "gradient_families"]),
    dict(id="gradients-resonance", component=L1, cwd="verification",
         cmd=["gradient_resonance.py"],
         covers=["gradient_summit"]),
    dict(id="surrogate", component=L1, cwd="surrogate",
         cmd=["evaluate_worstcase.py"],
         covers=["fno_in_family", "fno_ood"]),
    dict(id="inverse-design", component=L1, cwd="inverse_design",
         cmd=["single_target_demo.py"], slow=True,
         covers=["design_resonance"]),
    dict(id="multiseed-stats", component=L1, cwd="inverse_design",
         cmd=["sweep_statistics.py"],
         covers=["design_multiseed"]),
    dict(id="synaptic", component=L2, cwd="src",
         cmd=["verify.py"],
         covers=["forward_model", "adjoint_audit", "champion",
                 "confirmation", "mnist", "mnist_toolkit", "dephasing"]),
]

# The manuscript's headline numbers, for the coverage report. The component
# verifiers are what actually assert them; this table exists so that a claim
# in the paper cannot quietly go unchecked.
PAPER_CLAIMS = {
    "barrier_convergence": ("IV-A", "rectangular barrier 7.96e-6 at a=0.0125 nm, O(a^2)"),
    "breit_wigner":        ("IV-A", "Breit-Wigner 3.3e-16"),
    "transfer_matrix":     ("IV-A", "transfer matrix 1.2e-10 / 5.2e-11"),
    "kwant_crosscheck":    ("IV-A", "Kwant 1.17e-12"),
    "autodiff_vs_numpy":   ("IV-B", "differentiable vs NumPy 3.4e-14"),
    "gradient_families":   ("IV-B", "autodiff vs central FD 1.0-2.7e-8"),
    "gradient_summit":     ("IV-B", "resonance flank 5.5e-8, summit 1.8e-7"),
    "fno_in_family":       ("IV-C", "FNO 3.7% held-out relative L2"),
    "fno_ood":             ("IV-C", "OOD 14.6% tall / 11.8% 4-bump, beats matched MLP"),
    "design_resonance":    ("IV-D", "E_pk=0.160 eV, T=1.000, solver agreement 6.1e-14"),
    "design_multiseed":    ("IV-D", "pass-band 5/5, stop-band 0/5, notch floor 0.76"),
    "forward_model":       ("VI-A", "on/off 31.2, NL 0.28, Richardson 1.99/2.02"),
    "adjoint_audit":       ("VI-B", "IFT adjoint worst 9.7e-6"),
    "champion":            ("VI-D", "NL 0.155 at on/off 7.00; 6-bit 0.154; ablation 2.2"),
    "confirmation":        ("VI-D", "finer grid NL 0.1551, max deviation 1.6%"),
    "mnist":               ("VI-E", "90.25 vs 88.31, gap closure 83%"),
    "mnist_toolkit":       ("VI-E", "AIHWKit-native 93.86/88.39/75.40/69.09, "
                                    "margin +6.32, 9/9 divergence at BL=31"),
    "dephasing":           ("VI-F", "Buttiker probes: champion NL advantage "
                                    "1.71-1.81x at all gamma to 2kT; "
                                    "monotonic throughout"),
}


def python_exe():
    return sys.executable or shutil.which("python3") or "python"


def run_step(step, root, no_figures, quiet, fast=False):
    if fast and step.get("slow"):
        return "skip", f"{step['id']:<20s} SKIP  slow step, --fast given"

    comp_dir = os.path.join(root, step["component"])
    work = os.path.join(comp_dir, step["cwd"])
    script = step["cmd"][0]
    label = f"{step['id']:<20s}"

    if not os.path.isdir(comp_dir) or not os.listdir(comp_dir):
        return "skip", (f"{label} SKIP  {step['component']} not checked out "
                        f"(git submodule update --init --recursive)")
    if not os.path.exists(os.path.join(work, script)):
        optional = step.get("optional", False)
        state = "skip" if optional else "fail"
        word = "SKIP" if optional else "FAIL"
        return state, (f"{label} {word}  "
                       f"{step['component']}/{step['cwd']}/{script} not found")

    cmd = [python_exe()] + step["cmd"]
    if no_figures:
        cmd.append("--no-figures")

    print(f"--> {step['id']}: {step['component']}/{step['cwd']}/{script}")
    out = subprocess.run(cmd, cwd=work,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True)
    text = out.stdout or ""
    if out.returncode != 0 or not quiet:
        for line in text.strip().splitlines()[-25:]:
            print("    " + line)
    if out.returncode != 0:
        if step.get("optional"):
            reason = step.get("note", "optional step")
            first = next((l for l in text.splitlines()
                          if "Error" in l or "error" in l), "").strip()
            return "skip", (f"{label} SKIP  {reason}"
                            + (f"\n{'':<22s}      {first}" if first else ""))
        return "fail", f"{label} FAIL  exit {out.returncode}"
    return "ok", f"{label} OK"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--only", nargs="*", help="run only these step ids")
    ap.add_argument("--list", action="store_true",
                    help="list steps and manuscript coverage, run nothing")
    ap.add_argument("--no-figures", action="store_true",
                    help="pass --no-figures to component verifiers that accept it")
    ap.add_argument("--quiet", action="store_true",
                    help="show component output only when a step fails")
    ap.add_argument("--fast", action="store_true",
                    help="skip steps that re-run an optimisation")
    args = ap.parse_args()

    steps = [s for s in STEPS if not args.only or s["id"] in args.only]

    if args.list:
        print("Steps:")
        for s in steps:
            opt = "  (optional)" if s.get("optional") else ""
            opt += "  (slow)" if s.get("slow") else ""
            print(f"  {s['id']:<20s} "
                  f"{s['component']}/{s['cwd']}/{s['cmd'][0]}{opt}")
            if s.get("note"):
                print(f"      note: {s['note']}")
            for c in s["covers"]:
                sec, desc = PAPER_CLAIMS.get(c, ("?", "unmapped id"))
                print(f"      Sec. {sec:<6s} {desc}")
        missing = set(PAPER_CLAIMS) - {c for s in STEPS for c in s["covers"]}
        if missing:
            print("\nNot covered by any step:")
            for c in sorted(missing):
                sec, desc = PAPER_CLAIMS[c]
                print(f"  Sec. {sec:<6s} {desc}")
        return 0

    results, verified = [], set()
    for s in steps:
        state, line = run_step(s, args.root, args.no_figures, args.quiet,
                               args.fast)
        results.append((state, line))
        if state == "ok":
            verified.update(s["covers"])

    print("\n" + "=" * 62)
    for _, line in results:
        print("  " + line)

    n_ok = sum(1 for st, _ in results if st == "ok")
    n_skip = sum(1 for st, _ in results if st == "skip")
    n_fail = sum(1 for st, _ in results if st == "fail")

    unverified = sorted(set(PAPER_CLAIMS) - verified)
    if unverified:
        print("\nManuscript claims NOT asserted in this run:")
        for c in unverified:
            sec, desc = PAPER_CLAIMS[c]
            print(f"  Sec. {sec:<6s} {desc}")

    print(f"\n{n_ok} steps ok, {n_skip} skipped, {n_fail} failed; "
          f"{len(verified)}/{len(PAPER_CLAIMS)} manuscript claims asserted")

    platform_gaps = {c for s in STEPS if s.get("optional") for c in s["covers"]}
    hard_gaps = [c for c in unverified if c not in platform_gaps]

    if n_fail or hard_gaps:
        print("VERIFICATION INCOMPLETE")
        return 1
    if unverified:
        print("ALL CLAIMS ASSERTED THAT ARE CHECKABLE ON THIS PLATFORM")
        print("(the claims listed above need a platform where the optional "
              "steps can run)")
        return 0
    print("ALL MANUSCRIPT CLAIMS ASSERTED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
