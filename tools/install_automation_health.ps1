[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string] $RepositoryRoot = "C:\Projects\TradingAgents",
    [string] $ArchiveRoot = "C:\TradingAgentsData\archive",
    [string] $RuntimeRoot = "",
    [string] $InstallRoot = "C:\TradingAgentsMaintenance",
    [ValidateSet(5, 10, 15, 30)][int] $IntervalMinutes = 10,
    [switch] $NoStart
)
# Registers a read-only watchdog. It never places orders: it only reads the
# HALT file, lane logs, the autotrader receipt and ledger, and sends one
# Telegram message per new problem (and one when it clears).
$ErrorActionPreference = 'Stop'
$installedScript = Join-Path $InstallRoot 'run_local_automation.ps1'
$hiddenLauncher = Join-Path $InstallRoot 'run_powershell_hidden.vbs'
if (-not (Test-Path -LiteralPath $installedScript) -or -not (Test-Path -LiteralPath $hiddenLauncher)) {
    throw 'Install the current local automation scripts (install_local_automation.ps1 -UpdateScriptsOnly) first.'
}
$name = 'LocalAutomation-health'
if ($PSCmdlet.ShouldProcess($name, 'Register the read-only automation health watchdog')) {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    $principal = New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
    $arguments = "//B //Nologo `"$hiddenLauncher`" `"$installedScript`" -Command health -RepositoryRoot `"$RepositoryRoot`" -ArchiveRoot `"$ArchiveRoot`""
    if (-not [string]::IsNullOrWhiteSpace($RuntimeRoot)) { $arguments += " -RuntimeRoot `"$RuntimeRoot`"" }
    $action = New-ScheduledTaskAction -Execute (Join-Path $env:SystemRoot 'System32\wscript.exe') -Argument $arguments
    $trigger = New-ScheduledTaskTrigger -Once -At ([DateTime]::Now.AddMinutes(1)) -RepetitionInterval (New-TimeSpan -Minutes $IntervalMinutes)
    $logon = New-ScheduledTaskTrigger -AtLogOn -User $identity
    $logon.Delay = 'PT3M'
    $settings = New-ScheduledTaskSettingsSet -Priority 6 -MultipleInstances IgnoreNew -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -Hidden -ExecutionTimeLimit (New-TimeSpan -Minutes 5)
    Register-ScheduledTask -TaskPath '\TradingAgents\' -TaskName $name -Action $action -Trigger @($trigger, $logon) -Principal $principal -Settings $settings -Force | Out-Null
    if (-not $NoStart) { Start-ScheduledTask -TaskPath '\TradingAgents\' -TaskName $name }
}
