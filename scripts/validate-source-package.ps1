param(
    [string]$PackagePath
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($PackagePath)) {
    $latest = Get-ChildItem dist -File -Filter "flappy-bird-gesture-source-*.zip" |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1
    if (-not $latest) {
        throw "No source package found in dist/. Build one first."
    }
    $PackagePath = $latest.FullName
}

if (-not (Test-Path $PackagePath)) {
    throw "Package not found: $PackagePath"
}

$tmp = Join-Path "dist" "_validate_$(Get-Date -Format 'yyyyMMdd-HHmmss')"
New-Item -ItemType Directory -Path $tmp | Out-Null

try {
    Expand-Archive -Path $PackagePath -DestinationPath $tmp -Force
    $required = @(
        "main.py",
        "README.md",
        "requirements.txt",
        "flappy_bird_game\game.py",
        "flappy_bird_game\gesture_controller.py",
        "scripts\setup-python310-venv-and-run.ps1"
    )
    foreach ($item in $required) {
        $full = Join-Path $tmp $item
        if (-not (Test-Path $full)) {
            throw "Package validation failed. Missing: $item"
        }
    }
    Write-Host "Package validation passed: $PackagePath"
}
finally {
    if (Test-Path $tmp) {
        Remove-Item -Recurse -Force $tmp
    }
}

