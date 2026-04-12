param(
    [string]$PythonCommand = "py -3.10",
    [string]$AppName = "FlappyBirdGesture"
)

$ErrorActionPreference = "Stop"

Write-Host "[0/6] Checking Python command..."
try {
    Invoke-Expression "$PythonCommand --version" | Out-Null
}
catch {
    throw "Cannot run '$PythonCommand'. Install Python 3.10, then retry."
}

Write-Host "[1/6] Creating or updating virtual environment..."
if (-not (Test-Path ".venv")) {
    Invoke-Expression "$PythonCommand -m venv .venv"
}
$Py = ".\.venv\Scripts\python.exe"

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
