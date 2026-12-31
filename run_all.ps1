<#
.SYNOPSIS
One-command scalable batch runner for India IPO Red-Flag Index (DRHP Red-Flag Swarm v2).
Automatically discovers ANY number of SEBI DRHP PDFs in raw_pdfs/ (1, 10, 20+),
skips already-completed companies (pause/resume safe), runs stateless comparison on top N,
hydrates the IPO Risk Leaderboard web app, and builds web/dist for Vercel.

.USAGE
powershell -ExecutionPolicy Bypass -File .\run_all.ps1
powershell -ExecutionPolicy Bypass -File .\run_all.ps1 -MaxCompanies 1 -CompareTop 1
powershell -ExecutionPolicy Bypass -File .\run_all.ps1 -MaxCompanies 20 -CompareTop 4 -DelaySeconds 10
#>
param(
    [int]$MaxCompanies = 20,
    [int]$CompareTop = 4,
    [int]$DelaySeconds = 5,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
Write-Host "`n=== India IPO Red-Flag Index (DRHP Red-Flag Swarm v2) ===" -ForegroundColor Cyan

$pdfs = Get-ChildItem -Path "raw_pdfs" -Filter "*.pdf" -ErrorAction SilentlyContinue
if (-not $pdfs -or $pdfs.Count -eq 0) {
    Write-Host "`n[ACTION NEEDED] No PDFs found in raw_pdfs\ yet." -ForegroundColor Yellow
    Write-Host "Open raw_pdfs\SEBI_DEC2026_SOURCES.md for direct links to 10-20 December 2026 SEBI DRHPs."
    Write-Host "Drop as many PDFs as you want into $PWD\raw_pdfs\ and re-run this script." -ForegroundColor Cyan
    exit 1
}

Write-Host "Discovered $($pdfs.Count) SEBI DRHP PDF(s) in raw_pdfs\" -ForegroundColor Green

if (-not $env:GEMINI_API_KEY) {
    $secKey = Read-Host "Enter your GEMINI_API_KEY (stays local to this PowerShell window)" -AsSecureString
    $BSTR = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
    $env:GEMINI_API_KEY = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($BSTR)
}

if (-not (Test-Path "vendor\irys-stateful-swarms")) {
    Write-Host "`n[1/5] Cloning dl1683/irys-stateful-swarms..." -ForegroundColor Green
    New-Item -ItemType Directory -Force -Path "vendor" | Out-Null
    git clone https://github.com/dl1683/irys-stateful-swarms.git vendor\irys-stateful-swarms
}

if (-not (Test-Path ".venv")) {
    Write-Host "[2/5] Creating Python virtual environment (.venv)..." -ForegroundColor Green
    python -m venv .venv
}

& .\.venv\Scripts\Activate.ps1

Write-Host "[3/5] Installing irys-stateful-swarms + dependencies..." -ForegroundColor Green
if ((Test-Path "vendor\irys-stateful-swarms\pyproject.toml") -or (Test-Path "vendor\irys-stateful-swarms\setup.py")) {
    pip install --quiet -e .\vendor\irys-stateful-swarms
} elseif (Test-Path "vendor\irys-stateful-swarms\requirements.txt") {
    pip install --quiet -r .\vendor\irys-stateful-swarms\requirements.txt
}
pip install --quiet -r requirements.txt

Write-Host "`n[4/5] Running pause/resume batch pipeline (MaxCompanies=$MaxCompanies, CompareTop=$CompareTop)..." -ForegroundColor Green
$batchArgs = @(
    "scripts\batch_run.py",
    "--max-companies", "$MaxCompanies",
    "--compare-top", "$CompareTop",
    "--delay", "$DelaySeconds"
)
if ($Force) { $batchArgs += "--force" }
python @batchArgs

if (Get-Command npm -ErrorAction SilentlyContinue) {
    Write-Host "`n[5/5] Building production IPO Risk Leaderboard app in web\..." -ForegroundColor Green
    Push-Location web
    npm install
    npm run build
    Pop-Location
    Write-Host "`n[DONE] Ready to preview (cd web && npm run dev) or deploy (npx vercel --cwd web --prod)!" -ForegroundColor Cyan
} else {
    Write-Host "[WARN] Node.js/npm not found. Install Node.js LTS to build web\." -ForegroundColor Yellow
}

