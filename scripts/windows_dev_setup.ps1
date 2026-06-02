param(
    [string]$PythonExe = "",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$VenvDir = Join-Path $RepoRoot ".venv"
$BasePythonFile = Join-Path $VenvDir "base-python.txt"

function Resolve-PythonExe {
    param([string]$Preferred)

    $candidates = @()
    if ($Preferred) { $candidates += $Preferred }
    if ($env:WORKBUDDY_PYTHON) { $candidates += $env:WORKBUDDY_PYTHON }
    $candidates += "C:\Users\LCD\.workbuddy\binaries\python\versions\3.13.12\python.exe"

    foreach ($candidate in $candidates) {
        if ($candidate -and (Test-Path $candidate)) {
            return (Resolve-Path $candidate).Path
        }
    }

    foreach ($commandName in @("py", "python")) {
        $command = Get-Command $commandName -ErrorAction SilentlyContinue
        if ($command) {
            return $command.Source
        }
    }

    throw "No Python executable found. Pass -PythonExe explicitly."
}

$ResolvedPython = Resolve-PythonExe -Preferred $PythonExe
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$CommandPreview = @(
    "$ResolvedPython -m venv `"$VenvDir`" --system-site-packages --without-pip",
    "$VenvPython -m pytest -q"
)

if ($DryRun) {
    Write-Output "DRY-RUN"
    $CommandPreview | ForEach-Object { Write-Output $_ }
    return
}

if (Test-Path $VenvDir) {
    Remove-Item -LiteralPath $VenvDir -Recurse -Force
}

& $ResolvedPython -m venv $VenvDir --system-site-packages --without-pip
New-Item -ItemType Directory -Force -Path (Join-Path $RepoRoot "instance\logs") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $RepoRoot ".test-tmp") | Out-Null
$ResolvedPython | Set-Content -Path $BasePythonFile -Encoding UTF8

Write-Output "Windows local environment is ready."
Write-Output "Python: $ResolvedPython"
Write-Output "Venv: $VenvPython"
Write-Output "Fallback runtime marker: $BasePythonFile"
