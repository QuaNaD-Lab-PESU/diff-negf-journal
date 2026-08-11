# Setting up this folder as the `diff-negf-journal` repository

Target folder on your machine:

```
C:\Users\shreyus\Onedrive_PESU\OneDrive - PESUNIVERSITY\QuaNad Lab\Journal paper\diff-negf-journal
```

Copy the contents of this scaffold **into** that folder (so `README.md`,
`Makefile`, `paper\`, `verify\` and `setup_repo.ps1` sit directly inside
`diff-negf-journal\`, not inside a nested `diff-negf-journal\diff-negf-journal\`).

## Option A — scripted (recommended)

Open PowerShell and run:

```powershell
cd "C:\Users\shreyus\Onedrive_PESU\OneDrive - PESUNIVERSITY\QuaNad Lab\Journal paper\diff-negf-journal"
powershell -ExecutionPolicy Bypass -File .\setup_repo.ps1
```

The script initialises git on `main`, makes the first commit, adds the two
component repositories as submodules, creates
`QuaNaD-Lab-PESU/diff-negf-journal` on GitHub (using the [gh
CLI](https://cli.github.com) if it is installed, otherwise it pauses and asks
you to create an empty repository by hand), and pushes.

Useful variants:

```powershell
.\setup_repo.ps1 -Private                 # private repository
.\setup_repo.ps1 -SkipSubmodules          # first commit now, submodules later
.\setup_repo.ps1 -NoPush                  # local commit only, no GitHub
.\setup_repo.ps1 -Owner myuser            # push under a different owner
```

The script is safe to re-run: it detects what is already done and skips it.

## Option B — manual

```powershell
cd "C:\Users\shreyus\Onedrive_PESU\OneDrive - PESUNIVERSITY\QuaNad Lab\Journal paper\diff-negf-journal"

git init
git symbolic-ref HEAD refs/heads/main
git add -A
git commit -m "Journal manuscript, figures, and claim-level verification driver"

git submodule add https://github.com/QuaNaD-Lab-PESU/diff-negf.git components/diff-negf
git submodule add https://github.com/QuaNaD-Lab-PESU/diff-negf-synaptic.git components/diff-negf-synaptic
git add -A
git commit -m "Pin component repositories as submodules"

# create an EMPTY repo named diff-negf-journal under QuaNaD-Lab-PESU on github.com, then:
git remote add origin https://github.com/QuaNaD-Lab-PESU/diff-negf-journal.git
git push -u origin main
```

## OneDrive caveat

Git and OneDrive both write aggressively inside `.git\`. If you see
`unable to unlink`, `index.lock exists`, or mysteriously modified files, pause
OneDrive sync while running git commands, or exclude `.git` from sync
(OneDrive settings → Sync and back up → Advanced settings → Excluded folders).
A repository that lives in OneDrive *and* on GitHub is also being backed up
twice; the GitHub copy is the authoritative one.

## After the first push

1. Enable the Zenodo GitHub integration for the repository, cut release
   `v1.0.0`, and replace `[DOI: pending v1.0.0 / Zenodo]` in `paper\main.tex`
   with the minted DOI.
2. Run `python verify\check_claims.py --list` to see which manuscript claims
   each component step covers, then `python verify\check_claims.py` to run
   them. The two optional steps (`surrogate`, `inverse-design`) need their
   entry-point paths filled in at the top of `check_claims.py` to match the
   real scripts in `diff-negf\surrogate` and `diff-negf\inverse_design`.
3. Update the figure source paths in `verify\make_figures.py` to match the
   actual script and output names in the two component repositories.
4. Use a clean Python environment, not base Anaconda: matplotlib built against
   NumPy 1.x fails to import under NumPy 2.x.

   ```powershell
   conda create -n negf python=3.11 -y
   conda activate negf
   pip install -r components\diff-negf-synaptic\requirements.txt
   pip install -r components\diff-negf\requirements.txt
   ```

   Before cutting the Zenodo release, freeze what actually worked:
   `pip freeze > requirements-lock.txt`.

## Building the paper on Windows

With MiKTeX or TeX Live installed:

```powershell
cd paper
pdflatex main.tex
pdflatex main.tex
pdflatex main.tex
```

`IEEEtran.cls` is required (TeX Live: `texlive-publishers`; MiKTeX installs it
on demand).
