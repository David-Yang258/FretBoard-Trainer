param([switch] $CheckOnly)

$ErrorActionPreference = "Stop"

try {
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
} catch {
}

$projectRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
$mainFile = Join-Path $projectRoot "main.py"

function New-PythonCandidate {
    param(
        [string] $Command,
        [string[]] $Arguments,
        [string] $Label
    )

    [pscustomobject]@{
        Command = $Command
        Arguments = $Arguments
        Label = $Label
    }
}

function Test-PythonCandidate {
    param([pscustomobject] $Candidate)

    $checkScript = "import sys, tkinter; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] < (3, 14) else 2)"

    try {
        & $Candidate.Command @($Candidate.Arguments + @("-c", $checkScript)) *> $null
        return $LASTEXITCODE -eq 0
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
        $basePath = (& conda info --base 2>$null | Select-Object -First 1)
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
        Write-Host "未检测到可用的 Python 3.11-3.13，也未找到 winget。"
        Write-Host "请安装 Windows 10/11 的“应用安装程序”，或手动安装 Python 3.12 后再双击启动。"
        Write-Host "下载地址：https://www.python.org/downloads/windows/"
        return $false
    }

    Write-Host "未检测到可用的 Python 3.11-3.13。"
    Write-Host "正在通过 winget 安装 Python 3.12，这一步只在首次启动时需要。"

    & winget install --exact --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Python 自动安装失败。请检查网络，或手动安装 Python 3.12 后重试。"
        return $false
    }

    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machinePath;$userPath"

    return $true
}

Set-Location -LiteralPath $projectRoot

$python = Get-PythonCandidate
if ($CheckOnly) {
    if ($python) {
        Write-Host "Launcher check OK: $($python.Label)"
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
    Write-Host "仍未找到可用 Python。请安装 Python 3.12，并确认安装时勾选 Add python.exe to PATH。"
    exit 1
}

Write-Host "使用 $($python.Label) 启动 Fretboard Trainer..."
& $python.Command @($python.Arguments + @($mainFile))

if ($null -eq $LASTEXITCODE) {
    exit 0
}

exit $LASTEXITCODE
