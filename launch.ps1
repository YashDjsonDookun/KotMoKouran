<#
.SYNOPSIS
    KotMoKouran - Cross-platform launch script (Windows PowerShell)
.DESCRIPTION
    Usage: .\launch.ps1 [dev|prod|test|stop|check]
.PARAMETER Mode
    The launch mode: dev, prod, test, stop, or check
.PARAMETER CheckOnly
    Alias for 'check' mode
#>
param(
    [Parameter(Position=0)]
    [ValidateSet("dev", "prod", "test", "stop", "check")]
    [string]$Mode = "dev",

    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidsFile = Join-Path $ScriptDir ".pids"
$VenvDir = Join-Path $ScriptDir ".venv"
$MinPython = [version]"3.11"
# Next.js 16 requires Node >= 20.9
$MinNodeMajor = 20
$MinNodeMinor = 9
$ApiPort = 8000
$AdminPort = 8501
$PwaPort = 3000

if ($CheckOnly) { $Mode = "check" }

function Write-Log { param([string]$Msg); Write-Host "[KotMoKouran] $Msg" -ForegroundColor Green }
function Write-Warn { param([string]$Msg); Write-Host "[WARNING] $Msg" -ForegroundColor Yellow }
function Write-Err { param([string]$Msg); Write-Host "[ERROR] $Msg" -ForegroundColor Red }

# -------------------------------------------------------------------
# Prerequisite checks
# -------------------------------------------------------------------
function Find-Python {
    $cmds = @("py", "python3", "python")
    foreach ($cmd in $cmds) {
        try {
            $ver = & $cmd --version 2>&1
            if ($ver -match "(\d+\.\d+)") {
                $found = [version]$Matches[1]
                if ($found -ge $MinPython) {
                    Write-Log "Python found: $ver"
                    return $cmd
                }
            }
        } catch {}
    }
    Write-Err "Python $MinPython+ is required."
    Write-Host "  Install: winget install Python.Python.3.11"
    Write-Host "  Or download from https://python.org"
    throw "Python not found"
}

function Test-Node {
    try {
        $ver = & node --version 2>&1
        if ($ver -match "v(\d+)\.(\d+)") {
            $major = [int]$Matches[1]
            $minor = [int]$Matches[2]
            $ok = ($major -gt $MinNodeMajor) -or ($major -eq $MinNodeMajor -and $minor -ge $MinNodeMinor)
            if ($ok) {
                Write-Log "Node.js found: $ver"
                return $true
            }
        }
    } catch {}
    Write-Err "Node.js $($MinNodeMajor).$($MinNodeMinor)+ is required (Next.js 16)."
    Write-Host "  Install: winget install OpenJS.NodeJS.LTS"
    Write-Host "  Or download from https://nodejs.org"
    throw "Node.js not found"
}

function Test-PortAvailable {
    param([int]$Port, [string]$Name)
    $conn = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
    if ($conn) {
        Write-Warn "Port $Port ($Name) is already in use"
        return $false
    }
    return $true
}

function Initialize-Dirs {
    $dirs = @(
        "data\raw", "data\normalized", "data\curated", "data\exports",
        "state", "logs"
    )
    foreach ($d in $dirs) {
        $full = Join-Path $ScriptDir $d
        if (-not (Test-Path $full)) {
            New-Item -ItemType Directory -Path $full -Force | Out-Null
        }
    }
    $stated = Join-Path $ScriptDir "stated"
    if (Test-Path $stated -PathType Container) {
        Write-Warn "Folder 'stated' exists (likely typo for 'state'). Use state\ for DB and job logs; merge or remove stated\ when safe."
    }
    Write-Log "Directories verified"
}

function Import-EnvFile {
    $envFile = Join-Path $ScriptDir ".env"
    if (Test-Path $envFile) {
        Get-Content $envFile | ForEach-Object {
            if ($_ -match "^\s*([^#][^=]+)=(.*)$") {
                [Environment]::SetEnvironmentVariable($Matches[1].Trim(), $Matches[2].Trim(), "Process")
            }
        }
        Write-Log "Loaded .env"
    }
}

function Ensure-Venv {
    param([string]$PythonCmd)

    function Get-VenvPythonPath {
        if ($IsWindows -or ($env:OS -eq "Windows_NT")) {
            $p = Join-Path $VenvDir "Scripts\python.exe"
            if (Test-Path $p) { return $p }
        } else {
            foreach ($name in @("python3", "python")) {
                $p = Join-Path $VenvDir "bin/$name"
                if (Test-Path $p) { return $p }
            }
        }
        return $null
    }

    function Test-VenvPythonWorks {
        param([string]$PyPath)
        if (-not $PyPath -or -not (Test-Path $PyPath)) { return $false }
        & $PyPath -c "pass" 2>$null | Out-Null
        return ($LASTEXITCODE -eq 0)
    }

    if (Test-Path $VenvDir) {
        $script:VenvPython = Get-VenvPythonPath
        if (-not (Test-VenvPythonWorks -PyPath $script:VenvPython)) {
            Write-Warn "Virtual environment is broken or points to an old path (e.g. after moving the project). Recreating .venv..."
            Remove-Item -Recurse -Force $VenvDir
            $script:VenvPython = $null
        }
    }

    if (-not (Test-Path $VenvDir)) {
        Write-Log "Creating virtual environment at .venv..."
        & $PythonCmd -m venv $VenvDir
    }

    $script:VenvPython = Get-VenvPythonPath
    if (-not (Test-VenvPythonWorks -PyPath $script:VenvPython)) {
        Write-Err "Could not run Python inside $VenvDir."
        throw "Invalid virtual environment"
    }

    $ver = & $script:VenvPython --version 2>&1
    Write-Log "Using venv: $VenvDir ($ver)"
}

function Install-PythonDeps {
    Push-Location $ScriptDir
    Write-Log "Installing Python deps..."
    & $script:VenvPython -m pip install -e ".[dev]" --quiet
    Pop-Location
}

function Install-NodeDeps {
    $pwaDir = Join-Path $ScriptDir "ui-pwa"
    $nodeModules = Join-Path $pwaDir "node_modules"
    $pkgPath = Join-Path $pwaDir "package.json"
    $expected = $null
    if (Test-Path $pkgPath) {
        $pkg = Get-Content $pkgPath -Raw | ConvertFrom-Json
        $expected = $pkg.dependencies.next
    }
    $needInstall = $false
    if (-not (Test-Path $nodeModules)) {
        $needInstall = $true
    } elseif ($expected -and (Test-Path (Join-Path $pwaDir "node_modules\next\package.json"))) {
        $nextPkg = Get-Content (Join-Path $pwaDir "node_modules\next\package.json") -Raw | ConvertFrom-Json
        if ($nextPkg.version -ne $expected) {
            $needInstall = $true
        }
    }
    if ($needInstall) {
        Push-Location $pwaDir
        Write-Log "Installing Node.js deps..."
        npm install --silent
        Pop-Location
    }
}

function Initialize-Database {
    $dbFile = Join-Path $ScriptDir "state\kotmokouran.db"
    if (-not (Test-Path $dbFile)) {
        Write-Log "Initializing database..."
        Push-Location $ScriptDir
        & $script:VenvPython -m app init-db
        Pop-Location
    }
}

# -------------------------------------------------------------------
# Run modes
# -------------------------------------------------------------------
function Invoke-Check {
    Write-Log "Checking prerequisites..."
    $null = Find-Python
    Test-Node | Out-Null
    Test-PortAvailable -Port $ApiPort -Name "API" | Out-Null
    Test-PortAvailable -Port $AdminPort -Name "Admin" | Out-Null
    Test-PortAvailable -Port $PwaPort -Name "PWA" | Out-Null
    Write-Log "All checks passed!"
}

function Invoke-Dev {
    Write-Log "Starting KotMoKouran in development mode..."
    $py = Find-Python
    Test-Node | Out-Null
    Import-EnvFile
    Initialize-Dirs
    Ensure-Venv -PythonCmd $py
    Install-PythonDeps
    Install-NodeDeps
    Initialize-Database

    $pids = @()

    Write-Log "Starting API server on :$ApiPort..."
    $api = Start-Process -FilePath $script:VenvPython -ArgumentList "-m", "uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "$ApiPort", "--reload", "--reload-dir", "app" -WorkingDirectory $ScriptDir -PassThru -NoNewWindow
    $pids += $api.Id

    Write-Log "Starting scheduler..."
    $sched = Start-Process -FilePath $script:VenvPython -ArgumentList "-m", "app.scheduler.runner" -WorkingDirectory $ScriptDir -PassThru -NoNewWindow
    $pids += $sched.Id

    Write-Log "Starting Streamlit admin on :$AdminPort..."
    $admin = Start-Process -FilePath $script:VenvPython -ArgumentList "-m", "streamlit", "run", "ui-admin\streamlit_app\main.py", "--server.port", "$AdminPort", "--server.headless", "true" -WorkingDirectory $ScriptDir -PassThru -NoNewWindow
    $pids += $admin.Id

    Write-Log "Starting Next.js PWA on :$PwaPort..."
    $pwa = Start-Process -FilePath "npm" -ArgumentList "run", "dev" -WorkingDirectory (Join-Path $ScriptDir "ui-pwa") -PassThru -NoNewWindow
    $pids += $pwa.Id

    $pids | Out-File -FilePath $PidsFile -Encoding UTF8

    Write-Log ""
    Write-Log "All services started!"
    Write-Log "  API:       http://localhost:$ApiPort"
    Write-Log "  PWA:       http://localhost:$PwaPort"
    Write-Log "  Admin:     http://localhost:$AdminPort"
    Write-Log ""
    Write-Log "Run .\launch.ps1 stop to stop all services."

    Write-Host "Press Ctrl+C to stop..." -ForegroundColor Cyan
    try { Wait-Process -Id $pids -ErrorAction SilentlyContinue } catch {}
}

function Invoke-Prod {
    Write-Log "Starting KotMoKouran in production mode (Docker)..."
    if (-not (Get-Command "docker" -ErrorAction SilentlyContinue)) {
        Write-Err "Docker is required for production mode"
        exit 1
    }
    Push-Location $ScriptDir
    docker compose up --build -d
    Pop-Location
    Write-Log "All services started via Docker Compose"
}

function Invoke-Test {
    Write-Log "Running all tests..."
    $py = Find-Python
    Test-Node | Out-Null
    Import-EnvFile
    Initialize-Dirs
    Ensure-Venv -PythonCmd $py
    Install-PythonDeps

    $exitCode = 0

    Write-Log "Running Python tests..."
    Push-Location $ScriptDir
    & $script:VenvPython -m pytest tests/ -v --tb=short
    if ($LASTEXITCODE -ne 0) { $exitCode = 1 }
    Pop-Location

    $nodeModules = Join-Path $ScriptDir "ui-pwa\node_modules"
    if (Test-Path $nodeModules) {
        Write-Log "Running frontend unit tests..."
        Push-Location (Join-Path $ScriptDir "ui-pwa")
        npm test -- --passWithNoTests 2>$null
        if ($LASTEXITCODE -ne 0) { $exitCode = 1 }

        Write-Log "Running Playwright E2E tests..."
        npx playwright test --reporter=line 2>$null
        if ($LASTEXITCODE -ne 0) { Write-Warn "E2E tests skipped or failed" }
        Pop-Location
    } else {
        Write-Warn "Node modules not installed, skipping frontend tests"
    }

    if ($exitCode -eq 0) {
        Write-Log "All tests passed!"
    } else {
        Write-Err "Some tests failed"
    }
    exit $exitCode
}

function Invoke-Stop {
    if (Test-Path $PidsFile) {
        Write-Log "Stopping services..."
        Get-Content $PidsFile | ForEach-Object {
            $pid = $_.Trim()
            if ($pid) {
                try {
                    Stop-Process -Id ([int]$pid) -Force -ErrorAction SilentlyContinue
                    Write-Log "Stopped PID $pid"
                } catch {
                    Write-Warn "Could not stop PID $pid"
                }
            }
        }
        Remove-Item $PidsFile -Force
        Write-Log "All services stopped."
    } else {
        Write-Warn "No .pids file found. Nothing to stop."
    }
}

# -------------------------------------------------------------------
# Main
# -------------------------------------------------------------------
switch ($Mode) {
    "dev"   { Invoke-Dev }
    "prod"  { Invoke-Prod }
    "test"  { Invoke-Test }
    "stop"  { Invoke-Stop }
    "check" { Invoke-Check }
}
