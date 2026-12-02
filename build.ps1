param(
    [string]$Python = ".venv\Scripts\python.exe",
    [string]$MakeNsis = "makensis.exe"
)

$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    & $Python -m PyInstaller --noconfirm --clean --windowed --name 'Torrent Desk' --contents-directory 'TorrentDesk.runtime' --version-file 'windows-version.txt' --icon 'assets/app.ico' --add-data 'assets;assets' app.py
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }
    New-Item -ItemType Directory -Force -Path release | Out-Null
    & $MakeNsis /WX /V2 installer.nsi
    if ($LASTEXITCODE -ne 0) { throw 'NSIS failed.' }
    Get-Item -LiteralPath 'release\TorrentDesk-Setup-x64.exe'
} finally {
    Pop-Location
}
