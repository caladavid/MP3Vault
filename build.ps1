<#
.SYNOPSIS
    Builds dist\MP3Vault.exe from the hash-verified locks, after the tests pass.

.DESCRIPTION
    1. Creates .venv if missing and installs requirements-dev.txt with --require-hashes.
    2. With -UpdateYtDlp: bumps yt-dlp and yt-dlp-ejs (its JS challenge solver) in both locks (the only supported way to update it), then
       reinstalls them.
    3. Runs pytest and stops if anything fails: a broken build never reaches dist\.
    4. Runs PyInstaller with MP3Vault.spec.

.EXAMPLE
    .\build.ps1                 # rebuild with the current locks
    .\build.ps1 -UpdateYtDlp    # YouTube broke something: newest yt-dlp, test, rebuild
#>
param(
    [switch]$UpdateYtDlp
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'

# Runs a native command and stops the script if it fails ($ErrorActionPreference does not cover
# native exit codes in Windows PowerShell 5.1)
function Invoke-Step {
    param([string]$Title, [scriptblock]$Command)
    Write-Host "`n== $Title" -ForegroundColor Cyan
    # 'Continue' here: tools like PyInstaller log INFO lines to stderr, and under 'Stop' Windows
    # PowerShell 5.1 turns redirected stderr lines into a terminating error. Only the exit code counts.
    $ErrorActionPreference = 'Continue'
    & $Command
    $ErrorActionPreference = 'Stop'
    if ($LASTEXITCODE -ne 0) {
        Write-Host "FAILED: $Title (exit code $LASTEXITCODE)" -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

if (-not (Test-Path -LiteralPath $python)) {
    Invoke-Step 'Create .venv' { py -3.11 -m venv .venv }
}

Invoke-Step 'Install locked dependencies' {
    & $python -m pip install --quiet --require-hashes -r requirements-dev.txt
}

if ($UpdateYtDlp) {
    $before = & $python -c 'import yt_dlp; print(yt_dlp.version.__version__)'
    Invoke-Step 'Update yt-dlp in requirements.txt' {
        & $python -m piptools compile --quiet --generate-hashes --allow-unsafe --strip-extras --upgrade-package yt-dlp --upgrade-package yt-dlp-ejs -o requirements.txt requirements.in
    }
    # requirements-dev.txt is constrained by requirements.txt (-c), so it must follow the new pin
    Invoke-Step 'Update yt-dlp in requirements-dev.txt' {
        & $python -m piptools compile --quiet --generate-hashes --allow-unsafe --strip-extras --upgrade-package yt-dlp --upgrade-package yt-dlp-ejs -o requirements-dev.txt requirements-dev.in
    }
    Invoke-Step 'Install updated locks' {
        & $python -m pip install --quiet --require-hashes -r requirements-dev.txt
    }
    $after = & $python -c 'import yt_dlp; print(yt_dlp.version.__version__)'
    Write-Host "yt-dlp: $before -> $after"
}

Invoke-Step 'Run tests' { & $python -m pytest -q }

Invoke-Step 'Build .exe' { & $python -m PyInstaller --noconfirm --clean MP3Vault.spec }

$version = & $python -c 'import yt_dlp; print(yt_dlp.version.__version__)'
Write-Host "`nDone: dist\MP3Vault.exe (yt-dlp $version)" -ForegroundColor Green
if ($UpdateYtDlp) {
    Write-Host 'Commit requirements.txt and requirements-dev.txt so the repo matches the .exe.'
}
