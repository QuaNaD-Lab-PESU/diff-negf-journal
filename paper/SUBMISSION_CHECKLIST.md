# JCEL Submission — everything the portal will ask, ready to paste

Portal: https://submission.springernature.com/new-submission/10825/3

## Files to upload

| Portal slot | File |
|---|---|
| Manuscript (LaTeX source) | `main.tex` |
| Compiled PDF | `main.pdf` (24 pp, built 3-pass, zero errors) |
| Class/style files | `sn-jnl.cls`, `bst/` folder (all .bst files) |
| Figures | `Fig1.png` … `Fig12.png` |
| Cover letter | `cover_letter.pdf` |

Upload the source files exactly as named — the portal rejects submissions
without a complete editable source set. Figures are already named in
Springer's required `FigN` scheme and are referenced that way in the source.

## Fields to fill (copy-paste ready)

**Title**
Backpropagating Through the Barrier: A Verified Differentiable NEGF Stack for
Quantum-Transport Device Inverse Design

**Article type**: Original Research / Regular article

**Author**: Shreyus Goutham Kumar (sole, corresponding)
- Affiliation: Quantum and Nano Devices (QuaNaD) Laboratory, Department of
  Electronics and Communication Engineering, PES University -- Electronic City
  Campus, Bengaluru 560100, Karnataka, India
- Email: shreyasgouatham@pes.edu
- ORCID: 0000-0002-4713-5362

**Keywords** (6): NEGF; quantum transport; inverse design; adjoint method;
differentiable physics; analog in-memory computing

**Abstract**: copy from `main.tex` (224 words — inside the 150–250 limit).

## Declarations the interface will ask for

These MUST be entered in the submission interface — the interface entries are
what get published, not just the manuscript text. The manuscript's
"Statements and Declarations" section already matches; enter the same:

**Funding**: No external funding was received for this work.

**Competing interests**: The author declares no competing interests.

**Author contributions**: S.G.K. is the sole author: he conceived the study,
developed the code, performed all simulations and verification, and wrote the
manuscript.

**Data availability**: All code, data and scripts that regenerate every
figure, table and asserted number are openly available. Version of record:
Zenodo, https://doi.org/10.5281/zenodo.21923107 (self-contained archive
including both component codebases). Development:
https://github.com/QuaNaD-Lab-PESU/diff-negf-journal. The coherent-transport
layer is separately archived at https://doi.org/10.5281/zenodo.21510020.

## Questions the portal may ask

- **Preliminary conference versions?** Yes — indicate that two earlier
  conference-style reports on individual components are subsumed and
  substantially extended here (this transparency is required by the
  guidelines and is already stated in the cover letter).
- **Suggested reviewers** (optional): pick 3–5 independent researchers in
  differentiable device simulation / NEGF / analog IMC, different countries
  and institutions, none you have co-authored with. Provide institutional
  emails.
- **Graphical abstract** (optional): skip, or supply at first submission
  only — it cannot be added later. Fig1 cropped to the two-layer stack
  schematic would serve if you want one.

## Peer-review anonymity

JCEL uses single-anonymous review (reviewer names hidden, author names
visible), so the named public repository and Zenodo record are fine as-is.
If the editorial office unexpectedly requests double-anonymous handling,
respond that an anonymised data link can be provided.

## Pre-click sanity checks

- [ ] `main.pdf` opens; p.1 shows title/author/ORCID; last pages show
      References then Statements and Declarations
- [ ] Reference [numbers] in text render, no "??" anywhere
- [ ] 39/49 references carry DOI links; remaining 10 have none available
- [ ] Data availability names both Zenodo DOIs
- [ ] Repo is public and `git clone --recursive` + `verify/check_claims.py`
      passes from a clean environment (verified 13 Aug 2026: 7 ok / 1
      skipped / 0 failed; 17/18 claims)
