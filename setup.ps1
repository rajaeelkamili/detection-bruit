# setup.ps1 - installe tout le projet sur un PC Windows (a lancer une seule fois)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Check($msg) { if ($LASTEXITCODE -ne 0) { throw $msg } }

Write-Host "1/5 Environnement Python 3.12..." -ForegroundColor Cyan
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw "Le lanceur 'py' est introuvable. Installe Python 3.12 : winget install Python.Python.3.12" }
py -3.12 --version | Out-Null
Check "Python 3.12 est requis : winget install Python.Python.3.12"
if (-not (Test-Path .venv)) { py -3.12 -m venv .venv; Check "Creation du .venv impossible" }
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

Write-Host "2/5 Bibliotheques Python (quelques minutes)..." -ForegroundColor Cyan
& $py -m pip install --upgrade pip
& $py -m pip install --no-deps -r requirements.txt
Check "Installation des bibliotheques Python impossible"

Write-Host "Modele de reconnaissance en continu (Vosk)..." -ForegroundColor Cyan
if (-not (Test-Path models\vosk-model-small-fr-0.22)) {
    New-Item -ItemType Directory -Force models | Out-Null
    Invoke-WebRequest https://huggingface.co/rhasspy/vosk-models/resolve/main/fr/vosk-model-small-fr-0.22.zip -OutFile models\vosk-fr.zip
    Expand-Archive models\vosk-fr.zip models
    Remove-Item models\vosk-fr.zip
}

Write-Host "3/5 Voix de l'equipe..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force profiles | Out-Null
if (-not (Get-ChildItem profiles -Filter *.npz -ErrorAction SilentlyContinue)) {
    Copy-Item profils_equipe\* profiles\ -Force
    Write-Host "    Profils copies depuis profils_equipe."
} else {
    Write-Host "    Profils deja presents."
}

Write-Host "4/5 Web et mobile (npm)..." -ForegroundColor Cyan
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { throw "Node.js 18 ou plus est requis : https://nodejs.org" }
Push-Location frontend; npm install; Check "npm install impossible dans frontend"; Pop-Location
Push-Location mobile; npm install; Check "npm install impossible dans mobile"; Pop-Location

Write-Host "5/5 Adresse du backend pour le telephone..." -ForegroundColor Cyan
if (-not (Test-Path mobile\.env.local)) {
    $cfg = Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq "Up" } | Select-Object -First 1
    if ($cfg) {
        $ip = $cfg.IPv4Address.IPAddress
        Set-Content mobile\.env.local "EXPO_PUBLIC_API_URL=http://${ip}:8000"
        Write-Host "    mobile\.env.local cree avec http://${ip}:8000"
    } else {
        Copy-Item mobile\.env.example mobile\.env.local
        Write-Host "    Adresse non trouvee : modifie mobile\.env.local avec l'IPv4 du PC (ipconfig)."
    }
} else {
    Write-Host "    mobile\.env.local existe deja."
}

Write-Host ""
Write-Host "Installation terminee." -ForegroundColor Green
Write-Host "Lancer le backend :  .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000"
Write-Host "Lancer le web     :  cd frontend ; npm run dev"
Write-Host "Pour le telephone (une fois, PowerShell administrateur) :"
Write-Host '  New-NetFirewallRule -DisplayName "SoundScope 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow'