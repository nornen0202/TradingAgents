param(
    [ValidateSet("run-due", "publish", "paper", "autotrader", "review", "validate-kis", "strategy-kis", "research-kis", "refresh-kis", "health")][string] $Command,
    [string] $RepositoryRoot = "C:\Projects\TradingAgents",
    [string] $ArchiveRoot = "C:\TradingAgentsData\archive",
    [string] $RuntimeRoot = "",
    [ValidateRange(1024, 65535)][int] $ReviewPort = 8766,
    [ValidateSet("", "kr", "us")][string] $CatchUpMarket = "",
    [switch] $DryRun
)
$ErrorActionPreference = "Stop"
if ($CatchUpMarket -and $Command -ne 'research-kis') { throw 'Daily catch-up requires the research-kis lane.' }
if ([string]::IsNullOrWhiteSpace($RuntimeRoot)) { $RuntimeRoot = Join-Path $RepositoryRoot '.runtime' }
$stateRoot = Join-Path $RuntimeRoot "local-automation"
$pythonPath = Join-Path $RepositoryRoot ".venv\Scripts\python.exe"
. (Join-Path $PSScriptRoot 'local_automation_launcher_notifications.ps1')
$pythonInvoked = $false
$locationPushed = $false
$launcherErrorType = 'LocalRuntimeUnavailable'

# Resolve under the existing repository mutex. Four minute workers share this
# receipt so redundant remote fetches cannot delay a fresh observation past TTL.
# Only these commands may continue from the last verified revision when the
# remote cannot be reached: monitoring, risk management and the read-only viewer.
# Everything else, including every order-producing lane, still fails closed.
$script:LocalAutomationSourceStale = $null
function Resolve-LocalAutomationSourceRevision {
    param([string] $StateRoot, [string] $Command = '')
    $staleSourceCommands = @('health', 'autotrader', 'review')
    $script:LocalAutomationSourceStale = $null
    $receiptPath = Join-Path $StateRoot 'source-fetch.json'
    $cached = $false
    $now = [DateTimeOffset]::UtcNow
    $head = $null
    try { $head = (& git rev-parse fork/main 2>$null) } catch { $head = $null }
    if ($LASTEXITCODE -eq 0 -and $head -match '^[0-9a-f]{40}$' -and (Test-Path -LiteralPath $receiptPath)) {
        try {
            $receipt = Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
            $age = ($now - [DateTimeOffset]::Parse($receipt.checked_at)).TotalSeconds
            $cached = $receipt.revision -eq $head -and $age -ge 0 -and $age -lt 60
        } catch { $cached = $false }
    }
    if (-not $cached) {
        $fetchFailed = $false
        $savedSpeedLimit = $env:GIT_HTTP_LOW_SPEED_LIMIT
        $savedSpeedTime = $env:GIT_HTTP_LOW_SPEED_TIME
        try {
            # A stalled remote must not hold the repository mutex for the whole
            # task window: give up when the transfer stays below 1 kB/s for 30 s.
            $env:GIT_HTTP_LOW_SPEED_LIMIT = '1000'
            $env:GIT_HTTP_LOW_SPEED_TIME = '30'
            & git fetch fork main --quiet
            if ($LASTEXITCODE -ne 0) { $fetchFailed = $true }
        } catch { $fetchFailed = $true } finally {
            $env:GIT_HTTP_LOW_SPEED_LIMIT = $savedSpeedLimit
            $env:GIT_HTTP_LOW_SPEED_TIME = $savedSpeedTime
        }
        if ($fetchFailed) {
            # The remote is unreachable. Monitoring may continue from the last
            # revision this launcher fetched AND exported (its snapshot is
            # marked ready); anything else is the original fail-closed error.
            $verified = $null
            if ($Command -in $staleSourceCommands -and (Test-Path -LiteralPath $receiptPath)) {
                try {
                    $previous = Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
                    $candidate = [string]$previous.revision
                    $since = [DateTimeOffset]::Parse([string]$previous.checked_at).ToString('o')
                    if ($candidate -match '^[0-9a-f]{40}$' -and
                        (Test-Path -LiteralPath (Join-Path $StateRoot "source\$candidate\.source-ready"))) {
                        $verified = @{ revision = $candidate; since = $since }
                    }
                } catch { $verified = $null }
            }
            if (-not $verified) { throw 'Could not refresh fork/main.' }
            $script:LocalAutomationSourceStale = $verified
            return $verified.revision
        }
        $head = (& git rev-parse fork/main).Trim()
        if ($LASTEXITCODE -ne 0 -or $head -notmatch '^[0-9a-f]{40}$') { throw 'Invalid source revision.' }
        @{ revision = $head; checked_at = [DateTimeOffset]::UtcNow.ToString('o') } |
            ConvertTo-Json -Compress | Set-Content -LiteralPath $receiptPath -Encoding UTF8
    }
    return $head.Trim()
}

# Never change the user's checkout or the runner workspaces. Materialize a
# tracked, immutable main revision for each run; no credentials are copied.
try {
    if (-not (Test-Path -LiteralPath $pythonPath)) { throw "Local Python runtime is unavailable." }
    $launcherErrorType = 'StateDirectoryUnavailable'
    [IO.Directory]::CreateDirectory($stateRoot) | Out-Null
    $launcherErrorType = 'SourceFetchFailed'
    Push-Location $RepositoryRoot
    $locationPushed = $true
    # Both five-minute lanes share this checkout. Serialize the remote-ref update
    # and revision selection before taking the immutable snapshot's own lock.
    $repositoryIdentity = (Get-Location).ProviderPath.TrimEnd('\', '/').ToUpperInvariant()
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $repositoryKey = ([BitConverter]::ToString($sha.ComputeHash(
            [Text.Encoding]::UTF8.GetBytes($repositoryIdentity)))).Replace('-', '').ToLowerInvariant()
    } finally { $sha.Dispose() }
    $fetchMutex = [Threading.Mutex]::new($false, "Local\TradingAgentsSourceFetch-$repositoryKey")
    $fetchOwned = $false
    try {
        try { $fetchOwned = $fetchMutex.WaitOne(60000) } catch [Threading.AbandonedMutexException] { $fetchOwned = $true }
        if (-not $fetchOwned) { throw "Source refresh is still active." }
        $revision = Resolve-LocalAutomationSourceRevision -StateRoot $stateRoot -Command $Command
    } finally {
        if ($fetchOwned) { $fetchMutex.ReleaseMutex() }
        $fetchMutex.Dispose()
    }
    $launcherErrorType = 'SourceSnapshotUnavailable'
    $sourceRoot = Join-Path $stateRoot "source\$revision"
    $sourceMutex = [Threading.Mutex]::new($false, "Local\TradingAgentsSource-$revision")
    $sourceOwned = $false
    try {
        try { $sourceOwned = $sourceMutex.WaitOne(60000) } catch [Threading.AbandonedMutexException] { $sourceOwned = $true }
        if (-not $sourceOwned) { throw "Source snapshot preparation is still active." }
        if (-not (Test-Path -LiteralPath (Join-Path $sourceRoot ".source-ready"))) {
            $sourceParent = [IO.Path]::GetFullPath((Split-Path -Parent $sourceRoot))
            [IO.Directory]::CreateDirectory($sourceParent) | Out-Null
            $sourceRoot = Join-Path $sourceParent $revision
            $nonce = [Guid]::NewGuid().ToString('N')
            # Keep the staging path shorter than the final revision path so
            # extraction stays within the same Windows path-length envelope.
            $stagedSource = Join-Path $sourceParent ".$nonce"
            $zipPath = Join-Path $stateRoot "$revision-$nonce.zip"
            try {
                & git archive --format=zip "--output=$zipPath" $revision
                if ($LASTEXITCODE -ne 0) { throw "Could not export trusted source." }
                # Use the two-argument .NET Framework overload supported by
                # Windows PowerShell, independently of its Archive module.
                Add-Type -AssemblyName System.IO.Compression.FileSystem
                [IO.Compression.ZipFile]::ExtractToDirectory($zipPath, $stagedSource)
                Set-Content -LiteralPath (Join-Path $stagedSource ".source-ready") -Value $revision
                if ([IO.Directory]::Exists($sourceRoot)) {
                    $incompleteSource = Get-Item -LiteralPath $sourceRoot -Force
                    if ($incompleteSource.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                        throw 'Incomplete source cache is not an ordinary directory.'
                    }
                    [IO.Directory]::Move($sourceRoot, (Join-Path $sourceParent "$revision-incomplete-$nonce"))
                }
                [IO.Directory]::Move($stagedSource, $sourceRoot)
            } finally {
                [IO.File]::Delete($zipPath)
                if ([IO.Directory]::Exists($stagedSource)) {
                    $stagedItem = Get-Item -LiteralPath $stagedSource -Force
                    if ($stagedItem.FullName -eq $stagedSource -and
                        $stagedItem.Parent.FullName -eq $sourceParent -and
                        -not ($stagedItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                        Remove-Item -LiteralPath $stagedSource -Recurse -Force -ErrorAction SilentlyContinue
                    }
                }
            }
        }
    } finally {
        if ($sourceOwned) { $sourceMutex.ReleaseMutex() }
        $sourceMutex.Dispose()
    }
    $launcherErrorType = 'WorkerPreparationFailed'
    $telegramHelper = Join-Path $PSScriptRoot 'local_telegram_credentials.ps1'
    if (Test-Path -LiteralPath $telegramHelper) {
        . $telegramHelper
        $null = Import-TradingAgentsTelegramCredentials
    }
    $env:PYTHONUTF8 = "1"
    $env:TRADINGAGENTS_SOURCE_SHA = $revision
    # Never inherit a stale marker: it is set only when this run is on the last
    # verified revision after a failed fetch, and new entries stay blocked then.
    Remove-Item Env:TRADINGAGENTS_SOURCE_STALE_SINCE -ErrorAction SilentlyContinue
    if ($script:LocalAutomationSourceStale) {
        $env:TRADINGAGENTS_SOURCE_STALE_SINCE = [string]$script:LocalAutomationSourceStale.since
    }
    $env:TRADINGAGENTS_API_KEYS_PATH = Join-Path $RepositoryRoot "config\api_keys.json"
    $env:TRADINGAGENTS_PRISM_TELEGRAM_ARCHIVE_DIR = Join-Path (Split-Path -Parent $ArchiveRoot) 'prism-telegram-archive'
    $env:TRADINGAGENTS_YOUTUBE_ARCHIVE_DIR = Join-Path $ArchiveRoot "youtube-archive"
    $env:TRADINGAGENTS_MARKET_CALENDAR_CACHE_PATH = Join-Path $stateRoot "market-calendar.json"
    $env:TRADINGAGENTS_AUTOMATION_BACKEND = "local"
    $env:TRADINGAGENTS_SCHEDULED_CONSUMER_STATE_ROOT = $stateRoot
    # Large child-process temporary files belong on the configured runtime volume.
    $temporaryRoot = Join-Path $RuntimeRoot 'temp'
    [IO.Directory]::CreateDirectory($temporaryRoot) | Out-Null
    $env:TEMP = $temporaryRoot
    $env:TMP = $temporaryRoot
    $runtimeSettingsPath = Join-Path $stateRoot 'runtime-settings.json'
    if (Test-Path -LiteralPath $runtimeSettingsPath) {
        $runtimeSettings = Get-Content -LiteralPath $runtimeSettingsPath -Raw | ConvertFrom-Json
        if ($runtimeSettings.codex_binary) {
            $binaryPath = [string]$runtimeSettings.codex_binary
            if (-not [IO.Path]::IsPathRooted($binaryPath) -or -not [IO.File]::Exists($binaryPath)) {
                throw 'Configured Codex binary is unavailable.'
            }
            $env:CODEX_BINARY = $binaryPath
        }
        if ($runtimeSettings.codex_workspace_dir) {
            $workspacePath = [string]$runtimeSettings.codex_workspace_dir
            if (-not [IO.Path]::IsPathRooted($workspacePath)) { throw 'Codex workspace must be an absolute local path.' }
            [IO.Directory]::CreateDirectory($workspacePath) | Out-Null
            $env:TRADINGAGENTS_CODEX_WORKSPACE_DIR = [IO.Path]::GetFullPath($workspacePath)
        }
    }
    Set-Location $sourceRoot
    # A read-only probe can overlap a scheduled worker. Windows native
    # redirection keeps its file handle open for the worker's whole lifetime.
    $logName = if ($DryRun) { "$Command-dry-run-$PID.log" } elseif ($CatchUpMarket) {
        "$Command-catchup-$CatchUpMarket-$PID.log"
    } else { "$Command.log" }
    $logPath = Join-Path $stateRoot $logName
    $arguments = @("-u", "-m", "tradingagents.local_automation", $Command,
        "--archive-dir", $ArchiveRoot, "--state-dir", $stateRoot,
        "--runtime-dir", (Join-Path $RuntimeRoot "chatgpt-work"))
    if ($CatchUpMarket) { $arguments += @("--catch-up-market", $CatchUpMarket) }
    if ($DryRun) { $arguments += "--dry-run" }
    if ($Command -eq 'review') { $arguments += @('--review-port', [string]$ReviewPort) }
    $workerLogPath = $logPath
    $workerStartMarker = $null
    # Launchers may run a rollback revision without the rotating collector.
    # Its old native redirection remains compatible with those snapshots.
    if ($sourceRoot -and (Test-Path -LiteralPath (Join-Path $sourceRoot 'tradingagents\local_worker_logging.py'))) {
        $workerStartMarker = Join-Path $stateRoot ("$Command-worker-$PID-" + [Guid]::NewGuid().ToString('N') + '.started')
        $arguments = @('-u', '-m', 'tradingagents.local_worker_logging', '--log', $workerLogPath,
            '--started-marker', $workerStartMarker, '--') + $arguments
        $logPath = Join-Path $stateRoot "$Command-launcher-$PID.log"
    }
    # Windows PowerShell converts redirected native stderr to error records.
    # A recoverable Python warning must not terminate the worker mid-attempt.
    $savedErrorActionPreference = $ErrorActionPreference
    $launcherErrorType = 'WorkerLaunchFailed'
    $exitSentinel = [int]::MinValue
    $global:LASTEXITCODE = $exitSentinel
    try {
        $ErrorActionPreference = "Continue"
        & $pythonPath @arguments *>> $logPath
        $workerExitCode = $LASTEXITCODE
    } finally {
        # Native launch/redirection errors leave LASTEXITCODE unset. A real
        # Python exit, including failure, owns its existing terminal notification.
        $pythonInvoked = $LASTEXITCODE -ne $exitSentinel
        if ($workerStartMarker) {
            try {
                $pythonInvoked = [IO.File]::Exists($workerStartMarker) -and
                    [IO.File]::ReadAllText($workerStartMarker) -ceq 'STARTED'
                if ([IO.File]::Exists($workerStartMarker)) { [IO.File]::Delete($workerStartMarker) }
            } catch { Write-Warning 'Worker start receipt could not be read or removed.' }
        }
        $ErrorActionPreference = $savedErrorActionPreference
    }
    if (-not $pythonInvoked) { throw "Local Python worker could not start." }
    if ($workerExitCode -ne 0) {
        $failureLogs = if ($workerLogPath -ne $logPath) { "$workerLogPath and $logPath" } else { $logPath }
        throw "Local $Command failed. See $failureLogs"
    }
    if ($workerLogPath -and $logPath -ne $workerLogPath -and (Test-Path -LiteralPath $logPath -PathType Leaf)) {
        try {
            $launcherLog = Get-Item -LiteralPath $logPath -Force
            if ($launcherLog.Length -eq 0 -and -not ($launcherLog.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                [IO.File]::Delete($logPath)
            }
        } catch { Write-Warning 'Empty launcher log cleanup deferred.' }
    }
    # End worker process boundary.
} catch {
    if (-not $pythonInvoked -and -not $DryRun) {
        try { Send-LocalAutomationLauncherFailure -StateRoot $stateRoot -ErrorType $launcherErrorType }
        catch { Write-Warning 'Launcher notification remains pending; durable state or dispatch was unavailable.' }
    }
    throw
} finally {
    if ($locationPushed) { Pop-Location }
}
