$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw "Build command failed: $LASTEXITCODE" } }
py -3.12 -m venv .venv
Check-Exit
$Python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
& $Python -m pip install -r requirements.txt pyinstaller==6.16.0
Check-Exit
& $Python self_test.py
Check-Exit
& $Python -m PyInstaller --noconfirm --clean --onedir --windowed --name Autumn --add-data 'assets;assets' --add-data 'AUTUMN_USER_GUIDE.docx;.' --collect-all pydicom main.py
Check-Exit
& $Python -m PyInstaller --noconfirm --clean --onedir --name AutumnServer --add-data 'templates;templates' --add-data 'assets;assets' --collect-all pydicom server_cli.py
Check-Exit
& $Python -m PyInstaller --noconfirm --clean --onedir --name AutumnDICOM --collect-all pydicom dicom_network.py
Check-Exit
$Inno = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (-not (Test-Path $Inno)) { throw 'Install Inno Setup 6 from https://jrsoftware.org/isinfo.php, then rerun.' }
& $Inno packaging\autumn.iss
Check-Exit
