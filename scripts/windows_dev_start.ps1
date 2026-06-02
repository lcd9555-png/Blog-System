param(
    [string]$PythonExe = "",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$RunFile = Join-Path $RepoRoot "run.py"
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$BasePythonFile = Join-Path $RepoRoot ".venv\base-python.txt"

function Test-PythonModule {
    param(
        [string]$Executable,
        [string]$ModuleName
    )

    if (-not $Executable -or -not (Test-Path $Executable)) {
        return $false
    }

    & $Executable -c "import $ModuleName" *> $null
    return $LASTEXITCODE -eq 0
}

if ((Test-Path $VenvPython) -and (Test-PythonModule -Executable $VenvPython -ModuleName "flask")) {
    $ResolvedPython = $VenvPython
} elseif ($PythonExe) {
    $ResolvedPython = $PythonExe
} elseif (Test-Path $BasePythonFile) {
    $ResolvedPython = (Get-Content $BasePythonFile -Raw).Trim()
} else {
    throw "Missing Python runtime. Run scripts/windows_dev_setup.ps1 first or pass -PythonExe."
}

if ($DryRun) {
    Write-Output "DRY-RUN"
    Write-Output "$ResolvedPython `"$RunFile`""
    return
}

Push-Location $RepoRoot
try {
    $env:PYTHONIOENCODING = "utf-8"
    & $ResolvedPython $RunFile
}
finally {
    Pop-Location
}
