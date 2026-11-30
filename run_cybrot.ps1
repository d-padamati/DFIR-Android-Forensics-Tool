$ErrorActionPreference = "Stop"
$pythonCommand = Get-Command python.exe, python, py.exe, py -ErrorAction SilentlyContinue |
    Where-Object { $_.Source -notmatch "\\WindowsApps\\" } | Select-Object -First 1
if ($pythonCommand) {
    $pythonPath = $pythonCommand.Source
} else {
    $pythonCandidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python*\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Python\pythoncore-*\python.exe")
    )
    $pythonPath = Get-ChildItem -Path $pythonCandidates -File -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $pythonPath) {
    Write-Error "Python 3.10 or newer is required. Install Python from python.org, then run this script again."
    exit 1
}
& $pythonPath app.py
if ($LASTEXITCODE -ne 0) { throw "Cybrot exited with code $LASTEXITCODE." }
