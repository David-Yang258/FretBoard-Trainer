param([switch] $CheckOnly)

$ErrorActionPreference = "Stop"

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Definition
$projectRoot = (Resolve-Path -LiteralPath (Join-Path $scriptRoot "..")).Path
$mainFile = Join-Path $projectRoot "main.py"

function New-PythonCandidate {
    param(
        [string] $Command,
        [string[]] $Arguments,
        [string] $Label
    )

    return @{
        Command = $Command
        Arguments = $Arguments
        Label = $Label
    }
}

function Test-PythonCandidate {
    param($Candidate)

    $checkScript = "import sys, tkinter; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] < (3, 14) else 2)"
    $arguments = @()

    if ($Candidate["Arguments"]) {
        $arguments += $Candidate["Arguments"]
    }
    $arguments += "-c"
    $arguments += $checkScript

    try {
        & $Candidate["Command"] @arguments >$null 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    }
}

function Get-CondaPythonCandidate {
    $conda = Get-Command conda -ErrorAction SilentlyContinue
    if (-not $conda) {
        return $null
    }

    try {
        $basePath = & conda info --base 2>$null | Select-Object -First 1
    } catch {
        return $null
    }

    if (-not $basePath) {
        return $null
    }

    $pythonPath = Join-Path $basePath "python.exe"
    if (Test-Path -LiteralPath $pythonPath) {
        return New-PythonCandidate -Command $pythonPath -Arguments @() -Label "Conda Python"
    }

    return $null
}

function Get-PythonCandidate {
    $candidates = @()

    if (Get-Command py -ErrorAction SilentlyContinue) {
        $candidates += New-PythonCandidate -Command "py" -Arguments @("-3.13") -Label "Python 3.13"
        $candidates += New-PythonCandidate -Command "py" -Arguments @("-3.12") -Label "Python 3.12"
        $candidates += New-PythonCandidate -Command "py" -Arguments @("-3.11") -Label "Python 3.11"
    }

    $condaCandidate = Get-CondaPythonCandidate
    if ($condaCandidate) {
        $candidates += $condaCandidate
    }

    if (Get-Command python -ErrorAction SilentlyContinue) {
        $candidates += New-PythonCandidate -Command "python" -Arguments @() -Label "PATH Python"
    }

    foreach ($candidate in $candidates) {
        if (Test-PythonCandidate -Candidate $candidate) {
            return $candidate
        }
    }

    return $null
}

function Install-Python {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host "No compatible Python 3.11-3.13 was found, and winget is not available."
        Write-Host "Install Python 3.12 from https://www.python.org/downloads/windows/"
        Write-Host "During installation, enable: Add python.exe to PATH"
        return $false
    }

    Write-Host "No compatible Python 3.11-3.13 was found."
    Write-Host "Installing Python 3.12 with winget. This is only needed once."

    & winget install --exact --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Automatic Python installation failed. Check the network or install Python 3.12 manually."
        return $false
    }

    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = $machinePath + ";" + $userPath

    return $true
}

Set-Location -LiteralPath $projectRoot

$python = Get-PythonCandidate
if ($CheckOnly) {
    if ($python) {
        Write-Host ("Launcher check OK: " + $python["Label"])
    } else {
        Write-Host "Launcher check OK: no compatible Python detected"
    }
    exit 0
}

if (-not $python) {
    if (Install-Python) {
        $python = Get-PythonCandidate
    }
}

if (-not $python) {
    Write-Host "No usable Python was found. Install Python 3.12 and enable Add python.exe to PATH."
    exit 1
}

Write-Host ("Starting Fretboard Trainer with " + $python["Label"] + "...")
$runArguments = @()
if ($python["Arguments"]) {
    $runArguments += $python["Arguments"]
}
$runArguments += $mainFile
& $python["Command"] @runArguments

if ($null -eq $LASTEXITCODE) {
    exit 0
}

exit $LASTEXITCODE
