# Run from anywhere:  powershell -ExecutionPolicy Bypass -File "push.ps1"
param([string]$User = "CoffeeJellyMaster", [string]$Repo = "galawan-ds")
Set-Location $PSScriptRoot
$url = "https://github.com/$User/$Repo.git"
# create the GitHub repo if the GitHub CLI is installed and signed in; otherwise create it by hand at github.com/new
if (Get-Command gh -ErrorAction SilentlyContinue) { gh repo view "$User/$Repo" *> $null; if ($LASTEXITCODE -ne 0) { gh repo create "$User/$Repo" --public } }
# copy every CSV export from the simulation into data\   (make one first: Galawan > Export CSV)
$exports = "..\galawan\simulation\exports"
if (Test-Path $exports) { New-Item -ItemType Directory -Force data | Out-Null; Copy-Item "$exports\*" data -Recurse -Force }
else { Write-Host "No CSV exports yet (galawan\simulation\exports). Pushing the analysis code only." -ForegroundColor Yellow }
# reports are built separately:  python analysis.py data   (then run this script again)
if (-not (Test-Path .git)) { git init; git branch -M main }
git add -A
git commit -m "Galawan data science: analysis and CSV exports"
if (git remote) { git remote set-url origin $url } else { git remote add origin $url }
git push -u origin main
if ($LASTEXITCODE -ne 0) { Write-Host "`nPush failed. Does https://github.com/$User/$Repo exist? Create it (empty, no README) at github.com/new and run this again." -ForegroundColor Yellow }
