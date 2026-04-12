param(
    [string]$PythonLauncher = "py",
    [string]$PythonVersion = "3.10"
)

$ErrorActionPreference = "Stop"

function Invoke-PythonLauncher {
    param([string[]]$PythonArgs)
    & $PythonLauncher "-$PythonVersion" @PythonArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Cannot run Python $PythonVersion via '$PythonLauncher'. Install Python $PythonVersion, then retry."
    }
}

Write-Host "[0/4] Checking Python command..."
Invoke-PythonLauncher -PythonArgs @("--version")

Write-Host "[1/4] Creating virtual environment (.venv) with Python 3.10..."
if (Test-Path ".venv\Scripts\python.exe") {
    $existingVersion = & ".\.venv\Scripts\python.exe" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
    if ($LASTEXITCODE -eq 0 -and $existingVersion.Trim() -eq $PythonVersion) {
        Write-Host "Existing .venv already uses Python $PythonVersion."
    }
    else {
        Write-Host "Existing .venv version '$existingVersion' differs from required '$PythonVersion'. Recreating .venv..."
        Remove-Item -Recurse -Force ".venv"
    }
}
Invoke-PythonLauncher -PythonArgs @("-m", "venv", ".venv")

$Py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    throw "Virtual environment creation failed. Missing $Py"
}

Write-Host "[2/4] Upgrading pip..."
& $Py -m pip install --upgrade pip

Write-Host "[3/4] Installing runtime dependencies..."
& $Py -m pip install -r requirements.txt

Write-Host "[4/4] Starting game..."
& $Py main.py
