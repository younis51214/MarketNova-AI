$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

$local = "http://127.0.0.1:8501"
$public = "http://marketnovaai.dynv6.net"
$python = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
$key = Join-Path $HOME ".ssh\marketnova_serveo"

$mutex = New-Object System.Threading.Mutex(
    $false,
    "Local\MarketNovaPublicLauncher"
)

if (!$mutex.WaitOne(0)) {
    Write-Host "MarketNova launcher is already running."
    $mutex.Dispose()
    exit 1
}

function Test-Health($url) {

    try {
        $stamp = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()

        $response = curl.exe `
            --silent `
            --fail `
            --max-time 8 `
            -H "Cache-Control: no-cache" `
            "$url/health?t=$stamp" 2>$null

        if ($LASTEXITCODE -ne 0) {
            return $false
        }

        $data = $response | ConvertFrom-Json

        return (
            $data.application -eq "MarketNova AI" -and
            $data.status -eq "online"
        )
    }
    catch {
        return $false
    }
}

function Test-Page($url) {

    $stamp = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()

    $status = curl.exe `
        --silent `
        --max-time 10 `
        -H "Cache-Control: no-cache" `
        --output NUL `
        --write-out "%{http_code}" `
        "${url}?t=$stamp" 2>$null

    return (
        $LASTEXITCODE -eq 0 -and
        $status -eq "200"
    )
}

function Start-Backend {

    if (Test-Health $local) {
        return
    }

    $listener = Get-NetTCPConnection `
        -LocalPort 8501 `
        -State Listen `
        -ErrorAction SilentlyContinue

    if ($listener) {
        throw "Port 8501 occupied by an unverified service."
    }

    Write-Host "Starting Waitress backend..." -ForegroundColor Cyan

    Start-Process `
        -FilePath $python `
        -ArgumentList "-m waitress --listen=127.0.0.1:8501 app:app" `
        -WorkingDirectory $PSScriptRoot

    for ($i = 0; $i -lt 40; $i++) {

        Start-Sleep -Seconds 3

        if (Test-Health $local) {
            Write-Host "[PASS] Backend online." -ForegroundColor Green
            return
        }

        Write-Host "Waiting for backend initialization..."
    }

    throw "Backend startup timeout. Check Waitress terminal."
}

$sshArgs = @(
    "-T",
    "-p", "443",
    "-i", ('"' + $key + '"'),
    "-o", "IdentitiesOnly=yes",
    "-o", "StrictHostKeyChecking=yes",
    "-o", "HostKeyAlias=serveo.net",
    "-o", "ServerAliveInterval=30",
    "-o", "ServerAliveCountMax=3",
    "-o", "ConnectTimeout=15",
    "-o", "ExitOnForwardFailure=yes",
    "-R", "marketnovaai.dynv6.net:80:127.0.0.1:8501",
    "serveo.net"
)

$tunnel = $null
$opened = $false
$failures = 0

try {

    if (!(Test-Path $python)) {
        throw "Python virtual environment missing."
    }

    if (!(Test-Path $key)) {
        throw "Serveo SSH key missing."
    }

    Write-Host "MarketNova AI Public Deployment V2" -ForegroundColor Cyan

    Start-Backend

    if (!(Test-Page "$local/robots.txt")) {
        throw "Local robots.txt verification failed."
    }

    if (!(Test-Page "$local/sitemap.xml")) {
        throw "Local sitemap.xml verification failed."
    }

    Write-Host "[PASS] Local SEO endpoints online." -ForegroundColor Green

    while ($true) {

        if (!(Test-Health $local)) {

            Write-Host "[WARN] Backend unavailable." -ForegroundColor Yellow

            Start-Backend
        }

        if ($null -eq $tunnel -or $tunnel.HasExited) {

            $existing = Get-CimInstance Win32_Process `
                -Filter "Name='ssh.exe'" |
                Where-Object {
                    $_.CommandLine -like "*marketnovaai.dynv6.net:80:127.0.0.1:8501*" -and
                    $_.CommandLine -like "*serveo.net*"
                }

            if ($existing) {
                Write-Host "Existing Serveo session detected."
            }
            else {

                Write-Host "Connecting Serveo..." -ForegroundColor Cyan

                $tunnel = Start-Process `
                    -FilePath "ssh.exe" `
                    -ArgumentList $sshArgs `
                    -NoNewWindow `
                    -PassThru

                Start-Sleep -Seconds 15
            }
        }

        $healthy = Test-Health $public
        $homepage = Test-Page "$public/"

        if ($healthy -and $homepage) {

            $failures = 0

            Write-Host "[PASS] Public website online." -ForegroundColor Green

            if (!$opened) {
                Start-Process $public
                $opened = $true
            }
        }
        else {

            $failures++

            Write-Host "[WARN] Public connection failure $failures" -ForegroundColor Yellow

            if ($failures -ge 3) {

                if ($null -ne $tunnel -and !$tunnel.HasExited) {

                    Stop-Process `
                        -Id $tunnel.Id `
                        -ErrorAction SilentlyContinue

                    $tunnel = $null
                }
                else {
                    Write-Host "Check any existing manual Serveo session."
                }

                $failures = 0

                Write-Host "Retrying connection..." -ForegroundColor Yellow

                Start-Sleep -Seconds 15
            }
        }

        Start-Sleep -Seconds 15
    }
}
finally {

    if ($null -ne $tunnel -and !$tunnel.HasExited) {

        Stop-Process `
            -Id $tunnel.Id `
            -ErrorAction SilentlyContinue
    }

    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
