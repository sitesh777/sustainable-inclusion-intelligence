$ErrorActionPreference = "Stop"

$workspaceRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Join-Path $workspaceRoot "project"
$frontendRoot = Join-Path $projectRoot "frontend"
$python = Join-Path $workspaceRoot ".venv\Scripts\python.exe"
$nextCli = Join-Path $frontendRoot "node_modules\next\dist\bin\next"
$backendProcess = $null
$frontendProcess = $null
$script:shutdownRequested = $false

function Test-LocalPort {
    param([int]$Port)

    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $result = $client.BeginConnect("127.0.0.1", $Port, $null, $null)
        return $result.AsyncWaitHandle.WaitOne(250) -and $client.Connected
    }
    finally {
        $client.Dispose()
    }
}

if (!(Test-Path -LiteralPath $python)) {
    throw "Project Python environment not found at $python. Create the workspace .venv first."
}
if (!(Test-Path -LiteralPath $nextCli)) {
    throw "Frontend dependencies are missing. Run 'npm ci' in project\frontend first."
}

$nodeCommands = @(
    Get-Command node.exe -All -ErrorAction SilentlyContinue
    Get-Command node -All -ErrorAction SilentlyContinue
)
$nodeCandidates = [System.Collections.Generic.List[string]]::new()
foreach ($nodeCommand in $nodeCommands) {
    if ($nodeCommand.Source -and (Test-Path -LiteralPath $nodeCommand.Source)) {
        $nodeCandidates.Add($nodeCommand.Source)
    }
}

$whereNode = & where.exe node.exe 2>$null
foreach ($candidate in $whereNode) {
    if ($candidate -and (Test-Path -LiteralPath $candidate)) {
        $nodeCandidates.Add($candidate)
    }
}

$userNodeDirectory = Join-Path $HOME ".node22"
if (Test-Path -LiteralPath $userNodeDirectory) {
    Get-ChildItem -LiteralPath $userNodeDirectory -Filter "node.exe" -File -Recurse -ErrorAction SilentlyContinue |
        ForEach-Object { $nodeCandidates.Add($_.FullName) }
}

if ($nodeCandidates.Count -eq 0) {
    throw "Node.js is not installed or is not on PATH."
}

$nodeCandidates = @($nodeCandidates | Select-Object -Unique)
$node = $null
$nodeVersions = [System.Collections.Generic.List[string]]::new()
foreach ($candidate in $nodeCandidates) {
    $versionOutput = & $candidate --version 2>$null
    if ($LASTEXITCODE -ne 0 -or $versionOutput -notmatch "^v?(\d+)\.(\d+)\.") {
        continue
    }

    $major = [int]$Matches[1]
    $minor = [int]$Matches[2]
    $nodeVersions.Add("$versionOutput ($candidate)")
    if (($major -eq 22 -and $minor -ge 13) -or $major -ge 24) {
        $node = $candidate
        $nodeVersion = $versionOutput
        break
    }
}
if (!$node) {
    $foundVersions = if ($nodeVersions.Count) {
        $nodeVersions -join "; "
    }
    else {
        "no runnable Node.js installation was found"
    }
    throw "Next.js requires Node.js 22.13+ or 24+. Found: $foundVersions."
}

foreach ($port in @(3000, 8000)) {
    if (Test-LocalPort -Port $port) {
        throw "Port $port is already in use. Stop the existing service and run this command again."
    }
}

$cancelHandler = [ConsoleCancelEventHandler] {
    param($sender, $eventArgs)
    $eventArgs.Cancel = $true
    $script:shutdownRequested = $true
}

[Console]::add_CancelKeyPress($cancelHandler)
try {
    Write-Host "Starting API at http://localhost:8000 ..."
    $backendProcess = Start-Process `
        -FilePath $python `
        -ArgumentList @("-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000") `
        -WorkingDirectory $projectRoot `
        -NoNewWindow `
        -PassThru

    Write-Host "Starting frontend at http://localhost:3000 ..."
    $frontendProcess = Start-Process `
        -FilePath $node `
        -ArgumentList @("node_modules\next\dist\bin\next", "dev", "--hostname", "127.0.0.1", "--port", "3000") `
        -WorkingDirectory $frontendRoot `
        -NoNewWindow `
        -PassThru

    $deadline = (Get-Date).AddSeconds(120)
    $ready = $false
    while ((Get-Date) -lt $deadline -and !$script:shutdownRequested) {
        $backendProcess.Refresh()
        $frontendProcess.Refresh()
        if ($backendProcess.HasExited) {
            throw "The API exited during startup (exit code $($backendProcess.ExitCode))."
        }
        if ($frontendProcess.HasExited) {
            throw "The frontend exited during startup (exit code $($frontendProcess.ExitCode))."
        }

        if ((Test-LocalPort -Port 8000) -and (Test-LocalPort -Port 3000)) {
            try {
                $apiResponse = Invoke-WebRequest -Uri "http://127.0.0.1:8000/ready" -TimeoutSec 3
                $webResponse = Invoke-WebRequest -Uri "http://127.0.0.1:3000/" -TimeoutSec 3
                if ($apiResponse.StatusCode -eq 200 -and $webResponse.StatusCode -eq 200) {
                    $ready = $true
                    break
                }
            }
            catch {
                Start-Sleep -Seconds 1
            }
        }
        else {
            Start-Sleep -Seconds 1
        }
    }

    if ($script:shutdownRequested) {
        return
    }
    if (!$ready) {
        throw "The services did not become ready within 120 seconds."
    }

    Write-Host ""
    Write-Host "Project is running. Opening http://localhost:3000"
    Write-Host "Press Ctrl+C to stop the frontend and API."
    Start-Process "http://localhost:3000"

    while (!$script:shutdownRequested) {
        Start-Sleep -Milliseconds 250
        $backendProcess.Refresh()
        $frontendProcess.Refresh()
        if ($backendProcess.HasExited) {
            throw "The API stopped unexpectedly (exit code $($backendProcess.ExitCode))."
        }
        if ($frontendProcess.HasExited) {
            throw "The frontend stopped unexpectedly (exit code $($frontendProcess.ExitCode))."
        }
    }
}
finally {
    [Console]::remove_CancelKeyPress($cancelHandler)
    foreach ($process in @($frontendProcess, $backendProcess)) {
        if ($null -ne $process) {
            $process.Refresh()
            if (!$process.HasExited) {
                Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
            }
            $process.Dispose()
        }
    }
    Write-Host "Project services stopped."
}
