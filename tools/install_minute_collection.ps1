[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string] $RepositoryRoot = 'C:\Projects\TradingAgents',
    [Parameter(Mandatory)][string] $ArchiveRoot,
    [Parameter(Mandatory)][string] $OutputRoot,
    [string] $RuntimeRoot = '',
    [string] $InstallRoot = 'C:\TradingAgentsMaintenance',
    [string] $PythonExe = '',
    [ValidateSet('KR', 'US')][string] $RunMarket
)

$ErrorActionPreference = 'Stop'
if (-not $RuntimeRoot) { $RuntimeRoot = Join-Path $RepositoryRoot '.runtime' }
if (-not $PythonExe) { $PythonExe = Join-Path $RepositoryRoot '.venv\Scripts\python.exe' }
$stateRoot = Join-Path $RuntimeRoot 'local-automation'
$hours = @{ KR = 17; US = 7 }

if ($RunMarket) {
    if (-not $PSCmdlet.ShouldProcess($RunMarket, 'Collect regular-session minute bars')) { return }
    # US close falls on the following KST morning in both standard and daylight time.
    $seoulNow = [TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTimeOffset]::UtcNow, 'Korea Standard Time')
    $session = $seoulNow.Date
    if ($seoulNow.Hour -lt $hours[$RunMarket]) { $session = $session.AddDays(-1) }
    if ($RunMarket -eq 'US') { $session = $session.AddDays(-1) }
    $sessionDate = $session.ToString('yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture)
    Push-Location -LiteralPath $RepositoryRoot
    try {
        $env:PYTHONPATH = (Get-Location).Path
        $env:PYTHONUTF8 = '1'
        & $PythonExe -m tradingagents.dataflows.minute_store collect --market $RunMarket --date $sessionDate `
            --from-archive $ArchiveRoot --lookback-days 5 --root $OutputRoot --state-dir $stateRoot
        $code = $LASTEXITCODE
    } finally {
        Pop-Location
    }
    exit $code
}

$hiddenLauncher = Join-Path $InstallRoot 'run_powershell_hidden.vbs'
foreach ($market in 'KR', 'US') {
    $name = "LocalAutomation-minute-collection-$market"
    if ($PSCmdlet.ShouldProcess($name, 'Register daily minute collection after the regular session')) {
        if (-not (Test-Path -LiteralPath $hiddenLauncher -PathType Leaf)) {
            throw 'Install the local automation hidden launcher first.'
        }
        $identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
        $principal = New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
        $arguments = "//B //Nologo `"$hiddenLauncher`" `"$PSCommandPath`" -RunMarket $market -RepositoryRoot `"$RepositoryRoot`" -ArchiveRoot `"$ArchiveRoot`" -OutputRoot `"$OutputRoot`" -RuntimeRoot `"$RuntimeRoot`" -PythonExe `"$PythonExe`""
        $action = New-ScheduledTaskAction -Execute (Join-Path $env:SystemRoot 'System32\wscript.exe') -Argument $arguments
        $trigger = New-ScheduledTaskTrigger -Daily -At ([DateTime]::Today.AddHours($hours[$market]))
        $settings = New-ScheduledTaskSettingsSet -Priority 6 -MultipleInstances IgnoreNew -StartWhenAvailable `
            -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -Hidden -ExecutionTimeLimit (New-TimeSpan -Hours 2)
        Register-ScheduledTask -TaskPath '\TradingAgents\' -TaskName $name -Action $action -Trigger $trigger `
            -Principal $principal -Settings $settings -Force | Out-Null
    }
}
