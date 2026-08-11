<#
.SYNOPSIS
    Initialise the diff-negf-journal repository and push it to GitHub.

.DESCRIPTION
    Run this from inside the repository folder, e.g.

      cd "C:\Users\shreyus\Onedrive_PESU\OneDrive - PESUNIVERSITY\QuaNad Lab\Journal paper\diff-negf-journal"
      powershell -ExecutionPolicy Bypass -File .\setup_repo.ps1

    It initialises git, makes the first commit, adds the two component
    repositories as submodules, creates the GitHub repository (via the gh CLI
    if available), and pushes. Every step is skippable and safe to re-run:
    anything already done is detected and left alone.

.PARAMETER Owner
    GitHub owner / organisation. Default: QuaNaD-Lab-PESU

.PARAMETER RepoName
    Repository name. Default: diff-negf-journal

.PARAMETER Private
    Create the GitHub repository as private (default is public).

.PARAMETER SkipSubmodules
    Do not add the component submodules (useful for an offline first commit).

.PARAMETER NoPush
    Do everything locally but do not create the remote or push.

.EXAMPLE
    .\setup_repo.ps1
.EXAMPLE
    .\setup_repo.ps1 -Private -SkipSubmodules
#>
[CmdletBinding()]
param(
    [string]$Owner = "QuaNaD-Lab-PESU",
    [string]$RepoName = "diff-negf-journal",
    [switch]$Private,
    [switch]$SkipSubmodules,
    [switch]$NoPush
)

$ErrorActionPreference = "Stop"

function Info($m) { Write-Host "==> $m" -ForegroundColor Cyan }
function Ok($m)   { Write-Host "    $m" -ForegroundColor Green }
function Warn($m) { Write-Host "    $m" -ForegroundColor Yellow }

# --- sanity checks ---------------------------------------------------------
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "git is not on PATH. Install Git for Windows from https://git-scm.com/download/win"
}
if (-not (Test-Path ".\README.md") -or -not (Test-Path ".\paper\main.tex")) {
    throw "Run this from inside the diff-negf-journal folder (README.md and paper\main.tex must be here)."
}

$root = (Get-Location).Path
Info "Repository root: $root"
if ($root -match "OneDrive") {
    Warn "This folder is inside OneDrive. Sync and git can race on .git internals."
    Warn "If you hit 'unable to unlink' or index.lock errors, pause OneDrive sync while running git."
}

# --- git identity ----------------------------------------------------------
$uname = (git config --get user.name)  2>$null
$umail = (git config --get user.email) 2>$null
if (-not $uname -or -not $umail) {
    Warn "git user.name / user.email are not set globally."
    Warn 'Set them once:  git config --global user.name "Shreyus Goutham Kumar"'
    Warn '                git config --global user.email "shreyasgouatham@pes.edu"'
    throw "Set your git identity, then re-run."
}

# --- init ------------------------------------------------------------------
if (Test-Path ".\.git") {
    Ok "git repository already initialised"
} else {
    Info "Initialising git repository"
    git init | Out-Null
    git symbolic-ref HEAD refs/heads/main
    Ok "initialised on branch main"
}

# --- first commit ----------------------------------------------------------
$hasCommit = $false
try { git rev-parse HEAD 2>$null | Out-Null; $hasCommit = $LASTEXITCODE -eq 0 } catch { $hasCommit = $false }

if (-not $hasCommit) {
    Info "Creating the first commit"
    git add -A
    git commit -m "Journal manuscript, figures, and claim-level verification driver" | Out-Null
    Ok "committed"
} else {
    Info "Committing any local changes"
    git add -A
    $dirty = git status --porcelain
    if ($dirty) {
        git commit -m "Update manuscript and verification scaffold" | Out-Null
        Ok "committed"
    } else {
        Ok "nothing to commit"
    }
}

# --- submodules ------------------------------------------------------------
if (-not $SkipSubmodules) {
    Info "Adding component repositories as submodules"
    $subs = @(
        @{ Path = "components/diff-negf";          Url = "https://github.com/$Owner/diff-negf.git" },
        @{ Path = "components/diff-negf-synaptic"; Url = "https://github.com/$Owner/diff-negf-synaptic.git" }
    )
    foreach ($s in $subs) {
        $already = (git config --file .gitmodules --get-regexp path 2>$null) -match [regex]::Escape($s.Path)
        $present = Test-Path (Join-Path $s.Path ".git")
        if ($already -and $present) {
            Ok "$($s.Path) already present"
            continue
        }
        try {
            if (Test-Path $s.Path) { Remove-Item $s.Path -Recurse -Force -ErrorAction SilentlyContinue }
            git submodule add --force $s.Url $s.Path
            Ok "added $($s.Path)"
        } catch {
            Warn "could not add $($s.Path): $($_.Exception.Message)"
            Warn "If the repo is private, authenticate first (gh auth login) and re-run."
        }
    }
    git add -A
    $dirty = git status --porcelain
    if ($dirty) { git commit -m "Pin component repositories as submodules" | Out-Null; Ok "committed submodules" }
} else {
    Warn "skipping submodules (-SkipSubmodules)"
}

if ($NoPush) {
    Info "Done (local only, -NoPush given)."
    Write-Host ""
    Write-Host "To publish later:" -ForegroundColor Cyan
    Write-Host "  gh repo create $Owner/$RepoName --public --source=. --remote=origin --push"
    exit 0
}

# --- remote + push ---------------------------------------------------------
$remoteUrl = "https://github.com/$Owner/$RepoName.git"
$hasRemote = (git remote) -contains "origin"

if (-not $hasRemote) {
    if (Get-Command gh -ErrorAction SilentlyContinue) {
        Info "Creating the GitHub repository with the gh CLI"
        $vis = if ($Private) { "--private" } else { "--public" }
        gh repo create "$Owner/$RepoName" $vis --source=. --remote=origin --push
        if ($LASTEXITCODE -eq 0) { Ok "created and pushed to $remoteUrl"; exit 0 }
        Warn "gh repo create failed; falling back to a manual remote"
        git remote add origin $remoteUrl
    } else {
        Warn "gh CLI not found (https://cli.github.com)."
        Warn "Create an EMPTY repository named '$RepoName' under '$Owner' on github.com first."
        Read-Host "Press Enter once the empty repository exists"
        git remote add origin $remoteUrl
    }
} else {
    Ok "remote 'origin' already configured"
}

Info "Pushing to $remoteUrl"
git push -u origin main
Ok "pushed"

Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Check the render of README.md on GitHub."
Write-Host "  2. Enable the Zenodo GitHub integration for $Owner/$RepoName, then cut release v1.0.0"
Write-Host "     to mint the DOI, and replace '[DOI: pending v1.0.0 / Zenodo]' in paper\main.tex."
Write-Host "  3. Fill verify\claims.yaml artefact paths as the component results land."
