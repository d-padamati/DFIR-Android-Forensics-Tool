$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
Set-Location $projectRoot

$buildEnv = Join-Path $projectRoot ".build-venv"
$buildPython = Join-Path $buildEnv "Scripts\python.exe"
if (-not (Test-Path -LiteralPath $buildPython)) {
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
        throw "Python 3.10 or newer is required to build. Install Python for Windows, then rerun this script."
    }
    $versionOutput = & $pythonPath --version 2>&1
    if ($LASTEXITCODE -ne 0 -or $versionOutput -notmatch "Python 3\.(10|11|12|13|14|15)\.") {
        throw "Cybrot requires Python 3.10 or newer. Found: $versionOutput"
    }
    & $pythonPath -m venv $buildEnv
    if ($LASTEXITCODE -ne 0) { throw "Could not create the isolated build environment." }
}

& $buildPython -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw "Could not install the Windows packaging dependency." }
& $buildPython -m PyInstaller --noconfirm --clean Cybrot.spec
if ($LASTEXITCODE -ne 0) { throw "The Windows app build failed." }

$bundle = Join-Path $projectRoot "dist\Cybrot"
$addonsTarget = Join-Path $bundle "addons"
New-Item -ItemType Directory -Force -Path $addonsTarget | Out-Null
Get-ChildItem -LiteralPath (Join-Path $projectRoot "addons") -Directory | ForEach-Object {
    $targetFolder = Join-Path $addonsTarget $_.Name
    New-Item -ItemType Directory -Force -Path $targetFolder | Out-Null
    Copy-Item -LiteralPath (Join-Path $_.FullName "plugin.json") -Destination $targetFolder -Force
    Copy-Item -LiteralPath (Join-Path $_.FullName "plugin.py") -Destination $targetFolder -Force
}
Copy-Item -LiteralPath (Join-Path $projectRoot "README.md") -Destination (Join-Path $bundle "README.txt") -Force
Write-Host "Build complete: $bundle\Cybrot.exe"
Write-Host "Copy the full Cybrot folder to the target Windows computer."
