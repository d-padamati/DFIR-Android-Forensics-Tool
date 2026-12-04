$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
Set-Location $projectRoot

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
    throw "Python 3.10 or newer is required. Install Python from python.org with Tcl/Tk selected, then rerun this installer."
}

$version = & $pythonPath --version 2>&1
if ($LASTEXITCODE -ne 0 -or $version -notmatch "Python 3\.(10|11|12|13|14|15)\.") {
    throw "Cybrot requires Python 3.10 or newer. Found: $version"
}
& $pythonPath -c "import tkinter" 2>$null
if ($LASTEXITCODE -ne 0) {
    throw "Tkinter is missing. Rerun the Python installer and enable Tcl/Tk support."
}

$venv = Join-Path $projectRoot ".venv"
$venvPython = Join-Path $venv "Scripts\python.exe"
if (-not (Test-Path -LiteralPath $venvPython)) {
    & $pythonPath -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create the Cybrot virtual environment." }
}
& $venvPython -m pip --version *> $null
if ($LASTEXITCODE -ne 0) {
    & $venvPython -m ensurepip --upgrade
    if ($LASTEXITCODE -ne 0) { throw "Could not initialize pip in the Cybrot virtual environment." }
}
& $venvPython -m pip install -r (Join-Path $projectRoot "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Could not install Cybrot requirements." }
& $venvPython -c "import tkinter; from PIL import Image, ImageTk"
if ($LASTEXITCODE -ne 0) { throw "Runtime dependency check failed." }
Write-Host "Cybrot is installed. Start it with: .\run_cybrot.ps1"
