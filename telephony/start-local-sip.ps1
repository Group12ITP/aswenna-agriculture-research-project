param([switch]$OfficerLab, [switch]$Integrated)

$ErrorActionPreference = 'Stop'
$sipRepo = Split-Path -Parent $PSScriptRoot
$sipRuntime = Join-Path $sipRepo '.runtime/local-sip'
$sipName = 'aswanna-private-sip'
if ($OfficerLab -and $Integrated) { throw 'Choose either -OfficerLab or -Integrated.' }
$sipMode = if ($OfficerLab) { 'officer-lab' } elseif ($Integrated) { 'integrated' } else { 'standard' }

$null = docker info --format '{{.ServerVersion}}' 2>$null
if ($LASTEXITCODE -ne 0) { throw 'Start Docker Desktop and wait for its engine.' }
$null = docker image inspect aswanna-local-pbx 2>$null
if ($LASTEXITCODE -ne 0) { throw 'Build aswanna-local-pbx using the command in telephony/README.md.' }

$sipExisting = docker inspect --type container --format '{{index .Config.Labels "com.aswanna.local-sip"}} {{.State.Running}}' $sipName 2>$null
if ($LASTEXITCODE -eq 0) {
    if ($sipExisting -ne '1 true') { throw "The Docker name $sipName is already in use." }
    if ($OfficerLab -or $Integrated) {
        $sipExistingMode = docker inspect --format '{{index .Config.Labels "com.aswanna.routing-mode"}}' $sipName
        if ($sipExistingMode -ne $sipMode) { throw "Stop the private test line before changing its routing: docker stop $sipName" }
    }
    Write-Output "The private extension is already running. See $sipRuntime\accounts.json."
    exit 0
}

if (-not (Test-NetConnection -ComputerName '127.0.0.1' -Port 9019 -InformationLevel Quiet -WarningAction SilentlyContinue)) {
    throw 'Start the Sinhala AudioSocket gateway and wait for it to be ready on port 9019.'
}

if ($OfficerLab) {
    $labCredentials = Join-Path $sipRepo '.runtime/officer-lab/credentials.json'
    if (-not (Test-Path -LiteralPath $labCredentials)) { throw 'Start Aswanna/scripts/run-officer-lab.mjs first.' }
    $labToken = (Get-Content -LiteralPath $labCredentials -Raw | ConvertFrom-Json).routingToken
    if ($labToken -notmatch '^[a-f0-9]{64}$') { throw 'The officer lab routing token is invalid.' }
    $labRoute = Invoke-RestMethod -Uri 'http://127.0.0.1:8730/api/call-availability/route' -TimeoutSec 3 -Headers @{ Authorization = "Bearer $labToken" }
    if ($labRoute -notin @('agent', 'officer')) { throw 'The officer lab did not return a call route.' }
    $env:CALL_ROUTING_TOKEN = $labToken
    $env:CALL_ROUTING_URL = 'http://host.docker.internal:8730/api/call-availability/route'
}
if ($Integrated) {
    $apiBase = 'http://127.0.0.1:8000/api/aswanna'
    $health = Invoke-RestMethod -Uri "$apiBase/integration-health" -TimeoutSec 60
    if ($health.service -ne 'Aswanna') { throw 'Start the main Aswanna API on port 8000 first.' }
    $routeToken = $env:CALL_ROUTING_TOKEN
    if (-not $routeToken) {
        $tokenFile = Join-Path $sipRepo '.runtime/aswanna/call-routing-token'
        if (-not (Test-Path -LiteralPath $tokenFile)) { throw 'Configure a call officer on the main Aswanna API first.' }
        $routeToken = (Get-Content -LiteralPath $tokenFile -Raw).Trim()
    }
    if ($routeToken -notmatch '^[A-Za-z0-9._~-]{32,256}$') { throw 'The integrated routing token is invalid.' }
    $mainRoute = Invoke-RestMethod -Uri "$apiBase/call-availability/route" -TimeoutSec 5 -Headers @{ Authorization = "Bearer $routeToken" }
    if ($mainRoute -notin @('agent', 'officer')) { throw 'The integrated Aswanna API did not return a call route.' }
    $env:CALL_ROUTING_TOKEN = $routeToken
    $env:CALL_ROUTING_URL = 'http://host.docker.internal:8000/api/aswanna/call-availability/route'
}

New-Item -ItemType Directory -Path $sipRuntime -Force | Out-Null
$sipAccounts = Join-Path $sipRuntime 'accounts.json'
if (-not (Test-Path -LiteralPath $sipAccounts)) {
    [ordered]@{
        'farmer-test' = [guid]::NewGuid().ToString('N')
        'aswanna-officer' = [guid]::NewGuid().ToString('N')
    } | ConvertTo-Json | Set-Content -LiteralPath $sipAccounts -Encoding UTF8
}

$sipConfigMount = 'type=bind,src=' + $PSScriptRoot + ',dst=/test,readonly'
$sipRuntimeMount = 'type=bind,src=' + $sipRuntime + ',dst=/run/aswanna-local,readonly'
$sipOptions = @('run', '--detach', '--rm', '--name', $sipName, '--label', 'com.aswanna.local-sip=1',
    '--label', "com.aswanna.routing-mode=$sipMode",
    '--memory', '320m', '--publish', '127.0.0.1:5070:5070/udp',
    '--publish', '127.0.0.1:10020-10029:10020-10029/udp',
    '--mount', $sipConfigMount, '--mount', $sipRuntimeMount,
    '--env', 'CALL_ROUTING_URL', '--env', 'CALL_ROUTING_TOKEN', '--entrypoint', 'python3')
$null = docker @sipOptions aswanna-local-pbx /test/run_local_pbx.py
if ($LASTEXITCODE -ne 0) { throw 'Docker could not start the private SIP extension.' }

for ($sipAttempt = 0; $sipAttempt -lt 25; $sipAttempt++) {
    $sipDialplan = docker exec $sipName asterisk -rx 'dialplan show 7000@aswanna-local' 2>$null
    if ($LASTEXITCODE -eq 0 -and ($sipDialplan -join ' ') -match 'aswanna-advisory,s,1') {
        Write-Output "Dial extension 7000 at 127.0.0.1:5070 over UDP. See $sipAccounts for the farmer-test password."
        exit 0
    }
    Start-Sleep -Milliseconds 400
}
throw "The private SIP extension did not load. Check docker logs $sipName."
