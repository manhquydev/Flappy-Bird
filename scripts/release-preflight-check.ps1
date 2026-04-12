param(
    [string]$PythonLauncher = "py",
    [string]$PythonVersion = "3.10"
)

$ErrorActionPreference = "Stop"

function Write-Check($ok, $message) {
    if ($ok) {
        Write-Host "[OK] $message" -ForegroundColor Green
    }
    else {
        Write-Host "[FAIL] $message" -ForegroundColor Red
    }
}

function Test-Python {
    & $PythonLauncher "-$PythonVersion" --version | Out-Null
    return ($LASTEXITCODE -eq 0)
}

Write-Host "== Release Preflight Check =="

$pythonOk = Test-Python
Write-Check $pythonOk "Python $PythonVersion available via '$PythonLauncher'"
if (-not $pythonOk) {
    throw "Missing Python $PythonVersion. Install it before packaging release."
}

$requiredFiles = @(
    "main.py",
    "README.md",
    "requirements.txt",
    "requirements-build.txt",
    "scripts/build-source-zip-package.ps1",
    "scripts/build-windows-exe-with-pyinstaller.ps1"
)
foreach ($file in $requiredFiles) {
    Write-Check (Test-Path $file) "Required file: $file"
    if (-not (Test-Path $file)) {
        throw "Missing required file: $file"
    }
}

Write-Host "[INFO] Python versions detected:"
& $PythonLauncher -0

Write-Host "[INFO] Git status summary:"
if (Test-Path ".git") {
    git status --short
}
else {
    Write-Host "No git repo detected in current folder."
}

Write-Host "Preflight completed."

