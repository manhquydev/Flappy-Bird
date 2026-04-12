param(
    [string]$PythonLauncher = "py",
    [string]$PythonVersion = "3.10",
    [string]$AppName = "FlappyBirdGesture"
)

$ErrorActionPreference = "Stop"

function Invoke-PythonLauncher {
    param([string[]]$Args)
    & $PythonLauncher "-$PythonVersion" @Args
    if ($LASTEXITCODE -ne 0) {
        throw "Cannot run Python $PythonVersion via '$PythonLauncher'. Install Python $PythonVersion, then retry."
    }
}

Write-Host "[0/6] Checking Python command..."
Invoke-PythonLauncher @("--version")

Write-Host "[1/6] Creating or updating virtual environment..."
if (-not (Test-Path ".venv")) {
    Invoke-PythonLauncher @("-m", "venv", ".venv")
}
$Py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    throw "Virtual environment not found at $Py."
}

Write-Host "[2/6] Upgrading pip..."
& $Py -m pip install --upgrade pip

Write-Host "[3/6] Installing runtime dependencies..."
& $Py -m pip install -r requirements.txt

Write-Host "[4/6] Installing build dependencies..."
& $Py -m pip install -r requirements-build.txt

Write-Host "[5/6] Building Windows app folder with PyInstaller..."
& $Py -m PyInstaller `
    --noconfirm `
    --clean `
    --onedir `
    --windowed `
    --name $AppName `
    --collect-all mediapipe `
    --collect-all cv2 `
    --collect-all pygame `
    main.py

Write-Host "[6/6] Build completed."
Write-Host "Output: dist\$AppName\$AppName.exe"
