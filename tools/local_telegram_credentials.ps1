# This file contains no credentials. The optional CLIXML profile is encrypted
# by Windows DPAPI for the scheduled task user on this PC.
function Import-TradingAgentsTelegramCredentials {
    param([string] $Path = (Join-Path $PSScriptRoot 'tradingagents-telegram.credentials.xml'))
    # Never pass another project's generic credentials to old or rollback
    # snapshots. This touches only this launcher process, not User/Machine env.
    foreach ($name in @('TELEGRAM_BOT_TOKEN', 'TELEGRAM_NOTIFICATION_CHAT_ID', 'TELEGRAM_CHAT_ID')) {
        Remove-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue
    }
    $env:TRADINGAGENTS_TELEGRAM_ALLOW_LEGACY_ENV = '0'
    if (-not (Test-Path -LiteralPath $Path)) { return $false }
    # A present project profile is authoritative even when it is unreadable.
    try {
        $profile = Import-Clixml -LiteralPath $Path
        if ($profile.Project -cne 'TradingAgents' -or [string]$profile.BotId -cne '8432004971' -or
            $profile.BotToken -isnot [Security.SecureString] -or
            $profile.ChatId -isnot [Security.SecureString]) { throw 'Invalid profile' }
        $token = [Net.NetworkCredential]::new('', $profile.BotToken).Password
        $recipient = [Net.NetworkCredential]::new('', $profile.ChatId).Password
        if ($token -notmatch '^8432004971:[A-Za-z0-9_-]+$' -or $recipient -notmatch '^[1-9][0-9]*$') {
            throw 'Invalid profile'
        }
        $env:TRADINGAGENTS_TELEGRAM_BOT_TOKEN = $token
        $env:TRADINGAGENTS_TELEGRAM_NOTIFICATION_CHAT_ID = $recipient
        # Python performs getMe + getChat validation before the first send.
        return $true
    } catch {
        Remove-Item Env:TRADINGAGENTS_TELEGRAM_BOT_TOKEN -ErrorAction SilentlyContinue
        Remove-Item Env:TRADINGAGENTS_TELEGRAM_NOTIFICATION_CHAT_ID -ErrorAction SilentlyContinue
        Write-Warning 'TradingAgents Telegram profile unavailable; notifications fail closed.'
        return $false
    } finally {
        $token = $null
        $recipient = $null
        $profile = $null
    }
}
