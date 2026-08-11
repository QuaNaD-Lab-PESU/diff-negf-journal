#!/usr/bin/env python3
"""Assert every headline number in the manuscript against archived artefacts.

Usage:  python3 verify/check_claims.py --claims verify/claims.yaml

Each entry in claims.yaml names a value reported in the paper, the JSON
artefact that produced it, and the key (dotted path) to read from that
artefact. Missing artefacts are reported as SKIP so that a partial checkout
still gives a useful report; any mismatch is a hard failure.
"""
import argparse
import json
import os
import sys

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is required: pip install pyyaml")


def dotted(obj, key):
    for part in key.split("."):
        obj = obj[part]
    return obj


def close(got, want, tol_rel, tol_abs):
    if isinstance(want, list):
        return (len(got) == len(want)
                and all(close(g, w, tol_rel, tol_abs) for g, w in zip(got, want)))
    if tol_abs is not None:
        return abs(got - want) <= tol_abs
    if want == 0:
        return abs(got) <= (tol_rel or 0.0)
    return abs(got - want) / abs(want) <= (tol_rel if tol_rel is not None else 1e-6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--claims", default="verify/claims.yaml")
    ap.add_argument("--root", default=".")
    args = ap.parse_args()

    with open(args.claims) as fh:
        spec = yaml.safe_load(fh)

    n_ok = n_skip = n_fail = 0
    for layer, claims in spec.items():
        print(f"\n[{layer}]")
        for c in claims:
            path = os.path.join(args.root, c["artifact"])
            label = f"  {c['id']:<32s} (Sec. {c['section']})"
            if not os.path.exists(path):
                print(f"{label} SKIP  missing {c['artifact']}")
                n_skip += 1
                continue
            with open(path) as fh:
                data = json.load(fh)
            try:
                got = dotted(data, c["key"])
            except (KeyError, TypeError):
                print(f"{label} FAIL  key {c['key']} not in {c['artifact']}")
                n_fail += 1
                continue
            if close(got, c["value"], c.get("tol_rel"), c.get("tol_abs")):
                print(f"{label} OK    {got}")
                n_ok += 1
            else:
                print(f"{label} FAIL  got {got}, paper reports {c['value']}")
                n_fail += 1

    print(f"\n{n_ok} ok, {n_skip} skipped, {n_fail} failed")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
