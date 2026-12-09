<#
.SYNOPSIS
Registers and runs the R6 multi-lane shadow pass from a frozen, lane-only checkout.

.DESCRIPTION
The 63-session verification window (Docs/lane_preregistration_and_r5_r6_spec_20261208_ko.md) requires the
lane code and the preregistration file to stay unchanged until the window ends. The lane therefore runs from
its own detached checkout (default C:\Projects\TradingAgents-lane) that is never fast-forwarded, while every
other task keeps using the main checkout.

  -Install  copies this script to the maintenance directory and registers
            \TradingAgents\LocalAutomation-lane-shadow (every 5 minutes, two minutes after the operating
            autotrader, also at logon; StartWhenAvailable, IgnoreNew). Existing tasks are not touched.
  -Run      one pass: `lane_shadow run --market ALL`; writes the last result and failures under
            <state>\lane-shadow\. Exit code mirrors the pass.

The KIS key file is read from the main checkout through TRADINGAGENTS_API_KEYS_PATH; nothing is copied.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [switch] $Install,
    [switch] $Run,
    [string] $LaneRoot = 'C:\Projects\TradingAgents-lane',
    [string] $MainRoot = 'C:\Projects\TradingAgents',
    [string] $ArchiveRoot = 'C:\TradingAgentsData\archive',
    [string] $RuntimeRoot = '',
    [string] $InstallRoot = 'C:\TradingAgentsMaintenance',
    [string] $PythonExe = ''
)

$ErrorActionPreference = 'Stop'
if (($Install -and $Run) -or (-not $Install -and -not $Run)) { throw 'Pass exactly one of -Install or -Run.' }
if (-not $RuntimeRoot) { $RuntimeRoot = Join-Path $MainRoot '.runtime' }
if (-not $PythonExe) { $PythonExe = Join-Path $MainRoot '.venv\Scripts\python.exe' }
$stateRoot = Join-Path $RuntimeRoot 'local-automation'
$installed = Join-Path $InstallRoot 'run_lane_shadow.ps1'

if ($Run) {
    $outputRoot = Join-Path $stateRoot 'lane-shadow'
    New-Item -ItemType Directory -Force -Path $outputRoot | Out-Null
    $revision = ''
    try { $revision = (& git -C $LaneRoot rev-parse HEAD 2>$null) } catch { $revision = '' }
    $env:PYTHONUTF8 = '1'
    $env:PYTHONPATH = $LaneRoot
    $env:TRADINGAGENTS_API_KEYS_PATH = Join-Path $MainRoot 'config\api_keys.json'
    $env:TRADINGAGENTS_MARKET_CALENDAR_CACHE_PATH = Join-Path $stateRoot 'market-calendar.json'
    $env:TRADINGAGENTS_KIS_MARKET_CALENDAR_ENABLED = '1'
    $env:TRADINGAGENTS_SOURCE_SHA = [string]$revision
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    $OutputEncoding = [Text.UTF8Encoding]::new($false)
    $started = [DateTimeOffset]::UtcNow
    Push-Location -LiteralPath $LaneRoot
    try {
        $lines = & $PythonExe -m tradingagents.execution.lane_shadow --archive-dir $ArchiveRoot --state-dir $stateRoot run --market ALL 2>&1
        $code = $LASTEXITCODE
    } finally {
        Pop-Location
    }
    $text = ($lines | ForEach-Object { "$_" }) -join "`n"
    $record = [ordered]@{
        schema = 'tradingagents.lane-shadow-task/v1'
        started_at = $started.ToString('o')
        finished_at = [DateTimeOffset]::UtcNow.ToString('o')
        lane_checkout_revision = [string]$revision
        exit_code = $code
        output = $text.Substring(0, [Math]::Min($text.Length, 20000))
    }
    [IO.File]::WriteAllText((Join-Path $outputRoot 'last-run-output.json'), $text, [Text.UTF8Encoding]::new($false))
    $json = $record | ConvertTo-Json -Depth 4
    [IO.File]::WriteAllText((Join-Path $outputRoot 'last-run.json'), $json, [Text.UTF8Encoding]::new($false))
    if ($code -ne 0) {
        $failures = Join-Path $outputRoot 'failures.log'
        if ((Test-Path -LiteralPath $failures) -and (Get-Item -LiteralPath $failures).Length -gt 1MB) {
            Move-Item -LiteralPath $failures -Destination "$failures.1" -Force
        }
        Add-Content -LiteralPath $failures -Encoding utf8 -Value ("{0} exit={1} {2}" -f $started.ToString('o'), $code, $text.Substring(0, [Math]::Min($text.Length, 2000)))
    }
    exit $code
}

# -Install
foreach ($path in @($LaneRoot, $MainRoot)) {
    if (-not (Test-Path -LiteralPath $path -PathType Container)) { throw "Missing checkout: $path" }
}
$hidden = Join-Path $InstallRoot 'run_powershell_hidden.vbs'
if (-not (Test-Path -LiteralPath $hidden -PathType Leaf)) { throw 'Install the local automation hidden launcher first.' }
$name = 'LocalAutomation-lane-shadow'
if ($PSCmdlet.ShouldProcess($name, 'Register the R6 lane shadow task')) {
    Copy-Item -LiteralPath $PSCommandPath -Destination $installed -Force
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    $principal = New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
    $arguments = "//B //Nologo `"$hidden`" `"$installed`" -Run -LaneRoot `"$LaneRoot`" -MainRoot `"$MainRoot`" -ArchiveRoot `"$ArchiveRoot`" -RuntimeRoot `"$RuntimeRoot`" -PythonExe `"$PythonExe`""
    $action = New-ScheduledTaskAction -Execute (Join-Path $env:SystemRoot 'System32\wscript.exe') -Argument $arguments
    # The operating autotrader fires at :x1/:x6; the lane fires two minutes later.
    $timed = New-ScheduledTaskTrigger -Once -At ([DateTime]::Today.AddHours(21).AddMinutes(53)) `
        -RepetitionInterval (New-TimeSpan -Minutes 5) -RepetitionDuration ([TimeSpan]::FromDays(3650))
    $logon = New-ScheduledTaskTrigger -AtLogOn -User $identity
    $logon.Delay = 'PT3M'
    $settings = New-ScheduledTaskSettingsSet -Priority 6 -MultipleInstances IgnoreNew -StartWhenAvailable `
        -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -Hidden -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
    Register-ScheduledTask -TaskPath '\TradingAgents\' -TaskName $name -Action $action -Trigger @($timed, $logon) `
        -Principal $principal -Settings $settings -Force | Out-Null
}
