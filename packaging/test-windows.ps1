$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$InstallDir = Join-Path $env:TEMP 'Autumn-Installer-Smoke-Test'
if ($env:RUNNER_TEMP) { $InstallDir = Join-Path $env:RUNNER_TEMP 'Autumn-Installed' }
$Installer = Join-Path (Get-Location) 'dist\installer\Autumn-Setup-4.0.exe'
$Install = Start-Process -FilePath $Installer -ArgumentList @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/DIR=`"$InstallDir`"") -PassThru
if (-not $Install.WaitForExit(120000)) { $Install.Kill(); throw 'Installer timed out' }
if ($Install.ExitCode -ne 0) { throw "Installer failed: $($Install.ExitCode)" }
$TestData = Join-Path $env:TEMP ('Autumn-Test-' + [guid]::NewGuid().ToString('N'))
New-Item -Path $TestData -ItemType Directory | Out-Null
$PreviousData = $env:AUTUMN_DATA_DIR
$PreviousPlatform = $env:QT_QPA_PLATFORM
try {
    $env:AUTUMN_DATA_DIR = Join-Path $TestData 'desktop'
    $env:QT_QPA_PLATFORM = 'offscreen'
    $Desktop = Start-Process -FilePath (Join-Path $InstallDir 'Desktop\Autumn.exe') -ArgumentList '--smoke-test' -PassThru
    if (-not $Desktop.WaitForExit(45000)) { $Desktop.Kill(); throw 'Desktop startup timed out' }
    if ($Desktop.ExitCode -ne 0) { throw "Desktop startup failed: $($Desktop.ExitCode)" }
    & (Join-Path $InstallDir 'DICOM\AutumnDICOM.exe') --help
    if ($LASTEXITCODE -ne 0) { throw 'Packaged DICOM CLI failed' }
    $ServerData = Join-Path $TestData 'server'
    $Server = Start-Process -FilePath (Join-Path $InstallDir 'Server\AutumnServer.exe') -ArgumentList @('--data-dir', "`"$ServerData`"", 'serve', '--local-http', '--port', '18080') -PassThru
    try {
        $Ready = $false
        for ($Attempt = 0; $Attempt -lt 30; $Attempt++) {
            if ($Server.HasExited) { throw "Packaged server exited: $($Server.ExitCode)" }
            try {
                $Health = Invoke-RestMethod -Uri 'http://127.0.0.1:18080/health' -TimeoutSec 2
                if ($Health.status -eq 'ok') { $Ready = $true; break }
            } catch { Start-Sleep -Seconds 1 }
        }
        if (-not $Ready) { throw 'Packaged server readiness failed' }
        $Login = Invoke-WebRequest -Uri 'http://127.0.0.1:18080/' -UseBasicParsing
        if ($Login.Content -notmatch 'csrf_token' -or $Login.Content -notmatch 'Sign in') { throw 'Packaged login template missing or broken' }
    } finally { if (-not $Server.HasExited) { Stop-Process -Id $Server.Id -Force } }
    $Uninstaller = Start-Process -FilePath (Join-Path $InstallDir 'unins000.exe') -ArgumentList @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART') -PassThru
    if (-not $Uninstaller.WaitForExit(120000)) { $Uninstaller.Kill(); throw 'Uninstall timed out' }
    if ($Uninstaller.ExitCode -ne 0) { throw 'Uninstall failed' }
    if (-not (Test-Path $TestData)) { throw 'Uninstaller removed data outside its installation directory' }
} finally {
    $env:AUTUMN_DATA_DIR = $PreviousData
    $env:QT_QPA_PLATFORM = $PreviousPlatform
    Remove-Item -Path $TestData -Recurse -Force
}
$Hash = (Get-FileHash -Path $Installer -Algorithm SHA256).Hash.ToLower()
"$Hash  Autumn-Setup-4.0.exe" | Set-Content -Path 'dist/installer/SHA256SUMS.txt' -Encoding ascii
Write-Output 'PASS: installer, desktop startup, DICOM CLI, server health/login and uninstall.'
