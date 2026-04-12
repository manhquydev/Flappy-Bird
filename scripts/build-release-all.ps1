param(
    [string]$PythonLauncher = "py",
    [string]$PythonVersion = "3.10",
    [string]$AppName = "FlappyBirdGesture",
    [switch]$SkipExe
)

$ErrorActionPreference = "Stop"

Write-Host "== Build Release: Start =="

Write-Host "[1/5] Running preflight..."
powershell -ExecutionPolicy Bypass -File .\scripts\release-preflight-check.ps1 `
    -PythonLauncher $PythonLauncher `
    -PythonVersion $PythonVersion

Write-Host "[2/5] Building source package..."
powershell -ExecutionPolicy Bypass -File .\scripts\build-source-zip-package.ps1

if (-not $SkipExe) {
    Write-Host "[3/5] Building Windows EXE package..."
    powershell -ExecutionPolicy Bypass -File .\scripts\build-windows-exe-with-pyinstaller.ps1 `
        -PythonLauncher $PythonLauncher `
        -PythonVersion $PythonVersion `
        -AppName $AppName
}
else {
    Write-Host "[3/5] Skipping EXE build (--SkipExe)."
}

Write-Host "[4/5] Generating checksums..."
$hashFile = "dist\release-sha256.txt"
if (Test-Path $hashFile) {
    Remove-Item -Force $hashFile
}
Get-ChildItem dist -Recurse -File | ForEach-Object {
    $h = Get-FileHash -Algorithm SHA256 $_.FullName
    "$($h.Hash)  $($_.FullName)" | Out-File -FilePath $hashFile -Append -Encoding utf8
}

Write-Host "[5/5] Build release completed."
Write-Host "Artifacts in ./dist"

