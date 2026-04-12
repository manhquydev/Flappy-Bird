param(
    [string]$PythonCommand = "py -3.10"
)

$ErrorActionPreference = "Stop"

Write-Host "[0/4] Checking Python command..."
try {
    Invoke-Expression "$PythonCommand --version" | Out-Null
}
catch {
    throw "Cannot run '$PythonCommand'. Install Python 3.10, then retry."
}

Write-Host "[1/4] Creating virtual environment (.venv) with Python 3.10..."
Invoke-Expression "$PythonCommand -m venv .venv"

$Py = ".\.venv\Scripts\python.exe"

Write-Host "[2/4] Upgrading pip..."
& $Py -m pip install --upgrade pip

Write-Host "[3/4] Installing runtime dependencies..."
& $Py -m pip install -r requirements.txt

Write-Host "[4/4] Starting game..."
& $Py main.py
