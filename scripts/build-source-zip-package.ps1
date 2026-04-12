param(
    [string]$OutputDir = "dist"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir | Out-Null
}

$timestamp = Get-Date -Format "yyyyMMdd-HHmm"
$zipPath = Join-Path $OutputDir "flappy-bird-gesture-source-$timestamp.zip"
$stage = Join-Path $OutputDir "_stage_source_$timestamp"

if (Test-Path $stage) {
    Remove-Item -Recurse -Force $stage
}
New-Item -ItemType Directory -Path $stage | Out-Null

$includePaths = @(
    "main.py",
    "README.md",
    "requirements.txt",
    "requirements-build.txt",
    ".gitignore",
    "flappy_bird_game",
    "scripts"
)

foreach ($path in $includePaths) {
    if (Test-Path $path) {
        Copy-Item -Recurse -Force $path $stage
    }
}

if (Test-Path $zipPath) {
    Remove-Item -Force $zipPath
}
Compress-Archive -Path (Join-Path $stage "*") -DestinationPath $zipPath -CompressionLevel Optimal
Remove-Item -Recurse -Force $stage

Write-Host "Source package created: $zipPath"

