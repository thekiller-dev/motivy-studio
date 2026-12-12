# Installation de Motivy sur Windows 10/11.
# Clic droit > « Exécuter avec PowerShell », ou :  powershell -ExecutionPolicy Bypass -File installateur\installer.ps1
# Ce script installe ce qui manque (Python 3.12, ffmpeg, Node.js) avec winget, prépare un environnement Python isolé,
# installe l'application de bureau, branche Motivy sur Claude Code, Antigravity et/ou Grok Build, et crée un raccourci.
# Rien n'est envoyé sur Internet en dehors des téléchargements des outils. Relançable sans risque.

param(
    [switch]$Leger,          # machine modeste : pas de flou du décor, rendu plus rapide
    [switch]$PasDeRaccourci  # ne pas créer le raccourci sur le bureau (tests)
)

$ErrorActionPreference = 'Stop'
$Racine = Split-Path -Parent $PSScriptRoot
$Donnees = Join-Path $env:LOCALAPPDATA 'Motivy'
$Venv = Join-Path $Donnees 'venv'

function Etape($t) { Write-Host "`n== $t" -ForegroundColor Cyan }
function Present($cmd) { [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Winget($id) {
    if (-not (Present 'winget')) { throw "winget est absent : installe « App Installer » depuis le Microsoft Store, puis relance." }
    winget install --id $id --silent --accept-package-agreements --accept-source-agreements | Out-Null
}
function RafraichirPath {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

Etape 'Vérification des outils'
$py = $null
foreach ($c in @('py -3.12', 'python')) {
    try { $v = & ([scriptblock]::Create("$c --version")) 2>$null; if ($v -match 'Python 3\.(1[1-9])') { $py = $c; break } } catch {}
}
if (-not $py) { Write-Host 'Python 3.12 absent : installation...'; Winget 'Python.Python.3.12'; RafraichirPath; $py = 'py -3.12' }
if (-not (Present 'ffmpeg')) { Write-Host 'ffmpeg absent : installation...'; Winget 'Gyan.FFmpeg'; RafraichirPath }
if (-not (Present 'node')) { Write-Host 'Node.js absent : installation...'; Winget 'OpenJS.NodeJS.LTS'; RafraichirPath }
Write-Host "Python : $py ; ffmpeg et Node.js présents."

Etape 'Environnement Python isolé'
New-Item -ItemType Directory -Force $Donnees | Out-Null
if (-not (Test-Path (Join-Path $Venv 'Scripts\python.exe'))) { & ([scriptblock]::Create("$py -m venv `"$Venv`"")) }
$PyVenv = Join-Path $Venv 'Scripts\python.exe'
& $PyVenv -m pip install --upgrade pip --quiet
& $PyVenv -m pip install -r (Join-Path $Racine 'python\requirements.txt') --quiet
& $PyVenv -m playwright install chromium

Etape 'Application de bureau'
Push-Location (Join-Path $Racine 'desktop')
npm install --include=dev --no-fund --no-audit --loglevel=error  # Electron est une dépendance de dev : forcée même si NODE_ENV=production
if (-not (Test-Path 'node_modules\electron')) { throw 'Electron ne s''est pas installé : vérifie ta connexion puis relance l''installateur.' }
Pop-Location

Etape 'Configuration'
$env:PYTHONPATH = Join-Path $Racine 'python'
& $PyVenv -c "from motivy_local import config; config.lire(); print('Configuration :', config.FICHIER)"
if ($Leger) {
    & $PyVenv -c "from motivy_local import config; config.ecrire({'leger': True}); print('Mode léger activé')"
}

Etape 'Branchement sur ton IA (OpenCode / Claude Code / Antigravity / Grok Build)'
& $PyVenv -m motivy_local.brancher_ia

if (-not $PasDeRaccourci) {
Etape 'Raccourci'
$Lanceur = Join-Path $Donnees 'Motivy.cmd'
@"
@echo off
set PYTHONPATH=$Racine\python
set MOTIVY_PYTHON=$PyVenv
cd /d "$Racine\desktop"
npm start
"@ | Set-Content -Encoding ASCII $Lanceur
$Bureau = [Environment]::GetFolderPath('Desktop')
$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $Bureau 'Motivy.lnk'))
$s.TargetPath = $Lanceur; $s.WorkingDirectory = (Join-Path $Racine 'desktop'); $s.WindowStyle = 7
$s.IconLocation = (Join-Path $Racine 'desktop\icon.ico'); $s.Save()
}

if ($PasDeRaccourci) { Write-Host "`nMotivy est installé." -ForegroundColor Green }
else { Write-Host "`nMotivy est installé. Double-clique sur le raccourci « Motivy » de ton bureau." -ForegroundColor Green }
Write-Host 'Au premier lancement, un écran te demande ton nom et ton style ; les modèles (détourage, transcription)'
Write-Host 'se téléchargent tout seuls la première fois. Ensuite, dans OpenCode, Claude Code, Antigravity ou Grok Build : « monte ma vidéo avec Motivy ».'
Write-Host "`nMotivy est gratuit. Si l'outil te sert, une étoile sur GitHub aide d'autres créateurs à le trouver :"
Write-Host 'https://github.com/rogerfarolix/motivy-studio' -ForegroundColor Cyan
